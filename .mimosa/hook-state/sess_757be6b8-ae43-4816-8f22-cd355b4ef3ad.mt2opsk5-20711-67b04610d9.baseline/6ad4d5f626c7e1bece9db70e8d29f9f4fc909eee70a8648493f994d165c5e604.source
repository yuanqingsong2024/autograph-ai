"""
OpenAI 兼容模型的适配器
支持 OpenAI、DeepSeek、Moonshot 等提供商
"""
import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
try:
    import openai
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

from .base_adapter import (
    AIModelAdapter,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError
)

logger = logging.getLogger(__name__)

if not OPENAI_AVAILABLE:
    logger.warning("openai 库未安装，OpenAI功能将不可用。安装命令: pip install openai")


class OpenAIAdapter(AIModelAdapter):
    """OpenAI 及兼容协议模型适配器"""
    
    # 默认配置
    DEFAULT_BASE_URL = "https://api.openai.com/v1"
    
    def __init__(self, api_key: str, model: str = "gpt-3.5-turbo", base_url: Optional[str] = None, **kwargs):
        super().__init__(api_key, model, **kwargs)
        
        if not OPENAI_AVAILABLE:
            raise ImportError("openai 未安装。请运行: pip install openai")
        
        self.base_url = base_url or os.getenv("OPENAI_API_BASE", self.DEFAULT_BASE_URL)
        
        # 初始化异步客户端
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=kwargs.get("timeout", 60.0)
        )
    
    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成文本 (OpenAI Chat API)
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
        对话生成 (OpenAI Chat API)
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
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
                output_tokens=output_tokens
            )
            
        except Exception as e:
            self._handle_error(e)
            
    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        n: int = 1,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成图片 (OpenAI Images API)
        """
        try:
            response = await self.client.images.generate(
                model=self.model,
                prompt=prompt,
                size=size,
                quality=quality,
                n=n,
                **kwargs
            )
            
            data = []
            for item in response.data:
                data.append({
                    "url": getattr(item, "url", None),
                    "b64_json": getattr(item, "b64_json", None),
                    "revised_prompt": getattr(item, "revised_prompt", None)
                })
                
            return {
                "data": data,
                "model": self.model,
                "provider": "openai",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self._handle_error(e)
            
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        """
        provider = "openai"
        if "deepseek" in self.base_url.lower() or "deepseek" in self.model.lower():
            provider = "deepseek"
        elif "moonshot" in self.base_url.lower() or "kimi" in self.model.lower() or "moonshot" in self.model.lower():
            provider = "moonshot"
            
        # 根据模型名猜测 token
        max_tokens = 4096
        if "16k" in self.model: max_tokens = 16384
        if "32k" in self.model: max_tokens = 32768
        if "128k" in self.model: max_tokens = 128000
        
        return {
            "provider": provider,
            "provider_name": provider.capitalize(),
            "model": self.model,
            "display_name": self.model,
            "description": f"提供商 {provider.capitalize()} 的 {self.model} 模型",
            "max_tokens": max_tokens,
            "cost_per_1k_tokens": 0.0,
            "supports_streaming": True,
            "supports_function_calling": True
        }
    
    async def test_connection(self) -> bool:
        """
        测试API连接
        """
        try:
            response = await self.generate_text(
                prompt="Hello",
                max_tokens=5
            )
            return response.get('content') is not None
        except Exception as e:
            logger.error(f"OpenAI 协议连接测试失败 (BaseURL={self.base_url}): {str(e)}")
            return False
            
    def _handle_error(self, error: Exception):
        """
        处理API错误
        """
        err_msg = str(error)
        if isinstance(error, openai.AuthenticationError):
            raise APIKeyError(f"API密钥无效: {err_msg}")
        elif isinstance(error, openai.RateLimitError):
            if "quota" in err_msg.lower():
                raise QuotaExceededError(f"配额超限: {err_msg}")
            raise RateLimitError(f"请求超限: {err_msg}")
        elif isinstance(error, openai.NotFoundError):
            raise ModelNotFoundError(f"模型不存在: {err_msg}")
        else:
            raise APIKeyError(f"API调用失败: {err_msg}")
