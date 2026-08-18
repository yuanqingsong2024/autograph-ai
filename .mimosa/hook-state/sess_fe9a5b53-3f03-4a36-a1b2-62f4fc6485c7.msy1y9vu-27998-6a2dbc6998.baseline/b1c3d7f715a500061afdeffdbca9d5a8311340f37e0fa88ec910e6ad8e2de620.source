"""
内容安全过滤服务（薄壳）

业务逻辑已迁入 SDK autograph_content_sdk.analyzers.sensitive.SensitiveWordDetector，
本文件仅做返回格式适配：(is_safe, matched_words) ← SDK detect() dict。
"""
from __future__ import annotations

from typing import List, Tuple

from autograph_content_sdk.analyzers.sensitive import (
    DEFAULT_SENSITIVE_RULES,
    SensitiveWordDetector,
)


class ContentFilter:
    """内容安全过滤器（委托 SDK）"""

    def __init__(self) -> None:
        # 使用 SDK 默认规则集（单一来源）
        self._sdk_detector = SensitiveWordDetector(rules=DEFAULT_SENSITIVE_RULES)

    def check_content(self, content: str) -> Tuple[bool, List[str]]:
        """
        检查内容安全性

        Returns:
            (is_safe, matched_words)
        """
        if not content:
            return True, []

        result = self._sdk_detector.detect(content)
        return (not result["has_sensitive"], result["words"])

    def filter_content(self, content: str) -> str:
        """将匹配到的敏感片段替换为 ***"""
        return self._sdk_detector.filter_content(content)


_content_filter_instance: "ContentFilter | None" = None


def get_content_filter() -> ContentFilter:
    """获取内容过滤器单例"""
    global _content_filter_instance
    if _content_filter_instance is None:
        _content_filter_instance = ContentFilter()
    return _content_filter_instance
