"""
内容统计计算器 - 统一接口

聚合 ContentAnalyzer + QualityScorer + SEOScorer 的结果。
"""
from __future__ import annotations

from typing import Dict, List

from autograph_content_sdk.analyzers.content import ContentAnalyzer
from autograph_content_sdk.analyzers.quality import QualityScorer
from autograph_content_sdk.analyzers.seo_scorer import SEOScorer

__all__ = ["ContentStatsCalculator"]


class ContentStatsCalculator:
    """内容统计计算器 - 统一接口"""

    def __init__(self) -> None:
        self.content_analyzer = ContentAnalyzer()
        self.quality_scorer = QualityScorer()
        self.seo_scorer = SEOScorer()

    def calculate_all_stats(
        self,
        content: str,
        title: str = "",
        keywords: List[str] = None,
    ) -> Dict:
        """计算所有统计数据"""
        if not content:
            content = ""
        if not title:
            title = ""
        if keywords is None:
            keywords = []

        word_stats = self.content_analyzer.count_words(content)
        quality_result = self.quality_scorer.calculate_quality_score(content, title)
        seo_result = self.seo_scorer.calculate_seo_score(content, title, keywords)

        return {
            "word_count": word_stats["total_words"],
            "char_count": word_stats["total_chars"],
            "sentence_count": word_stats["sentences"],
            "paragraph_count": word_stats["paragraphs"],
            "quality_score": quality_result["overall_score"],
            "quality_details": quality_result,
            "seo_score": seo_result["overall_score"],
            "seo_details": seo_result,
            "basic_stats": word_stats,
        }
