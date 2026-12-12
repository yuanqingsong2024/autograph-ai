"""
内容审核服务
支持三种审核模式：严格、标准、宽松
"""
import re
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


class AuditMode(str, Enum):
    """审核模式枚举"""
    STRICT = "strict"
    STANDARD = "standard"
    LENIENT = "lenient"


class AuditIssue(BaseModel):
    """审核问题项"""
    id: int
    type: str
    priority: str  # high, medium, low
    message: str
    position: Optional[int] = None  # 问题在文本中的位置
    suggestion: Optional[str] = None  # 修复建议


class AuditResult(BaseModel):
    """审核结果"""
    mode: AuditMode
    score: int = Field(ge=0, le=100)
    issues: list[AuditIssue] = []
    keywords: list[str] = []
    statistics: dict = {}


class ContentAuditRequest(BaseModel):
    """内容审核请求"""
    content: str
    mode: AuditMode = AuditMode.STANDARD
    brand_id: Optional[int] = None
    forbidden_words: Optional[list[str]] = None


# 敏感词库（示例）
SENSITIVE_WORDS = {
    "strict": [
        # 政治敏感词
        "台独", "港独", "藏独", "疆独",
        # 色情低俗
        "色情", "赌博", "诈骗",
        # 虚假信息
        "谣言", "虚假宣传",
    ],
    "standard": [
        "赌博", "诈骗", "传销",
        "色情内容", "暴力血腥",
    ],
    "lenient": [
        "赌博", "诈骗",
    ],
}

# AI 风格检测模式
AI_PATTERNS = [
    r"首先", r"其次", r"综上所述", r"总而言之",
    r"值得注意的是", r"从.*?角度来看",
    r"众所周知", r"值得注意的是",
    r"第一.*?第二.*?第三",
    r"一方面.*?另一方面",
]

# 禁止词（全局）
GLOBAL_FORBIDDEN_WORDS = [
    "色情", "赌博", "毒品", "暴力", "恐怖主义",
]


def detect_ai_style(content: str) -> tuple[int, list[str]]:
    """
    检测 AI 生成风格
    
    返回: (ai_score, matched_patterns)
    """
    matches = []
    score = 0
    
    for pattern in AI_PATTERNS:
        if re.search(pattern, content):
            score += 15
            matches.append(pattern)
    
    # 检查句子长度均匀度（AI 倾向于生成均匀长度的句子）
    #
    # A-S5 关联缺陷：原实现对**单句**文本也做方差判定 —— 只有一句时方差恒为 0
    # （必然 < 100），于是「这是一句很短的话。」被判「AI 风格 +20」。
    # 方差是有意义的统计量至少要 3 个样本；样本不足时不作判断。
    sentences = re.split(r'[。！？\n]+', content)
    if sentences:
        lengths = [len(s) for s in sentences if s.strip()]
        if len(lengths) >= 3:
            avg = sum(lengths) / len(lengths)
            variance = sum((l - avg) ** 2 for l in lengths) / len(lengths)
            # 方差小可能表示 AI 生成
            if variance < 100:
                score += 20
    
    # 限制分数在 0-100
    score = min(100, score)
    return score, matches


def detect_sensitive_words(
    content: str,
    mode: AuditMode,
    custom_forbidden: Optional[list[str]] = None
) -> list[AuditIssue]:
    """检测敏感词"""
    issues = []
    forbidden = set(GLOBAL_FORBIDDEN_WORDS)
    
    # 根据模式添加敏感词
    mode_words = SENSITIVE_WORDS.get(mode.value, SENSITIVE_WORDS["standard"])
    forbidden.update(mode_words)
    
    # 添加自定义禁止词
    if custom_forbidden:
        forbidden.update(custom_forbidden)
    
    issue_id = 1
    for word in forbidden:
        if word in content:
            issues.append(AuditIssue(
                id=issue_id,
                type="sensitive_word",
                priority="high",
                message=f"检测到敏感词: {word}"
            ))
            issue_id += 1
    
    return issues


def detect_profanity(content: str) -> list[AuditIssue]:
    """检测脏话（宽松模式）"""
    # 简化实现
    return []


