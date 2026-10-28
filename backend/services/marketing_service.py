"""
营销生成服务 - SDK 薄壳

持有 MarketingGenerator 单例（注入 ModelManagerAIAdapter），
提供可用模型预检与三个营销生成入口；prompt 构建与调用委托 SDK。
"""
from typing import Any, Dict, List, Optional

from autograph_content_sdk import MarketingGenerator

from backend.services.sdk_bridge import ModelManagerAIAdapter


class MarketingService:
    """营销内容生成服务（SDK 薄壳）"""

    def __init__(self) -> None:
        self._sdk = MarketingGenerator(ai_adapter=ModelManagerAIAdapter())

    def has_available_model(self) -> bool:
        """是否有可用 AI 模型（供路由 503 预检）。"""
        from backend.services.ai_model_manager import get_model_manager

        return bool(get_model_manager().adapters)

    async def generate_headlines(
        self,
        topic: str,
        audience: str = "",
        formula_ids: Optional[List[str]] = None,
        brand_context: str = "",
        n_per_formula: int = 1,
        *,
        model: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """生成标题矩阵。"""
        return await self._sdk.generate_headlines(
            topic=topic,
            audience=audience,
            formula_ids=formula_ids,
            brand_context=brand_context,
            n_per_formula=n_per_formula,
            model=model,
            user_id=user_id,
        )

    async def generate_hooks(
        self,
        topic: str,
        segment: str = "",
        motivation: str = "",
        format: str = "",
        n: int = 8,
        *,
        model: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """生成 Hook 矩阵。"""
        return await self._sdk.generate_hooks(
            topic=topic,
            segment=segment,
            motivation=motivation,
            format=format,
            n=n,
            model=model,
            user_id=user_id,
        )

    async def generate_marketing_article(
        self,
        topic: str,
        title_hint: str = "",
        narrative: str = "human-action",
        psychology_tags: Optional[List[str]] = None,
        brand_context: str = "",
        *,
        model: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """生成三拍叙事营销文章。"""
        return await self._sdk.generate_marketing_article(
            topic=topic,
            title_hint=title_hint,
            narrative=narrative,
            psychology_tags=psychology_tags,
            brand_context=brand_context,
            model=model,
            user_id=user_id,
        )

    def quality_check(
        self,
        content: str,
        title: str = "",
        customer_language: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """营销转化质检（确定性规则引擎，不调用 LLM）。"""
        from dataclasses import asdict

        from autograph_content_sdk import ConversionChecker

        result = ConversionChecker().check(
            content=content, title=title, customer_language=customer_language
        )
        return asdict(result)

    async def quality_check_with_llm(
        self,
        content: str,
        title: str = "",
        customer_language: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """营销转化质检 + "Now you can" LLM 判别（需模型可用）。"""
        from dataclasses import asdict

        from autograph_content_sdk import ConversionChecker

        checker = ConversionChecker(ai_adapter=ModelManagerAIAdapter())
        result = await checker.check_with_llm(
            content=content, title=title, customer_language=customer_language
        )
        return asdict(result)


_marketing_service: Optional[MarketingService] = None


def get_marketing_service() -> MarketingService:
    """获取营销生成服务单例。"""
    global _marketing_service
    if _marketing_service is None:
        _marketing_service = MarketingService()
    return _marketing_service
