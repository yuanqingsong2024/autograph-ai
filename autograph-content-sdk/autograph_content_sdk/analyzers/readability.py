"""
可读性分析器

原项目 content_optimizer.py 中 ReadabilityAnalyzer 的解耦版。
"""
from __future__ import annotations

import re
from typing import Dict, List

from autograph_content_sdk.analyzers.chinese_text_stats import readability_metrics

__all__ = ["ReadabilityAnalyzer"]


class ReadabilityAnalyzer:
    """可读性分析器"""

    def analyze(self, content: str) -> Dict:
        """分析内容可读性（中英混排字符口径，见 chinese_text_stats）"""
        metrics = readability_metrics(content)
        if metrics["word_count"] == 0:
            return {"score": 0, "level": "unknown", "issues": ["内容为空"]}

        sentences = metrics["sentence_count"]
        words = metrics["word_count"]
        chars = metrics["char_count"]
        avg_sentence_length = chars / sentences if sentences else 0.0
        avg_word_length = chars / words
        long_sentences_count = metrics["long_sentences_count"]
        long_sentences = [None] * long_sentences_count  # 占位，仅用计数

        score = 100
        issues: List[str] = []

        if avg_sentence_length > 50:
            score -= 20
            issues.append(f"平均句长过长（{avg_sentence_length:.1f}字符），建议控制在40字符以内")

        if long_sentences_count > sentences * 0.3:
            score -= 15
            issues.append(f"复杂句过多（{long_sentences_count}个），建议简化")

        if score >= 85:
            level = "easy"
        elif score >= 70:
            level = "moderate"
        else:
            level = "hard"

        return {
            "score": max(0, score),
            "level": level,
            # 暴露底层统计量，供上层/前端同源展示（与 chinese_text_stats 口径一致）
            "word_count": words,
            "char_count": chars,
            "sentence_count": sentences,
            "avg_sentence_length": round(avg_sentence_length, 1),
            "avg_word_length": round(avg_word_length, 1),
            "long_sentences_count": len(long_sentences),
            "issues": issues,
        }
