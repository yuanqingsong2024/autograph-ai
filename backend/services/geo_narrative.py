"""Source-bound checks shared by generation and the internal copy desk."""

import re
import unicodedata

# Match a whole time reference (including the day part) rather than looking
# for a bare digit anywhere in a quote. NFKC handles full-width clock notation.
_NUM = r"[零〇一二三四五六七八九十百千万两\d]{1,8}"
_DAYPART = r"(?:凌晨|清晨|早上|上午|中午|下午|傍晚|晚上|夜间|晚间)"
_WEEK = r"(?:周|星期|礼拜)[一二三四五六日天末1-7]"
_CLOCK = rf"(?:\d{{1,2}}:\d{{2}}(?::\d{{2}})?|{_NUM}(?:点钟?|时)(?!间|限|段|效|长|差|的作用)(?:半|{_NUM}分(?:钟)?|[一三]刻)?)"
_TIME = re.compile(
    rf"(?:{_WEEK})?{_DAYPART}{_CLOCK}?"
    rf"|(?<!\d)(?:\d{{4}}[/-])?\d{{1,2}}[/-]\d{{1,2}}(?!\d)"
    rf"|{_WEEK}"
    rf"|(?:{_NUM}年)?{_NUM}月(?:{_NUM}[日号])?"
    rf"|{_NUM}(?:个工作日|工作日|个?小时|分钟|秒钟|个月|周|天|年|日|号)(?!志|期|常|程|益|码|牌|线|机)"
    rf"|半(?:个?小时|天|年|个月)|{_CLOCK}"
)


def time_marks(text):
    text = unicodedata.normalize("NFKC", text)
    # Preserve the boundary between an ISO date and the following clock.
    text = re.sub(r"(?<=\d)[ \t]+(?=\d)", "\n", text)
    text = re.sub(r"[ \t]+", "", text)
    # “这一点”“还有一点”“时长” are not appointments.
    text = re.sub(
        r"第[一二三四五六七八九十]+点|[这那每另同某哪有多少差]一点|一点[点儿]|一点也|一点都",
        " ",
        text,
    )
    return tuple(dict.fromkeys(m[0] for m in _TIME.finditer(text)))


def source_marks(sources):
    known = {mark for quote in sources for mark in time_marks(quote)}
    # A cited “周末上午九点” does mention 周末, not any other hour.
    known.update(day for q in sources for day in re.findall(_WEEK, q))
    return known


def unknown_times(text, sources):
    known = source_marks(sources)
    return [mark for mark in time_marks(text) if mark not in known]


def questions(text):
    """Return the number of questions and longest uninterrupted run."""
    count = longest = run = 0
    for stop in re.findall(r"[。？！!?]+", text):
        if "？" in stop or "?" in stop:
            run += 1
            count += 1
            longest = max(longest, run)
        else:
            run = 0
    return count, longest


class ProseGuard:
    """Reject a whole sentence before counting it towards a chapter budget."""

    def __init__(self, quotes):
        self.facts = [{"content": q} for q in quotes]
        self.known = source_marks(quotes)
        self.cuts = {"time": 0, "claim": 0}

    def reason(self, text):
        from backend.services.geo_writing import FEATURE, semantics

        if any(mark not in self.known for mark in time_marks(text)):
            return "time"
        # A question can embed a false premise before a comma. Verify feature
        # assertions also when made inside hypotheticals or leading questions.
        check = (
            text.replace("？", "。").replace("?", "。")
            if FEATURE.search(text)
            else text
        )
        if semantics(check, self.facts)["conflicts"]:
            return "claim"
        return None

    def generalise(self, sentence):
        """Drop invented precision only in an explicitly hypothetical check.

        Do not touch source quotes, instructions or assertions. If a substitution
        would lose an ordering, duration or exception, reject the whole sentence
        later instead.
        """
        if not (
            sentence.startswith(("如果", "假设", "若", "假如"))
            and sentence.endswith("？")
        ):
            return sentence
        if re.search(r"[《“”》]|必须|禁止|应当|请勿|务必|立即|不得|紧急", sentence):
            return sentence
        original = sentence
        for mark in time_marks(sentence):
            if mark in self.known:
                continue
            token = re.escape(mark)
            sentence = re.sub(r"(提前|延后|推迟)(?:至|到)" + token, r"\1", sentence)
            sentence = re.sub(
                r"(?<=在)"
                + token
                + r"(?=到达|抵达|来到|完成|进行|提交|计划|前往|预约|取件|出发|才|就|错过|发现|出现|开放)",
                "某个时段",
                sentence,
            )
            sentence = re.sub(
                r"(?<=在)" + token + r"(?:之)?前(?=未|没|仍)", "预期时间之前", sentence
            )
            sentence = re.sub(
                token + r"(?=的(?:预约|参观|出行|安排|课程|取件))", "原定时段", sentence
            )
            sentence = re.sub(
                r"(?<=提前)" + token + r"(?=办理|预约|提交|申请|准备)", "", sentence
            )
        if sentence != original and self.reason(sentence) is None:
            self.cuts["time"] += 1
            return sentence
        return original

    def reject(self, text):
        key = self.reason(text)
        if key:
            self.cuts[key] += 1
            return True
        return False


