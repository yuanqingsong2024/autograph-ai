#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BE-R2a · B-S3 SEO 分析口径修复的鉴别力用例

覆盖：
  B-S3-① 建议输出可读文案（不输出原始 JSON 串）
  B-S3-② 中文字数按**字符**计数（不再 split() ⇒ 「内容过短（1字）」）
  B-S3-③ 关键词按包含 / 同义匹配（「SEO优化」不再判「未出现」）
  B-S3-④ 综合分与 SEO 分各自回传 weights / formula / scope

鉴别力（变异 → 打红 → 还原 → 转绿）见 workspace/residual-2026-12-10/BE-R2a-report.md。
"""
import json

import pytest

from autograph_content_sdk.analyzers.seo import SEOAnalyzer

# 走查样例：约 89 字中文正文（无空格），旧实现 split() 得 1「字」
ZH_CONTENT = (
    "内容优化是提升网站搜索表现的核心工作。我们建议围绕用户真实搜索意图组织文章结构，"
    "在标题中自然融入关键词，正文保持段落清晰与信息密度，同时补充外部权威链接与图片说明，"
    "并在结尾给出明确的行动指引，帮助读者快速获取答案，也便于搜索引擎抓取与理解页面主题。"
)


class TestBS3WordCountByChars:
    """B-S3-②：中文按字符计数"""

    def test_chinese_word_count_is_char_based_not_split(self):
        analyzer = SEOAnalyzer()
        result = analyzer.analyze(ZH_CONTENT, title="内容优化实践指南")
        content = result["content"]

        # 旧实现：len(content.split()) == 1
        assert content["word_count"] > 50, f"中文字数仍被按空格分词：{content['word_count']}"
        # 字符口径：汉字数应接近字符数
        assert content["char_count"] >= content["word_count"]

    def test_89_char_chinese_not_reported_as_1_char_too_short(self):
        analyzer = SEOAnalyzer()
        issues = analyzer.analyze(ZH_CONTENT, title="内容优化实践指南")["content"]["issues"]

        joined = "".join(issues)
        assert "内容过短（1字）" not in joined
        assert "（1字）" not in joined
        # 篇幅提示里的数字必须是真实字符数，不是 1
        for issue in issues:
            if "字" in issue:
                assert "（1字）" not in issue

    def test_readability_avg_sentence_length_is_char_based(self):
        analyzer = SEOAnalyzer()
        readability = analyzer.analyze(ZH_CONTENT, title="内容优化实践指南")["readability"]

        # 旧实现：1 词 / 多句 ⇒ 平均句长远小于 1
        assert readability["avg_sentence_length"] > 1
        assert readability["sentence_count"] >= 1


class TestBS3KeywordMatch:
    """B-S3-③：关键词包含 / 同义匹配"""

    def test_keyword_with_ascii_cjk_space_is_matched(self):
        """「SEO 优化」（带空格）必须命中关键词「SEO优化」"""
        analyzer = SEOAnalyzer()
        content = "本文介绍 SEO 优化的完整流程，包括关键词研究与站内结构优化。"
        result = analyzer.analyze(content, title="SEO优化完整流程说明文档示例", keywords=["SEO优化"])

        assert result["keywords"]["density"]["SEO优化"]["count"] >= 1
        assert not any("未出现" in i for i in result["keywords"]["issues"])

    def test_keyword_full_width_variant_is_matched(self):
        """全角/大小写差异不得导致漏判"""
        analyzer = SEOAnalyzer()
        content = "本文介绍ＳＥＯ优化 的完整流程与常见误区。"
        result = analyzer.analyze(content, title="SEO优化流程与误区详解示例文档", keywords=["SEO优化"])

        assert result["keywords"]["density"]["SEO优化"]["count"] >= 1

    def test_keyword_synonym_is_matched(self):
        """同义扩展：「搜索引擎优化」命中关键词「SEO优化」"""
        analyzer = SEOAnalyzer()
        content = "搜索引擎优化是长期工程，需要持续产出高质量内容。"
        result = analyzer.analyze(content, title="搜索引擎优化长期工程实践说明", keywords=["SEO优化"])

        assert result["keywords"]["density"]["SEO优化"]["count"] >= 1
        assert not any("未出现" in i for i in result["keywords"]["issues"])

    def test_short_text_keyword_hit_not_flagged_as_stuffing(self):
        """短文本命中关键词只判「出现」，不因密度虚高误报「关键词堆砌」"""
        analyzer = SEOAnalyzer()
        content = "本文介绍 SEO 优化的完整流程，包括关键词研究与站内结构优化。"
        result = analyzer.analyze(content, title="SEO优化完整流程说明文档示例", keywords=["SEO优化"])

        assert result["keywords"]["density"]["SEO优化"]["count"] >= 1
        assert not any("堆砌" in i for i in result["keywords"]["issues"]), (
            f"短文本被误判关键词堆砌：{result['keywords']['issues']}"
        )
        assert result["keywords"]["score"] == 100

    def test_absent_keyword_still_reported(self):
        """反向保护：真正没出现的词仍要报，避免恒真"""
        analyzer = SEOAnalyzer()
        result = analyzer.analyze("本文只讨论排版与配色。", title="排版与配色设计说明文档示例", keywords=["量化交易"])

        assert result["keywords"]["density"]["量化交易"]["count"] == 0
        assert any("未出现" in i for i in result["keywords"]["issues"])


class TestBS3ScoringScope:
    """B-S3-④：评分口径（权重定义 / 计算实现 / 响应回传三处同源）"""

    def test_seo_score_equals_weighted_sum_of_components(self):
        analyzer = SEOAnalyzer()
        result = analyzer.analyze(ZH_CONTENT, title="内容优化实践指南", keywords=["内容优化"])
        scoring = result["scoring"]

        expected = int(sum(
            scoring["components"][key] * weight
            for key, weight in scoring["weights"].items()
        ))
        assert result["score"] == expected

    def test_seo_scoring_carries_scope_weights_formula(self):
        analyzer = SEOAnalyzer()
        scoring = analyzer.analyze(ZH_CONTENT, title="内容优化实践指南")["scoring"]

        assert scoring["scope"] == "SEO"
        assert abs(sum(scoring["weights"].values()) - 1.0) < 1e-9
        assert "SEO" in scoring["formula"]

    @pytest.mark.asyncio
    async def test_overall_and_seo_scores_have_separate_scopes(self):
        """综合分与 SEO 分必须各自带口径，页面才能解释「75 C vs 39 F」"""
        from autograph_content_sdk.processors.optimizer import ContentOptimizer

        class _StubAdapter:
            async def generate_text(self, **kwargs):  # pragma: no cover - 未使用
                raise AssertionError("analyze_content 不应调用 AI")

        result = await ContentOptimizer(ai_adapter=_StubAdapter()).analyze_content(
            ZH_CONTENT, title="内容优化实践指南", keywords=["内容优化"]
        )

        assert result["scoring"]["overall"]["scope"] == "CONTENT_OVERALL"
        assert result["scoring"]["seo"]["scope"] == "SEO"
        assert "formula" in result["scoring"]["overall"]
        assert result["score_note"]

        overall = int(sum(
            result["scoring"]["overall"]["components"][k] * w
            for k, w in result["scoring"]["overall"]["weights"].items()
        ))
        assert result["overall_score"] == overall


class TestBS3SuggestionsReadable:
    """B-S3-①：建议不得输出原始 JSON 串"""

    @pytest.mark.asyncio
    async def test_suggestions_are_plain_text_not_json(self):
        from backend.services.content_optimizer import ContentOptimizer

        optimizer = ContentOptimizer.__new__(ContentOptimizer)  # 不初始化 SDK/DB
        payload = optimizer._normalize_analysis({
            "overall_score": 75,
            "suggestions": [
                {"type": "keywords", "priority": "high",
                 "message": "关键词 'SEO优化' 未出现", "action": "调整关键词使用"},
                "内容为空",
            ],
        })

        for item in payload["suggestions"]:
            assert isinstance(item, str)
            assert not item.strip().startswith("{")
            assert not item.strip().startswith("[")
            # 直接 json.loads 不应成功（说明不是 JSON 串）
            with pytest.raises(json.JSONDecodeError):
                json.loads(item)

        # 结构化字段仍然保留，供其他消费方使用
        assert payload["suggestions_detail"][0]["type"] == "keywords"
        assert "调整关键词使用" in payload["suggestions"][0]
