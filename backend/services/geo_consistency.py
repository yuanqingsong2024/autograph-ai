"""Bounded editorial suggestions. No factual, review or publication decisions."""

import re
from decimal import Decimal

from fastapi import HTTPException

from backend.services.geo_copydesk import HEADING, TEMPLATE
from backend.services.geo_writing import TOPICS, claims, subject

LABELS = {key: aliases[0] for key, aliases in TOPICS.items()}
LIMIT = 1000


def conflicts(rows):
    # Compare each alternative to a representative; avoid quadratic pair expansion.
    seen = {}
    issues = []
    emitted = set()
    for index, row in enumerate(rows[:LIMIT], 1):
        for sentence in re.split(r"[。；！\n]", row.content):
            sentence = sentence.strip()
            if not sentence or re.search(r"[?？]|假设|如果|例如|可能|预计", sentence):
                continue
            name = subject(sentence)
            matches = list(claims(sentence))
            if not name or len(matches) != 1:
                continue
            kind, attrs, raw, unit = matches[0]
            if len(attrs) != 1:
                continue
            attr = next(iter(attrs))
            key = (name, kind, attr, unit)
            value = Decimal(raw) if kind == "quantity" else raw
            candidate = {
                "entry": row.id,
                "revision": row.revision,
                "title": row.title,
                "value": raw + unit
                if kind == "quantity"
                else ("支持" if raw else "不支持") + unit,
            }
            old, first = seen.setdefault(key, (value, candidate))
            marker = (first["entry"], row.id, key)
            if old == value or row.id == first["entry"] or marker in emitted:
                continue
            emitted.add(marker)
            issues.append(
                {
                    "subject": name,
                    "attribute": LABELS.get(attr, attr),
                    "left": first,
                    "right": candidate,
                }
            )
            if len(issues) > 50:
                return {
                    "items": issues[:50],
                    "truncated": True,
                    "scanned": index,
                }
    return {
        "items": issues,
        "truncated": len(rows) > LIMIT,
        "scanned": min(len(rows), LIMIT),
    }


def repair(content, fields):
    """Edit only non-quoted prose. Apply frozen terminology in one pass."""
    quotes = [f["text"] for f in fields.get("facts", []) if f.get("text")]
    standards = (fields.get("editorial_rules") or {}).get("standards") or {}
    terms = sorted(set(standards) | set(standards.values()), key=lambda t: (-len(t), t))
    pattern = (
        re.compile("|".join(map(re.escape, terms))) if terms and all(terms) else None
    )
    changes = []
    head = ""
    if depth := fields.get("depth"):
        from backend.services.geo_chapters import split

        try:
            head = split(content, depth)[0]
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    result = []
    for line in content[len(head) :].split("\n"):
        if HEADING.fullmatch(line) or any(q in line for q in quotes):
            result.append(line)
            continue
        revised = []
        for piece in re.findall(r"[^。！？]*[。！？]|[^。！？]+$", line):
            fixed = piece
            if pattern:
                fixed = pattern.sub(
                    lambda m: m[0] if m[0] in standards.values() else standards[m[0]],
                    fixed,
                )
            stripped = TEMPLATE.sub("", fixed)
            if len(stripped) >= 10:
                fixed = stripped
            if len(fixed) >= 12 and revised and fixed == revised[-1]:
                fixed = ""
            if fixed != piece:
                changes.append({"before": piece[:160], "after": fixed[:160]})
            if fixed:
                revised.append(fixed)
        result.append("".join(revised))
    text = head + "\n".join(result)
    if any(text.count(q) != content.count(q) for q in quotes):
        raise HTTPException(422, "批量修复不得改变绑定引文")
    if depth:
        from backend.services.geo_depth import length_ok

        if not length_ok(
            text, depth, (fields.get("editorial_rules") or {}).get("strict"), quotes
        ):
            raise HTTPException(422, "修复后篇幅或章节结构不符，请先手动补写")
    return text, changes
