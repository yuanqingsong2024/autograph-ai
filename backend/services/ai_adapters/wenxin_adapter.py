"""
文心一言（百度千帆）适配器
"""
import asyncio
import aiohttp
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from .base_adapter import (
    AIModelAdapter,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError
)



import logging
logger = logging.getLogger(__name__)
class WenxinAdapter(AIModelAdapter):
    """文心一言适配器"""
    
    # 模型配置
    MODELS = {
        "ERNIE-Bot-turbo": {
            "display_name": "文心一言-Turbo",
            "description": "快速响应，适合日常对话",
            "endpoint": "ernie_bot_turbo",
            "max_tokens": 11200,
            "cost_per_1k_tokens": 0.008
        },
        "ERNIE-Bot": {
            "display_name": "文心一言",
            "description": "标准版本，平衡性能和成本",
            "endpoint": "completions",
            "max_tokens": 11200,
            "cost_per_1k_tokens": 0.012
        },
        "ERNIE-Bot-4": {
            "display_name": "文心一言-4.0",
            "description": "最强性能，适合复杂任务",
            "endpoint": "completions_pro",
            "max_tokens": 11200,
            "cost_per_1k_tokens": 0.12
        },
        "ERNIE-Speed": {
            "display_name": "文心一言-极速版",
            "description": "超快响应，适合简单任务",
            "endpoint": "ernie_speed",
            "max_tokens": 7168,
            "cost_per_1k_tokens": 0.004
        },
        "Stable-Diffusion-XL": {
            "display_name": "Stable-Diffusion-XL",
            "description": "百度千帆提供的文字生图模型",
            "endpoint": "sd_xl",
            "max_tokens": 0,
            "cost_per_1k_tokens": 0.0
        }
    }
    
    # API 基础URL
    BASE_URL = "https://aip.baidubce.com"
    
    def __init__(
        self,
        api_key: str,
        secret_key: str,
        model: str = "ERNIE-Bot-turbo",
        **kwargs
    ):
        super().__init__(api_key, model, **kwargs)
        self.secret_key = secret_key
        self.access_token: Optional[str] = None
        self.token_expires_at: Optional[datetime] = None
        
        # 验证模型
        if model not in self.MODELS:
            raise ModelNotFoundError(
                f"模型 {model} 不存在。可用模型: {list(self.MODELS.keys())}"
            )
    
    async def _get_access_token(self) -> str:
        """
        获取访问令牌
        """
        # 检查是否有有效的token
        if self.access_token and self.token_expires_at:
            if datetime.now() < self.token_expires_at:
                return self.access_token
        
        # 获取新token
        url = f"{self.BASE_URL}/oauth/2.0/token"
        params = {
            "grant_type": "client_credentials",
            "client_id": self.api_key,
            "client_secret": self.secret_key
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, params=params) as response:
                    if response.status != 200:
                        raise APIKeyError(f"获取访问令牌失败: HTTP {response.status}")
                    
                    data = await response.json()
                    
                    if "error" in data:
                        raise APIKeyError(f"获取访问令牌失败: {data.get('error_description', data['error'])}")
                    
                    self.access_token = data.get("access_token")
                    expires_in = data.get("expires_in", 2592000)  # 默认30天
                    
                    # 设置过期时间（提前5分钟刷新）
                    self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 300)
                    
                    return self.access_token
        
        except aiohttp.ClientError as e:
            raise APIKeyError(f"网络请求失败: {str(e)}")
    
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
        # 文心一言使用对话接口，将prompt转换为消息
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
            # 获取访问令牌
            access_token = await self._get_access_token()
            
            # 获取模型端点
            model_config = self.MODELS[self.model]
            endpoint = model_config["endpoint"]
            
            # 构建请求URL
            url = f"{self.BASE_URL}/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/{endpoint}"
            params = {"access_token": access_token}
            
            # 构建请求体
            payload = {
                "messages": messages,
                "temperature": temperature,
                "max_output_tokens": max_tokens,
                **kwargs
            }
            
            # 发送请求
            async with aiohttp.ClientSession() as session:
                async with session.post(url, params=params, json=payload) as response:
                    if response.status != 200:
                        raise APIKeyError(f"API请求失败: HTTP {response.status}")
                    
                    data = await response.json()
                    
                    # 检查错误
                    if "error_code" in data:
                        self._handle_error(data)
                    
                    # 提取结果
                    content = data.get("result", "")
                    usage = data.get("usage", {})
                    
                    tokens_used = usage.get("total_tokens", 0)
                    finish_reason = data.get("finish_reason", "stop")
                    
                    return self._format_response(
                        content=content,
                        tokens_used=tokens_used,
                        finish_reason=finish_reason,
                        prompt_tokens=usage.get("prompt_tokens", 0),
                        completion_tokens=usage.get("completion_tokens", 0)
                    )
        
        except aiohttp.ClientError as e:
            raise APIKeyError(f"网络请求失败: {str(e)}")
        except Exception as e:
            if "wenxin" in str(e).lower() or "ernie" in str(e).lower():
                raise APIKeyError(f"API调用失败: {str(e)}")
            raise
            
    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        n: int = 1,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成图片
        """
        try:
            # 获取访问令牌
            access_token = await self._get_access_token()
            
            # 使用文心的 SD-XL API 端点
            url = f"{self.BASE_URL}/rpc/2.0/ai_custom/v1/wenxinworkshop/text2image/sd_xl"
            params = {"access_token": access_token}
            
            # 兼容 OpenAI 的 size，支持 1024x1024
            
            payload = {
                "prompt": prompt,
                "size": size,
                "n": n,
                **kwargs
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, params=params, json=payload) as response:
                    if response.status != 200:
                        raise APIKeyError(f"API请求失败: HTTP {response.status}")
                        
                    data = await response.json()
                    
                    if "error_code" in data:
                        self._handle_error(data)
                        
                    images = []
                    results = data.get("data", [])
                    for res in results:
                        if "b64_image" in res:
                            # 前端直接支持 base64 或者带前缀使用
                            b64 = f"data:image/png;base64,{res['b64_image']}"
                            images.append({"url": b64, "b64_json": res['b64_image']})
                            
                    return {
                        "success": True,
                        "data": images,
                        "provider": "wenxin",
                        "model": "Stable-Diffusion-XL",
                    }
                    
        except aiohttp.ClientError as e:
            raise APIKeyError(f"网络请求失败: {str(e)}")
        except Exception as e:
            logger.error(f"文心生图调用异常: {str(e)}")
            raise

    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        """
        model_config = self.MODELS.get(self.model, {})
        
        return {
            "provider": "wenxin",
            "provider_name": "文心一言",
            "model": self.model,
            "display_name": model_config.get('display_name', self.model),
            "description": model_config.get('description', ''),
            "max_tokens": model_config.get('max_tokens', 11200),
            "cost_per_1k_tokens": model_config.get('cost_per_1k_tokens', 0.008),
            "supports_streaming": True,
            "supports_function_calling": True
        }
    
    async def test_connection(self) -> bool:
        """
        测试API连接
        """
        try:
            # 测试获取访问令牌
            await self._get_access_token()
            
            # 发送一个简单的测试请求
            response = await self.generate_text(
                prompt="你好",
                max_tokens=10
            )
            
            return response.get('content') is not None
        
        except Exception as e:
            logger.error(f"连接测试失败: {str(e)}")
            return False
    
    def _handle_error(self, data: Dict[str, Any]):
        """
        处理API错误
        """
        error_code = data.get("error_code")
        error_msg = data.get("error_msg", "Unknown error")
        
        # 错误码映射
        error_map = {
            110: APIKeyError,  # Access token invalid or no longer valid
            111: APIKeyError,  # Access token expired
            336000: QuotaExceededError,  # Quota exceeded
            336001: QuotaExceededError,  # QPM limit exceeded
            336002: QuotaExceededError,  # QPS limit exceeded
            336003: RateLimitError,  # Request limit exceeded
            336100: ModelNotFoundError,  # Invalid model
        }
        
        error_class = error_map.get(error_code, Exception)
        raise error_class(f"API错误 [{error_code}]: {error_msg}")
    
    @classmethod
    def get_available_models(cls) -> List[Dict[str, Any]]:
        """
        获取所有可用模型列表
        """
        models = []
        for model_name, config in cls.MODELS.items():
            models.append({
                "provider": "wenxin",
                "name": model_name,
                "display_name": config['display_name'],
                "description": config['description'],
                "max_tokens": config['max_tokens'],
                "cost_per_1k_tokens": config['cost_per_1k_tokens']
            })
        return models


# 便捷函数
async def create_wenxin_adapter(
    api_key: str,
    secret_key: str,
    model: str = "ERNIE-Bot-turbo"
) -> WenxinAdapter:
    """
    创建文心一言适配器
    
    Args:
        api_key: API Key
        secret_key: Secret Key
        model: 模型名称
    
    Returns:
        WenxinAdapter实例
    """
    adapter = WenxinAdapter(api_key, secret_key, model)
    
    # 测试连接
    if not await adapter.test_connection():
        raise APIKeyError("API密钥无效或网络连接失败")
    
    return adapter
