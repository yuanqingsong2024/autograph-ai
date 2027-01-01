"""Approved delivery comparisons. Never expose a previous grant's text to a new client."""

from difflib import SequenceMatcher
from html import escape

from fastapi import HTTPException

from backend.models.geo_trusted_models import GEOAssetVersion as Version
from backend.models.geo_trusted_models import GEOHandoff
from backend.services import geo_handoff
from backend.services.geo_argument import terminology

LABELS = {
    "title": "标题",
    "content": "正文",
    "edition": "配套文案",
    "structure": "结构字段",
}


def changes(before, after):
    """Bound work and response size even for line-by-line imports."""
    if before == after:
        return []
    a, b = before.splitlines(), after.splitlines()
    if len(a) + len(b) > 1200:
        # Count the changed span as a single replacement instead of reporting
        # a one-line edit at line 1 or matching unbounded repeated paragraphs.
        start = 0
        while start < min(len(a), len(b)) and a[start] == b[start]:
            start += 1
        end_a, end_b = len(a), len(b)
        while min(end_a, end_b) > start and a[end_a - 1] == b[end_b - 1]:
            end_a -= 1
            end_b -= 1
        if end_a == end_b == start:
            return []
        ops = [
            (
                "insert"
                if start == end_a
                else "delete"
                if start == end_b
                else "replace",
                start,
                end_a,
                start,
                end_b,
            )
        ]
    else:
        ops = SequenceMatcher(None, a, b).get_opcodes()
    result = []
    for tag, i, j, k, l in ops:
        if tag == "equal":
            continue
        result.append(
            {
                "kind": tag,
                "start": i + 1,
                "target": k + 1,
                "before": "\n".join(a[i:j])[:300],
                "after": "\n".join(b[k:l])[:300],
                "removed": j - i,
                "added": l - k,
            }
        )
    return result


def client_report(db, ticket, batch):
    previous = geo_handoff.history(db, batch).filter(GEOHandoff.id < ticket.id).first()
    if not previous or previous.state != "resubmitted":
        return []
    if len(previous.versions) != len(batch.job_ids) or len(ticket.versions) != len(
        batch.job_ids
    ):
        raise HTTPException(409, "修订轮次不完整")
    ids = set(previous.versions + ticket.versions)
    versions = {
        v.id: v
        for v in db.query(Version).filter(
            Version.id.in_(ids),
            Version.user_id == batch.user_id,
            Version.approval_status == "approved",
            Version.generation_job_id.in_(batch.job_ids),
        )
    }
    rows = []
    for job, old, new in zip(
        batch.job_ids, previous.versions, ticket.versions, strict=True
    ):
        left, right = versions.get(old), versions.get(new)
        if (
            not left
            or not right
            or left.generation_job_id != job
            or right.generation_job_id != job
            or left.asset_id != right.asset_id
        ):
            raise HTTPException(409, "修订对照不可用")
        a, b = geo_handoff.visible(left), geo_handoff.visible(right)
        diff = changes(a["content"], b["content"])
        # Only changed field names and counts. No prior text, staff comments, or vote data.
        rows.append(
            {
                "fields": [label for k, label in LABELS.items() if a[k] != b[k]],
                "added": sum(h["added"] for h in diff),
                "removed": sum(h["removed"] for h in diff),
                "lines": [h["target"] for h in diff if h["added"]][:10],
            }
        )
    return rows


def appendix(doc):
    rows = doc.get("revisions") or []
    if not rows:
        return "<h2>首次交付或没有可对照的修订轮次</h2><p>请核对本轮目录，无需查阅上轮内容。</p>"
    parts = [
        "<h2>与上次退回稿对照</h2><p>按正文行统计，替换同时记为删除和新增，两版合计超过 1200 行时将首末变化之间的内容合并为一次替换，列出前十处变更起始行。只展示本轮授权内容。</p>"
    ]
    for item, row in zip(doc["items"], rows, strict=True):
        labels = "、".join(row["fields"]) or "未修改"
        lines = "、".join(map(str, row["lines"])) or "无新增"
        parts.append(
            f"<section><b>{escape(item['title'])}</b><p>{escape(labels)} · 新增 {row['added']} 行，删除 {row['removed']} 行 · 本轮位置：{lines}</p></section>"
        )
    return "".join(parts)


