"""Read-only line review: offer reversible edits, never manufacture evidence."""

import re

from backend.services.geo_edition import paragraphs
from backend.services.geo_narrative import questions, source_marks, time_marks


def soften(line):
    """Promote an existing yes/no question; do not remove conditions or infer answers."""
    first, sep, rest = line.partition("？")
    if (
        sep
        and first.startswith("请问")
        and len(first) > 6
        and not re.search(r"[。！]", first)
    ):
        return first[2:].lstrip("，、 ") + sep + rest
    question = re.match(
        r"^请(?:核实|确认|检查|核对)(?:一下)?([^。！？；，]*是否[^。！？；，]+)[。？]",
        line,
    )
    if question:
        return question[1] + "？" + line[question.end() :]
    return line


def combine_questions(line):
    """Report two simple open checks indirectly; neither answer is inferred."""
    match = re.fullmatch(
        r"([^。！？；：，、]{1,18}是否[^。！？；：，、]{1,16})？([^。！？；：，、]{1,18}是否[^。！？；：，、]{1,16})？",
        line,
    )
    if not match or match[1] == match[2] or len(line) > 48 or line.count("是否") != 2:
        return line
    if re.search(
        r"谁|何|哪些|吗|呢|请|假设|如果|能否|禁止|切勿|紧急|立即|必须|务必|\d", line
    ):
        return line
    return f"可分别核实{match[1]}，以及{match[2]}。"


def review(content, members, rules):
    lines = content.split("\n")
    # Keep line numbering identical to the textarea even with Unicode separators.
    plain = re.sub(r"[\r\v\f\x1c-\x1e\x85\u2028\u2029]", " ", content)
    flags = {p["line"]: p["flags"] for p in paragraphs(plain, members)}
    evidence = "\n".join(
        m["content"]
        for m in members
        if m.get("source_ids")
        and m.get("entry_type") != "prohibited_claim"
        and m.get("content")
    )
    references = [
        m
        for m in members
        if m.get("source_ids")
        and m.get("entry_type") != "prohibited_claim"
        and m.get("content")
    ]
    known_times = source_marks([m["content"] for m in references])
    timed = [m for m in references if time_marks(m["content"])]
    seen = {}
    protected = set()
    for m in members:
        quote = m.get("content")
        if quote and quote in content:
            protected.update(part.strip() for part in quote.split("\n") if part.strip())
    standards = rules.get("standards") or {}
    terms = sorted(set(standards) | set(standards.values()), key=len, reverse=True)
    pattern = re.compile("|".join(map(re.escape, terms))) if terms else None
    result = []
    previous = ""
    quotes = []
    fence = None
    directives = sum(s.startswith("请") for s in lines)
    for n, line in enumerate(lines, 1):
        text = line.strip()
        if not text:
            continue
        if fence:
            if text.startswith(fence):
                fence = None
            continue
        if text.startswith(("```", "~~~")):
            fence = text[:3]
            continue
        marks = time_marks(text)
        missing = [t for t in marks if t not in known_times]
        _, run = questions(text)
        caution = []
        if missing:
            caution.append(
                "来源未列明时间：" + "、".join(missing[:5]) + "。即使是假设也请核对"
            )
        if run >= 3:
            caution.append(
                f"连续 {run} 个问句，建议保留核心问题，其余改为说明或核对步骤"
            )
        caution.extend(flags.get(n, []))
        caution.extend(
            "禁用词：" + word
            for word in rules.get("avoid", [])
            if word and word in text
        )
        if text == previous:
            caution.append("与上段完全相同，请核对是否重复")
        previous = text
        locked = (
            bool(quotes)
            or text.startswith(("#", ">", "|", "- ", "* ", "!["))
            or any(q in line for q in protected)
            or bool(re.search(r'[“”「」‘’『』"\x60]|https?://', line))
        )
        if not locked:
            for sentence in re.split(r"[。！？]", text):
                phrase = re.sub(r"[，；、：\s]", "", sentence)
                if len(phrase) >= 12:
                    first = seen.setdefault(phrase, n)
                    if first != n:
                        caution.append(f"与第 {first} 行存在重复论述，建议合并")
            for statement in re.findall(r"[^。！？?]+(?:[。！]|$)", text):
                for term in re.findall(
                    r"内部报告|后台数据|认证证书|权威排名|独家授权|官方认证|实测结果|审计结论|客户好评率|获奖记录",
                    statement,
                ):
                    if term not in evidence:
                        caution.append("缺少可核实来源：" + term)
        caution = list(dict.fromkeys(caution))[:6]
        pairs = {"“": "”", "「": "」", "‘": "’", "『": "』", '"': '"'}
        for c in line:
            if quotes and c == quotes[-1]:
                quotes.pop()
            elif c in pairs:
                quotes.append(pairs[c])
        after = line
        reasons = []
        if not locked and not caution:
            if (
                not marks
                and run == 2
                and not any(
                    x in line
                    for x in ("支持", "可以", "允许", "无法", "开通", "导出", "退款")
                )
            ):
                after = combine_questions(line)
                if after != line:
                    reasons.append("把相邻提问合为两项待核内容，不推定答案")
            if directives >= 2 and line.startswith("请"):
                after = soften(line)
                if after != line:
                    reasons.append("减少重复指令，改成直接提问")
                else:
                    caution.append("多段以请开头，建议结合本段条件调整语气")
            if pattern and not caution:
                original = after
                after = pattern.sub(lambda m: standards.get(m[0], m[0]), after)
                if after != original:
                    reasons.append("统一品牌术语")
            cleaned = re.sub(
                r"^(\s*)(?:众所周知|综上所述|值得一提的是|不难看出)[，,]\s*(?=\S)",
                r"\1",
                after,
            )
            if cleaned != after:
                reasons.append("删去套话")
            after = re.sub(r"([，。；：])\1+", r"\1", cleaned)
            if cleaned != after:
                reasons.append("合并重复标点")
            sentences = re.findall(r"[^。！？]*[。！？]|[^。！？]+$", after)
            unique = "".join(
                s
                for i, s in enumerate(sentences)
                if not i or len(s) < 6 or s != sentences[i - 1]
            )
            if unique != after:
                after = unique
                reasons.append("删除连续重复句")
        if caution or reasons:
            result.append(
                {
                    "line": n,
                    "before": line,
                    "after": after if reasons and not caution else None,
                    "reasons": caution or reasons,
                    **(
                        {
                            "missing_times": missing[:5],
                            "references": [
                                {
                                    "revision": m.get("revision_id"),
                                    "text": m["content"][:160],
                                }
                                for m in (timed or references)[:3]
                            ],
                        }
                        if missing
                        else {}
                    ),
                    **({"question_run": run} if run >= 3 else {}),
                }
            )
    return result
