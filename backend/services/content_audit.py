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
    sentences = re.split(r'[。！？\n]+', content)
    if sentences:
        lengths = [len(s) for s in sentences if s.strip()]
        if lengths:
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
    """计算可读性指标"""
    sentences = re.split(r'[。！？\n]+', text)
    words = len(text)
    chars = len(text.replace(' ', '')
    
    return {
        "char_count": chars,
        "word_count": words,
        "sentence_count": len([s for s in sentences if s.strip()]),
        "avg_sentence_length": chars / max(1, len([s for s in sentences if s.strip()])),
    }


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
                priority="medium" if mode == AuditMode.STANDARD" else "high",
                message=f"AI 风格检测分数: {ai_score}，可能存在 AI 生成痕迹"
            ))
            issue_id += 1
    
    # 3. 可读性统计
    readability = calculate_readability(content)
    
    # 4. 计算综合评分
    # 基础分 100，扣分规则
    base_score = 100
    
    # 敏感词扣分（每个-20分）
    sensitive_count = sum(1 for i in all_issues if i.type == "sensitive_word")
    base_score -= sensitive_count * 20
    
    # AI 风格扣分（分数超过阈值后每 10 分扣 5 分）
    if ai_score > 30:
        base_score -= (ai_score - 30) // 10 * 5
    
    final_score = max(0, min(100, base_score))
    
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
