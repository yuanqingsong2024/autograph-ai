"""
Google (Gemini / Imagen) 适配器
"""
import asyncio
from typing import List, Dict, Any, Optional

try:
    import google.generativeai as genai
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False
    import logging
    logger = logging.getLogger(__name__)
    logger.warning("⚠️  google-generativeai 未安装，Google 功能将不可用")
    logger.info("   安装命令: pip install google-generativeai")

from .base_adapter import (
    AIModelAdapter,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError
)

import logging
logger = logging.getLogger(__name__)


class GoogleAdapter(AIModelAdapter):
    """Google Gemini/Imagen 适配器"""
    
    # 模型配置
    MODELS = {
        "gemini-pro": {
            "display_name": "Gemini Pro",
            "description": "Google 强大的自然语言模型",
            "max_tokens": 32000,
            "cost_per_1k_tokens": 0.0005
        },
        "gemini-1.5-pro": {
            "display_name": "Gemini 1.5 Pro",
            "description": "超大上下文窗口模型",
            "max_tokens": 1000000,
            "cost_per_1k_tokens": 0.005
        },
        "gemini-1.5-flash": {
            "display_name": "Gemini 1.5 Flash",
            "description": "快速响应的大模型",
            "max_tokens": 1000000,
            "cost_per_1k_tokens": 0.001
        },
        "imagen-3.0-generate-001": {
            "display_name": "Imagen 3",
            "description": "高质量生图模型",
            "max_tokens": 0,
            "cost_per_1k_tokens": 0.0
        }
    }
    
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash", **kwargs):
        super().__init__(api_key, model, **kwargs)
        
        if not GOOGLE_AVAILABLE:
            raise ImportError(
                "google-generativeai 未安装。请运行: pip install google-generativeai"
            )
            
        genai.configure(api_key=api_key)
        
        # 验证模型
        if model not in self.MODELS and not model.startswith("models/"):
            # 宽容处理自定义模型
            pass
            
    async def generate_text(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """文本生成"""
        try:
            model_name = self.model if self.model.startswith('models/') else f"models/{self.model}"
            model = genai.GenerativeModel(model_name)
            
            response = await asyncio.to_thread(
                model.generate_content,
                prompt,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=max_tokens,
                    temperature=temperature,
                )
            )
            
            content = response.text
            
            # 简单估算 token (如果不支持usage的话)
            # 实际目前 google-generativeai 较新版本有 usage_metadata
            usage = getattr(response, 'usage_metadata', None)
            tokens_used = usage.total_token_count if usage else len(content) // 2
            p_tokens = usage.prompt_token_count if usage else 0
            c_tokens = usage.candidates_token_count if usage else 0
            
            return self._format_response(
                content=content,
                tokens_used=tokens_used,
                finish_reason="stop",
                prompt_tokens=p_tokens,
                completion_tokens=c_tokens
            )
        except Exception as e:
            self._handle_error(e)
            
    async def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """目前简单实现：将 messages 拼接为单 prompt 传入 text_generation"""
        prompt = "\\n".join([f"{m['role']}: {m['content']}" for m in messages])
        return await self.generate_text(prompt, max_tokens, temperature, **kwargs)

    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        n: int = 1,
        **kwargs
    ) -> Dict[str, Any]:
        """
        生成图片（需要启用 Vertex AI 或者对应的 Gemini api proxy）
        由于 google-generativeai 官方库尚未全量开源 Imagen 3 的无缝支持(目前通常在 Vertex AI)，
        在此只提供抛出 NotImplement 或者占位逻辑。
        """
        raise NotImplementedError("Google Imagen 暂不支持通过标准 API 库调用生图，需要接入 Google Cloud Vertex AI SDK。")

    def _handle_error(self, e: Exception):
        error_msg = str(e).lower()
        if "api_key" in error_msg or "invalid authentication" in error_msg:
            raise APIKeyError(f"API密钥无效: {str(e)}")
        elif "quota" in error_msg:
            raise QuotaExceededError(f"配额超限: {str(e)}")
        else:
            raise APIKeyError(f"API调用失败: {str(e)}")
            
    def get_model_info(self) -> Dict[str, Any]:
        model_config = self.MODELS.get(self.model, {})
        return {
            "provider": "google",
            "provider_name": "Google",
            "model": self.model,
            "display_name": model_config.get('display_name', self.model),
            "description": model_config.get('description', ''),
            "max_tokens": model_config.get('max_tokens', 1000000),
            "cost_per_1k_tokens": model_config.get('cost_per_1k_tokens', 0.0),
            "supports_streaming": True,
            "supports_function_calling": False
        }
        
    async def test_connection(self) -> bool:
        try:
            res = await self.generate_text("hi", max_tokens=10)
            return res.get('content') is not None
        except:
            return False

    @classmethod
    def get_available_models(cls) -> List[Dict[str, Any]]:
        models = []
        for model_name, config in cls.MODELS.items():
            models.append({
                "provider": "google",
                "name": model_name,
                "display_name": config['display_name'],
                "description": config['description'],
                "max_tokens": config['max_tokens'],
                "cost_per_1k_tokens": config['cost_per_1k_tokens']
            })
        return models

async def create_google_adapter(api_key: str, model: str = "gemini-1.5-flash", **kwargs) -> GoogleAdapter:
    adapter = GoogleAdapter(api_key, model, **kwargs)
    if not await adapter.test_connection():
        raise APIKeyError("API密钥无效或网络连接失败")
    return adapter
