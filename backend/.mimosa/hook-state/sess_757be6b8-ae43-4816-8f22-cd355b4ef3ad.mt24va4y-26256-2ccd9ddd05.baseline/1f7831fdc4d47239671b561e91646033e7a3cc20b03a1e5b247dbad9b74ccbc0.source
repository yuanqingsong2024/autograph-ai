"""
通义千问（阿里云 DashScope）适配器
"""
import asyncio
from typing import List, Dict, Any
try:
    import dashscope
    from dashscope import Generation, ImageSynthesis
    DASHSCOPE_AVAILABLE = True
except ImportError:
    DASHSCOPE_AVAILABLE = False

from .base_adapter import (
    AIModelAdapter,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError
)

import logging
logger = logging.getLogger(__name__)

if not DASHSCOPE_AVAILABLE:
    logger.warning("dashscope 未安装，通义千问功能将不可用。安装命令: pip install dashscope")


class QwenAdapter(AIModelAdapter):
    """通义千问适配器"""
    
    # 模型配置
    MODELS = {
        "qwen-turbo": {
            "display_name": "通义千问-Turbo",
            "description": "快速响应，适合日常对话和内容生成",
            "max_tokens": 8000,
            "cost_per_1k_tokens": 0.002
        },
        "qwen-plus": {
            "display_name": "通义千问-Plus",
            "description": "平衡性能和成本，适合复杂任务",
            "max_tokens": 32000,
            "cost_per_1k_tokens": 0.004
        },
        "qwen-max": {
            "display_name": "通义千问-Max",
            "description": "最强性能，适合专业内容创作",
            "max_tokens": 8000,
            "cost_per_1k_tokens": 0.02
        },
        "qwen-max-longcontext": {
            "display_name": "通义千问-Max-长文本",
            "description": "支持超长文本，最大30K tokens",
            "max_tokens": 30000,
            "cost_per_1k_tokens": 0.02
        },
        "wanx-v1": {
            "display_name": "通义万相-V1",
            "description": "阿里云通义万相生图模型",
            "max_tokens": 0,
            "cost_per_1k_tokens": 0.0
        }
    }
    
    def __init__(self, api_key: str, model: str = "qwen-turbo", **kwargs):
        super().__init__(api_key, model, **kwargs)
        
        if not DASHSCOPE_AVAILABLE:
            raise ImportError(
                "dashscope 未安装。请运行: pip install dashscope"
            )
        
        # 设置API密钥
        dashscope.api_key = api_key
        
        # 验证模型
        if model not in self.MODELS:
            raise ModelNotFoundError(
                f"模型 {model} 不存在。可用模型: {list(self.MODELS.keys())}"
            )
    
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
        try:
            # 调用 DashScope API
            response = await asyncio.to_thread(
                Generation.call,
                model=self.model,
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                result_format='message',
                **kwargs
            )
            
            # 检查响应状态
            if response.status_code != 200:
                self._handle_error(response)
            
            # 提取结果
            output = response.output
            usage = response.usage
            
            content = output.get('text', '')
            finish_reason = output.get('finish_reason', 'stop')
            tokens_used = usage.get('total_tokens', 0)
            
            return self._format_response(
                content=content,
                tokens_used=tokens_used,
                finish_reason=finish_reason,
                input_tokens=usage.get('input_tokens', 0),
                output_tokens=usage.get('output_tokens', 0)
            )
        
        except Exception as e:
            if "dashscope" in str(e).lower():
                raise APIKeyError(f"API调用失败: {str(e)}")
            raise
    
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
            # 调用 DashScope API
            response = await asyncio.to_thread(
                Generation.call,
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                result_format='message',
                **kwargs
            )
            
            # 检查响应状态
            if response.status_code != 200:
                self._handle_error(response)
            
            # 提取结果
            output = response.output
            usage = response.usage
            
            # 获取回复内容
            choices = output.get('choices', [])
            if choices:
                content = choices[0].get('message', {}).get('content', '')
                finish_reason = choices[0].get('finish_reason', 'stop')
            else:
                content = output.get('text', '')
                finish_reason = output.get('finish_reason', 'stop')
            
            tokens_used = usage.get('total_tokens', 0)
            
            return self._format_response(
                content=content,
                tokens_used=tokens_used,
                finish_reason=finish_reason,
                input_tokens=usage.get('input_tokens', 0),
                output_tokens=usage.get('output_tokens', 0)
            )
        
        except Exception as e:
            if "dashscope" in str(e).lower():
                raise APIKeyError(f"API调用失败: {str(e)}")
            raise
            
    async def generate_image(
        self,
        prompt: str,
        size: str = "1024*1024",
        n: int = 1,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成图片
        """
        try:
            # 兼容 OpenAI 的 1024x1024，转换成阿里云格式 1024*1024
            dashscope_size = size.replace("x", "*")
            
            # 使用 ImageSynthesis 异步调用
            response = await asyncio.to_thread(
                ImageSynthesis.call,
                model="wanx-v1",
                prompt=prompt,
                n=n,
                size=dashscope_size,
                **kwargs
            )
            
            if response.status_code != 200:
                self._handle_error(response)
                
            results = response.output.get("results", [])
            images = [{"url": res.get("url")} for res in results if "url" in res]
            
            return {
                "success": True,
                "data": images,
                "provider": "qwen",
                "model": "wanx-v1",
            }
        except Exception as e:
            logger.error(f"千问生图调用异常: {str(e)}")
            raise

    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        """
        model_config = self.MODELS.get(self.model, {})
        
        return {
            "provider": "qwen",
            "provider_name": "通义千问",
            "model": self.model,
            "display_name": model_config.get('display_name', self.model),
            "description": model_config.get('description', ''),
            "max_tokens": model_config.get('max_tokens', 8000),
            "cost_per_1k_tokens": model_config.get('cost_per_1k_tokens', 0.002),
            "supports_streaming": True,
            "supports_function_calling": True
        }
    
    async def test_connection(self) -> bool:
        """
        测试API连接
        """
        try:
            # 发送一个简单的测试请求
            response = await self.generate_text(
                prompt="你好",
                max_tokens=10
            )
            
            return response.get('content') is not None
        
        except Exception as e:
            logger.error(f"连接测试失败: {str(e)}")
            return False
    
    def _handle_error(self, response):
        """
        处理API错误
        """
        code = response.code
        message = response.message
        
        error_map = {
            'InvalidApiKey': APIKeyError,
            'QuotaExceeded': QuotaExceededError,
            'ModelNotFound': ModelNotFoundError,
            'Throttling': RateLimitError
        }
        
        error_class = error_map.get(code, Exception)
        raise error_class(f"API错误 [{code}]: {message}")
    
    @classmethod
    def get_available_models(cls) -> List[Dict[str, Any]]:
        """
        获取所有可用模型列表
        """
        models = []
        for model_name, config in cls.MODELS.items():
            models.append({
                "provider": "qwen",
                "name": model_name,
                "display_name": config['display_name'],
                "description": config['description'],
                "max_tokens": config['max_tokens'],
                "cost_per_1k_tokens": config['cost_per_1k_tokens']
            })
        return models


# 便捷函数
async def create_qwen_adapter(
    api_key: str,
    model: str = "qwen-turbo"
) -> QwenAdapter:
    """
    创建通义千问适配器
    
    Args:
        api_key: API密钥
        model: 模型名称
    
    Returns:
        QwenAdapter实例
    """
    adapter = QwenAdapter(api_key, model)
    
    # 测试连接
    if not await adapter.test_connection():
        raise APIKeyError("API密钥无效或网络连接失败")
    
    return adapter
