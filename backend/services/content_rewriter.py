"""
内容改写服务 - 改写、扩写、缩写、翻译

薄壳：提示词构建与结果封装等业务逻辑委托给 autograph_content_sdk.ContentRewriter
（本仓库独立内容处理 SDK）。后端仅负责注入 AI 适配器与维护全局单例，
路由契约与返回结构保持不变。
"""
from typing import Dict, Optional

from autograph_content_sdk import ContentRewriter as SDKContentRewriter

from backend.services.sdk_bridge import ModelManagerAIAdapter


class ContentRewriter:
    """内容改写服务（SDK 薄壳）"""

    def __init__(self) -> None:
        self._sdk = SDKContentRewriter(ai_adapter=ModelManagerAIAdapter())

    async def rewrite(
        self,
        content: str,
        style: str = 'professional',
        preserve_meaning: bool = True
    ) -> Dict:
        """改写内容"""
        return await self._sdk.rewrite(
            content=content, style=style, preserve_meaning=preserve_meaning
        )

    async def expand(
        self,
        content: str,
        target_length: Optional[int] = None,
        expansion_type: str = 'detailed'
    ) -> Dict:
        """扩写内容"""
        return await self._sdk.expand(
            content=content, target_length=target_length, expansion_type=expansion_type
        )

    async def summarize(
        self,
        content: str,
        target_length: Optional[int] = None,
        summary_type: str = 'concise'
    ) -> Dict:
        """缩写/摘要内容"""
        return await self._sdk.summarize(
            content=content, target_length=target_length, summary_type=summary_type
        )

    async def translate(
        self,
        content: str,
        target_language: str,
        source_language: str = 'auto'
    ) -> Dict:
        """翻译内容"""
        return await self._sdk.translate(
            content=content,
            target_language=target_language,
            source_language=source_language,
        )


# 全局实例
_content_rewriter: Optional[ContentRewriter] = None


def get_content_rewriter() -> ContentRewriter:
    """获取全局内容改写器实例"""
    global _content_rewriter

    if _content_rewriter is None:
        _content_rewriter = ContentRewriter()

    return _content_rewriter
