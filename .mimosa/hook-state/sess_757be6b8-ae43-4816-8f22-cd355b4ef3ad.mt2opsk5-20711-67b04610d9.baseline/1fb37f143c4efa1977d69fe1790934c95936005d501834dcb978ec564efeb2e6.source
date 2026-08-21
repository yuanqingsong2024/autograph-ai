"""
文心一言适配器

通过 baidu-aip 或兼容端点实现。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from autograph_content_sdk.adapters.base import AIModelAdapter
from autograph_content_sdk.exceptions import AIModelError

logger = logging.getLogger(__name__)

try:
    import qianfan

    _QIANFAN_AVAILABLE = True
except ImportError:  # pragma: no cover
    _QIANFAN_AVAILABLE = False


__all__ = ["WenxinAdapter"]


class WenxinAdapter(AIModelAdapter):
    """文心一言适配器 (使用 qianfan 库)"""

    def __init__(
        self,
        api_key: str,
        secret_key: str,
        model: str = "ERNIE-Bot-turbo",
        **kwargs: Any,
    ) -> None:
        super().__init__(api_key, model, **kwargs)
        self.secret_key = secret_key

        if not _QIANFAN_AVAILABLE:
            raise ImportError(
                "qianfan 库未安装。请运行: pip install qianfan"
            )

        # 不初始化全局 qianfan，而是在方法内按需创建
        self._chat = None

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
            # 每次调用都创建新的 qianfan 实例，避免全局污染
            if self._chat is None:
                self._chat = qianfan.ChatCompletion()

            resp = await self._chat.async_do(
                messages=messages,
                model=self.model,
                max_output_tokens=max_tokens,
                temperature=temperature,
                ak=self.api_key,
                sk=self.secret_key,
                **kwargs,
            )

            content = resp.get("result", "")
            tokens_used = (
                resp.get("usage", {}).get("total_tokens", 0)
                if isinstance(resp.get("usage"), dict)
                else 0
            )

            return self._format_response(
                content=content,
                tokens_used=tokens_used,
                finish_reason="stop",
            )
        except Exception as e:
            raise AIModelError(f"文心一言调用失败: {e}") from e

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "provider": "wenxin",
            "provider_name": "Wenxin Yiyan",
            "model": self.model,
            "display_name": f"文心一言 ({self.model})",
            "description": f"百度文心一言 {self.model} 模型",
            "max_tokens": 4096,
            "cost_per_1k_tokens": 0.0,
            "supports_streaming": True,
            "supports_function_calling": False,
        }

    async def test_connection(self) -> bool:
        try:
            await self.generate_text(prompt="Hello", max_tokens=5)
            return True
        except Exception:
            return False
