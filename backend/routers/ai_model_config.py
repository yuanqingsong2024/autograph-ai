"""
AI模型配置管理 API 路由
实现AI模型配置的完整CRUD操作

包含完整的请求验证、业务逻辑验证和错误处理
"""
from fastapi import APIRouter, HTTPException, Depends, status, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_async_db
from services.ai_model_service import AIModelService
from services.config_manager import ConfigManager
from services.ai_model_manager import get_model_manager
import logging
import traceback

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ai/models", tags=["ai-model-config"])


# 自定义异常类
class AIModelValidationError(Exception):
    """AI模型验证错误"""
    def __init__(self, message: str, error_code: str = "VALIDATION_ERROR", details: Optional[Dict] = None):
        self.message = message
        self.error_code = error_code
        self.details = details
        super().__init__(self.message)


class AIModelNotFoundError(Exception):
    """AI模型不存在错误"""
    def __init__(self, model_name: str):
        self.message = f"模型不存在: {model_name}"
        self.error_code = "MODEL_NOT_FOUND"
        self.model_name = model_name
        super().__init__(self.message)


class AIModelDefaultError(Exception):
    """默认模型操作错误"""
    def __init__(self, message: str):
        self.message = message
        self.error_code = "DEFAULT_MODEL_ERROR"
        super().__init__(self.message)


# Note: Exception handlers are registered in main.py, not on the router
# These custom exceptions are used for better error handling in endpoints


# Pydantic 请求/响应模型
class AIModelConfigCreate(BaseModel):
    """创建AI模型配置请求"""
    model_name: str = Field(..., min_length=1, max_length=100, description="模型名称")
    display_name: str = Field(..., min_length=1, max_length=200, description="显示名称")
    provider: str = Field(..., description="提供商")
    api_key: str = Field(..., min_length=1, description="API密钥")
    secret_key: Optional[str] = Field(None, description="Secret密钥（文心一言需要）")
    base_url: Optional[str] = Field(None, max_length=500, description="基础URL")
    model_type: str = Field(..., min_length=1, max_length=50, description="模型类型")
    max_tokens: int = Field(2000, ge=1, le=8000, description="最大token数")
    temperature: float = Field(0.7, ge=0, le=2, description="温度参数")
    cost_per_1k_tokens: float = Field(0.0, ge=0, description="每1k tokens成本")
    is_default: bool = Field(False, description="是否设为默认")
    is_enabled: bool = Field(True, description="是否启用")
    
    @validator('provider')
    def validate_provider(cls, v):
        """验证提供商"""
        # 国内主流提供商 + 国际提供商 + 自定义
        valid_providers = [
            'qwen', 'wenxin', 'zhipu', 'deepseek', 'moonshot', 'baichuan', 'minimax',  # 国内
            'openai', 'anthropic', 'google', 'meta', 'mistral', 'cohere',  # 国际
            'custom'  # 自定义
        ]
        if v not in valid_providers:
            raise ValueError(f'provider必须是以下之一: {", ".join(valid_providers)}')
        return v
    
    @validator('model_name')
    def validate_model_name(cls, v):
        """验证模型名称格式"""
        import re
        # 只允许字母、数字、下划线、连字符
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('模型名称只能包含字母、数字、下划线和连字符')
        return v
    
    @validator('api_key')
    def validate_api_key(cls, v):
        """验证API密钥"""
        if len(v.strip()) == 0:
            raise ValueError('API密钥不能为空')
        return v.strip()
    
    @validator('secret_key')
    def validate_secret_key(cls, v, values):
        """验证Secret密钥（文心一言必需）"""
        if values.get('provider') == 'wenxin' and not v:
            raise ValueError('文心一言需要提供Secret密钥')
        return v
    
    @validator('base_url')
    def validate_base_url(cls, v):
        """验证基础URL格式"""
        if v:
            import re
            url_pattern = re.compile(
                r'^https?://'  # http:// or https://
                r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
                r'localhost|'  # localhost...
                r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
                r'(?::\d+)?'  # optional port
                r'(?:/?|[/?]\S+)$', re.IGNORECASE)
            if not url_pattern.match(v):
                raise ValueError('无效的URL格式')
        return v