def calculate_readability(text: str) -> dict:
    """计算可读性指标（与页面展示的「字数」同源：都按非空白字符计）"""
    sentences = re.split(r'[。！？\n]+', text)
    effective_chars = len(re.sub(r'\s', '', text))
    sentence_list = [s for s in sentences if s.strip()]

    return {
        "char_count": effective_chars,
        "word_count": effective_chars,
        "sentence_count": len(sentence_list),
        "avg_sentence_length": (
            effective_chars / len(sentence_list) if sentence_list else 0.0
        ),
    }


#: 内容质量分各维度满分（合计 100）
QUALITY_DIMENSION_MAX = {
    "length": 25,      # 内容长度（信息量）
    "structure": 25,   # 段落/句子/结构标记
    "readability": 20, # 句长是否适合阅读
    "ai_style": 15,    # AI 风格越重分越低
    "risk": 15,        # 敏感词/风险内容扣分
}

#: 长度维度满分对应的有效字符数（≥ 该值即得满分）
QUALITY_FULL_LENGTH_CHARS = 1000

#: 可读性：句长超过该字符数开始明显扣分
QUALITY_LONG_SENTENCE_CHARS = 40


def _score_length(effective_chars: int) -> int:
    """内容长度维度：信息量不足的内容拿不到分（线性到 QUALITY_FULL_LENGTH_CHARS）"""
    if effective_chars <= 0:
        return 0
    ratio = min(effective_chars / QUALITY_FULL_LENGTH_CHARS, 1.0)
    return int(round(ratio * QUALITY_DIMENSION_MAX["length"]))


def _score_structure(text: str, sentence_count: int) -> int:
    """结构维度：段落、句子数量与结构化标记（列表/标题）"""
    paragraphs = [p for p in re.split(r'\n\s*\n|\n', text) if p.strip()]
    score = 0

    # 段落：>=3 段 10 分，2 段 6 分，1 段 2 分
    if len(paragraphs) >= 3:
        score += 10
    elif len(paragraphs) == 2:
        score += 6
    elif len(paragraphs) == 1:
        score += 2

    # 句子数：>=8 句 8 分，>=4 句 5 分，>=2 句 2 分
    if sentence_count >= 8:
        score += 8
    elif sentence_count >= 4:
        score += 5
    elif sentence_count >= 2:
        score += 2

    # 结构化标记：列表（- / 1.）或标题（#）7 分，仅换行分段 4 分
    has_list = bool(re.search(r'(?m)^\s*(?:[-*+]|\d+[.、])\s+', text))
    has_heading = bool(re.search(r'(?m)^\s*#{1,6}\s+', text))
    if has_list or has_heading:
        score += 7
    elif len(paragraphs) >= 2:
        score += 4

    return min(score, QUALITY_DIMENSION_MAX["structure"])


def _score_readability(effective_chars: int, sentence_count: int) -> int:
    """可读性维度：平均句长（字符/句）落在舒适区间才拿满分

    句数太少（<3）时句长没有统计意义，按句数比例给部分分 ——
    否则「这是一句很短的话。」会因为 9 字/1 句 = 9 字符而拿满可读性分。
    """
    if sentence_count <= 0 or effective_chars <= 0:
        return 0
    max_score = QUALITY_DIMENSION_MAX["readability"]
    avg_len = effective_chars / sentence_count
    if avg_len > QUALITY_LONG_SENTENCE_CHARS:
        # 超长句按超出比例衰减，最短保留 5 分
        excess_ratio = (avg_len - QUALITY_LONG_SENTENCE_CHARS) / QUALITY_LONG_SENTENCE_CHARS
        base = max(5, int(round(max_score * (1 - min(excess_ratio, 1.0)))))
    else:
        base = max_score
    if sentence_count < 3:
        # 样本不足：最多给到 3 句时满分的等比例
        return min(base, int(round(max_score * sentence_count / 3)))
    return base


def _score_ai_style(ai_score: int) -> int:
    """AI 风格维度：ai_style_score 越高扣得越多（0 → 满分，100 → 0 分）"""
    max_score = QUALITY_DIMENSION_MAX["ai_style"]
    return max(0, int(round(max_score * (1 - min(ai_score, 100) / 100))))


def _score_risk(sensitive_count: int) -> int:
    """风险维度：每个敏感词扣 7.5 分（满分 15）"""
    max_score = QUALITY_DIMENSION_MAX["risk"]
    return max(0, max_score - int(round(sensitive_count * 7.5)))



def audit_content(request: ContentAuditRequest) -> AuditResult:
    """
    审核内容
    
    Args:
        request: 审核请求
    
    Returns:
        AuditResult: 审核结果
    """
    content = request.content
    mode = request.mode
    
    all_issues: list[AuditIssue] = []
    issue_id = 1
    
    # 1. 敏感词检测（严格模式全量检测，其他模式按配置）
    if mode in [AuditMode.STRICT, AuditMode.STANDARD]:
        sensitive_issues = detect_sensitive_words(
            content, mode, request.forbidden_words
        )
        for issue in sensitive_issues:
            issue.id = issue_id
            all_issues.append(issue)
            issue_id += 1
    
    # 宽松模式只检测高风险
    if mode == AuditMode.LENIENT and request.forbidden_words:
        for word in request.forbidden_words:
            if word in content:
                all_issues.append(AuditIssue(
                    id=issue_id,
                    type="sensitive_word",
                    priority="high",
                    message=f"检测到禁止词: {word}"
                ))
                issue_id += 1
    
    # 2. AI 风格检测（严格模式）
    ai_score = 0
    if mode in [AuditMode.STRICT, AuditMode.STANDARD]:
        ai_score, ai_patterns = detect_ai_style(content)
        if ai_score > 30:
            all_issues.append(AuditIssue(
                id=issue_id,
                type="ai_style",
                priority="medium" if mode == AuditMode.STANDARD else "high",
                message=f"AI 风格检测分数: {ai_score}，可能存在 AI 生成痕迹"
            ))
            issue_id += 1
    
    # 3. 可读性统计
    readability = calculate_readability(content)

    # 4. 计算综合评分（A-S5 / A-G6）
    #
    # 缺陷背景：原实现是「基础分 100 - 敏感词/超阈值 AI 风格扣分」，
    # 于是**只要内容不含敏感词、AI 风格不超 30 分，任何输入都拿 100 分** ——
    # 4 段全文与 1 行短文本得到同一个分（走查记录为恒定 85，属同类占位分）。
    # 现在改为五个维度的加权求和，每一项都由输入内容算出来：
    #   内容长度 25 + 结构 25 + 可读性 20 + AI 风格 15 + 风险 15 = 100
    effective_chars = readability["char_count"]
    sentence_count = readability["sentence_count"]

    sensitive_count = sum(1 for i in all_issues if i.type == "sensitive_word")

    dimension_scores = {
        "length": _score_length(effective_chars),
        "structure": _score_structure(content, sentence_count),
        "readability": _score_readability(effective_chars, sentence_count),
        "ai_style": _score_ai_style(ai_score),
        "risk": _score_risk(sensitive_count),
    }

    final_score = max(0, min(100, sum(dimension_scores.values())))
    
    # 5. 关键词提取
    keywords = list(set(re.findall(r'\w{2,}', content)))[:10]  # 简化实现
    
    return AuditResult(
        mode=mode,
        score=final_score,
        issues=all_issues,
        keywords=keywords,
        statistics={
            "ai_style_score": ai_score,
            "sensitive_word_count": sensitive_count,
            "readability": readability,
            # A-S5 / A-G6：把打分口径随响应返回，页面/复核方都能看到分数由什么算出来
            "quality_dimensions": dimension_scores,
            "quality_dimension_max": dict(QUALITY_DIMENSION_MAX),
            "score_basis": (
                "内容质量分 = 内容长度(25) + 结构(25) + 可读性(20) + "
                "AI 风格(15) + 风险(15)，各项均由输入内容实测计算，非占位常量"
            ),
        }
    )


def get_mode_description(mode: AuditMode) -> str:
    """获取模式描述"""
    descriptions = {
        AuditMode.STRICT: "严格模式：适合官方账号、企业品牌、高风险行业，全方位检测",
        AuditMode.STANDARD: "标准模式：适合常规运营，平衡检测与便利性",
        AuditMode.LENIENT: "宽松模式：适合个人账号、测试阶段，仅检测高风险内容",
    }
    return descriptions.get(mode, "")
