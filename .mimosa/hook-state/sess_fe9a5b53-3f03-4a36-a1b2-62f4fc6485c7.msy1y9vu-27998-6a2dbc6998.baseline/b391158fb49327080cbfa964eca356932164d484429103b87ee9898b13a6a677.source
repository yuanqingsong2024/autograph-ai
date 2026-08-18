"""
内容分析器

提供中英文内容字数统计。
原项目 backend/services/content_analyzer.py 的解耦版。
"""
from __future__ import annotations

import re
from typing import Dict

__all__ = ["ContentAnalyzer"]


class ContentAnalyzer:
    """内容分析器（纯统计，不依赖 jieba 之外的任何库）"""

    def __init__(self) -> None:
        self.chinese_pattern = re.compile(r"[\u4e00-\u9fff]")
        self.english_pattern = re.compile(r"[a-zA-Z]+")
        self.punctuation_pattern = re.compile(
            r'[。！？；，、：""''（）【】《》]'
        )

    def count_words(self, content: str) -> Dict[str, int]:
        """计算内容字数统计"""
        if not content or not content.strip():
            return {
                "total_chars": 0,
                "chinese_chars": 0,
                "english_words": 0,
                "total_words": 0,
                "sentences": 0,
                "paragraphs": 0,
            }

        chinese_chars = len(self.chinese_pattern.findall(content))
        english_words = len(self.english_pattern.findall(content))
        total_chars = len(
            content.replace(" ", "").replace("\n", "").replace("\r", "")
        )
        total_words = chinese_chars + english_words
        sentences = len(
            [s for s in re.split(r"[。！？]", content) if s.strip()]
        )
        paragraphs = len([p for p in content.split("\n") if p.strip()])

        return {
            "total_chars": total_chars,
            "chinese_chars": chinese_chars,
            "english_words": english_words,
            "total_words": total_words,
            "sentences": sentences,
            "paragraphs": paragraphs,
        }