class AIModelConfigUpdate(BaseModel):
    """更新AI模型配置请求"""
    display_name: Optional[str] = Field(None, min_length=1, max_length=200, description="显示名称")
    api_key: Optional[str] = Field(None, min_length=1, description="API密钥")
    secret_key: Optional[str] = Field(None, description="Secret密钥")
    base_url: Optional[str] = Field(None, max_length=500, description="基础URL")
    max_tokens: Optional[int] = Field(None, ge=1, le=8000, description="最大token数")
    temperature: Optional[float] = Field(None, ge=0, le=2, description="温度参数")
    cost_per_1k_tokens: Optional[float] = Field(None, ge=0, description="每1k tokens成本")
    is_default: Optional[bool] = Field(None, description="是否设为默认")
    is_enabled: Optional[bool] = Field(None, description="是否启用")


class AIModelConfigResponse(BaseModel):
    """AI模型配置响应"""
    id: int
    model_name: str
    display_name: str
    provider: str
    model_type: str
    base_url: Optional[str]
    max_tokens: int
    temperature: float
    cost_per_1k_tokens: float
    is_default: bool
    is_enabled: bool
    is_available: bool
    total_requests: int
    total_tokens: int
    total_cost: float
    last_used_at: Optional[str]
    created_at: str
    updated_at: str
    
    class Config:
        from_attributes = True


class ErrorResponse(BaseModel):
    """错误响应"""
    success: bool = False
    message: str
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


# 依赖注入
async def get_ai_model_service(db: AsyncSession = Depends(get_async_db)) -> AIModelService:
    """获取AI模型服务实例"""
    config_manager = ConfigManager()
    model_manager = get_model_manager()
    return AIModelService(db, config_manager, model_manager)


# API端点
@router.post("", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
async def create_model(
    config: AIModelConfigCreate,
    service: AIModelService = Depends(get_ai_model_service)
):
    """
    创建AI模型配置
    
    - **model_name**: 模型名称（唯一标识）
    - **display_name**: 显示名称
    - **provider**: 提供商（qwen/wenxin/zhipu/openai/custom）
    - **api_key**: API密钥
    - **secret_key**: Secret密钥（文心一言需要）
    - **model_type**: 模型类型
    - **max_tokens**: 最大token数（1-8000）
    - **temperature**: 温度参数（0-2）
    - **cost_per_1k_tokens**: 每1k tokens成本
    - **is_default**: 是否设为默认
    - **is_enabled**: 是否启用
    
    **错误码说明：**
    - VALIDATION_ERROR: 请求参数验证失败
    - MODEL_EXISTS: 模型名称已存在
    - CONNECTION_TEST_FAILED: API连接测试失败
    - INTERNAL_ERROR: 服务器内部错误
    """
    try:
        logger.info(
            f"创建AI模型配置请求",
            extra={
                "model_name": config.model_name,
                "provider": config.provider,
                "is_default": config.is_default
            }
        )
        
        # 转换为字典
        config_data = config.dict()
        
        # 调用服务层创建模型
        result = await service.create_model(config_data)
        
        logger.info(
            f"AI模型配置创建成功: {config.model_name}",
            extra={"model_id": result.get("id")}
        )
        
        return {
            "success": True,
            "message": "AI模型配置创建成功",
            "data": result
        }
    
    except ValueError as e:
        error_message = str(e)
        logger.warning(
            f"创建AI模型配置验证失败: {error_message}",
            extra={"model_name": config.model_name}
        )
        
        # 判断具体错误类型
        if "已存在" in error_message:
            error_code = "MODEL_EXISTS"
            status_code = status.HTTP_409_CONFLICT
        elif "连接" in error_message or "测试" in error_message:
            error_code = "CONNECTION_TEST_FAILED"
            status_code = status.HTTP_400_BAD_REQUEST
        else:
            error_code = "VALIDATION_ERROR"
            status_code = status.HTTP_400_BAD_REQUEST
        
        raise HTTPException(
            status_code=status_code,
            detail={
                "success": False,
                "message": error_message,
                "error_code": error_code,
                "details": {
                    "model_name": config.model_name,
                    "provider": config.provider
                }
            }
        )
    
    except Exception as e:
        logger.error(
            f"创建AI模型配置失败: {str(e)}",
            extra={
                "model_name": config.model_name,
                "traceback": traceback.format_exc()
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "message": "服务器错误，请联系管理员",
                "error_code": "INTERNAL_ERROR",
                "details": {
                    "error": str(e) if logger.level <= logging.DEBUG else None
                }
            }
        )


@router.get("", response_model=Dict[str, Any])
async def get_all_models(
    service: AIModelService = Depends(get_ai_model_service)
):
    """
    获取所有AI模型配置
    
    返回所有已配置的AI模型列表，包括：
    - 模型基本信息
    - 状态信息（默认/启用/可用）
    - 使用统计
    
    **错误码说明：**
    - DATABASE_ERROR: 数据库查询失败
    - INTERNAL_ERROR: 服务器内部错误
    """
    try:
        logger.info("获取所有AI模型配置请求")
        
        models = await service.get_all_models()
        
        # 找出默认模型
        default_model = None
        for model in models:
            if model.get('is_default'):
                default_model = model.get('model_name')
                break
        
        logger.info(
            f"成功获取AI模型配置列表",
            extra={"total": len(models), "default_model": default_model}
        )
        
        return {
            "success": True,
            "data": {
                "models": models,
                "total": len(models),
                "default_model": default_model
            }
        }
    
    except ConnectionError as e:
        logger.error(
            f"获取AI模型配置列表数据库连接失败: {str(e)}",
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "success": False,
                "message": "数据库连接失败，请稍后重试",
                "error_code": "DATABASE_ERROR"
            }
        )
    
    except Exception as e:
        logger.error(
            f"获取AI模型配置列表失败: {str(e)}",
            extra={"traceback": traceback.format_exc()},
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "message": "服务器错误，请联系管理员",
                "error_code": "INTERNAL_ERROR"
            }
        )


