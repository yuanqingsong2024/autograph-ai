"""Grounded industry guides and local editorial checks. No inference calls here."""
import re
import unicodedata

EVIDENCE_TERMS = ("日志", "权限", "审计记录", "成员名单", "操作记录")

TEMPLATES = {
    "software": (
        "软件选型", "试用前先写下谁会使用、要完成哪件事，以及交付的文件由谁接收。把必须满足的条件和可协商的偏好分开，避免一次演示掩盖实际使用中的限制。",
        "把容量需求换算成实际协作名单，分别标明固定使用者和偶尔参与者。向提供方核实账户的计数口径、权限边界和超出限制时的处理方式。不要把一个工作区的参数套用到其他套餐。",
        "准备一份不含客户信息的样表，列出期望保留的字段和字符格式。若有试用条件，请用真实工作步骤复核导出、交接与重新读取的结果，记录丢失字段或格式变化。不要从一种格式推断另一种格式也可用。",
        "将演示中看到的行为、书面说明和仍待确认的问题分栏保存。尤其注意版本更新后权限或容量口径是否变化。若工作流有缺口，先向提供方索取明确说明，再决定是否迁移。",
    ),
    "manufacturing": (
        "设备选型", "先描述设备要解决的任务，再把现场条件、预期工况和验收责任人写清楚。下列参数只适用于资料指向的产品，不宜拿相似型号的数据代替。",
        "请把铭牌型号、技术说明和报价单逐项对照，特别检查单位、测量位置与额定条件。若现场环境不同，请由专业人员确认适用性；不要把额定值直接当作所有工况下的实际表现。",
        "到货前约定验收记录的留存方式，写清测试条件和偏差如何复核。涉及售后时，另向供应方确认服务起算日、范围、排除情形及联系渠道。不要从一个期限推断所有维修费用均由供应方承担。",
        "将待确认的技术问题交由相应负责人书面回复。若资料之间存在差异，保留各自的版本号和日期，先查清适用的设备批次与条件，再作采购判断。本导读不能替代现场安全评估。",
    ),
    "travel": (
        "场馆出行", "规划行程时，先确定希望到访的具体日期、同行人员和必须预留的交通时间。把已核实的开放安排与仍待确认的入场条件分开记录，以免将常规安排当作特殊日期的承诺。",
        "先核对场馆全名与计划到访的日期，留意资料说明的是开放时间、入场时间还是预约时间。若遇节假日或临时调整，请向场馆核实当天安排，不要只依据过去一次参观的经历推断。",
        "如资料涉及预约，按原文核对渠道与提前量，留意所选日期和同行人数。提交前先确认是否需要准备材料，提交后保存办理结果。没有写明的票务规则、优惠或其他渠道都需要另行查证。",
        "出发前重新核实地址、交通和入场要求，让同行人员知道哪些安排已经确认。若关键条件尚未明确，先取得场馆答复再安排后续行程，不要把咨询建议当成可直接办理的服务。",
    ),
    "education": (
        "课程规划", "选课可以从希望独立完成的作品倒推。具体写下当前卡住的步骤和希望得到的指导，带着问题阅读课程介绍，避免只凭课程名称判断适合程度。",
        "拿出日常安排表，逐项核对上课时段、课后练习和答疑需要投入的时间。遇到无法参加的时段，向课程负责人询问缺课后的衔接办法，不能从课时信息推断可以补课。",
        "如果能看到作业示例，可以先自己尝试，再对照反馈标准找出差距。询问需要哪些基础，反馈由谁提供，是否有机会根据意见修订。把描述不清的环节列为待确认事项。",
        "决定报名之前，再核实课程适用期、调整安排和相关约定。把个人目标与可验证的学习过程区分开，不把介绍中的学习方向当成对具体结果的承诺。",
    ),
    "logistics": (
        "寄送安排", "选择寄送方案时，先写清发件与收件地点、物品包装后的状态以及双方方便交接的时段。把时间限制和费用限制并排列出，比单独比较报价更容易发现不匹配之处。",
        "请寄件方按包装后的状态记录重量与外形，再向服务方确认采用的计量方式。比较报价前先核实适用线路、货物类别与起算条件，不要把某条线路的说明套用到所有目的地。",
        "把交货、运输和签收分别标记在时间线上。询问各个时点由谁记录，发生改约时如何通知。若涉及特殊包装或额外交接，提前确认有哪些限制以及是否产生其他费用。",
        "发出前与收件人确认交接安排，妥善保存物品状态、交接凭证和书面约定。收到信息不一致时先向服务方核对，避免只按预计时间安排无法更改的后续行程。",
    ),
    "exhibition": (
        "展会筹备", "准备参展时，把设计方案和现场执行表放在一起看。列出展品抵达、搭建、开展和撤离分别由谁负责，再核对场地方已说明的时间和空间限制。",
        "将展位平面图按实际比例标出展品位置，留意通道、边界及观众停留空间。把需向主办方申请的事项单列出来，请对方明确适用区域与办理条件，不从面积推断可用高度。",
        "从展品运输路线反推卸货和交接顺序。事先询问现场联系人是否有指定的进场安排，核实证件、包装回收和暂存要求。若回答存在差异，记录各自对应的日期及场次。",
        "交接前由搭建方和现场负责人复核执行表，重点关注变更后仍待答复的问题。把影响进场的条件优先处理，保留场地方最新书面说明，避免沿用其他展会的旧规则。",
    ),
}


