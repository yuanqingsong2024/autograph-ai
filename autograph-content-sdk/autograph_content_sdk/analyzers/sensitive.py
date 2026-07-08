"""
敏感词检测器

支持自定义敏感词库。
"""
from __future__ import annotations

from typing import Dict, List, Optional

__all__ = ["SensitiveWordDetector"]


# 默认示例敏感词库（生产环境应从外部加载）
DEFAULT_SENSITIVE_WORDS = [
    "政治敏感词", "暴力", "色情", "赌博", "毒品",
]


class SensitiveWordDetector:
    """敏感词检测器"""

    def __init__(self, sensitive_words: Optional[List[str]] = None) -> None:
        """
        Args:
            sensitive_words: 自定义敏感词列表。不传则使用默认词库。
        """
        self.sensitive_words = sensitive_words or list(DEFAULT_SENSITIVE_WORDS)

    def add_words(self, words: List[str]) -> None:
        """追加敏感词"""
        for w in words:
            if w not in self.sensitive_words:
                self.sensitive_words.append(w)

    def set_words(self, words: List[str]) -> None:
        """替换敏感词库"""
        self.sensitive_words = list(words)

    def detect(self, content: str) -> Dict:
        """检测敏感词"""
        found_words: List[str] = []
        positions: List[Dict] = []
        content_lower = content.lower()

        for word in self.sensitive_words:
            if word in content_lower:
                found_words.append(word)
                start = 0
                while True:
                    pos = content_lower.find(word, start)
                    if pos == -1:
                        break
                    positions.append({
                        "word": word,
                        "position": pos,
                        "context": content[
                            max(0, pos - 10): min(len(content), pos + len(word) + 10)
                        ],
                    })
                    start = pos + 1

        return {
            "has_sensitive": len(found_words) > 0,
            "count": len(found_words),
            "words": list(set(found_words)),
            "positions": positions,
            "risk_level": "high" if found_words else "safe",
        }
