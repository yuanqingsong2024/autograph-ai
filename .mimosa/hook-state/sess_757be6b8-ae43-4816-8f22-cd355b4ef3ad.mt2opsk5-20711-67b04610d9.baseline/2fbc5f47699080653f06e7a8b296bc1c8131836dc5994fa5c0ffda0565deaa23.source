"""
Qwen (通义千问) 适配器

通过 DashScope 兼容 OpenAI 协议端点访问。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from autograph_content_sdk.adapters.base import AIModelAdapter
from autograph_content_sdk.adapters.openai_adapter import OpenAIAdapter


__all__ = ["QwenAdapter"]

DEFAULT_QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


class QwenAdapter(OpenAIAdapter):
    """通义千问适配器 (基于 OpenAI 兼容端点)"""

    def __init__(
        self,
        api_key: str,
        model: str = "qwen-turbo",
        base_url: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            api_key=api_key,
            model=model,
            base_url=base_url or DEFAULT_QWEN_BASE_URL,
            **kwargs,
        )

    def get_model_info(self) -> Dict[str, Any]:
        model_map = {
            "qwen-turbo": "Qwen Turbo - 快速响应，高性价比",
            "qwen-plus": "Qwen Plus - 均衡性能",
            "qwen-max": "Qwen Max - 最高质量",
            "qwen-long": "Qwen Long - 长文本处理 (100K)",
        }
        desc = model_map.get(self.model, f"通义千问 {self.model}")
        return {
            "provider": "qwen",
            "provider_name": "Qwen",
            "model": self.model,
            "display_name": f"通义千问 ({self.model})",
            "description": desc,
            "max_tokens": 128000 if "long" in self.model else 8192,
            "cost_per_1k_tokens": 0.002,
            "supports_streaming": True,
            "supports_function_calling": True,
        }
