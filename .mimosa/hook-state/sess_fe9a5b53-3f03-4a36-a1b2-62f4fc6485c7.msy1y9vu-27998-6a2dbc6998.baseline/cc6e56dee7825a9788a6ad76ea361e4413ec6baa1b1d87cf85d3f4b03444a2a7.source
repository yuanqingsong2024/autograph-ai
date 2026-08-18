"""
AI 模型管理 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends, Body
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

from services.ai_model_manager import get_model_manager, initialize_model_manager
from services.ai_adapters.base_adapter import AIModelError
from backend.services.usage_tracker import get_usage_tracker
from backend.middleware.auth_middleware import get_current_user_optional

router = APIRouter(prefix="/api/v1/ai", tags=["ai-models"])


# Pydantic 模型
class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="输入提示词")
    model: Optional[str] = Field(None, description="模型名称")
    max_tokens: int = Field(2000, ge=1, le=8000, description="最大生成token数")
    temperature: float = Field(0.7, ge=0, le=2, description="温度参数")


class ChatRequest(BaseModel):
    messages: List[Dict[str, str]] = Field(..., description="对话消息列表")
    model: Optional[str] = Field(None, description="模型名称")
    max_tokens: int = Field(2000, ge=1, le=8000, description="最大生成token数")
    temperature: float = Field(0.7, ge=0, le=2, description="温度参数")


class ModelConfigRequest(BaseModel):
    provider: str = Field(..., description="模型提供商")
    model: str = Field(..., description="模型名称")
    api_key: str = Field(..., description="API密钥")
    secret_key: Optional[str] = Field(None, description="Secret密钥（文心一言需要）")
    is_default: bool = Field(False, description="是否设为默认")


# 依赖注入
async def get_initialized_manager():
    """获取已初始化的模型管理器"""
    manager = get_model_manager()
    if not manager._initialized:
        await manager.initialize()
    return manager


@router.post("/generate")
async def generate_text(
    request: GenerateRequest,
    manager = Depends(get_initialized_manager)
):
    """
    生成文本
    
    - **prompt**: 输入提示词
    - **model**: 模型名称（可选，不指定则使用默认模型）
    - **max_tokens**: 最大生成token数 (1-8000)
    - **temperature**: 温度参数 (0-2)
    """
    try:
        result = await manager.generate_text(
            prompt=request.prompt,
            model=request.model,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )
        
        return {
            "success": True,
            "data": result
        }
    
    except AIModelError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.post("/chat")
async def chat(
    request: ChatRequest,
    manager = Depends(get_initialized_manager)
):
    """
    对话生成
    
    - **messages**: 对话消息列表 [{"role": "user", "content": "..."}]
    - **model**: 模型名称（可选）
    - **max_tokens**: 最大生成token数
    - **temperature**: 温度参数
    """
    try:
        result = await manager.chat(
            messages=request.messages,
            model=request.model,
            max_tokens=request.max_tokens,
            temperature=request.temperature
        )
        
        return {
            "success": True,
            "data": result
        }
    
    except AIModelError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")


@router.get("/models")
async def get_available_models(
    manager = Depends(get_initialized_manager)
):
    """
    获取所有可用的AI模型列表
    
    返回所有已配置和可用的模型信息，包括：
    - 模型名称和显示名称
    - 提供商信息
    - 成本信息
    - 是否为默认模型
    """
    try:
        models = manager.get_available_models()
        
        return {
            "success": True,
            "data": {
                "models": models,
                "total": len(models),
                "default_model": manager.default_model
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型列表失败: {str(e)}")


@router.get("/models/{model}/info")
async def get_model_info(
    model: str,
    manager = Depends(get_initialized_manager)
):
    """
    获取指定模型的详细信息
    
    - **model**: 模型名称
    """
    try:
        info = manager.get_model_info(model)
        
        return {
            "success": True,
            "data": info
        }
    
    except AIModelError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型信息失败: {str(e)}")


@router.post("/models/{model}/test")
async def test_model(
    model: str,
    manager = Depends(get_initialized_manager)
):
    """
    测试模型连接
    
    - **model**: 模型名称
    """
    try:
        is_available = await manager.test_model(model)
        
        return {
            "success": True,
            "data": {
                "model": model,
                "is_available": is_available,
                "message": "连接成功" if is_available else "连接失败"
            }
        }
    
    except Exception as e:
        return {
            "success": False,
            "data": {
                "model": model,
                "is_available": False,
                "message": f"测试失败: {str(e)}"
            }
        }


@router.post("/models/default")
async def set_default_model(
    model: str = Body(..., embed=True),
    manager = Depends(get_initialized_manager)
):
    """
    设置默认模型
    
    - **model**: 模型名称
    """
    try:
        manager.set_default_model(model)
        
        return {
            "success": True,
            "data": {
                "default_model": model,
                "message": "默认模型设置成功"
            }
        }
    
    except AIModelError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设置失败: {str(e)}")


@router.get("/providers")
async def get_providers():
    """
    获取所有支持的AI提供商列表
    """
    providers = [
        {
            "id": "qwen",
            "name": "通义千问",
            "description": "阿里云 DashScope",
            "website": "https://dashscope.aliyun.com",
            "models": ["qwen-turbo", "qwen-plus", "qwen-max", "qwen-max-longcontext"],
            "requires_secret_key": False
        },
        {
            "id": "wenxin",
            "name": "文心一言",
            "description": "百度千帆大模型平台",
            "website": "https://cloud.baidu.com/product/wenxinworkshop",
            "models": ["ERNIE-Speed", "ERNIE-Bot-turbo", "ERNIE-Bot", "ERNIE-Bot-4"],
            "requires_secret_key": True
        },
        {
            "id": "zhipu",
            "name": "智谱AI",
            "description": "智谱开放平台",
            "website": "https://open.bigmodel.cn",
            "models": ["glm-4", "glm-4-flash", "glm-3-turbo"],
            "requires_secret_key": False
        },
        {
            "id": "openai",
            "name": "OpenAI",
            "description": "OpenAI API",
            "website": "https://platform.openai.com",
            "models": ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"],
            "requires_secret_key": False
        }
    ]
    
    return {
        "success": True,
        "data": providers
    }


@router.get("/usage/statistics")
async def get_usage_statistics(
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    获取AI使用统计
    
    返回token使用量、成本统计等信息
    """
    try:
        user_id = int(current_user['id']) if current_user else 1
        tracker = get_usage_tracker()
        
        # 获取最近30天统计
        stats = await tracker.get_user_stats(user_id=user_id)
        
        return {
            "success": True,
            "data": {
                "total_requests": stats['total']['requests'],
                "total_tokens": stats['total']['tokens'],
                "total_cost": stats['total']['cost'],
                "by_model": {item['model']: item['requests'] for item in stats['by_model']},
                "by_date": stats['daily']
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    try:
        manager = get_model_manager()
        is_initialized = manager._initialized
        available_models = len(manager.adapters) if is_initialized else 0
        
        return {
            "status": "healthy",
            "service": "ai-models",
            "initialized": is_initialized,
            "available_models": available_models,
            "default_model": manager.default_model if is_initialized else None,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "ai-models",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }
