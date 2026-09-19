"""
营销转化质检规则数据

确定性规则数据（正则/词表），供 ConversionChecker 消费。
规则来源：marketingskills copywriting 技能的质检清单中文化迁移。
规则引擎为确定性计算，不依赖 LLM。
"""
from __future__ import annotations

import re

# 空洞词 / 营销黑话（出现即扣分）
BUZZWORDS = [
    "streamline", "optimize", "innovative", "cutting-edge", "world-class",
    "game-changing", "leverage", "synergy", "seamless", "revolutioniz",
    "赋能", "助力", "打造", "一站式", "高效", "强大", "极致", "完美",
    "颠覆", "重构", "顶级", "全面", "深度", "先进",
]

# 过度限定词（弱化语气）
HEDGE_WORDS = [
    "非常", "真的", "几乎", "很", "非常地", "相当", "比较",
    "somewhat", "really", "very", "almost", "quite", "pretty",
]

# CTA 行动词（结尾区出现任一即算有 CTA）
CTA_EXPRESSIONS = [
    "立即", "马上", "现在", "注册", "免费试用", "获取", "下载", "开始",
    "联系我们", "了解更多", "领取", "报名", "购买", "预约",
    "sign up", "start free", "download", "get", "buy", "try now", "join",
]

# 第一拍（痛点/不适）模式：开头 30% 文本出现任一即认为有
PAIN_PATTERNS = [
    r"你是不是", r"还在为", r"你有没有", r"是否在", r"苦恼", r"焦虑",
    r"痛点", r"问题在于", r"束手无策", r"抓狂", r"内耗", r"浪费时间",
    r"struggl", r"frustrat", r"pain point", r"wasting",
]

# 第二拍（更好愿景）模式：中部文本出现任一即认为有
VISION_PATTERNS = [
    r"从此", r"再也不用", r"现在可以", r"很快就能", r"终于", r"愿景",
    r"理想", r"轻松搞定", r"不再", r"reimagine", r"imagine", r"imagine a",
    r"no more", r"finally",
]

# 第三拍（路径/行动）模式：结尾 30% 文本出现任一即认为有
ACTION_PATTERNS = [
    "立即", "马上", "下载", "注册", "现在", "领取", "试用", "开始",
    "能帮助", "这一步", "解决方案", "现在就", "帮你",
    "the first step", "solution", "start now", "how to",
]

# 被动语态（中文特征词，简单启发式）
PASSIVE_MARKERS = [
    "被", "遭到", "受到", "由...完成", "is ", "are ", "was ", "were ",
]

BUZZWORD_RE = re.compile(r"|".join(re.escape(w) for w in BUZZWORDS), re.IGNORECASE)
HEDGE_RE = re.compile(r"|".join(re.escape(w) for w in HEDGE_WORDS), re.IGNORECASE)
CTA_RE = re.compile(r"|".join(re.escape(w) for w in CTA_EXPRESSIONS), re.IGNORECASE)
PAIN_RE = re.compile(r"|".join(PAIN_PATTERNS), re.IGNORECASE)
VISION_RE = re.compile(r"|".join(VISION_PATTERNS), re.IGNORECASE)
ACTION_RE = re.compile(r"|".join(ACTION_PATTERNS), re.IGNORECASE)

# 三拍：标题/首句/金句 无重复规则提示（供建议生成）
DEDUP_NOTE = "标题/首句/金句 三组件禁止互相重复，各司其职"