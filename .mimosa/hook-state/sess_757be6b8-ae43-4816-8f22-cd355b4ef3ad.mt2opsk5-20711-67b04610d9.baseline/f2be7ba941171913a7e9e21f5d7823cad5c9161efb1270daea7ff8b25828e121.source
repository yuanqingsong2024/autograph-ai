"""
OpenAI 兼容协议适配器

支持 OpenAI、DeepSeek、Moonshot、Minimax、Mistral 等所有
兼容 OpenAI Chat API 的供应商。
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from autograph_content_sdk.adapters.base import AIModelAdapter
from autograph_content_sdk.exceptions import (
    APIKeyError,
    ModelNotFoundError,
    QuotaExceededError,
    RateLimitError,
)

logger = logging.getLogger(__name__)

try:
    import openai
    from openai import AsyncOpenAI

    _OPENAI_AVAILABLE = True
except ImportError:  # pragma: no cover
    _OPENAI_AVAILABLE = False


__all__ = ["OpenAIAdapter"]


class OpenAIAdapter(AIModelAdapter):
    """OpenAI 及兼容协议模型适配器"""

    DEFAULT_BASE_URL = "https://api.openai.com/v1"

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-3.5-turbo",
        base_url: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(api_key, model, **kwargs)

        if not _OPENAI_AVAILABLE:
            raise ImportError(
                "openai 库未安装。请运行: pip install openai"
            )

        self.base_url = base_url or self.DEFAULT_BASE_URL
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=kwargs.get("timeout", 60.0),
        )

    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        messages = [{"role": "user", "content": prompt}]
        return await self.chat(messages, max_tokens, temperature, **kwargs)

    async def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs,
            )

            content = response.choices[0].message.content
            finish_reason = response.choices[0].finish_reason

            usage = response.usage
            tokens_used = usage.total_tokens if usage else 0
            input_tokens = usage.prompt_tokens if usage else 0
            output_tokens = usage.completion_tokens if usage else 0

            return self._format_response(
                content=content,
                tokens_used=tokens_used,
                finish_reason=finish_reason,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            )
        except Exception as e:
            self._handle_error(e)

    def get_model_info(self) -> Dict[str, Any]:
        provider = "openai"
        if "deepseek" in self.base_url.lower() or "deepseek" in self.model.lower():
            provider = "deepseek"
        elif "moonshot" in self.base_url.lower() or "kimi" in self.model.lower():
            provider = "moonshot"

        max_tokens = 4096
        if "16k" in self.model:
            max_tokens = 16384
        if "32k" in self.model:
            max_tokens = 32768
        if "128k" in self.model:
            max_tokens = 128000

        return {
            "provider": provider,
            "provider_name": provider.capitalize(),
            "model": self.model,
            "display_name": self.model,
            "description": f"提供商 {provider.capitalize()} 的 {self.model} 模型",
            "max_tokens": max_tokens,
            "cost_per_1k_tokens": 0.0,
            "supports_streaming": True,
            "supports_function_calling": True,
        }

    async def test_connection(self) -> bool:
        try:
            response = await self.generate_text(prompt="Hello", max_tokens=5)
            return response.get("content") is not None
        except Exception as e:
            logger.error(
                "OpenAI 协议连接测试失败 (BaseURL=%s): %s",
                self.base_url,
                e,
            )
            return False

    def _handle_error(self, error: Exception) -> None:
        err_msg = str(error)
        if isinstance(error, openai.AuthenticationError):
            raise APIKeyError(f"API密钥无效: {err_msg}") from error
        elif isinstance(error, openai.RateLimitError):
            if "quota" in err_msg.lower():
                raise QuotaExceededError(f"配额超限: {err_msg}") from error
            raise RateLimitError(f"请求超限: {err_msg}") from error
        elif isinstance(error, openai.NotFoundError):
            raise ModelNotFoundError(f"模型不存在: {err_msg}") from error
        raise APIKeyError(f"API调用失败: {err_msg}") from error
