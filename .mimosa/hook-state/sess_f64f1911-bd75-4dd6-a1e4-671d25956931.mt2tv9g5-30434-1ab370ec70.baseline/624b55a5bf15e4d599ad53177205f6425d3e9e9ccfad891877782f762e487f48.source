"""
AI 模型适配器基类

与原项目 base_adapter.py 保持一致的接口，
但去掉了与 backend 包的耦合。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List

from autograph_content_sdk.exceptions import (
    AIModelError,
    APIKeyError,
    ModelNotFoundError,
    QuotaExceededError,
    RateLimitError,
)

__all__ = [
    "AIModelAdapter",
    "AIModelError",
    "APIKeyError",
    "QuotaExceededError",
    "ModelNotFoundError",
    "RateLimitError",
]


class AIModelAdapter(ABC):
    """AI 模型适配器基类，定义统一接口规范"""

    def __init__(self, api_key: str, model: str, **kwargs: Any) -> None:
        self.api_key = api_key
        self.model = model
        self.config = kwargs

    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """生成文本"""
        ...

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """对话生成"""
        ...

    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        ...

    @abstractmethod
    async def test_connection(self) -> bool:
        """测试 API 连接"""
        ...

    def _calculate_cost(self, tokens_used: int, cost_per_1k: float) -> float:
        return (tokens_used / 1000) * cost_per_1k

    def _format_response(
        self,
        content: str,
        tokens_used: int,
        finish_reason: str = "stop",
        **extra: Any,
    ) -> Dict[str, Any]:
        model_info = self.get_model_info()
        cost = self._calculate_cost(
            tokens_used,
            model_info.get("cost_per_1k_tokens", 0),
        )
        return {
            "content": content,
            "tokens_used": tokens_used,
            "model": self.model,
            "provider": model_info.get("provider"),
            "finish_reason": finish_reason,
            "cost": round(cost, 6),
            "timestamp": datetime.now().isoformat(),
            **extra,
        }
