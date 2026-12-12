"""BE-R2c · C-G5 GEO 分析与 C-S7/N16 句长口径。

走查残留：
  - C-G5：分析建议 11 条中 6 条含 `[ARTICLE]` 占位符；
  - C-G5：优化页把未应用的预测分「优化后 100 +26 A」当已达呈现；
  - C-G5：E-E-A-T 建议 experience 重复两次；
  - C-G5：可引用性 32 vs GEO 分析 74 两套分数无口径说明；
  - N16：「81 字，平均句子长度 30.7」（81/3 应为 27）。

鉴别力（变异 → 打红 → 还原 → 转绿）：
  - 把 `geo_analyzer._analyze_readability` 的 `word_count / sentences` 改回
    `metrics["char_count"] / sentences` ⇒ 句长用例打红；
  - 把建议 message 改回 `f"[{content_type.upper()}] {action}"` ⇒ 占位符用例打红；
  - 去掉 `geo_optimizer` 里的 E-E-A-T 去重 ⇒ 去重用例打红。
"""

from __future__ import annotations

import pytest

from autograph_content_sdk.analyzers.chinese_text_stats import (
    count_words_cn,
    split_sentences,
)
from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
from autograph_content_sdk.processors.geo_optimizer import GEOOptimizer

#: 走查用的样例正文（81 字 / 3 句，N16 原始场景）
SAMPLE_81 = (
    "搜索引擎优化是提升网站在搜索结果中排名的关键手段。"
    "通过关键词研究、内容优化和技术调整，企业可以让自己的页面更容易被搜索引擎发现。"
    "持续的监测与迭代，是让排名稳定上升的必要条件。"
)

#: 结构化长文（带标题与列表，便于触发内容类型建议）
STRUCTURED = """# 生成式引擎优化指南

生成式引擎优化（GEO）关注内容能否被 AI 直接引用。首先要让答案自包含。

## 关键做法

- 在开头直接给出结论
- 每个段落只讲一个要点
- 用数据支撑判断，并标注来源

## 常见误区

只堆砌关键词，却不提供可被引用的答案块。根据 2025 年的一项研究，结构化内容的引用率提升 42%。
"""


# =============================================================================
# N16：平均句长与页面显示字数同源
# =============================================================================


def test_avg_sentence_length_uses_displayed_word_count():
    """N16：81 字 / 3 句 ⇒ 27.0，而不是含标点的 92/3=30.7。"""
    expected_words = count_words_cn(SAMPLE_81)["total_words"]
    expected_sentences = len(split_sentences(SAMPLE_81))
    assert (expected_words, expected_sentences) == (81, 3), (
        f"样例正文口径变化：words={expected_words} sentences={expected_sentences}"
    )

    result = GEOAnalyzer().analyze(content=SAMPLE_81, content_type="article")
    readability = result["readability_score"]

    # 展示字数与句长分子必须同源
    assert readability["word_count"] == expected_words
    assert readability["sentence_count"] == expected_sentences
    assert readability["avg_sentence_length"] == round(expected_words / expected_sentences, 1)
    assert readability["avg_sentence_length"] == 27.0

    # 反例：旧的字符口径（含标点）会给出 30.7
    assert readability["avg_sentence_length"] != round(
        readability["char_count"] / expected_sentences, 1
    ) or readability["char_count"] == expected_words


# =============================================================================
# C-G5：建议里不得出现 [ARTICLE] 之类占位符
# =============================================================================


@pytest.mark.parametrize("content_type", ["article", "post", "ad", "email", "script", "summary"])
def test_suggestions_have_no_placeholder_tokens(content_type):
    """C-G5：所有内容类型的建议文本都不得含方括号占位前缀，且条数不被删减。"""
    analyzer = GEOAnalyzer()
    result = analyzer.analyze(content=STRUCTURED, content_type=content_type)
    suggestions = result["suggestions"]
    assert suggestions, "结构化长文应当给出建议"

    for item in suggestions:
        message = str(item.get("message", ""))
        assert "[" not in message, f"建议含方括号占位: {message}"
        assert "]" not in message, f"建议含方括号占位: {message}"
        # 不得为空壳（简单删掉占位符会留下空 message）
        assert message.strip(), "建议 message 不得为空"

    # 内容类型建议条数不得被"简单删除该条建议"式修复抹掉
    type_items = [s for s in suggestions if s.get("type") == "content_type"]
    assert type_items, f"{content_type} 类型建议不应被删除"
    for item in type_items:
        assert item.get("content_type") == content_type


def test_summary_has_no_bracket_prefix():
    """C-G5：总体评价不再以 `[文章]` 这类占位前缀开头。"""
    result = GEOAnalyzer().analyze(content=STRUCTURED, content_type="article")
    summary = result["summary"]
    assert not summary.startswith("[")
    assert "按文章内容类型评估" in summary


# =============================================================================
# C-G5：预测分必须标注未应用
# =============================================================================