def guide(industry, title, quotes, guided_text=None):
    name, intro, first, second, close = TEMPLATES[industry]
    evidence = [guided_text] if guided_text else ["资料原文", *dict.fromkeys(quotes)]
    lines = [intro, *evidence, "如何结合实际需求核对", first, second,
             "需要进一步确认的事项", close,
             "建议用一份核对记录收尾：写下原文依据、自己的需求、尚未解决的差异和负责跟进的人。"
             "取得答复后标注日期，并注明答复适用的范围。上面的核对步骤是阅读建议，并非新增的产品或服务条款。"]
    return f"{name}指南｜{title}"[:500], "\n\n".join(lines)


def normalized(value):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", value).casefold())


def shingles(value):
    text = normalized(value)
    return {text[i:i+5] for i in range(len(text)-4)}


def overlap(a, b):
    if not a or not b:
        return 0
    return round(200 * len(a & b) / (len(a) + len(b)))


# Match quantities by attribute, not by the presence of the same number somewhere in a snapshot.
QUANTITY = re.compile(r"(\d+(?:\.\d+)?)\s*(个月|月|天|小时|分钟|米|人|个|点|席位|元|%|GB|MB|年)", re.I)
TOPICS = {"warranty": ("质保", "保修"), "capacity": ("席位", "成员", "人数"),
          "head": ("扬程",), "opening": ("开门", "开放"), "reservation": ("预约", "提前"),
          "price": ("售价", "价格", "费用"), "storage": ("存储", "空间")}
FEATURE = re.compile(r"(不支持|未支持|支持|不可以|可以|无法|不能|可|禁止|不允许|允许)(?:直接)?(导出|导入|预约|退款|下载)([A-Za-z]*)", re.I)


def claims(line):
    line = unicodedata.normalize("NFKC", line).lower()
    attrs = {key for key, aliases in TOPICS.items() if any(t in line for t in aliases)}
    for n, unit in QUANTITY.findall(line):
        unit = {"个月": "月", "人": "席位", "个": "席位" if "capacity" in attrs else "个"}.get(unit, unit)
        yield ("quantity", attrs, n, unit)
    for mode, action, obj in FEATURE.findall(line):
        yield ("feature", {action}, mode in {"支持", "可以", "可", "允许"}, obj)


SUBJECT = re.compile(r"(?:暂不|未|不)?(?:支持|允许|可以|无法|不能|导入|导出|可|额定|最多|最多可|最少|保修|质保|扬程|售价|价格|存储|提供|拥有|的|需提前|周末|开放|\d)")


def subject(line):
    head = SUBJECT.split(line, maxsplit=1)[0].strip()
    return normalized(head) if 2 <= len(head) <= 40 else ""


