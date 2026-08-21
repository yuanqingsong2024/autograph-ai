"""
AI 模型适配器基类
定义统一的接口规范
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime


class AIModelAdapter(ABC):
    """AI 模型适配器基类"""
    
    def __init__(self, api_key: str, model: str, **kwargs):
        self.api_key = api_key
        self.model = model
        self.config = kwargs
    
    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成文本
        
        Args:
            prompt: 输入提示词
            max_tokens: 最大生成token数
            temperature: 温度参数（0-1）
            **kwargs: 其他参数
        
        Returns:
            {
                "content": "生成的内容",
                "tokens_used": 1500,
                "model": "model_name",
                "finish_reason": "stop"
            }
        """
        pass
    
    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """
        对话生成
        
        Args:
            messages: 对话消息列表 [{"role": "user", "content": "..."}]
            max_tokens: 最大生成token数
            temperature: 温度参数
            **kwargs: 其他参数
        
        Returns:
            {
                "content": "回复内容",
                "tokens_used": 1500,
                "model": "model_name",
                "finish_reason": "stop"
            }
        """
        pass
    
    @abstractmethod
    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard",
        n: int = 1,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成图片
        
        Args:
            prompt: 图片描述提示词
            size: 图片尺寸 (如 "1024x1024")
            quality: 图片质量 ("standard" 或 "hd")
            n: 生成数量
            **kwargs: 其他参数
            
        Returns:
            {
                "data": [
                    {"url": "...", "revised_prompt": "..."}
                ],
                "model": "dall-e-3",
                "provider": "openai",
                "timestamp": "2024-01-01T00:00:00"
            }
        """
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            {
                "provider": "qwen",
                "model": "qwen-turbo",
                "display_name": "通义千问-Turbo",
                "description": "快速响应模型",
                "max_tokens": 8000,
                "cost_per_1k_tokens": 0.002
            }
        """
        pass
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """
        测试API连接
        
        Returns:
            True if connection successful, False otherwise
        """
        pass
    
    def _calculate_cost(self, tokens_used: int, cost_per_1k: float) -> float:
        """
        计算成本
        
        Args:
            tokens_used: 使用的token数
            cost_per_1k: 每1000 tokens的成本
        
        Returns:
            总成本（元）
        """
        return (tokens_used / 1000) * cost_per_1k
    
    def _format_response(
        self,
        content: str,
        tokens_used: int,
        finish_reason: str = "stop",
        **extra
    ) -> Dict[str, Any]:
        """
        格式化响应
        
        Args:
            content: 生成的内容
            tokens_used: 使用的token数
            finish_reason: 完成原因
            **extra: 额外信息
        
        Returns:
            标准化的响应格式
        """
        model_info = self.get_model_info()
        cost = self._calculate_cost(
            tokens_used,
            model_info.get('cost_per_1k_tokens', 0)
        )
        
        return {
            "content": content,
            "tokens_used": tokens_used,
            "model": self.model,
            "provider": model_info.get('provider'),
            "finish_reason": finish_reason,
            "cost": round(cost, 6),
            "timestamp": datetime.now().isoformat(),
            **extra
        }


class AIModelError(Exception):
    """AI 模型错误基类"""
    pass


class APIKeyError(AIModelError):
    """API密钥错误"""
    pass


class QuotaExceededError(AIModelError):
    """配额超限错误"""
    pass


class ModelNotFoundError(AIModelError):
    """模型不存在错误"""
    pass


class RateLimitError(AIModelError):
    """请求频率限制错误"""
    pass
