from abc import ABC, abstractmethod
from typing import Any
import logging


class BasePublisher(ABC):
    """发布适配器基类"""

    def __init__(self, platform_name: str):
        self.platform_name: str = platform_name
        self.logger: logging.Logger = logging.getLogger(f"publisher.{platform_name}")

    @abstractmethod
    async def publish(
        self, content_data: dict[str, Any], platform_config: dict[str, Any]
    ) -> dict[str, Any]:
        """
        发布内容到平台

        Args:
            content_data: {"title": str, "content": str} - 内容数据
            platform_config: 平台配置（含API密钥等）

        Returns:
            {"success": bool, "post_id": str|None, "url": str|None, "error": str|None}
        """
        pass

    @abstractmethod
    async def validate_config(self, platform_config: dict[str, Any]) -> bool:
        """验证平台配置是否有效"""
        pass

    def _truncate_content(self, content: str, max_length: int) -> str:
        """截断内容到指定长度"""
        import re

        plain = re.sub(r"<[^>]+>", "", content)
        if len(plain) <= max_length:
            return plain
        return plain[: max_length - 3] + "..."