@router.get("/{model_name}", response_model=Dict[str, Any])
async def get_model(
    model_name: str,
    service: AIModelService = Depends(get_ai_model_service)
):
    """
    获取单个AI模型配置
    
    - **model_name**: 模型名称
    
    **错误码说明：**
    - MODEL_NOT_FOUND: 模型不存在
    - INTERNAL_ERROR: 服务器内部错误
    """
    try:
        logger.info(
            f"获取AI模型配置请求",
            extra={"model_name": model_name}
        )
        
        model = await service.get_model(model_name, include_api_key=False)
        
        logger.info(
            f"成功获取AI模型配置: {model_name}",
            extra={"model_id": model.get("id")}
        )
        
        return {
            "success": True,
            "data": model
        }
    
    except ValueError as e:
        logger.warning(
            f"模型不存在: {model_name}",
            extra={"model_name": model_name}
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "success": False,
                "message": "模型不存在",
                "error_code": "MODEL_NOT_FOUND",
                "details": {
                    "model_name": model_name
                }
            }
        )
    
    except Exception as e:
        logger.error(
            f"获取AI模型配置失败: {str(e)}",
            extra={
                "model_name": model_name,
                "traceback": traceback.format_exc()
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "message": "服务器错误，请联系管理员",
                "error_code": "INTERNAL_ERROR",
                "details": {
                    "model_name": model_name
                }
            }
        )


@router.put("/{model_name}", response_model=Dict[str, Any])
async def update_model(
    model_name: str,
    config: AIModelConfigUpdate,
    service: AIModelService = Depends(get_ai_model_service)
):
    """
    更新AI模型配置
    
    - **model_name**: 模型名称
    - 其他字段为可选更新字段
    
    **错误码说明：**
    - MODEL_NOT_FOUND: 模型不存在
    - VALIDATION_ERROR: 请求参数验证失败
    - CONNECTION_TEST_FAILED: API连接测试失败（当更新API密钥时）
    - INTERNAL_ERROR: 服务器内部错误
    """
    try:
        logger.info(
            f"更新AI模型配置请求",
            extra={"model_name": model_name}
        )
        
        # 转换为字典，排除None值
        update_data = config.dict(exclude_none=True)
        
        if not update_data:
            raise ValueError("没有提供任何更新字段")
        
        logger.debug(
            f"更新字段",
            extra={"model_name": model_name, "fields": list(update_data.keys())}
        )
        
        # 调用服务层更新模型
        result = await service.update_model(model_name, update_data)
        
        logger.info(
            f"AI模型配置更新成功: {model_name}",
            extra={"model_id": result.get("id"), "updated_fields": list(update_data.keys())}
        )
        
        return {
            "success": True,
            "message": "AI模型配置更新成功",
            "data": result
        }
    
    except ValueError as e:
        error_message = str(e)
        logger.warning(
            f"更新AI模型配置验证失败: {error_message}",
            extra={"model_name": model_name}
        )
        
        # 判断错误类型
        if "不存在" in error_message:
            status_code = status.HTTP_404_NOT_FOUND
            error_code = "MODEL_NOT_FOUND"
            friendly_message = "模型不存在"
        elif "连接" in error_message or "测试" in error_message:
            status_code = status.HTTP_400_BAD_REQUEST
            error_code = "CONNECTION_TEST_FAILED"
            friendly_message = error_message
        else:
            status_code = status.HTTP_400_BAD_REQUEST
            error_code = "VALIDATION_ERROR"
            friendly_message = error_message
        
        raise HTTPException(
            status_code=status_code,
            detail={
                "success": False,
                "message": friendly_message,
                "error_code": error_code,
                "details": {
                    "model_name": model_name
                }
            }
        )
    
    except Exception as e:
        logger.error(
            f"更新AI模型配置失败: {str(e)}",
            extra={
                "model_name": model_name,
                "traceback": traceback.format_exc()
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "message": "服务器错误，请联系管理员",
                "error_code": "INTERNAL_ERROR",
                "details": {
                    "model_name": model_name
                }
            }
        )


