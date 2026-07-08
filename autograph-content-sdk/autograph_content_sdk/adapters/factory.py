"""
适配器工厂

用于根据 provider_key 创建对应的适配器实例。
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Type

from autograph_content_sdk.adapters.base import AIModelAdapter
from autograph_content_sdk.adapters.qwen_adapter import QwenAdapter
from autograph_content_sdk.adapters.openai_adapter import OpenAIAdapter
from autograph_content_sdk.adapters.wenxin_adapter import WenxinAdapter

__all__ = ["AdapterFactory"]


class AdapterFactory:
    """
    适配器工厂

    新增供应商只需在此处添加一个 elif，调用方无需改动。
    """

    OPENAI_COMPATIBLE_PROVIDERS = frozenset({
        "openai", "deepseek", "moonshot", "baichuan", "minimax",
        "mistral", "qwen", "custom",
    })

    @classmethod
    def create(
        cls,
        provider_key: str,
        api_key: str,
        model_id: str,
        base_url: Optional[str] = None,
        secret_key: Optional[str] = None,
        **kwargs: Any,
    ) -> AIModelAdapter:
        """
        创建适配器实例

        Args:
            provider_key: 供应商标识符 (如 "openai", "qwen")
            api_key: API 密钥
            model_id: 模型 ID
            base_url: 自定义端点 (可选)
            secret_key: 双 key 供应商的密钥 (如文心一言)

        Returns:
            AIModelAdapter 实例
        """
        if provider_key == "wenxin":
            if not secret_key:
                raise ValueError("文心一言需要同时提供 api_key 和 secret_key")
            return WenxinAdapter(api_key, secret_key, model_id)

        if provider_key in cls.OPENAI_COMPATIBLE_PROVIDERS:
            return OpenAIAdapter(api_key, model_id, base_url=base_url)

        # 兜底：未知供应商尝试走 OpenAI 兼容接口
        if base_url:
            return OpenAIAdapter(api_key, model_id, base_url=base_url)

        raise ValueError(
            f"不支持的供应商: {provider_key}，请配置自定义 base_url 或选择已知供应商"
        )

    @classmethod
    def get_default_base_url(cls, provider_key: str) -> Optional[str]:
        """返回供应商的默认 base_url"""
        defaults = {
            "openai": "https://api.openai.com/v1",
            "deepseek": "https://api.deepseek.com/v1",
            "moonshot": "https://api.moonshot.cn/v1",
            "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "wenxin": "https://aip.baidubce.com",
            "mistral": "https://api.mistral.ai/v1",
        }
        return defaults.get(provider_key)

    @classmethod
    def is_dual_key_provider(cls, provider_key: str) -> bool:
        """判断该供应商是否需要双 key"""
        return provider_key in {"wenxin"}

    @classmethod
    def list_providers(cls) -> list[str]:
        """列出所有支持的供应商"""
        return list(cls.OPENAI_COMPATIBLE_PROVIDERS) + ["wenxin"]
