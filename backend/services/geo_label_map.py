"""可引用性评分（Citability）文案映射表 —— 唯一映射来源。

背景（C-S7 / C-M2）：
    评分器 `GEOCitabilityScorer._get_grade` 返回的是**机器码**
    （`excellent` / `good` / `fair` / `poor`），历史库里也按机器码存储。
    但接口响应与页面此前把机器码原样透出，导致中文页面出现
    「poor」「Citability Score」等英文残留。

契约：
    1. 库里仍存机器码（迁移与历史对比不受影响）；
    2. **接口响应只出中文**：`grade` 字段返回中文等级，`grade_label` 同值；
       机器码只出现在 `grade_code` 且默认不返回（由调用方显式要求时才带）；
    3. 副标题/指标名走 `SCORE_LABELS`，不得再出现 `Citability Score`。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

#: 可引用性等级机器码 → 中文文案
CITABILITY_GRADE_LABELS: Dict[str, str] = {
    "excellent": "优秀",
    "good": "良好",
    "fair": "中等",
    "poor": "较差",
}

#: 可引用性等级机器码 → 区间说明（展示用，解释为什么是这个等级）
CITABILITY_GRADE_RANGES: Dict[str, str] = {
    "excellent": "85 分及以上",
    "good": "75–84 分",
    "fair": "50–74 分",
    "poor": "50 分以下",
}

#: 各评分口径的中文指标名（替换英文原名，禁止再出 Citability Score）
SCORE_LABELS: Dict[str, str] = {
    "citability": "可引用性评分",
    "geo": "GEO 分析评分",
    "seo": "SEO 评分",
}

#: 各评分口径的一句话说明（用于两套分数并排展示时解释差异）
SCORE_SCOPES: Dict[str, Dict[str, str]] = {
    "GEO_Citability": {
        "label": SCORE_LABELS["citability"],
        "basis": (
            "可引用性评分：按答案块潜力、自包含性、结构化程度、数据统计、"
            "权威性五项等权求和，衡量内容本身「是否好被 AI 引用」"
        ),
    },
    "GEO": {
        "label": SCORE_LABELS["geo"],
        "basis": (
            "GEO 分析评分：按实体、引用友好度、结构、可读性四项加权求和"
            "（权重随内容类型动态变化），衡量内容对 AI 搜索的整体友好度"
        ),
    },
    "SEO": {
        "label": SCORE_LABELS["seo"],
        "basis": "SEO 评分：按关键词密度、标题优化、内容结构三项加权求和，衡量传统搜索引擎优化度",
    },
}

#: 两套分数并列时的统一口径说明（C-G5：不得强行改成同一个数）
CROSS_SCORE_NOTE = (
    "可引用性评分与 GEO 分析评分是两套不同口径的分析器结果：前者只看内容能否被引用"
    "（五项等权，满分 100），后者看内容对 AI 搜索的整体友好度（四项加权，满分 100）。"
    "两者分数不同属正常现象，不可互相替代；对比时应各自看自己的分项得分。"
)


def citability_grade_label(code: Optional[str]) -> Optional[str]:
    """把等级机器码翻成中文文案。

    - `None` 原样返回 `None`（未评分场景，页面显示「-」）；
    - 未知码不臆造文案，回落为原码本身（避免静默丢失信息）。
    """
    if code is None:
        return None
    return CITABILITY_GRADE_LABELS.get(str(code), str(code))


def citability_grade_range(code: Optional[str]) -> Optional[str]:
    """等级对应的分数区间说明；未知码返回 None。"""
    if code is None:
        return None
    return CITABILITY_GRADE_RANGES.get(str(code))


def citability_score_meta(code: Optional[str] = None) -> Dict[str, Any]:
    """可引用性评分的口径元数据，直接并入响应体。"""
    scope = SCORE_SCOPES["GEO_Citability"]
    return {
        "score_label": scope["label"],
        "scoring_scope": "GEO_Citability",
        "score_basis": scope["basis"],
        "grade_label": citability_grade_label(code),
        "grade_range": citability_grade_range(code),
        "cross_score_note": CROSS_SCORE_NOTE,
    }


def citability_score_payload(score: Any, grade_code: Optional[str]) -> Dict[str, Any]:
    """构造「分数 + 中文等级 + 口径说明」的标准响应片段。

    调用方用它替换原先直接透传 `result.grade` 的写法：
        payload = citability_score_payload(result.score, result.grade)
    返回体中的 `grade` 已是中文，机器码不出现在响应里。
    """
    payload: Dict[str, Any] = {
        "score": score,
        "grade": citability_grade_label(grade_code),
    }
    payload.update(citability_score_meta(grade_code))
    return payload


__all__ = [
    "CITABILITY_GRADE_LABELS",
    "CITABILITY_GRADE_RANGES",
    "CROSS_SCORE_NOTE",
    "SCORE_LABELS",
    "SCORE_SCOPES",
    "citability_grade_label",
    "citability_grade_range",
    "citability_score_meta",
    "citability_score_payload",
]