@router.delete("/{model_name}", response_model=Dict[str, Any])
async def delete_model(
    model_name: str,
    service: AIModelService = Depends(get_ai_model_service)
):
    """
    删除AI模型配置
    
    - **model_name**: 模型名称
    
    **业务规则：**
    - 无法删除默认模型，请先设置其他模型为默认
    - 删除操作不可恢复
    
    **错误码说明：**
    - MODEL_NOT_FOUND: 模型不存在
    - CANNOT_DELETE_DEFAULT: 无法删除默认模型
    - INTERNAL_ERROR: 服务器内部错误
    
    **错误消息示例：**
    - "模型不存在" - 当指定的模型名称不存在时
    - "无法删除默认模型，请先设置其他模型为默认" - 当尝试删除默认模型时
    - "网络错误，请稍后重试" - 当网络连接失败时
    - "服务器错误，请联系管理员" - 当服务器内部错误时
    """
    try:
        logger.info(
            f"删除AI模型配置请求",
            extra={"model_name": model_name}
        )
        
        # 调用服务层删除模型
        await service.delete_model(model_name)
        
        logger.info(
            f"AI模型配置删除成功: {model_name}",
            extra={"operation": "delete", "model_name": model_name}
        )
        
        return {
            "success": True,
            "message": "AI模型配置删除成功"
        }
    
    except ValueError as e:
        error_message = str(e)
        logger.warning(
            f"删除AI模型配置失败: {error_message}",
            extra={"model_name": model_name, "reason": error_message}
        )
        
        # 判断错误类型并返回友好的错误消息
        if "不存在" in error_message:
            status_code = status.HTTP_404_NOT_FOUND
            error_code = "MODEL_NOT_FOUND"
            friendly_message = "模型不存在"
        elif "默认模型" in error_message:
            status_code = status.HTTP_400_BAD_REQUEST
            error_code = "CANNOT_DELETE_DEFAULT"
            friendly_message = "无法删除默认模型，请先设置其他模型为默认"
        else:
            status_code = status.HTTP_400_BAD_REQUEST
            error_code = "VALIDATION_ERROR"
            friendly_message = error_message
        
        raise HTTPException(
            status_code=status_code,
            detail={
                "success": False,
                "message": friendly_message,
                "error_code": error_code,
                "details": {
                    "model_name": model_name
                }
            }
        )
    
    except ConnectionError as e:
        logger.error(
            f"删除AI模型配置网络错误: {str(e)}",
            extra={"model_name": model_name},
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "success": False,
                "message": "网络错误，请稍后重试",
                "error_code": "NETWORK_ERROR",
                "details": {
                    "model_name": model_name
                }
            }
        )
    
    except Exception as e:
        logger.error(
            f"删除AI模型配置失败: {str(e)}",
            extra={
                "model_name": model_name,
                "traceback": traceback.format_exc()
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "message": "服务器错误，请联系管理员",
                "error_code": "INTERNAL_ERROR",
                "details": {
                    "model_name": model_name,
                    "error": str(e) if logger.level <= logging.DEBUG else None
                }
            }
        )


