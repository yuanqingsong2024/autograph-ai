"""
字节跳动（火山引擎豆包）适配器
"""
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime

try:
    from volcenginesdkarkruntime import AsyncArk
    VOLCENGINE_AVAILABLE = True
except ImportError:
    VOLCENGINE_AVAILABLE = False
    import logging
    logger = logging.getLogger(__name__)
    logger.warning("⚠️  volcenginesdkarkruntime 未安装，字节跳动（豆包）功能将不可用")
    logger.info("   安装命令: pip install volcengine-python-sdk volcenginesdkarkruntime")

from .base_adapter import (
    AIModelAdapter,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError
)

import logging
logger = logging.getLogger(__name__)


class DoubaoAdapter(AIModelAdapter):
    """火山引擎（豆包）适配器"""
    
    # 模型配置
    MODELS = {
        "doubao-pro-32k": {
            "display_name": "Doubao-pro-32k",
            "description": "提供优秀的推理和泛化能力",
            "max_tokens": 32000,
            "cost_per_1k_tokens": 0.0008
        },
        "doubao-pro-4k": {
            "display_name": "Doubao-pro-4k",
            "description": "短文本推理强",
            "max_tokens": 4096,
            "cost_per_1k_tokens": 0.0008
        },
        "doubao-lite-32k": {
            "display_name": "Doubao-lite-32k",
            "description": "轻量级大模型，响应更快",
            "max_tokens": 32000,
            "cost_per_1k_tokens": 0.0003
        },
        "doubao-lite-4k": {
            "display_name": "Doubao-lite-4k",
            "description": "轻量级短文本模型",
            "max_tokens": 4096,
            "cost_per_1k_tokens": 0.0003
        },
        "doubao-vision-pro-32k": {
            "display_name": "Doubao-vision-pro-32k",
            "description": "视觉大模型，支持图文理解",
            "max_tokens": 32000,
            "cost_per_1k_tokens": 0.001
        }
    }
    
    def __init__(self, api_key: str, model: str = "doubao-pro-4k", **kwargs):
        super().__init__(api_key, model, **kwargs)
        
        if not VOLCENGINE_AVAILABLE:
            raise ImportError(
                "volcenginesdkarkruntime 未安装。请运行: pip install volcenginesdkarkruntime"
            )
            
        # 注意：火山引擎的 model 往往是 Endpoint ID (ep-xxx)
        # 这里我们在实际调用时将 `model` 字段作为传入 api_key 或者 endpoint，前端可以配 endpoints
        self.endpoint_id = model
        
        # 初始化客户端
        self.client = AsyncArk(api_key=api_key)
        
    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成文本
        """
        messages = [{"role": "user", "content": prompt}]
        return await self.chat(messages, max_tokens, temperature, **kwargs)
        
    async def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """
        对话生成
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.endpoint_id,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            choice = response.choices[0]
            content = choice.message.content
            finish_reason = choice.finish_reason
            
            usage = response.usage
            tokens_used = usage.total_tokens
            
            return self._format_response(
                content=content,
                tokens_used=tokens_used,
                finish_reason=finish_reason,
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens
            )
            
        except Exception as e:
            error_msg = str(e).lower()
            if "api_key" in error_msg or "unauthorized" in error_msg or "authentication" in error_msg:
                raise APIKeyError(f"API密钥无效: {str(e)}")
            elif "quota" in error_msg or "balance" in error_msg:
                raise QuotaExceededError(f"配额超限/余额不足: {str(e)}")
            elif "rate limit" in error_msg or "too many requests" in error_msg:
                raise RateLimitError(f"请求频率限制: {str(e)}")
            else:
                raise APIKeyError(f"API调用失败: {str(e)}")
                
    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        n: int = 1,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成图片（火山方舟视觉生成 API，走 AsyncArk SDK）

        豆包生图通过 volcenginesdkarkruntime 的 AsyncArk images 接口。
        需安装 volcengine-python-sdk + volcenginesdkarkruntime 并配置 ARK_API_KEY。
        """
        if not hasattr(self, "client") or self.client is None:
            raise APIKeyError(
                "豆包生图需要 AsyncArk 客户端（volcenginesdkarkruntime）与 ARK_API_KEY。"
                "安装: pip install volcengine-python-sdk volcenginesdkarkruntime"
            )

        images_api = getattr(self.client, "images", None)
        if images_api is None:
            raise APIKeyError(
                "当前 volcenginesdkarkruntime 版本不支持 images 接口，"
                "请升级 SDK 或改用火山方舟视觉生成 OpenAPI 端点"
            )

        try:
            response = await images_api.generate(
                model=self.model,
                prompt=prompt,
                size=size,
                n=n,
                **kwargs
            )

            data = []
            for item in response.data:
                data.append({
                    "url": getattr(item, "url", None),
                    "b64_json": getattr(item, "b64_json", None),
                    "revised_prompt": getattr(item, "revised_prompt", None),
                })

            return {
                "data": data,
                "model": self.model,
                "provider": "doubao",
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            error_msg = str(e).lower()
            if "api_key" in error_msg or "unauthorized" in error_msg or "authentication" in error_msg:
                raise APIKeyError(f"API密钥无效: {str(e)}")
            elif "quota" in error_msg or "balance" in error_msg:
                raise QuotaExceededError(f"配额超限/余额不足: {str(e)}")
            elif "rate limit" in error_msg or "too many requests" in error_msg:
                raise RateLimitError(f"请求频率限制: {str(e)}")
            else:
                raise APIKeyError(f"豆包生图 API 调用失败: {str(e)}")

    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        """
        # 尝试匹配已知配置，如果是自定义的 endpoint id 也可以
        model_config = self.MODELS.get(self.endpoint_id, {})
        
        return {
            "provider": "doubao",
            "provider_name": "字节跳动",
            "model": self.endpoint_id,
            "display_name": model_config.get('display_name', self.endpoint_id),
            "description": model_config.get('description', '自定义接入点'),
            "max_tokens": model_config.get('max_tokens', 4096),
            "cost_per_1k_tokens": model_config.get('cost_per_1k_tokens', 0.0),
            "supports_streaming": True,
            "supports_function_calling": True
        }
        
    async def test_connection(self) -> bool:
        """
        测试连接
        """
        try:
            response = await self.generate_text("Hi", max_tokens=10)
            return response.get('content') is not None
        except Exception as e:
            logger.error(f"连接测试失败: {str(e)}")
            return False

    @classmethod
    def get_available_models(cls) -> List[Dict[str, Any]]:
        models = []
        for model_name, config in cls.MODELS.items():
            models.append({
                "provider": "doubao",
                "name": model_name,
                "display_name": config['display_name'],
                "description": config['description'],
                "max_tokens": config['max_tokens'],
                "cost_per_1k_tokens": config['cost_per_1k_tokens']
            })
        return models

async def create_doubao_adapter(api_key: str, model: str = "ep-xxxx", **kwargs) -> DoubaoAdapter:
    adapter = DoubaoAdapter(api_key, model, **kwargs)
    if not await adapter.test_connection():
        raise APIKeyError("API密钥无效或网络连接失败")
    return adapter
