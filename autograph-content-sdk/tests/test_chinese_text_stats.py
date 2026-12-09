"""
BE-4 中文统计口径与评分公式统一 · 回归测试

覆盖走查编号：B-S3 / B-S8 / C-S7 / C-G5
- B-S3 /seo/analyze「内容过短(1字)」「平均句长 0.3」「平均词长 76」
- B-S8 「字数 13」vs 约 110 字正文
- C-S7 citability「内容已 365 天未更新」（无日期不应默认 365）
- C-G5 实体识别 0 个（含 Autograph.ai / ChatGPT / Perplexity / 2026）

变异鉴别力约定：
    每条用例的缺陷等价于把实现改回 ``content.split()``（或无日期默认 365）。
    用例在正确实现下转绿；变异（改回旧行为）后打红。
"""
from __future__ import annotations

import pytest

from autograph_content_sdk.analyzers.chinese_text_stats import (
    count_words_cn,
    char_count,
    split_sentences,
    readability_metrics,
    extract_entities_mixed,
)
from autograph_content_sdk.analyzers.readability import ReadabilityAnalyzer
from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer
from autograph_content_sdk.analyzers.geo_citability import GEOCitabilityScorer
from autograph_content_sdk.analyzers.seo_scorer import SEOScorer


# 约 110 字中文正文（走查 B-S8「字数 13」vs 约 110 字正文的对照样例）
TEXT_110_CN = (
    "内容优化是提升搜索引擎可见度的核心手段。"
    "我们通过结构化的方法，帮助创作者产出更易被引用的高质量文章。"
    "平台会从可读性、实体覆盖、权威信号三个维度给出建议，"
    "让每一篇内容都具备清晰的逻辑与可信的来源。"
    "同时系统会持续跟踪效果，形成可复核的数据闭环。"
)


# 含中英数混排 + 英文品牌 / AI 平台 / 年份（走查 C-G5 实体样例）
TEXT_MIXED = (
    "Autograph.ai 是一款内容优化工具，对标 ChatGPT 与 Perplexity。"
    "2026 年我们计划接入更多语言模型，覆盖中英双语场景。"
)


# --------------------------------------------------------------------------
# 字数口径
# --------------------------------------------------------------------------

def test_count_words_110_cn_in_reasonable_range():
    """B-S8：约 110 字中文 ⇒ 字数落在合理区间（不再=13）"""
    stats = count_words_cn(TEXT_110_CN)
    # 该样例约 110 汉字，字数应 ≥ 80（旧行为 split() 会得 5 左右）
    assert stats["total_words"] >= 80
    assert stats["chinese_chars"] >= 80
    # 旧行为变异鉴别：按空格 split 的词数远小于汉字数
    assert stats["total_words"] > len(TEXT_110_CN.split())


def test_count_words_mixed_text():
    """中英数混排：汉字逐字计 + 英文词 + 数字词"""
    stats = count_words_cn(TEXT_MIXED)
    # 至少识别出 Autograph / ai / ChatGPT / Perplexity / 年 份 等英文词与数字
    assert stats["english_words"] >= 4   # Autograph, ai, ChatGPT, Perplexity
    assert stats["digit_words"] >= 1     # 2026
    assert stats["chinese_chars"] >= 10
    assert stats["total_words"] == (
        stats["chinese_chars"] + stats["english_words"] + stats["digit_words"]
    )


def test_char_count_strips_whitespace_only():
    """字符数 = 去空白（含标点），与 word_count 口径可区分"""
    assert char_count("你好 世界") == 4          # 去掉空格
    assert char_count("你好，世界。") == 6        # 含标点
    assert count_words_cn("hello world")["char_count"] == 10


def test_split_sentences_cn():
    """句数按中英句末标点切分"""
    assert len(split_sentences("第一句。第二句！第三句？")) == 3
    assert len(split_sentences("A. B! C?")) == 3


# --------------------------------------------------------------------------
# 句长 / 词长（字符口径）
# --------------------------------------------------------------------------

def test_readability_metrics_char_based():
    """B-S3：平均句长/词长用字符口径，杜绝「词长 76」「句长 0.3」"""
    m = readability_metrics(TEXT_110_CN)
    # 词数远大于句数 ⇒ 句长（字符/句）不会是 0.x
    assert m["word_count"] > m["sentence_count"]
    # avg_sentence_length = char_count / sentence_count，字符口径下 ≥ 1
    assert m["avg_sentence_length"] >= 1.0
    # avg_word_length = char_count / total_words，中文约 1.x，不可能是 76
    assert m["avg_word_length"] < 10
    # 验算：句长 ≈ 字符数 / 句数
    assert abs(m["avg_sentence_length"] - m["char_count"] / m["sentence_count"]) < 0.5


def test_readability_analyzer_no_space_tokenizer():
    """B-S3 变异鉴别：ReadabilityAnalyzer 不再用 content.split()"""
    result = ReadabilityAnalyzer().analyze(TEXT_110_CN)
    assert result["score"] > 0
    # 旧行为下 avg_sentence_length = 1/句子数 ≈ 0.x，score 会被误判
    assert "word_count" in result
    assert result["word_count"] > len(TEXT_110_CN.split())


# --------------------------------------------------------------------------
# 实体识别（C-G5）
# --------------------------------------------------------------------------

def test_entities_mixed_not_zero():
    """C-G5：含 Autograph.ai/ChatGPT/Perplexity/2026 的文本识别不为 0"""
    entities = extract_entities_mixed(TEXT_MIXED)
    texts = {e["text"] for e in entities}
    assert len(entities) > 0
    assert any("Autograph" in t for t in texts)
    assert any("ChatGPT" in t for t in texts)
    assert any("Perplexity" in t for t in texts)
    assert "2026" in texts


