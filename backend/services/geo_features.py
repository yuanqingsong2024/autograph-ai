"""Evidence-first long-form editing. Only operate on bound quotations and complete advice."""

import re
from typing import Literal

from backend.services.geo_writing import normalized, overlap, shingles

Industry = Literal[
    "software", "manufacturing", "travel", "education", "logistics", "exhibition"
]

# An editorial dilemma and an actionable example per sector, not product claims.
DESKS = {
    "software": (
        "协作工具",
        "团队准备迁移资料时，演示能跑通和交接后能继续工作是两回事。不妨让实际接收文件的人也参加试用，看看他能否独立接手。",
        "选一份虚构的交接表，在原工具和备选工具里各走一遍流程。对照参与名单和交接结果，把丢失的字段、打不开的文件或需要额外操作的环节记下来，再决定哪些差异会影响迁移。",
    ),
    "manufacturing": (
        "设备采购",
        "同一份报价，采购关心交付边界，现场人员关心的是设备到了以后能否适用。把两边的疑问放在同一张验收记录上，更容易看清分歧。",
        "把现场工况和技术说明并排交给工程人员复核，让供应方注明参数适用的条件。如果现场条件发生变化，先确认原结论是否仍适用，再把答复写入验收约定。",
    ),
    "travel": (
        "行程安排",
        "决定出发时间之前，不妨从同行的人最晚能到场的时刻往回推。有时决定行程能否成行的，恰恰是没写在开放时间旁边的入场要求。",
        "试着把行程往后挪一段时间，看看会不会错过入场安排。把仍需确认的事项交给同行人分头核实，临行前核对当天公告，再把最终安排发给大家。",
    ),
    "education": (
        "课程选择",
        "课程介绍适合用来缩小选择范围，真正决定能否跟完的，往往是学习安排能否融进日常生活。可以拿自己最忙的一周做一次预演。",
        "把上课、练习和反馈分别标在日历上，标出和工作冲突的部分。带着这份日历向课程负责人了解缺课时如何衔接，以及作业反馈是否来得及用于下一次练习。",
    ),
    "logistics": (
        "寄送安排",
        "安排寄件时，发件人看到的是交接时间，收件人关心的却是何时能实际取到货。用一件典型货物把两端的需求串起来，才好判断方案是否合适。",
        "把货物交接、运输和签收画成一条时间线，标明各段由谁确认。若收货方临时不在场，提前询问交接如何改约、额外费用如何确认，并保留双方的书面答复。",
    ),
    "exhibition": (
        "参展筹备",
        "展位方案落地时，设计团队和现场团队常常面临不同的时间约束。比起只看效果图，不如先沿着展品进场的路线推演一遍。",
        "用一件最难搬运的展品做桌面推演，从卸货区一路核对到展位。把需要场地方协助的环节逐项列出来，提前确认进场凭证和交接责任，以免现场人员各自等待。",
    ),
}


def focus(facts, questions):
    """Narrow a crowded short snapshot only for a single explicit named subject.

    A second named subject, comparisons and ambiguous briefs keep the full input.
    Original snapshot remains the source of truth for validation.
    """
    if len(questions) != 1 or not 5 <= len(facts) <= 24:
        return facts
    question = normalized(questions[0])
    if re.search("比较|对比|分别|区别|两者|相比|以及|还是|哪家|哪些", question):
        return facts
    # Require a literal subject explicitly delimited by the author, not fuzzy similarity.
    names = re.findall(r"《([^《》]{3,40})》", questions[0])
    if len(names) != 1:
        return facts
    matched = [f for f in facts if names[0] in f["content"]]
    return matched if 2 <= len(matched) <= 4 else facts


# For decision-oriented briefs, use a concrete exception rather than a generic checklist.
SCENARIOS = {
    "software": (
        "如果接手项目的同事只拿到一份导出文件，他能不能还原原来的工作？迁移前先把这个问题问清楚，再看工具说明。",
        "找一位没有参与配置的同事做接收测试。请他标出无法辨认的内容，区分是缺少操作说明、文件字段不全，还是当前权限不足。把测试文件和软件版本一并保存，方便复核。",
    ),
    "manufacturing": (
        "采购会上，设备参数和售后条件常常分属不同附件。先确认它们是否指向同一型号和使用环境，再用来判断合同是否合适。",
        "假设设备换到另一处场地，哪些条件需要重新评估？请技术人员圈出受环境影响的项目，把保修边界和性能要求分开记录。涉及现场操作时，以专业评估和正式说明为准。",
    ),
    "travel": (
        "假如行程临时换了一天，原先的参观安排还能沿用吗？先把计划到访的日期和入场要求写在一起，再决定是否调整交通。",
        "把临时闭馆和错过预约分别当成一种可能情况，预先想好何时查询当天安排、由谁通知同行人。若找不到最新公告，先联系场馆，不要把往常的作息当作当日确认。",
    ),
    "education": (
        "工作日偶尔需要加班，还能不能跟上学习进度？先挑一个容易被工作占用的时段，看看它会影响哪一项学习安排。",
        "把一次完整的学习过程拆开：从进入课堂、完成练习到收到意见，哪一步最需要连续时间？把这个难点告诉授课方，请对方说明错过环节时能否衔接，别只按授课时长预留日程。",
    ),
    "logistics": (
        "一票货临近发出时才完成包装，原来的时间和费用估算还适用吗？在交给承运方之前，把最终包装和实际交接时间重新核对。",
        "如果出库晚于计划，先询问承运方是否要调整班次，再与收货人确认后续安排。费用则请按最终交货状态重新核算，保留重量记录和费用说明，便于查清差异来自哪一个环节。",
    ),
    "exhibition": (
        "参展名单临时变更时，最先需要重新确认的往往是进出场安排。把人员和展品的交接时间放在一起看，更容易找到缺口。",
        "假设搭建人员与撤场人员并非同一批人，请双方各自列出所需凭证、可用通道和时间窗口。将不一致的地方交给主办方确认，并指定现场联系人负责转达最后一次变更。",
    ),
}

