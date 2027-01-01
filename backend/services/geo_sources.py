"""Bounded local text import. Each paragraph/row is a draft, never an approved fact."""

import hashlib
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import GEOKnowledgeEntry
from backend.schemas.geo_trusted import (
    KnowledgeEntryCreate,
    RevisionCreate,
    SourceCreate,
)
from backend.services.geo_knowledge_service import GEOKnowledgeService


def extract(filename, raw):
    suffix = Path(filename).suffix.lower()
    if suffix not in {".docx", ".xlsx", ".pdf"} or not 0 < len(raw) <= 4 * 1024**2:
        raise ValueError("仅支持不超过 4 MiB 的 docx、xlsx 或 PDF")
    if suffix == ".pdf":
        import pdfplumber

        with pdfplumber.open(BytesIO(raw)) as doc:
            if len(doc.pages) > 30:
                raise ValueError("每份 PDF 最多 30 页")
            for page in doc.pages:
                yield from (page.extract_text() or "").splitlines()
        return
    with ZipFile(BytesIO(raw)) as z:
        if (
            len(z.infolist()) > 500
            or sum(f.file_size for f in z.infolist()) > 16 * 1024**2
        ):
            raise ValueError("Office 文档解压后过大")
        if suffix == ".docx":
            data = z.read("word/document.xml")
            root = ElementTree.fromstring(data)
            for para in root.iterfind(".//{*}p"):
                yield "".join(t.text or "" for t in para.iterfind(".//{*}t"))
            return
    from openpyxl import load_workbook

    book = load_workbook(
        BytesIO(raw), read_only=True, data_only=False, keep_links=False
    )
    try:
        for sheet in book.worksheets:
            if sheet.sheet_state != "visible":
                continue
            if (sheet.max_row or 0) > 500 or (sheet.max_column or 0) > 30:
                raise ValueError("工作表最多 500 行、30 列")
            for row in sheet.iter_rows(max_row=501, max_col=30):
                if any(c.data_type == "f" for c in row):
                    raise ValueError("请将公式转为值后再导入")
                yield "｜".join(
                    str(c.value).strip() for c in row if c.value is not None
                )
    finally:
        book.close()


def prepare(files, stats=None):
    import unicodedata

    if stats is not None:
        stats.update(blanks=0, duplicates=0, cleaned=0)
    seen = set()
    result = []
    for name, raw in files:
        digest = hashlib.sha256(raw).hexdigest()
        count = 0
        for line in extract(name, raw):
            original = line
            line = " ".join(
                unicodedata.normalize(
                    "NFC", line.replace("\ufeff", "").replace("\u200b", "")
                ).split()
            )
            if not line:
                if stats is not None:
                    stats["blanks"] += 1
                continue
            if stats is not None and line != original:
                stats["cleaned"] += 1
            count += 1
            key = "doc-" + hashlib.sha256(line.encode()).hexdigest()
            if key in seen:
                if stats is not None:
                    stats["duplicates"] += 1
                continue
            seen.add(key)
            if len(line) > 1500 or len(seen) > 100:
                raise ValueError("每次最多 100 条，每条不超过 1500 字")
            result.append((name[:120], digest, key, line))
        if not count:
            raise ValueError("未提取到文字，请先对扫描件进行文字识别")
    return result


def existing_keys(db, kb, rows):
    return {
        k
        for (k,) in db.query(GEOKnowledgeEntry.entry_key)
        .filter_by(user_id=kb.user_id, knowledge_base_id=kb.id)
        .filter(GEOKnowledgeEntry.entry_key.in_([r[2] for r in rows]))
    }


def ingest(db, kb, rows):
    # Existing repository methods commit. Join an explicit parent transaction so
    # those commits only release savepoints, and roll back the entire batch on error.
    uid = kb.user_id
    existing = existing_keys(db, kb, rows)
    sources = {}
    created = []
    with Session(
        bind=db.connection(),
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    ) as nested:
        service = GEOKnowledgeService(nested)
        for name, digest, key, line in rows:
            if key in existing:
                continue
            if digest not in sources:
                source = service.create_source(
                    uid,
                    kb.id,
                    SourceCreate(source_type="file", title=name, content_hash=digest),
                )
                sources[digest] = source.id
            entry = service.create_entry(
                uid,
                kb.id,
                KnowledgeEntryCreate(
                    entry_key=key, entry_type="brand_fact", title=line[:80]
                ),
            )
            revision = service.create_revision(
                entry.id,
                uid,
                RevisionCreate(content=line, source_ids=[sources[digest]]),
            )
            created.append(revision.id)
    db.commit()
    return {"drafts": created, "skipped": len(existing)}