def test_optimizer_marks_optimized_score_as_predicted():
    """C-G5：optimized_score / improvement 是预测值，必须显式标注未应用。"""
    result = GEOOptimizer(enable_enhancement=True).optimize(
        content=STRUCTURED, title="生成式引擎优化指南", target_platform="doubao"
    )
    assert result["success"] is True

    assert result["optimized_score_is_predicted"] is True
    assert result["optimized_score_applied"] is False
    assert result["improvement_is_predicted"] is True
    assert "预测" in result["optimized_score_note"]
    assert "尚未" in result["optimized_score_note"] or "不代表" in result["optimized_score_note"]

    # 分数本身不被改造成"已达"（仍是估算值，且 >= 原始分）
    assert result["optimized_score"] >= result["original_score"]


# =============================================================================
# C-G5：E-E-A-T 建议去重
# =============================================================================


def test_eeat_suggestions_are_deduplicated(monkeypatch):
    """C-G5：E-E-A-T 建议不得出现两条一模一样的条目，且带真实建议文本。

    注入 3 条同为 experience 的建议（复刻 eeat_analyzer 的真实产出顺序）：
    旧实现取前 2 条、标题只由维度拼 ⇒ 两条「E-E-A-T 优化：experience」；
    新实现按 (维度, 标题) 去重 + 用真实 title ⇒ 两条不同。
    """
    from autograph_content_sdk.analyzers.eeat_analyzer import EEATAnalyzer

    injected = {
        "overall_score": 40,
        "suggestions": [
            {"dimension": "experience", "title": "增加第一人称实践经验",
             "action": "在内容中加入您的亲身经历或实践经验", "example": "我在2024年调研了10家企业"},
            {"dimension": "experience", "title": "丰富场景细节",
             "action": "添加具体的时间、地点、人物等细节", "example": "在杭州的会议上，我注意到"},
            {"dimension": "experience", "title": "添加具体数据",
             "action": "用具体数字展示实践结果", "example": "效率提升了 35%"},
        ],
    }
    monkeypatch.setattr(EEATAnalyzer, "analyze", lambda self, content: injected)

    result = GEOOptimizer(enable_enhancement=True).optimize(
        content="我们做了一个东西。它很好用。", title="短文"
    )
    eeat = [s for s in result["suggestions"] if s.get("category") == "eeat"]
    assert eeat, "低分内容应当给出 E-E-A-T 建议"

    signatures = [(s.get("dimension"), s.get("title")) for s in eeat]
    assert len(signatures) == len(set(signatures)), f"E-E-A-T 建议重复: {signatures}"

    for item in eeat:
        # 旧实现读 reason/recommendation ⇒ action 恒为空；现须有真实建议文本
        assert item.get("action"), f"E-E-A-T 建议缺少可执行文本: {item}"
        assert item.get("dimension_label"), "E-E-A-T 维度需中文标签"
        # 标题不得是「E-E-A-T 优化：<英文维度>」这种机器拼串
        assert "E-E-A-T 优化：" not in item["title"]


# =============================================================================
# C-G5：两套分数口径说明
# =============================================================================


def test_two_score_scopes_are_explained_not_merged():
    """C-G5：GEO 优化响应带口径说明，且明确与「可引用性评分」不是同一指标。"""
    result = GEOOptimizer(enable_enhancement=True).optimize(content=STRUCTURED, title="t")
    assert result["scoring_scope"] == "GEO"
    basis = result["score_basis"]
    assert "可引用性" in basis
    assert "不是同一指标" in basis or "不可互相替代" in basis


def test_geo_analyze_response_carries_cross_score_note():
    """C-G5：/geo/analyze 响应同时返回本分口径与两套分数换算说明。"""
    from backend.routers import geo as geo_router
    from backend.services.geo_label_map import CROSS_SCORE_NOTE

    captured = {}

    class _FakeAnalyzer:
        def analyze(self, **kwargs):
            return {
                "score": 74,
                "grade": "B",
                "entity_score": {"total_entities": 3},
                "citation_score": {"faq_count": 0},
                "structure_score": {},
                "readability_score": {},
                "platform_scores": {},
                "suggestions": [],
                "summary": "ok",
            }

    import asyncio

    class _Req:
        content = STRUCTURED
        title = "t"
        platform = None
        content_type = "article"

    original = geo_router.get_geo_analyzer
    geo_router.get_geo_analyzer = lambda **kw: _FakeAnalyzer()
    try:
        # 持久化失败不影响返回（端点内已 try/except）
        resp = asyncio.run(
            geo_router.analyze_geo(
                request=_Req(), current_user={"id": 4242, "role": "user"}
            )
        )
    finally:
        geo_router.get_geo_analyzer = original

    data = resp.data
    captured.update(data)
    assert data["scoring_scope"] == "GEO"
    assert data["score_label"] == "GEO 分析评分"
    assert data["cross_score_note"] == CROSS_SCORE_NOTE
    # 口径说明必须把两套分数的关系讲清楚（哪套更宽、为什么数字不同）
    assert "可引用性" in data["cross_score_note"]
    assert "不同口径" in data["cross_score_note"] or "两套" in data["cross_score_note"]
    assert "GEO 分析评分" in data["score_basis"]