@router.post("/{model_name}/set-default", response_model=Dict[str, Any])
async def set_default_model(
    model_name: str,
    service: AIModelService = Depends(get_ai_model_service)
):
    """
    设置默认模型
    
    - **model_name**: 模型名称
    
    **业务规则：**
    - 只能设置已启用且可用的模型为默认
    - 设置新的默认模型会自动取消之前的默认模型
    
    **错误码说明：**
    - MODEL_NOT_FOUND: 模型不存在
    - MODEL_UNAVAILABLE: 模型不可用（未启用或连接失败）
    - INTERNAL_ERROR: 服务器内部错误
    """
    try:
        logger.info(
            f"设置默认模型请求",
            extra={"model_name": model_name}
        )
        
        # 调用服务层设置默认模型
        await service.set_default_model(model_name)
        
        logger.info(
            f"默认模型设置成功: {model_name}",
            extra={"operation": "set_default", "model_name": model_name}
        )
        
        return {
            "success": True,
            "message": "默认模型设置成功",
            "data": {
                "default_model": model_name
            }
        }
    
    except ValueError as e:
        error_message = str(e)
        logger.warning(
            f"设置默认模型失败: {error_message}",
            extra={"model_name": model_name}
        )
        
        # 判断错误类型并返回友好的错误消息
        if "不存在" in error_message:
            status_code = status.HTTP_404_NOT_FOUND
            error_code = "MODEL_NOT_FOUND"
            friendly_message = "模型不存在"
        elif "不可用" in error_message:
            status_code = status.HTTP_400_BAD_REQUEST
            error_code = "MODEL_UNAVAILABLE"
            friendly_message = "模型不可用，请确保模型已启用且连接正常"
        else:
            status_code = status.HTTP_400_BAD_REQUEST
            error_code = "VALIDATION_ERROR"
            friendly_message = error_message
        
        raise HTTPException(
            status_code=status_code,
            detail={
                "success": False,
                "message": friendly_message,
                "error_code": error_code,
                "details": {
                    "model_name": model_name
                }
            }
        )
    
    except Exception as e:
        logger.error(
            f"设置默认模型失败: {str(e)}",
            extra={
                "model_name": model_name,
                "traceback": traceback.format_exc()
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "message": "服务器错误，请联系管理员",
                "error_code": "INTERNAL_ERROR",
                "details": {
                    "model_name": model_name
                }
            }
        )


@router.post("/{model_name}/test", response_model=Dict[str, Any])
async def test_model_connection(
    model_name: str,
    service: AIModelService = Depends(get_ai_model_service)
):
    """
    测试模型连接
    
    - **model_name**: 模型名称
    
    返回测试结果，包括：
    - 是否可用
    - 响应时间
    - 错误信息（如果失败）
    
    **错误码说明：**
    - MODEL_NOT_FOUND: 模型不存在
    - CONNECTION_FAILED: 连接测试失败
    
    **注意：** 连接测试失败不会抛出异常，而是返回失败结果
    """
    try:
        logger.info(
            f"测试模型连接请求",
            extra={"model_name": model_name}
        )
        
        # 调用服务层测试连接
        result = await service.test_model_connection(model_name)
        
        if result.get("is_available"):
            logger.info(
                f"模型连接测试成功: {model_name}",
                extra={
                    "model_name": model_name,
                    "response_time": result.get("response_time")
                }
            )
        else:
            logger.warning(
                f"模型连接测试失败: {model_name}",
                extra={
                    "model_name": model_name,
                    "message": result.get("message")
                }
            )
        
        return {
            "success": True,
            "data": result
        }
    
    except ValueError as e:
        logger.warning(
            f"测试模型连接失败: {str(e)}",
            extra={"model_name": model_name}
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "success": False,
                "message": "模型不存在",
                "error_code": "MODEL_NOT_FOUND",
                "details": {
                    "model_name": model_name
                }
            }
        )
    
    except Exception as e:
        logger.error(
            f"测试模型连接异常: {str(e)}",
            extra={
                "model_name": model_name,
                "traceback": traceback.format_exc()
            },
            exc_info=True
        )
        # 测试失败不抛出异常，返回失败结果
        return {
            "success": False,
            "data": {
                "model_name": model_name,
                "is_available": False,
                "message": f"测试失败: {str(e)}",
                "response_time": 0
            }
        }