def semantics(text, facts):
    """Flag high-confidence conflicts separately from statements needing human verification."""
    sources = [str(f.get("content", "")) for f in facts]
    literals = {part.strip() for s in sources for part in re.split(r"[。，；！？\n]", s)}
    known = [(subject(part), *c) for part in literals for c in claims(part)]
    conflicts, uncertain = [], []
    for line in re.split(r"[。，；！\n]", text):
        line = line.strip()
        if not line or line.endswith(("?", "？")) or line in literals:
            continue
        for kind, attrs, value, unit in claims(line):
            candidates = [(name, v, u) for name, k, a, v, u in known if k == kind and attrs & a
                          and (kind != "feature" or not u or not unit or u == unit)]
            target = subject(line)
            specific = [(v, u) for name, v, u in candidates if target and target == name]
            matches = specific or [(v, u) for _, v, u in candidates]
            if matches and (value, unit) not in matches:
                if kind == "feature" and any(v == value for v, _ in matches):
                    uncertain.append(line[:120])
                else:
                    conflicts.append(line[:120])
            elif not matches or (not specific and len(set(matches)) > 1):
                uncertain.append(line[:120])
        if re.search(r"免费|永久|无需|保证|承诺|百分百", line):
            uncertain.append(line[:120])
    return {k: list(dict.fromkeys(v))[:10] for k, v in (("conflicts", conflicts), ("uncertain", uncertain))}


def audit(report, text, facts, fields):
    review = semantics(text, facts)
    if fields.get("industry"):
        if len({f["text"] for f in fields.get("facts", [])}) < 2:
            review["conflicts"].append("行业导读至少需要两条不同的已审核原文")
    if target:=fields.get("depth"):
        from backend.services.geo_depth import advisory
        from backend.services import geo_copydesk as desk
        prose=text.split("\n",1)[-1].strip()
        full_body=prose
        for binding in fields.get("facts",[]):
            prose=prose.replace(binding.get("text",""),"")
        if any(not advisory(sentence) for sentence in re.findall(r"[^。！？\n]+[。！？]",prose)):
            review["conflicts"].append("发现未经原文确认的产品功能或操作描述")
        review["uncertain"].extend(desk.notes(prose))
        inconsistencies, repetitions = desk.continuity(prose)
        review["conflicts"].extend(inconsistencies)
        review["uncertain"].extend(repetitions)
        if any(desk.unsupported(line) for line in re.split(r"(?<=[。！？])|\n", prose)):
            review["conflicts"].append("发现未被引文支持的能力或条款断言")
        # A proposed check can presuppose features the cited facts never described.
        # Surface these for the editor rather than treating questions as assertions.
        evidence = "\n".join(item.get("text", "") for item in fields.get("facts", []))
        for term in EVIDENCE_TERMS:
            if term in prose and term not in evidence:
                review["uncertain"].append(f"引文未说明「{term}」，请确认适用条件或改为待核实问题")
        from backend.services.geo_depth import length_ok
        if not length_ok(full_body,target,(fields.get("editorial_rules") or {}).get("strict"),[f["text"] for f in fields.get("facts",[])]):
            review["conflicts"].append("深度文章篇幅不符合目标范围")
    rules=fields.get("editorial_rules") or {}
    from backend.services.geo_argument import terminology
    review["uncertain"].extend(terminology(text,rules,[f["text"] for f in fields.get("facts",[])]))
    missing = [term for term in rules.get("preferred") or [] if term not in text]
    if missing:
        review["uncertain"].append("未使用品牌推荐用语（非强制）："+"、".join(missing))
    if rules.get("cadence")=="brief" and any(len(p)>180 for p in text.splitlines()):
        review["uncertain"].append("简洁风格建议将超过 180 字的段落拆开")
    if any(word in text for word in rules.get("avoid",[]) if word):
        review["conflicts"].append("命中品牌禁用词，请修改后再送审")
    if fields.get("previous_overlap",0)>=25:
        review["uncertain"].append("与近期已批准文章重合较高，建议换角度改写")
    report["semantic_review"] = review
    if review["conflicts"]:
        report.update(overall_passed=False, status="quality_failed", error_code="GEO_QUALITY_GATE_FAILED")
        report["scores"]["consistency"] = min(50, report["scores"]["consistency"])
