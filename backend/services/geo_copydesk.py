"""Long-form editorial controls on prose only. Never rewrite the source block."""

import re
from collections import Counter
from itertools import pairwise

from backend.services.geo_argument import outline_review
from backend.services.geo_writing import normalized

LENSES = {
    "software": "迁移者与接手人如何核对样表、协作规模与交接结果",
    "manufacturing": "采购方如何区分额定参数、实际工况、验收与售后范围",
    "travel": "同行者如何核对出行日期、场馆安排和临时变更",
    "education": "学员如何比较课程时间、练习投入与反馈预期",
    "logistics": "寄收双方如何核实交接时间、计量口径与签收分工",
    "exhibition": "参展团队如何协调布展、进场、场地边界与撤展交接",
}
VOICES = {
    "neutral": "客观陈述，区分已知和未知",
    "expert": "解释判断依据、限制条件和反例，避免绝对结论",
    "practical": "面向一线执行者，短句写清核对对象与可交付的记录",
}
FILLER = re.compile(
    r"在当今|随着.{0,10}(?:不断发展|飞速发展)|不言而喻|至关重要的是|值得一提的是|不可或缺的|本文将|让我们一起|显而易见"
)
CLAIM = re.compile(
    r"自带|内置|一键|必定|均可享受|随时可用|系统(?:提供|允许|记录|保存|生成)|(?:提供|拥有|可查看|可查询).{0,6}(?:日志|权限|记录|名单)|(?:可|能|允许)随时(?:取消|修改|退换)|(?:费用|价格|时长|期限|容量)(?:固定)?为"
)


def direction(industry, profile, rules):
    tone = profile.get("tone", "neutral")
    style = rules.get("cadence", "balanced")
    cadence = {
        "brief": "段落紧凑，优先用短句",
        "analysis": "先给判断条件，再解释原因与例外",
    }.get(style, "自然分段")
    return "；".join(
        filter(None, [LENSES.get(industry), VOICES[tone], cadence, brand_voice(rules)])
    )


def brand_voice(rules):
    perspective = {
        "reader": "站在读者立场，用第二人称提出具体问题",
        "advisor": "用独立顾问视角解释证据和边界，不代表品牌承诺",
        "team": "用团队复盘视角说明如何协作，不虚构经历",
    }.get(rules.get("perspective"))
    ending = {
        "question": "文末留一个待核实的问题",
        "action": "文末给出一个可执行的核查动作",
        "comparison": "文末对比两个选择的条件",
    }.get(rules.get("ending"))
    return "；".join(filter(None, [perspective, ending]))


def unsupported(sentence):
    return bool(CLAIM.search(sentence)) and not sentence.endswith(("？", "?"))


def fingerprint(text):
    plain = normalized(text)
    return (
        {plain[i : i + 5] for i in range(len(plain) - 4)} if len(plain) >= 18 else set()
    )


def similar(grams, prior):
    return bool(grams) and any(
        min(len(grams), len(old)) * 5 >= 4 * max(len(grams), len(old))
        and len(grams & old) * 5 >= 4 * max(len(grams), len(old))
        for old in prior
    )


def notes(prose):
    """Quality hints are distinct from blocking claims. Keep review output bounded."""
    sentences = re.findall(r"[^。！？\n]+[。！？]", prose)
    alerts = []
    seen = []
    leads = Counter()
    for sentence in sentences:
        grams = fingerprint(sentence)
        if FILLER.search(sentence):
            alerts.append("套话：" + sentence[:36])
        if similar(grams, seen):
            alerts.append("相似句：" + sentence[:36])
        if grams:
            seen.append(grams)
            leads[sentence[:5]] += 1
        if len(alerts) >= 5:
            break
    alerts.extend("句首多次重复：" + lead for lead, n in leads.items() if n >= 4)
    return alerts[:5]


HEADING = re.compile(r"^第([一二三四五六七八九十])章：([^\n]+)$", re.MULTILINE)
CONDITIONAL = re.compile(
    r"若|假如|如果|假设|可能|例如|确认|核实|咨询|询问|是否|建议|以免|假定|比如|不同|分别|此前|原先|未来|视情况|[？?]"
)


def flow_notes(body):
    """Flag dangling references and repetitive directive paragraphs for a human pass."""
    matches = list(HEADING.finditer(body))
    hints = []
    for i, heading in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        chapter = body[heading.end() : end].strip()
        label = f"第{heading[1]}章"
        if (not i and re.search("上一章|前文提到|如上文", chapter)) or (
            i == len(matches) - 1 and re.search("下一章|下文将|后文再", chapter)
        ):
            hints.append(f"{label}引用了不存在的前后章节，请改用具体条件")
        lead = re.findall(
            r"^(建议|请|可以|应当|首先|需要|务必|如果)", chapter, flags=re.MULTILINE
        )
        if any(n >= 4 for n in Counter(lead).values()):
            hints.append(f"{label}多段用相同指令开头，建议改用场景或对照说明")
        if "您" in chapter and re.search(r"你(?!们)", chapter):
            hints.append(f"{label}混用你和您，请统一读者称谓")
    return hints[:4]


