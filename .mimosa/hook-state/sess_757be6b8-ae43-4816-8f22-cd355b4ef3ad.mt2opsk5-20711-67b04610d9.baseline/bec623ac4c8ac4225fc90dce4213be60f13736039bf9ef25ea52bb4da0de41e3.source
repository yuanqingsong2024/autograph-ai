#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ContentStatsCalculator 契约测试

ContentStatsCalculator 已从 backend/services/content_analyzer.py 迁移到
autograph_content_sdk，本测试锁定其返回结构，作为单一来源切换后的防线
（content_repository / simple_content_repository / content_service 三处
消费者全部走 calculate_all_stats 这一个统一接口）。
"""

import autograph_content_sdk
from autograph_content_sdk.analyzers import ContentStatsCalculator as FromAnalyzersModule
from autograph_content_sdk import ContentStatsCalculator as FromTopLevel

# 统一使用顶层导出的别名（测试内部以 ContentStatsCalculator 引用）
ContentStatsCalculator = FromTopLevel

EXPECTED_KEYS = {
    "word_count",
    "char_count",
    "sentence_count",
    "paragraph_count",
    "quality_score",
    "quality_details",
    "seo_score",
    "seo_details",
    "basic_stats",
}

SAMPLE_CONTENT = (
    "这是一段用于测试的中文内容，包含 SEO 与可读性评估所需的信息。\n"
    "It also has some English words to verify mixed-language word counting.\n"
    "最后再补一句，确保句子数与段落数统计正确。"
)
SAMPLE_TITLE = "内容统计契约测试"
SAMPLE_KEYWORDS = ["测试", "SEO", "内容"]


class TestContentStatsCalculatorContract:
    """ContentStatsCalculator 返回结构契约"""

    def test_top_level_and_analyzers_export_are_same_class(self):
        """SDK 顶层与 analyzers 子模块导出的应是同一个类"""
        assert FromTopLevel is FromAnalyzersModule

    def test_calculate_all_stats_returns_all_expected_keys(self):
        calculator = ContentStatsCalculator()
        result = calculator.calculate_all_stats(SAMPLE_CONTENT, SAMPLE_TITLE, SAMPLE_KEYWORDS)

        assert set(result.keys()) == EXPECTED_KEYS

    def test_stats_values_are_sane(self):
        calculator = ContentStatsCalculator()
        result = calculator.calculate_all_stats(SAMPLE_CONTENT, SAMPLE_TITLE, SAMPLE_KEYWORDS)

        # 字数 / 句子 / 段落应为正数（样本非空）
        assert result["word_count"] > 0
        assert result["char_count"] > 0
        assert result["sentence_count"] >= 1
        assert result["paragraph_count"] >= 1

        # 评分应在 [0, 100] 区间
        assert 0 <= result["quality_score"] <= 100
        assert 0 <= result["seo_score"] <= 100

        # 明细应是非空 dict
        assert isinstance(result["quality_details"], dict)
        assert isinstance(result["seo_details"], dict)
        assert isinstance(result["basic_stats"], dict)
        assert result["basic_stats"]

    def test_empty_content_does_not_crash(self):
        """空内容应优雅处理（消费者依赖此行为）"""
        calculator = ContentStatsCalculator()
        result = calculator.calculate_all_stats("", "", [])

        assert set(result.keys()) == EXPECTED_KEYS
        assert result["word_count"] == 0

    def test_module_path_in_sdk_package(self):
        """确认实例来自 SDK 包，而非 backend 旧副本"""
        calculator = ContentStatsCalculator()
        assert calculator.__class__.__module__.startswith("autograph_content_sdk")
