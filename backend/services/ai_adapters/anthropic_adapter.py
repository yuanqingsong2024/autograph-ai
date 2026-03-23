"""
Anthropic (Claude) 模型适配器
通过 HTTPX 实现，避免引入过多的 SDK 依赖
"""
import logging
import httpx
from typing import List, Dict, Any, Optional

from .base_adapter import (
    AIModelAdapter,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError
)

logger = logging.getLogger(__name__)

class AnthropicAdapter(AIModelAdapter):
    """Anthropic (Claude) 适配器"""
    
    DEFAULT_BASE_URL = "https://api.anthropic.com/v1"
    
    def __init__(self, api_key: str, model: str = "claude-3-haiku-20240307", base_url: Optional[str] = None, **kwargs):
        super().__init__(api_key, model, **kwargs)
        self.base_url = base_url or self.DEFAULT_BASE_URL
        self.timeout = kwargs.get("timeout", 60.0)
        
    def _get_headers(self) -> Dict[str, str]:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        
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
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/messages",
                    headers=self._get_headers(),
                    json=payload
                )
                
                if response.status_code != 200:
                    self._handle_error(response)
                    
                data = response.json()
                
                content = ""
                for block in data.get("content", []):
                    if block.get("type") == "text":
                        content += block.get("text", "")
                        
                finish_reason = data.get("stop_reason", "stop")
                usage = data.get("usage", {})
                
                input_tokens = usage.get("input_tokens", 0)
                output_tokens = usage.get("output_tokens", 0)
                tokens_used = input_tokens + output_tokens
                
                return self._format_response(
                    content=content,
                    tokens_used=tokens_used,
                    finish_reason=finish_reason,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens
                )
        except httpx.RequestError as e:
            raise APIKeyError(f"请求失败: {str(e)}")
            
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            "provider": "anthropic",
            "provider_name": "Anthropic",
            "model": self.model,
            "display_name": f"Claude {self.model}",
            "description": "Anthropic Claude 模型",
            "max_tokens": 4096,
            "cost_per_1k_tokens": 0.0,
            "supports_streaming": True,
            "supports_function_calling": True
        }
        
    async def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = await self.generate_text("Hello", max_tokens=10)
            return response.get("content") is not None
        except Exception as e:
            logger.error(f"Anthropic 连接测试失败: {str(e)}")
            return False
            
    def _handle_error(self, response: httpx.Response):
        """错误处理"""
        try:
            error_data = response.json().get("error", {})
            error_type = error_data.get("type", "")
            error_message = error_data.get("message", response.text)
        except:
            error_type = ""
            error_message = response.text
            
        status = response.status_code
        err_msg = f"API错误 [{status}]: {error_message}"
        
        if status == 401 or status == 403:
            raise APIKeyError(f"认证失败: {err_msg}")
        elif status == 404:
            raise ModelNotFoundError(f"模型不存在: {err_msg}")
        elif status == 429:
            raise RateLimitError(f"频率超限或配额不足: {err_msg}")
        else:
            raise APIKeyError(err_msg)
