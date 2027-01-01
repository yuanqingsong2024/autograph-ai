"""Explainable concept matching, not evidence of entailment."""

import re

from backend.services.geo_writing import normalized

# Actions and their objects are matched independently of word order.
GROUPS = (
    "核实|核验|查验|确认|检查|核对|复核|验证|查清|查明",
    "对照|比较|比对|对比",
    "保存|保留|备份|留存|存档",
    "索取|申请|获取|取得",
    "费用|成本|价格|花费|价钱|收费",
    "截止时间|截止日期|期限|有效期|到期日",
    "时间|日期|时段|日程|时刻",
    "场馆|场地|场所|地点",
    "成员|人数|席位|名额|用户数",
    "数据|记录|资料|信息",
    "导出|下载|取出",
    "文件|文档|表格|样表",
    "设备|机器|机型",
    "参数|规格|指标",
    "课程|教学|培训|课时",
    "交接|签收|收货|验收",
    "预约|预订|预定",
    "要求|条件|限制|前提",
    "许可|授权|权限",
    "差异|不同点|偏差|区别",
    "书面|书面形式|文字形式",
    "出发|出行|启程",
    "日志|操作记录|审计记录",
)
PATTERNS = tuple(re.compile(g) for g in GROUPS)
NEG = re.compile("禁止|不能|不可|无需|不应|没有|并非|不得|不必|不支持|无法")
ROLES = (
    "明确读者要做的决定",
    "对照原文与适用条件",
    "列出尚未确认的前提",
    "比较可替代的方案",
    "用反例检验限制",
    "说明证据采集办法",
    "辨析潜在误读",
    "验证条件变化的影响",
    "交代记录与交接",
    "给出有条件的取舍",
)


def concepts(text):
    return frozenset(i for i, p in enumerate(PATTERNS) if p.search(text))


def signature(text):
    return (
        concepts(text),
        bool(NEG.search(text)),
        tuple(re.findall(r"\d+(?:\.\d+)?", text)),
    )


def related(a, b):
    x, neg, nums = a
    y, other, counts = b
    return (
        neg == other
        and nums == counts
        and len(x & y) >= 3
        and bool(x & y & {0, 1, 2, 3})
        and len(x & y) * 5 >= 4 * len(x | y)
    )


def plan(outline, selected):
    support = [concepts(q) for q in selected]
    rows = []
    for i, heading in enumerate(outline):
        role = ROLES[round(i * (len(ROLES) - 1) / max(1, len(outline) - 1))]
        terms = concepts(heading)
        refs = [n for n, c in enumerate(support, 1) if terms & c]
        rows.append({"topic": heading, "role": role, "references": refs})
    return rows


def outline_review(chapters):
    previous = []
    findings = []
    for n, chapter in enumerate(chapters, 1):
        for sentence in re.split(r"[。！？\n]", chapter):
            if len(normalized(sentence)) < 8:
                continue
            key = signature(sentence)
            if len(key[0]) < 3:
                continue
            match = next(
                (idx for idx, old in previous if idx != n and related(key, old)), None
            )
            if match:
                findings.append(
                    {
                        "chapter": n,
                        "earlier": match,
                        "quote": sentence[:52],
                        "fix": "改用未出现的证据、适用边界或反例；不要只替换近义词",
                    }
                )
                break
            if len(previous) < 160:
                previous.append((n, key))
    return findings


def terminology(text, rules, quotes=()):
    for quote in sorted(set(quotes), key=len, reverse=True):
        if quote:
            text = text.replace(quote, "")
    for standard in (rules.get("standards") or {}).values():
        text = text.replace(standard, "")
    return [
        f"将「{alias}」改为「{canonical}」"
        for alias, canonical in (rules.get("standards") or {}).items()
        if alias in text
    ]


def actions(report):
    """Return editable remedies, not raw exceptions or unverified facts."""
    fixes = []
    review = report.get("semantic_review") or {}
    for flag in (*review.get("conflicts", []), *review.get("uncertain", [])):
        method = "核查原文，无法确认时改作待核实问题"
        for key, value in (
            ("字数", "用完整的对照或反例调整篇幅"),
            ("篇幅", "检查净正文和章节边界"),
            ("禁用", "移除禁用表达，再核对配套文案"),
            ("重复", "只重写重复的段落，引入新的判断依据"),
            ("重合", "更换本章场景和证据"),
            ("改为「", "按标准表述替换，保留原文不变"),
        ):
            if key in flag:
                method = value
                break
        fixes.append({"reason": flag[:120], "action": method})
    if not report.get("overall_passed") and not fixes:
        fixes.append(
            {
                "reason": "基础质检未通过",
                "action": "核对原文、来源、标题与必填结构后重新送审",
            }
        )
    return fixes[:8]