# Indirect questions must retain the embedded uncertainty. Select an action by
# the *kind* of missing information, rather than turning a question into a claim.
_REPORT = (
    ("如何|怎样|怎么", "可先对照适用条件，再决定"),
    ("谁|哪一方|何人", "可以向经办人核实"),
    ("哪些|哪项|哪种|哪份|哪个|哪类|什么|何种", "对照原文时，可标出"),
    ("多长|多久|何时|什么时候|多少", "核对材料时，需向提供方确认"),
    ("有何|有无|有没有|能否|是否|可否|会不会|是不是", "还需根据原始记录判断"),
)


def clean_question(sentence):
    """Keep only a complete question if the grammar fused a second thought."""
    if not sentence.endswith("？") or re.search(
        "禁止|紧急|停止|立即|切勿|必须|[《“”》]", sentence
    ):
        return sentence
    joined = re.search(r"[呢吗](?=[一-鿿])", sentence)
    if joined and joined.start() >= 10:
        sentence = sentence[: joined.end()] + "？"
    sentence = re.sub(r"呢，(?:能否|是否可以)(?:再)?详细说明一下？$", "？", sentence)
    if "是否" in sentence and sentence.endswith("吗？"):
        sentence = sentence[:-2] + "？"
    return sentence


def narrate(sentence, starts=None):
    """Reframe an open question as a verification step, never supply its answer."""
    if not sentence.endswith("？") or re.search(
        r"禁止|紧急|立即|停止|务必|必须|切勿|[《“”》]|支持|保证|承诺|请勿|尚未|\d",
        sentence,
    ):
        return sentence
    text = sentence[:-1].rstrip("吗呢")
    condition = ""
    if (
        text.startswith(("如果", "假设", "若", "当", "如遇", "一旦", "在"))
        and "，" in text
    ):
        condition, text = text.split("，", 1)
        condition += "，"
    text = re.sub(r"^(?:那么|此时|这时|请问|请教|则)+", "", text)
    # Keep the possessive pronoun and the person whose view is being asked.
    # "您的纸质文件" is not interchangeable with "的纸质文件".
    text = re.sub(
        r"^(?:我们|您|你们|大家|我)(?:会)?(?=是否|如何|怎样|能否|需要|应当|应该|怎么)",
        "",
        text,
    )
    if not text or re.search(
        "请|问一下|知道吗|能告诉|有没有办法|能提供|认为|觉得|打算|举例|详细说明|你会|您会|如何确保|想知道",
        text,
    ):
        return sentence
    if "，" in text or len(text) < 6:
        return sentence
    # Keep a direct question when its verb already requests an explanation.
    # Avoid constructions like “还需判断记录…”, “还要核实核实…”.
    if re.match(
        r"^(?:确认|核实|记录|查阅|判断|检查|对照|比较|能否详细|是否方便)", text
    ):
        return sentence
    for pattern, action in _REPORT:
        if not re.search(pattern, text):
            continue
        if text.startswith(
            ("需确认", "应检查", "请核实", "能否介绍", "能否说明", "是否可以提供")
        ):
            return sentence
        if condition:
            if re.search(r"如何|怎样|怎么", text):
                action = "可先比较可行方案，再考虑"
            elif re.search(r"是否|能否|有无|可否|会不会", text):
                action = "还要核实"
            else:
                action = "不妨先确认"
            return condition + action + text + "。"
        leads = [
            action,
            "可查阅原文，进一步厘清",
            "有待核实的是，",
            "判断前应先确认",
            "可向相关方询问",
            "还要对照实际情况，看清",
        ]
        for lead in leads:
            if not starts or not starts.get(lead[:5]):
                return lead + text + "。"
    return sentence
