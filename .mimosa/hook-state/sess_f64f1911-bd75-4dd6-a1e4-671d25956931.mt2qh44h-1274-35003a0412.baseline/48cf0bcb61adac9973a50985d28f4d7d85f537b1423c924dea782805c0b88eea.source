"""
质量评分器

分析内容的可读性、结构和完整性。
"""
from __future__ import annotations

from typing import Dict

from autograph_content_sdk.analyzers.content import ContentAnalyzer

__all__ = ["QualityScorer"]


class QualityScorer:
    """质量评分器"""

    def __init__(self) -> None:
        self.content_analyzer = ContentAnalyzer()

    def calculate_quality_score(
        self, content: str, title: str = ""
    ) -> Dict:
        """计算内容质量评分"""
        if not content or not content.strip():
            return {
                "overall_score": 0,
                "readability": 0,
                "structure": 0,
                "completeness": 0,
                "details": {
                    "avg_sentence_length": 0,
                    "paragraph_count": 0,
                    "has_title": False,
                    "content_length": 0,
                },
            }

        word_stats = self.content_analyzer.count_words(content)

        readability_score = self._calculate_readability(content, word_stats)
        structure_score = self._calculate_structure(content, title, word_stats)
        completeness_score = self._calculate_completeness(content, word_stats)

        overall_score = (
            readability_score * 0.4 + structure_score * 0.3 + completeness_score * 0.3
        )

        return {
            "overall_score": round(overall_score, 1),
            "readability": round(readability_score, 1),
            "structure": round(structure_score, 1),
            "completeness": round(completeness_score, 1),
            "details": {
                "avg_sentence_length": round(
                    word_stats["total_words"] / max(word_stats["sentences"], 1), 1
                ),
                "paragraph_count": word_stats["paragraphs"],
                "has_title": bool(title and title.strip()),
                "content_length": word_stats["total_words"],
            },
        }

    def _calculate_readability(self, content: str, word_stats: Dict) -> float:
        if word_stats["sentences"] == 0:
            return 0

        avg_len = word_stats["total_words"] / word_stats["sentences"]
        if 15 <= avg_len <= 25:
            length_score = 100
        elif (10 <= avg_len < 15) or (25 < avg_len <= 35):
            length_score = 80
        elif (5 <= avg_len < 10) or (35 < avg_len <= 50):
            length_score = 60
        else:
            length_score = 40

        if word_stats["paragraphs"] > 1:
            avg_para_len = word_stats["total_words"] / word_stats["paragraphs"]
            if 50 <= avg_para_len <= 150:
                para_score = 100
            elif (30 <= avg_para_len < 50) or (150 < avg_para_len <= 200):
                para_score = 80
            else:
                para_score = 60
        else:
            para_score = 50

        return length_score * 0.6 + para_score * 0.4

    def _calculate_structure(self, content: str, title: str, word_stats: Dict) -> float:
        score = 0

        if title and title.strip():
            tlen = len(title.strip())
            if 5 <= tlen <= 30:
                score += 20
            elif (3 <= tlen < 5) or (30 < tlen <= 50):
                score += 15
            else:
                score += 10

        if word_stats["paragraphs"] >= 3:
            score += 40
        elif word_stats["paragraphs"] == 2:
            score += 30
        elif word_stats["paragraphs"] == 1:
            score += 20

        logical_words = [
            "因此", "所以", "但是", "然而", "首先", "其次",
            "最后", "总之", "另外", "此外",
        ]
        count = sum(1 for w in logical_words if w in content)
        if count >= 3:
            score += 40
        elif count >= 2:
            score += 30
        elif count >= 1:
            score += 20
        else:
            score += 10

        return min(score, 100)

    def _calculate_completeness(self, content: str, word_stats: Dict) -> float:
        wc = word_stats["total_words"]
        if wc >= 300:
            length_score = 100
        elif wc >= 200:
            length_score = 80
        elif wc >= 100:
            length_score = 60
        elif wc >= 50:
            length_score = 40
        else:
            length_score = 20

        density_score = (
            min(100, (word_stats["sentences"] / max(word_stats["paragraphs"], 1)) * 20)
            if word_stats["sentences"] > 0
            else 0
        )

        return length_score * 0.7 + density_score * 0.3
