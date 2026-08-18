"""
情感分析器

简化版情感分析，基于情感词典统计。
"""
from __future__ import annotations

from typing import Dict

__all__ = ["SentimentAnalyzer"]


class SentimentAnalyzer:
    """情感分析器"""

    POSITIVE_WORDS = [
        "好", "优秀", "出色", "完美", "精彩", "成功",
        "喜欢", "爱", "棒", "赞",
    ]
    NEGATIVE_WORDS = [
        "坏", "差", "糟糕", "失败", "讨厌", "恨",
        "烂", "垃圾", "问题", "错误",
    ]

    def analyze(self, content: str) -> Dict:
        """分析情感倾向"""
        content_lower = content.lower()

        positive_count = sum(1 for word in self.POSITIVE_WORDS if word in content_lower)
        negative_count = sum(1 for word in self.NEGATIVE_WORDS if word in content_lower)
        total = positive_count + negative_count

        if total == 0:
            return {
                "sentiment": "neutral",
                "score": 0,
                "confidence": 0.5,
                "positive_words": 0,
                "negative_words": 0,
            }

        positive_ratio = positive_count / total

        if positive_ratio > 0.6:
            sentiment, score, confidence = "positive", positive_ratio, 0.7
        elif positive_ratio < 0.4:
            sentiment, score, confidence = "negative", 1 - positive_ratio, 0.7
        else:
            sentiment, score, confidence = "neutral", 0.5, 0.6

        return {
            "sentiment": sentiment,
            "score": round(score, 2),
            "confidence": round(confidence, 2),
            "positive_words": positive_count,
            "negative_words": negative_count,
        }