def test_geo_analyzer_entities_not_zero():
    """C-G5 变异鉴别：GEOAnalyzer._analyze_entities 走中英混排识别。

    变异鉴别力：若改回纯中文规则 _EntityRecognizer（无 brand/date 类型），
    英文品牌/AI 平台/年份全部漏识别 ⇒ brand/date 计数为 0 ⇒ 本用例打红。
    """
    analysis = GEOAnalyzer().analyze(TEXT_MIXED, content_type="article")
    entity_analysis = analysis["entity_score"]
    assert entity_analysis["total_entities"] > 0
    # 必须识别出英文品牌与年份类型（纯中文规则给不出这些类型）
    assert entity_analysis["entity_types"]["brand"] >= 3   # Autograph.ai/ChatGPT/Perplexity
    assert entity_analysis["entity_types"]["date"] >= 1    # 2026
    # 实体文本里确实含这些英文专名
    texts = {e["text"] for e in entity_analysis["entities"]}
    assert any("ChatGPT" in t for t in texts)
    assert "2026" in texts


def test_entities_consistent_across_calls():
    """同一文本多次识别结果一致（各页面同源）"""
    e1 = extract_entities_mixed(TEXT_MIXED)
    e2 = extract_entities_mixed(TEXT_MIXED)
    assert e1 == e2


# --------------------------------------------------------------------------
# 365 天默认（C-S7）
# --------------------------------------------------------------------------

def test_citability_no_date_not_default_365():
    """C-S7：无 date_modified ⇒ days_since_update 为 None，不默认 365"""
    scorer = GEOCitabilityScorer()
    metrics = scorer._score_authority(
        author_name=None,
        same_as_links=0,
        date_modified=None,
    )
    assert metrics.days_since_update is None
    # 新鲜度用中性值，不判「365 天未更新」
    assert metrics.score >= 2


def test_citability_with_date_still_scores():
    """有 date_modified 时仍正常打分（不回归）"""
    scorer = GEOCitabilityScorer()
    recent = metrics_recent = scorer._score_authority(
        author_name="张三",
        same_as_links=2,
        date_modified="2026-12-01",
    )
    assert metrics_recent.days_since_update is not None
    assert metrics_recent.days_since_update < 365


def test_citability_total_equals_breakdown_sum():
    """C-S7：citability 总分 = 5 分项等权求和（算式随响应返回），且带口径标注"""
    result = GEOCitabilityScorer().score(
        content=TEXT_110_CN * 3 + " 该方法由张三提出，发布于 2026 年。",
        url="https://example.com/a",
    )
    bd = result.breakdown
    part_sum = (
        bd["answerBlock"]["score"]
        + bd["selfContainment"]["score"]
        + bd["structure"]["score"]
        + bd["statistics"]["score"]
        + bd["authority"]["score"]
    )
    # 总分 = 分项求和（round(total,1)）
    assert abs(result.score - round(part_sum, 1)) < 0.6
    # 算式与口径随响应返回，前端可直接展示
    assert "answerBlock" in bd["formula"]
    assert bd["scoring_scope"] == "GEO_Citability"


# --------------------------------------------------------------------------
# 评分公式权重算式写进响应
# --------------------------------------------------------------------------

def test_seo_score_formula_documented():
    """B-S3/B-S8：SEO 总分 = Σ 分项×权重，权重算式可从响应读出"""
    scorer = SEOScorer()
    result = scorer.calculate_seo_score(
        content=TEXT_110_CN,
        title="内容优化方法论",
        keywords=["内容优化"],
    )
    # 权重：关键词密度 0.4 + 标题 0.3 + 结构 0.3
    expected = (
        result["keyword_density"] * 0.4
        + result["title_optimization"] * 0.3
        + result["content_structure"] * 0.3
    )
    assert abs(result["overall_score"] - expected) < 0.5
    # 验收：权重算式写进 API 响应，前端可直接展示
    assert result["formula"]
    assert result["weights"] == {"keyword_density": 0.4, "title_optimization": 0.3, "content_structure": 0.3}
    # 口径标注：SEO 分须自标口径，区别于 GEO/综合分，不得一个 75 一个 39 而无解释
    assert result["scoring_scope"] == "SEO"


def test_geo_score_formula_matches_weights():
    """B-S3：GEO 总分 = 页面权重算式，且响应带 formula + 口径标注"""
    analysis = GEOAnalyzer().analyze(TEXT_110_CN, content_type="article")
    w = analysis["weights"]
    expected = (
        analysis["entity_score"]["score"] * w["entity"]
        + analysis["citation_score"]["score"] * w["citation"]
        + analysis["structure_score"]["score"] * w["structure"]
        + analysis["readability_score"]["score"] * w["readability"]
    )
    assert abs(analysis["score"] - expected) <= 1
    # 响应带可展示算式与口径标注
    assert "entity_score" in analysis["formula"]
    assert analysis["scoring_scope"] == "GEO"


# --------------------------------------------------------------------------
# 集成：全链路不出现按空格分词的退化结果
# --------------------------------------------------------------------------

def test_no_space_tokenizer_degradation():
    """总闸门：任何统计结果不得等于 content.split() 的退化值"""
    old_word_count = len(TEXT_110_CN.split())   # 旧行为 ≈ 5
    stats = count_words_cn(TEXT_110_CN)
    assert stats["total_words"] != old_word_count
    assert stats["total_words"] >= 80
