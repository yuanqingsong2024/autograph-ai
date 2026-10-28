"""
内容生成服务 - 薄壳

提示词构建与 AI 生成逻辑委托给 autograph_content_sdk.ContentGenerator
（本仓库独立内容处理 SDK）。后端仅负责注入 AI 适配器、维护全局单例、
提供「是否有可用模型」的预检；路由契约与返回结构保持不变。
"""
from typing import Any, Dict, List, Optional

from autograph_content_sdk import ContentGenerator as SDKContentGenerator

from backend.services.sdk_bridge import ModelManagerAIAdapter


class ContentGenerator:
    """内容生成服务（SDK 薄壳）"""

    def __init__(self) -> None:
        self._sdk = SDKContentGenerator(ai_adapter=ModelManagerAIAdapter())

    def has_available_model(self) -> bool:
        """是否有可用 AI 模型（供路由做 503 预检）。

        惰性 import ai_model_manager，避免其可选适配器依赖在缺包时
        拖累本模块的 import。
        """
        from backend.services.ai_model_manager import get_model_manager

        return bool(get_model_manager().adapters)

    @property
    def default_model(self) -> Optional[str]:
        """获取默认模型名称（用于图片生成响应的 model 字段兜底）。

        惰性 import，同上。
        """
        from backend.services.ai_model_manager import get_model_manager

        return get_model_manager().default_model

    async def generate(
        self,
        content_type: str = "article",
        style: str = "professional",
        platform: str = "wechat",
        title: str = "",
        additional_requirements: str = "",
        source_content: str = "",
        brand_context: str = "",
        *,
        model: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """生成内容"""
        return await self._sdk.generate(
            content_type=content_type,
            style=style,
            platform=platform,
            title=title,
            additional_requirements=additional_requirements,
            source_content=source_content,
            brand_context=brand_context,
            max_tokens=max_tokens,
            temperature=temperature,
            model=model,
            user_id=user_id,
        )

    async def generate_text(
        self,
        prompt: str,
        *,
        model: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """裸 prompt 文本生成（工作流等"只执行一段提示词"的场景使用）。

        与 generate()（结构化内容生成）不同，不构建提示词，直接转调 SDK
        的 generate_text 透传给 AIAdapter。
        """
        return await self._sdk.generate_text(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            model=model,
            user_id=user_id,
        )

    async def optimize_image_prompt(
        self,
        original_prompt: str,
        *,
        model: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """一键优化生图提示词"""
        return await self._sdk.optimize_image_prompt(
            original_prompt,
            model=model,
            user_id=user_id,
        )

    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        n: int = 1,
        *,
        model: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """生成图片"""
        return await self._sdk.generate_image(
            prompt=prompt,
            size=size,
            quality=quality,
            n=n,
            model=model,
            user_id=user_id,
        )

    def get_styles(self) -> List[Dict[str, str]]:
        """写作风格列表（UI 用，单一来源在 SDK）"""
        return self._sdk.get_styles()

    def get_content_types(self) -> List[Dict[str, str]]:
        """内容类型列表（UI 用，单一来源在 SDK）"""
        return self._sdk.get_content_types()


# 全局单例
_content_generator: Optional[ContentGenerator] = None


def get_content_generator() -> ContentGenerator:
    """获取内容生成服务单例"""
    global _content_generator
    if _content_generator is None:
        _content_generator = ContentGenerator()
    return _content_generator
