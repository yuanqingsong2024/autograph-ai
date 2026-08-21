#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI 适配器工厂

根据供应商 key 和模型 ID 创建对应的适配器实例，
消除各处重复的 if/elif provider 判断链。
"""
from typing import Optional
import logging

from backend.services.ai_adapters.base_adapter import AIModelAdapter
from backend.services.ai_adapters.qwen_adapter import QwenAdapter
from backend.services.ai_adapters.wenxin_adapter import WenxinAdapter
from backend.services.ai_adapters.openai_adapter import OpenAIAdapter
from backend.services.ai_adapters.anthropic_adapter import AnthropicAdapter
from backend.services.ai_adapters.zhipu_adapter import ZhipuAdapter
from backend.services.ai_adapters.doubao_adapter import DoubaoAdapter
from backend.services.ai_adapters.google_adapter import GoogleAdapter

logger = logging.getLogger(__name__)

# 使用 OpenAI 兼容协议的供应商集合（直接复用 OpenAIAdapter）
OPENAI_COMPATIBLE_PROVIDERS = frozenset({
    "openai", "deepseek", "moonshot", "baichuan", "minimax",
    "mistral", "qwen", "custom", # "zhipu", "google" 这些有独立库或特制要求，移除通用组
})


class AdapterFactory:
    """
    适配器工厂

    设计目的：
      - 统一适配器创建逻辑，避免在 ai_model_service / ai_model_manager 中重复 if/elif 链
      - 新增供应商时只需在此处添加一个 elif，调用方无需改动
    """

    @classmethod
    def create(
        cls,
        provider_key: str,
        api_key: str,
        model_id: str,
        base_url: Optional[str] = None,
        secret_key: Optional[str] = None,
    ) -> AIModelAdapter:
        """
        创建适配器

        Args:
            provider_key: 供应商标识符（如 "openai", "qwen"）
            api_key:      供应商 API 密钥（已解密）
            model_id:     模型 ID（如 "gpt-4o"，直接透传给 API）
            base_url:     可选的代理/自定义端点
            secret_key:   文心等双 key 供应商的 Secret Key

        Returns:
            对应的 AIModelAdapter 实例

        Raises:
            ValueError: 不支持的供应商
        """
        if provider_key == "wenxin":
            if not secret_key:
                raise ValueError("文心一言需要同时提供 api_key 和 secret_key")
            return WenxinAdapter(api_key, secret_key, model_id)

        if provider_key == "anthropic":
            return AnthropicAdapter(api_key, model_id, base_url=base_url)

        if provider_key == "doubao":
            return DoubaoAdapter(api_key, model_id, base_url=base_url)
            
        if provider_key == "zhipu":
            return ZhipuAdapter(api_key, model_id, base_url=base_url)
            
        if provider_key == "google":
            return GoogleAdapter(api_key, model_id, base_url=base_url)
            
        if provider_key in OPENAI_COMPATIBLE_PROVIDERS:
            return OpenAIAdapter(api_key, model_id, base_url=base_url)

        # 兜底：未知供应商尝试走 OpenAI 兼容接口
        if base_url:
            logger.warning(
                "未知供应商 '%s'，尝试使用 OpenAI 兼容协议（base_url=%s）",
                provider_key, base_url
            )
            return OpenAIAdapter(api_key, model_id, base_url=base_url)

        raise ValueError(f"不支持的供应商: {provider_key}，请配置自定义 base_url 或选择已知供应商")

    @classmethod
    def is_dual_key_provider(cls, provider_key: str) -> bool:
        """判断该供应商是否需要双 key（api_key + secret_key）"""
        return provider_key in {"wenxin"}

    @classmethod
    def get_default_base_url(cls, provider_key: str) -> Optional[str]:
        """返回供应商的默认 base_url（用于展示，不影响实际请求）"""
        defaults = {
            "openai": "https://api.openai.com/v1",
            "anthropic": "https://api.anthropic.com",
            "deepseek": "https://api.deepseek.com/v1",
            "moonshot": "https://api.moonshot.cn/v1",
            "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "wenxin": "https://aip.baidubce.com",
            "zhipu": "https://open.bigmodel.cn/api/paas/v4",
            "google": "https://generativelanguage.googleapis.com/v1beta/openai",
            "mistral": "https://api.mistral.ai/v1",
        }
        return defaults.get(provider_key)
