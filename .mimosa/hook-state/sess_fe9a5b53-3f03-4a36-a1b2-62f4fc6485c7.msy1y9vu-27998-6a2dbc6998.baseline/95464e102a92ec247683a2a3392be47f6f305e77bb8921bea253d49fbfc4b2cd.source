"""
可读性分析器

原项目 content_optimizer.py 中 ReadabilityAnalyzer 的解耦版。
"""
from __future__ import annotations

import re
from typing import Dict, List

__all__ = ["ReadabilityAnalyzer"]


class ReadabilityAnalyzer:
    """可读性分析器"""

    def analyze(self, content: str) -> Dict:
        """分析内容可读性"""
        sentences = re.split(r"[。！？.!?]", content)
        sentences = [s.strip() for s in sentences if s.strip()]
        words = content.split()
        chars = len(content)

        if not sentences or not words:
            return {"score": 0, "level": "unknown", "issues": ["内容为空"]}

        avg_sentence_length = len(words) / len(sentences)
        avg_word_length = chars / len(words)
        long_sentences = [s for s in sentences if len(s.split()) > 25]

        score = 100
        issues: List[str] = []

        if avg_sentence_length > 25:
            score -= 20
            issues.append(f"平均句长过长（{avg_sentence_length:.1f}词），建议控制在20词以内")

        if len(long_sentences) > len(sentences) * 0.3:
            score -= 15
            issues.append(f"复杂句过多（{len(long_sentences)}个），建议简化")

        if score >= 85:
            level = "easy"
        elif score >= 70:
            level = "moderate"
        else:
            level = "hard"

        return {
            "score": max(0, score),
            "level": level,
            "avg_sentence_length": round(avg_sentence_length, 1),
            "avg_word_length": round(avg_word_length, 1),
            "long_sentences_count": len(long_sentences),
            "issues": issues,
        }
