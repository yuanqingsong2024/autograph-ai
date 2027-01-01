"""Owner-only cross-batch handoff, with offline formatting checks."""

import json
import re
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import HTTPException, Response

from backend.services import geo_batches, geo_documents, geo_editorial
from backend.services.geo_argument import terminology
from backend.services.geo_edition import CHANNELS
from backend.services.geo_rights import active_branding, require


def check(title, content, fields, rules):
    """Project defaults, not promises of acceptance by a remote platform."""
    quotes = [
        f["text"]
        for f in fields.get("facts", [])
        if f.get("source_ids") and f.get("text")
    ]
    variants = (fields.get("edition") or {}).get("channels") or {}
    checks = []
    for key, label in CHANNELS.items():
        supplied = bool(variants.get(key))
        text = variants.get(key) or content
        limit = {"wechat": 20000, "social": 500, "qa": 5000}[key]
        issues = []
        if not title.strip() or len(title) > 64:
            issues.append("标题需要 1–64 字符")
        if not text.strip() or len(text) > limit:
            issues.append(f"正文需要 1–{limit} 字符，请调整篇幅")
        if not any(q in text for q in quotes):
            issues.append("至少保留一条可追溯的完整原文")
        if any(t in title + text for t in rules.get("avoid", []) if t):
            issues.append("命中当前品牌禁用词")
        issues.extend(terminology(title + "\n" + text, rules, quotes))
        if re.search(r"</?[a-zA-Z]|\{\{[^}]+\}\}|待填写|待补充", text + title):
            issues.append("请移除 HTML 或未填写占位符")
        if key == "qa" and not re.search("[?？]", title + text):
            issues.append("问答稿需要明确的问题")
        checks.append(
            {
                "channel": key,
                "label": label,
                "specific": supplied,
                "size": len(text),
                "limit": limit,
                "issues": issues,
            }
        )
    return checks


def bundle(db, campaign, pins, format_name="standard"):
    org = require(db, campaign, "white_label")["org_id"]
    if require(db, campaign, "batch_generation")["org_id"] != org:
        raise HTTPException(409, "组织已变化")
    if len({p.job for p in pins}) != len(pins):
        raise HTTPException(422, "不可重复选择同一任务")
    branding = active_branding(db, campaign)
    rules = geo_batches.preferences(campaign, org).get("rules", {})
    stream = BytesIO()
    index = []
    with ZipFile(stream, "w", ZIP_DEFLATED) as target:
        for p in sorted(pins, key=lambda x: (x.batch, x.job)):
            batch = geo_batches.batches(db, campaign, org).filter_by(id=p.batch).first()
            if not batch or p.job not in batch.job_ids:
                raise HTTPException(404, "所选批次或资产已不可用")
            task, v, fields = geo_editorial.approved(db, batch, p.job, p.version)
            checks = check(v.title, v.content, fields, rules)
            folder = f"batch-{p.batch}/job-{p.job}-v{v.version}"
            edition = fields.get("edition") or {}
            item = {
                "title": v.title,
                "content": v.content,
                "type": task.generation_type,
                "structure": {
                    k: fields[k] for k in geo_batches.EDITABLE_FIELDS if k in fields
                },
                # Never embed channel drafts in the main documents; only
                # individually checked copies are written below.
                "edition": {k: v for k, v in edition.items() if k != "channels"},
            }
            doc = geo_documents.projection(
                {"items": [item]}, f"批准稿 {p.job}", branding
            )
            formats = {
                "standard": ("md", "docx"),
                "office": ("docx", "pdf"),
                "editorial": ("md",),
            }
            for fmt in formats[format_name]:
                target.writestr(
                    f"{folder}/manuscript.{fmt}", geo_documents.download(doc, fmt).body
                )
            included = []
            for result in checks:
                if result["specific"] and not result["issues"]:
                    key = result["channel"]
                    target.writestr(f"{folder}/{key}.txt", edition["channels"][key])
                    included.append(key)
            index.append(
                {
                    "folder": folder,
                    "title": v.title,
                    "revision": v.version,
                    "included": included,
                    "review": [
                        {
                            "platform": r["label"],
                            "passed": not r["issues"],
                            "has_copy": r["specific"],
                        }
                        for r in checks
                    ],
                }
            )
        target.writestr("catalog.json", json.dumps(index, ensure_ascii=False, indent=2))
    return Response(
        stream.getvalue(),
        media_type="application/zip",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": 'attachment; filename="approved-delivery.zip"',
        },
    )