FOLLOW_UP = {
    "software": "如果只有管理员完成了试用，还要请实际使用者复核关键步骤。先记录操作角色，再记录结果，否则很难判断差异来自工具本身还是权限设置。",
    "manufacturing": "验收人员可以在记录中预留异议栏。遇到参数口径不一致的情况，写下双方采用的测试条件、依据文件和待确认事项，避免仅凭口头答复签字。",
    "travel": "最后再从返程时间倒推，给入场核验和同行人集合留出余量。若当天还安排了其他活动，优先确认不能改期的部分，以免临时调整影响后续行程。",
    "education": "还可以拿一篇自己写过的练习询问老师：提交以后，会从哪些方面收到意见？能否根据意见再做修改？这类具体问题比笼统询问学习效果更容易得到有用的答复。",
    "logistics": "若寄件和收件双方对交接完成的理解不同，先约定以哪份记录为准。把实际交接时间与预计时间分开填写，出现延误时才容易找到需要跟进的人。",
    "exhibition": "展品离场后的交接也值得提前安排。请现场负责人注明由谁清点、在哪里交还物品，交接有差异时拍照留存，并将处理结果同步给相应的负责人。",
}


def feature(industry, title, quotes, body, questions=()):
    """Reflow the guarded model sections; never split an original fact, even across newlines."""
    name, opening, example = DESKS[industry]
    if re.search("如何|核对|确认|选择|对比|比较|安排|决策|评估", " ".join(questions)):
        opening, example = SCENARIOS[industry]
    if any("\n" in q or body.count(q) != 1 for q in quotes):
        return None
    lines = [p.strip() for p in body.split("\n\n") if p.strip()]
    if not lines or not lines[0].startswith("以下原文来自"):
        return None
    output = [opening]
    seen, removed, bound = [], 0, []
    advice = []
    for line in lines[1:]:
        if line.startswith("已核实原文："):
            quote = line.removeprefix("已核实原文：")
            if quote not in quotes:
                return None
            bound.append(quote)
            output.append("资料原文｜" + quote)
        elif line.endswith("？") and not re.match(
            r"^(准备工作|核实方法|待确认事项|易错之处|记录建议)：", line
        ):
            if advice:
                output.append("".join(advice))
                advice = []
            output.append(line)
        else:
            sentence = re.sub(
                r"^(准备工作|核实方法|待确认事项|易错之处|记录建议)：", "", line
            )
            grams = shingles(sentence)
            if any(
                normalized(sentence) == text or overlap(grams, prev) >= 86
                for text, prev in seen
            ):
                removed += 1
                continue
            seen.append((normalized(sentence), grams))
            advice.append(
                sentence
                if sentence.endswith(("。", "？", "！", "?", "!"))
                else sentence + "。"
            )
    if bound != quotes:
        return None
    output.extend(["".join(advice), example])
    result = "\n\n".join(p for p in output if p)
    if len(result) < 430:
        result += "\n\n" + FOLLOW_UP[industry]
    if not all(result.count(q) == 1 for q in quotes):
        return None
    return (name + "｜" + title)[:500], result, removed


def diagnostics(content, facts):
    plain = content
    for fact in sorted(set(facts), key=len, reverse=True):
        if fact:
            plain = plain.replace(fact, "")
    lines = [normalized(p) for p in plain.splitlines() if len(normalized(p)) >= 12][
        :100
    ]
    grams = [shingles(p) for p in lines]
    peak = max(
        (overlap(g, h) for i, g in enumerate(grams) for h in grams[:i]), default=0
    )
    return {
        "prose_chars": len(normalized(plain)),
        "max_paragraph_overlap": peak,
        "quoted": len({q for q in facts if q and q in content}),
    }
