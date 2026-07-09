"""
智谱AI（GLM）适配器
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

try:
    from zhipuai import ZhipuAI
    ZHIPU_AVAILABLE = True
except ImportError:
    ZHIPU_AVAILABLE = False
    logger.warning("⚠️  zhipuai 未安装，智谱AI功能将不可用")
    logger.info("   安装命令: pip install zhipuai")

from .base_adapter import (
    AIModelAdapter,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError
)



class ZhipuAdapter(AIModelAdapter):
    """智谱AI适配器"""
    
    # 模型配置
    MODELS = {
        "glm-4-flash": {
            "display_name": "GLM-4-Flash",
            "description": "超快响应，适合简单对话",
            "max_tokens": 128000,
            "cost_per_1k_tokens": 0.001
        },
        "glm-4": {
            "display_name": "GLM-4",
            "description": "高性能模型，适合复杂任务",
            "max_tokens": 128000,
            "cost_per_1k_tokens": 0.1
        },
        "glm-4-air": {
            "display_name": "GLM-4-Air",
            "description": "平衡性能和成本",
            "max_tokens": 128000,
            "cost_per_1k_tokens": 0.001
        },
        "glm-4-airx": {
            "display_name": "GLM-4-AirX",
            "description": "增强版本，更强推理能力",
            "max_tokens": 8192,
            "cost_per_1k_tokens": 0.01
        },
        "glm-3-turbo": {
            "display_name": "GLM-3-Turbo",
            "description": "经济实用，适合日常使用",
            "max_tokens": 128000,
            "cost_per_1k_tokens": 0.0005
        },
        "cogview-3-plus": {
            "display_name": "CogView-3-Plus",
            "description": "智谱AI新一代生图模型",
            "max_tokens": 0,
            "cost_per_1k_tokens": 0.0
        }
    }
    
    def __init__(self, api_key: str, model: str = "glm-4-flash", **kwargs):
        super().__init__(api_key, model, **kwargs)
        
        if not ZHIPU_AVAILABLE:
            raise ImportError(
                "zhipuai 未安装。请运行: pip install zhipuai"
            )
        
        # 验证模型
        if model not in self.MODELS:
            raise ModelNotFoundError(
                f"模型 {model} 不存在。可用模型: {list(self.MODELS.keys())}"
            )
        
        # 初始化客户端
        self.client = ZhipuAI(api_key=api_key)
    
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
        # 智谱AI使用对话接口，将prompt转换为消息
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
            # 调用智谱AI API
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            # 提取结果
            choice = response.choices[0]
            content = choice.message.content
            finish_reason = choice.finish_reason
            
            # 获取使用统计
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
            
            if "api key" in error_msg or "unauthorized" in error_msg:
                raise APIKeyError(f"API密钥无效: {str(e)}")
            elif "quota" in error_msg or "limit" in error_msg:
                raise QuotaExceededError(f"配额超限: {str(e)}")
            elif "rate" in error_msg:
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
        生成图片
        """
        try:
            # 调用智谱AI生图 API
            response = await asyncio.to_thread(
                self.client.images.generate,
                model="cogview-3-plus",
                prompt=prompt,
                n=n,
                # 智谱CogView可能不支持某些分辨率，前端传过来的尺寸可能需要进一步映射，暂且透传
                **kwargs
            )
            
            # 提取结果
            images = [{"url": img.url} for img in response.data]
            
            return {
                "success": True,
                "data": images,
                "provider": "zhipu",
                "model": "cogview-3-plus",
            }
            
        except Exception as e:
            error_msg = str(e).lower()
            if "api key" in error_msg or "unauthorized" in error_msg:
                raise APIKeyError(f"API密钥无效: {str(e)}")
            elif "quota" in error_msg or "limit" in error_msg:
                raise QuotaExceededError(f"配额超限: {str(e)}")
            else:
                logger.error(f"智谱生图调用异常: {str(e)}")
                raise
                
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        """
        model_config = self.MODELS.get(self.model, {})
        
        return {
            "provider": "zhipu",
            "provider_name": "智谱AI",
            "model": self.model,
            "display_name": model_config.get('display_name', self.model),
            "description": model_config.get('description', ''),
            "max_tokens": model_config.get('max_tokens', 128000),
            "cost_per_1k_tokens": model_config.get('cost_per_1k_tokens', 0.001),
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
    
    @classmethod
    def get_available_models(cls) -> List[Dict[str, Any]]:
        """
        获取所有可用模型列表
        """
        models = []
        for model_name, config in cls.MODELS.items():
            models.append({
                "provider": "zhipu",
                "name": model_name,
                "display_name": config['display_name'],
                "description": config['description'],
                "max_tokens": config['max_tokens'],
                "cost_per_1k_tokens": config['cost_per_1k_tokens']
            })
        return models


# 便捷函数
async def create_zhipu_adapter(
    api_key: str,
    model: str = "glm-4-flash"
) -> ZhipuAdapter:
    """
    创建智谱AI适配器
    
    Args:
        api_key: API密钥
        model: 模型名称
    
    Returns:
        ZhipuAdapter实例
    """
    adapter = ZhipuAdapter(api_key, model)
    
    # 测试连接
    if not await adapter.test_connection():
        raise APIKeyError("API密钥无效或网络连接失败")
    
    return adapter
