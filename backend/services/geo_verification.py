"""Turn an isolated question into a testable comparison in strict prose."""

import re

# A comparison names two different things to look for, never a claim that
# either exists. Keep the actual issue and qualification from the local draft.
CONTRASTS = (
    (
        "取消|改期|延期|延迟|推迟",
        "核对变更条件时，可区分提出申请的时间和收到答复的时间",
        "若答复未明确生效范围，可先确认旧安排是否仍适用",
    ),
    (
        "授权|代签|本人|委托",
        "核对交接要求时，可分别确认身份材料和授权范围",
        "若拟由他人接手，宜先核实是否允许委托及所需的证明",
    ),
    (
        "工况|扬程|额定|功率",
        "比较标称参数和现场表现前，可先核对测量位置和运行条件",
        "若工况发生变化，宜向技术人员确认原来的测试结果能否用于比较",
    ),
    (
        "容量|席位|名额",
        "核实容量时，可先问清按登记总数还是按同时使用的人数计算",
        "若临时增加人员，需核对可用名额与申请条件，不能只看上限",
    ),
    (
        "作业|提交|收稿",
        "确认材料是否送达时，可区分发送记录与对方的接收凭据",
        "若多次提交同一材料，可逐次记录版本与接收时间，核实以哪份为准",
    ),
    (
        "数据|栏位|字段",
        "检查字段内容时，可以对照一份原始样本，特别留意空值和单位",
        "若两份记录无法直接对照，可先检查同名字段的含义是否一致",
    ),
    (
        "签字|签名|签收",
        "核对签收材料时，可确认签字人、签收时间与交接对象是否相符",
        "若交接记录缺少签收信息，可先向接收人询问并注明待核事项",
    ),
    (
        "试用|测试|试验|演示",
        "比较测试结果时，应先确认样本、环境和判断标准一致",
        "若演示和实际使用有差别，可记录重现差异的条件",
    ),
    (
        "导出|下载|字段|表格",
        "比较文件内容时，可以分别核对字段名称、行数和空白值",
        "若样表与原始内容不符，可按字段逐项对照变动位置",
    ),
    (
        "课程|教师|学习|授课",
        "核实课程安排时，可分开询问授课时间和课后练习要求",
        "若课程调整，可先对照调整前后的进度和适用人群",
    ),
    (
        "路线|交通|出发|到达|行程",
        "对照行程时，可将计划出发时间与实际抵达时间分开记录",
        "若出发地点有变，可重新核实衔接安排和预计用时",
    ),
    (
        "保修|维修|售后",
        "核实保修条件时，可分别询问期限、适用对象与除外条款",
        "若对保修有疑问，可对照故障出现时间和首次报修记录",
    ),
    (
        "人数|名单|人员|成员|用户",
        "比较名单时，可区分已登记、实际参与和中途退出的人",
        "若名单发生变化，可按变动日期核对加入或退出的记录",
    ),
    (
        "安全|风险|危险",
        "判断风险时，可区分已观察到的情况和仍待验证的假设",
        "若现场条件与原文不符，应先向专业人员核实风险",
    ),
    (
        "标准|合格|验收|质量",
        "核实验收条件时，可区分抽查结果和整体表现",
        "如双方判断不一，可以比较验收标准和取样方式",
    ),
    (
        "流程|步骤|手续|顺序",
        "核实步骤时，可区分哪些是前提、哪些仅在例外情形下适用",
        "若流程中断，可记录最后确认的步骤和仍缺少的材料",
    ),
    (
        "说明|规定|条款|要求|政策",
        "对照条款时，可分清强制条件和可协商的建议",
        "若有多份说明，可先查阅各自的适用范围和发布顺序",
    ),
    (
        "计划|方案|选择|安排",
        "比较方案时，可分别列出不可缺少的条件和可以调整的偏好",
        "若原计划有变，可先核对哪些前提仍成立、哪些需要重查",
    ),
    (
        "记录|保存|保留",
        "留存材料时，可分别记录发生时间、记录人和核实状态",
        "若记录不全，可对照原始材料标明缺失之处和待确认的问题",
    ),
    (
        # Calendar exceptions and effective dates share one chapter budget.
        "日期|时间|时段|上午|下午|周末|开放|节假日|工作日|平日",
        "核对时间时，先区分通知发布日和实际生效日",
        "如果日程临时调整，可按生效日期对照新旧安排",
    ),
    (
        "版本|更新|变更|修改|调整",
        "对照变更前后的版本时，先找出受影响的对象",
        "若只保留了最新版本，可向发布方核实变更范围",
    ),
    (
        "型号|规格|参数|性能|设备|工况",
        "比较参数前，可以先确认型号、单位和测试条件一致",
        "若实测结果与标称值不同，先核对测量时的工况",
    ),
    (
        "限制|适用|范围|条件|例外",
        "判断适用范围时，可分开核实一般条件和例外条款",
        "边界不清时，不妨比较条件相同与条件改变后的情况",
    ),
    (
        "容量|名额|席位|数量",
        "核对数量时，应区分标明的上限和当时的可用余量",
        "若双方统计不一，可比较清点时间和纳入名单的标准",
    ),
    (
        "交付|交接|接收|签收|送达|取件",
        "交接前可分别确认交出方和接收方各自保留的凭证",
        "如双方说法不一，可按交接时间比对各自的记录",
    ),
    (
        "文件|格式|样表|文档",
        "查验文件时，可把格式是否相符和内容是否完整分开判断",
        "若文件能打开但内容有出入，可对照原文逐项核实",
    ),
    (
        "异常|故障|失效|失败",
        "排查异常时，可以比较首次出现问题前后的条件变化",
        "若同一问题偶尔出现，可对照正常和异常时的记录",
    ),
    (
        "预约|申请|报名|预订",
        "核验申请进度时，需要区分已经提交和已经确认",
        "若找不到确认凭据，可按提交日期向受理方询问",
    ),
    (
        "费用|价格|成本|金额",
        "比较金额前，应核实计价单位和费用涵盖的范围",
        "若报价不同，可先对照必选项与另计费用的条件",
    ),
    (
        "差异|不一致|冲突|矛盾|偏差",
        "核实分歧时，可以并列记录各方说法和对应的依据",
        "若两份材料互相矛盾，可先比较适用对象再查生效时间",
    ),
    (
        "依据|来源|证据|证明|资料|凭证",
        "核对来源时，可分清哪些有原文支持、哪些只是转述",
        "若无法找到原始材料，可以先记录待核事项和确认人",
    ),
    (
        "通知|沟通|告知|联系",
        "核实沟通结果时，需要区分消息已发出和对方已确认",
        "若口头答复与书面通知有别，可请双方确认适用范围",
    ),
    (
        "期限|有效期|截止",
        "核查期限时，先确认起算条件，再对照截止日期",
        "若对起算时间有争议，可对照合同原文和实际交接日期",
    ),
    (
        "地点|现场|场地|位置|区域",
        "核实场地时，可以将示意图与实际可用区域对照",
        "若现场安排改变，可请负责人确认新的使用范围",
    ),
)


