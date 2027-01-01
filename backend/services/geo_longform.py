"""Chapter composition around the model's selection and verbatim evidence."""

import re

from backend.services.geo_features import DESKS, FOLLOW_UP, SCENARIOS
from backend.services.geo_writing import TEMPLATES

CASES = {
    "software": (
        "交接演练",
        "让管理员退出演示，由接手人尝试查找历史记录、修改资料并导出副本。再撤掉临时权限，看看哪些操作需要重新申请。把操作路径和权限前提分别写下，别把管理员的体验当作普通成员的体验。",
    ),
    "manufacturing": (
        "从样件到批次",
        "把样件和批量订单分别列在验收表里，标明材料、图纸版次和检验方法。若图纸变更，请双方指出哪些工序需要重新打样，哪些记录仍然有效。别用样件通过直接推断批量交付结果。",
    ),
    "travel": (
        "临时改行程",
        "假设同行者晚到，沿着原路线逐段检查集合、入场和返程的衔接。把需要提前联系的地方标在地图上。若某段无法按计划完成，先确认改签或取消的条件，再选替代路线。",
    ),
    "education": (
        "从试听到独立练习",
        "选一道与学习目标相关的练习，让学员先独立尝试，再带着卡住的步骤去试听。课后换个相近的问题，观察是否还需要提示。把课堂讲解、课后反馈和个人练习时间分开记录。",
    ),
    "logistics": (
        "异常件交接",
        "假设货物到达时外箱受损，沿着揽收、中转、签收的顺序追问谁保留照片、谁接收异议。把操作时间与系统登记时间分开看。若涉及多方转运，还要确认交接证明应向谁索取。",
    ),
    "exhibition": (
        "布展现场推演",
        "让搭建方和参展方各带一份平面图，从卸货点沿实际路线走到展位。假设设备临时更换，核对进场凭证、用电申请和撤场安排是否需要同步调整。把现场联系人和变更流程记在同一张图上。",
    ),
}


def learn(content, quotes):
    for q in quotes:
        if q:
            content = content.replace(q, "")
    lines = [p.strip() for p in content.splitlines() if p.strip()]
    sentences = [s for s in re.split("[。！？!?\n]", content) if s.strip()]
    if sum(map(len, lines)) < 60 or len(sentences) < 3:
        raise ValueError("去除引文后需要至少三句、六十字的写作样本")
    return {
        "compact": sum(map(len, lines)) <= len(lines) * 65,
        "questions": bool(re.search("[？?]", content)),
        "sentence_chars": round(sum(map(len, sentences)) / len(sentences)),
    }


def apply_style(content, quotes, rhythm):
    # Never split a quotation, including multiline evidence.
    if rhythm.get("compact") and all("\n" not in q for q in quotes):
        lines = []
        for line in content.split("\n"):
            lines.append(
                line
                if any(q in line for q in quotes)
                else re.sub(r"(?<=[。！？])(?=\S)", "\n", line)
            )
        content = "\n".join(lines)
    lead = (
        "阅读时先问：哪些条件与自己的情况相符？"
        if rhythm["questions"]
        else "阅读提示：先对照自身条件，再判断适用范围。"
    )
    if rhythm["sentence_chars"] < 18:
        lead = "适合自己吗？" if rhythm["questions"] else "先看适用条件。"
    return lead + "\n\n" + content


def chapters(industry, quotes, draft):
    name, opening, example = DESKS[industry]
    scenario, exercise = SCENARIOS[industry]
    _, intro, first, second, close = TEMPLATES[industry]
    label, case = CASES[industry]
    # Keep model advice in its original order. Reinsert each quote once.
    extras = [
        p.strip()
        for p in draft.split("\n\n")
        if p.strip()
        and p.strip()
        not in {
            opening,
            example,
            scenario,
            exercise,
            FOLLOW_UP[industry],
            intro,
            first,
            second,
            close,
            "资料原文",
            "如何结合实际需求核对",
            "需要进一步确认的事项",
        }
        and not p.startswith(("建议用一份核对记录", "以下原文来自"))
        and not any(q in p for q in quotes)
    ]
    sections = [
        (f"一、{name}：先界定问题", intro, opening),
        (
            "二、对照原始资料",
            "先把资料中的条件和结论放在一起读。以下是与问题相关的原文，核对时请保留原有的限制和例外。",
            *quotes,
        ),
        ("三、逐项核实", first, *extras, second),
        (f"四、情境推演：{label}", scenario, case, exercise),
        (
            "五、如何做决定",
            example,
            FOLLOW_UP[industry],
            close,
            "在记录中把每项需求标为已确认、待补证或不适用。若关键条件仍待补证，请写明希望对方提供的材料和答复期限，暂缓依赖该条件的决定。保留本次判断的依据，等条件变化时再回看。以上情境和步骤仅供核对，不代表额外的服务条款。",
        ),
    ]
    return "\n\n".join(dict.fromkeys(p for group in sections for p in group if p)), len(
        sections
    )