def style_report(content, rules, quotes=()):
    """Only evaluate explicit preferences. No content is sent to a provider."""
    import re

    prose = content
    for quote in sorted(set(quotes), key=len, reverse=True):
        if quote:
            prose = prose.replace(quote, "")
    paras = [
        p.strip()
        for p in prose.splitlines()
        if p.strip() and not re.match(r"^(原文依据|阅读说明|第.{1,3}章：|#)", p)
    ]
    text = "\n".join(paras)
    results = []

    def check(name, ok, suggestion):
        results.append(
            {"name": name, "passed": bool(ok), "hint": "" if ok else suggestion}
        )

    if text:
        for term in rules.get("avoid") or []:
            check("禁用语：" + term, term not in text, "移除或改写非引文中的禁用词")
        for term in rules.get("preferred") or []:
            check("推荐语：" + term, term in text, "在相关段落自然使用，不要强行插入")
        for alias, word in (rules.get("standards") or {}).items():
            if alias in text or word in text:
                check(
                    "标准词：" + word,
                    alias not in text.replace(word, ""),
                    "将「" + alias + "」统一为「" + word + "」",
                )
        if rules.get("cadence") == "brief":
            check("简洁执行", max(map(len, paras)) <= 180, "拆分超过 180 字符的长段")
        if rules.get("cadence") == "analysis":
            check(
                "条件分析",
                re.search("若|如果|前提|假设|条件", text),
                "说明判断成立的前提或例外",
            )
        voices = {
            "reader": ("读者提问", "您|你|读者|？"),
            "team": ("团队复盘", "团队|我们|分工|协作"),
            "advisor": ("独立顾问", "建议|对比|依据|边界|比较"),
        }
        endings = {
            "question": ("问题收尾", r"[？?]$"),
            "action": ("行动收尾", "核实|核对|询问|联系|检查|查阅|确认"),
            "comparison": ("比较收尾", "比较|对照|取舍|相比|差异|对比"),
        }
        for value, choices, part in [
            (rules.get("perspective"), voices, text),
            (rules.get("ending"), endings, paras[-1]),
        ]:
            if value in choices:
                label, pattern = choices[value]
                check(label, re.search(pattern, part), "核对项目偏好：" + label)
    return {
        "score": round(100 * sum(i["passed"] for i in results) / len(results))
        if results
        else None,
        "checks": results,
    }


def brand_check(branding, layout, rules, title, content, fields):
    branding = branding or {}
    layout = layout or {}
    warnings = []
    if not branding.get("publisher"):
        warnings.append("未配置出品方")
    if not branding.get("logo"):
        warnings.append("未配置标识")
    if not branding.get("footer"):
        warnings.append("未配置交付页脚")
    if (
        layout.get("accent")
        and branding.get("color")
        and layout["accent"].lower() != branding["color"].lower()
    ):
        warnings.append("报告强调色覆盖品牌色")
    edition = fields.get("edition") or {}
    copies = [
        title,
        content,
        edition.get("summary") or "",
        *(edition.get("channels") or {}).values(),
        layout.get("headline", ""),
        layout.get("introduction") or "",
        branding.get("footer", ""),
        branding.get("publisher", ""),
    ]
    text = "\n".join(copies)
    quotes = [q["text"] for q in fields.get("facts", []) if q.get("text")]
    warnings.extend(terminology(text, rules, quotes))
    for q in quotes:
        text = text.replace(q, "")
    warnings.extend(
        f"发现禁用词：{word}" for word in rules.get("avoid", []) if word in text
    )
    warnings.extend(
        f"未使用推荐词：{word}"
        for word in rules.get("preferred") or []
        if word not in text
    )
    return {
        "publisher": branding.get("publisher", ""),
        "warnings": warnings,
        "style": style_report(content, rules, quotes),
        "accent": layout.get("accent") or branding.get("color") or "#075c5a",
    }