def check_text(sentence):
    return re.split(r"[：；]", sentence)[-1]


def issue_key(sentence):
    """Compare the underlying check before attaching any editorial context."""
    raw = check_text(sentence)
    key = re.sub(
        r"请问|能否|是否|可以|请您|我们|一下|你|您|请|吗|呢|[，。！？、\s]", "", raw
    )
    return key if len(key) >= 10 else ""


def develop(sentence, completed, paragraphs, kept, secondary):
    """Attach at most one comparison per topic per chapter, never on its own."""
    if (
        not sentence.endswith(("？", "。"))
        or not 12 <= len(sentence) <= 52
        or any(x in sentence for x in "：“”《》")
    ):
        return sentence
    if re.search("禁止|紧急|停止|务必|立即|必须|切勿|如何确保", sentence):
        return sentence
    # An indirect question already has an introduction. Give its object
    # priority over another general instruction to consult the source.
    if re.match("可查阅原文|有待核实的是|判断前应先确认|还要对照实际情况", sentence):
        return sentence
    here = "".join([*paragraphs, *kept])
    if (
        sum(x.count("：") + x.count("；") for x in kept) >= 2
        or here.count("：") + here.count("；") >= 6
    ):
        return sentence
    for pattern, a, b in CONTRASTS:
        if not re.search(pattern, sentence):
            continue
        # At most one side of a comparison per section. Return to this topic
        # only for the complementary exception, never for the same advice.
        if a in here or b in here:
            continue
        for lead in (b, a) if secondary else (a, b):
            if all(lead not in section for section in completed):
                short_question = (
                    sentence.endswith("？") and len(lead) + len(sentence) <= 53
                )
                return lead + ("：" if short_question else "；") + sentence
    return sentence