def continuity(body):
    """Compare explicit claims across chapters, not questions or hypothetical scenarios."""
    from backend.services.geo_writing import claims, overlap, shingles, subject

    found = list(HEADING.finditer(body))
    previous = {}
    warnings, conflicts = flow_notes(body), []
    topics = []
    for i, heading in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(body)
        chapter = body[heading.end() : end]
        name = "第" + heading[1] + "章"
        grams = shingles(chapter)
        # Unordered bigrams catch reordered topics without treating them as factual errors.
        title = normalized(
            re.sub(r"如何|是否|哪些|核实|区分|什么|需要|中的|应当|请", "", heading[2])
        )
        terms = set(pairwise(title))
        for earlier, old, prior in topics:
            if len(grams) >= 60 and overlap(grams, old) >= 60:
                warnings.append(f"{earlier}与{name}正文大幅重合，请合并重复论述")
                break
            if len(terms & prior) >= 6 and overlap(terms, prior) >= 40:
                warnings.append(f"{earlier}与{name}标题主题相近，请核对分工或合并")
                break
        topics.append((name, grams, terms))
        for line in re.findall(r"[^。！？\n；]+[。！？；]?", chapter):
            line = line.strip()
            if not line or CONDITIONAL.search(line) or len(line) > 180 or "，" in line:
                continue
            who = subject(line)
            if not who:
                continue
            parts = list(claims(line))
            if len(parts) != 1:
                continue
            kind, attrs, value, unit = parts[0]
            if len(attrs) != 1:
                continue
            key = (who, kind, next(iter(attrs)), unit)
            if key in previous:
                other, first, old = previous[key]
                if name != other and value != first:
                    conflicts.append(
                        f"{other}与{name}口径冲突：{old[:42]} / {line[:42]}"
                    )
                    if len(conflicts) >= 5:
                        return conflicts, warnings[:4]
            else:
                previous[key] = (name, value, line)
    return conflicts, warnings[:4]


# Compare only substantive prose; quotes and chapter titles cannot earn coverage.
GENERIC = re.compile(
    r"如何|是否|哪些|什么|核实|分析|方法|问题|建议|进行|需要|具体|说明|通过|可以|一个|情况|以及|相关|检查|核对|首先|其次|最后"
)
TEMPLATE = re.compile(
    r"^(?:首先|其次|最后|总之|此外|同时|值得注意的是|由此可见|在此基础上|在这种情况下)[，,:：]"
)


def topic_words(value):
    return set(pairwise(normalized(GENERIC.sub("", value))))


def increment(section, previous):
    from backend.services.geo_writing import shingles

    grams = shingles(section)
    return round(100 * len(grams - previous) / len(grams)) if grams else 0


def inspect_copy(title, body, target, *, semantic=False):
    from backend.services.geo_chapters import split
    from backend.services.geo_writing import shingles

    try:
        _, headings, chapters = split(body, target)
    except ValueError:
        return {"alerts": ["章节结构异常，请检查编号和空行"], "sections": []}
    alerts = []
    seen = set()
    rows = []
    terms = topic_words(title)
    corpus = set()
    for i, (heading, part) in enumerate(zip(headings, chapters, strict=True), 1):
        words = topic_words(part)
        fresh = increment(part, seen)
        topics = topic_words(heading)
        hints = []
        if len(topics) >= 3 and not topics & words:
            hints.append("章名关键词未在正文出现")
        if seen and fresh < 55:
            hints.append("新增信息偏少，改用新证据或反例")
        lines = [s.strip() for s in re.split(r"[。！？\n]", part) if s.strip()]
        if sum(bool(TEMPLATE.match(s)) for s in lines) >= 3:
            hints.append("过渡词堆叠，改为直接说明判断依据")
        if (
            i > 1
            and lines
            and re.match(r"^(因此|据此|由此|所以)", lines[0])
            and not topic_words(lines[0])
            & topic_words(chapters[i - 2].splitlines()[-1])
        ):
            hints.append("结论与上一章末段缺少显式衔接")
        seen.update(shingles(part))
        corpus.update(words)
        rows.append({"chapter": i, "novelty": fresh, "hints": hints})
        alerts.extend(f"第{i}章：{hint}" for hint in hints)
    if len(terms) >= 3 and not terms & corpus:
        alerts.insert(0, "总标题与正文没有共同关键词，请核对选题")
    return {
        "alerts": alerts[:10],
        "sections": rows,
        "title_matches": len(terms & corpus),
        **({"semantic": outline_review(chapters)} if semantic else {}),
    }
