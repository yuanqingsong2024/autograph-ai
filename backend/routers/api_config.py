"""
API配置管理路由
管理数据采集系统的API密钥和配置

优化内容：
- 应用统一响应格式 (APIResponse)
- 增加字段验证
- 统一错误码定义
符合 Requirements 3.2, 4.1, 4.2
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime

from backend.services.config_manager import ConfigManager
from backend.models.api_response import (
    APIResponse, 
    ErrorCode, 
    ConfigValidationError,
    ConfigError
)

logger = logging.getLogger(__name__)

router = APIRouter()

# 全局配置管理器实例
_config_manager: Optional[ConfigManager] = None


async def get_config_manager() -> ConfigManager:
    """获取配置管理器实例"""
    global _config_manager
    
    if _config_manager is None:
        _config_manager = ConfigManager()
    
    return _config_manager


def generate_masked_key(api_key: str) -> Optional[str]:
    """
    根据密钥长度生成合适的掩码
    
    Args:
        api_key: 原始API密钥
        
    Returns:
        掩码后的密钥字符串，如果密钥为空则返回None
        
    规则:
        - 密钥长度 >= 8: 显示前8个字符 + "****"
        - 密钥长度 4-7: 显示前4个字符 + "****"
        - 密钥长度 < 4: 仅显示 "****"
    """
    if not api_key:
        return None
    
    key_length = len(api_key)
    
    if key_length >= 8:
        return api_key[:8] + "****"
    elif key_length >= 4:
        return api_key[:4] + "****"
    else:
        return "****"


# 支持的服务列表
SUPPORTED_SERVICES = ["juhe", "jina", "jina_reader", "dify"]

# 服务配置验证规则
SERVICE_VALIDATION_RULES = {
    "juhe": {
        "required_fields": ["api_key"],
        "optional_fields": ["api_secret"]
    },
    "jina": {
        "required_fields": [],  # Jina允许空密钥（免费版）
        "optional_fields": ["api_key"]
    },
    "jina_reader": {
        "required_fields": [],
        "optional_fields": ["api_key"]
    },
    "dify": {
        "required_fields": ["api_key"],
        "optional_fields": ["agent_id", "base_url"]
    }
}


def validate_service_config(service: str, config: Dict[str, Any]) -> None:
    """
    验证服务配置
    
    Args:
        service: 服务名称
        config: 配置数据
        
    Raises:
        ConfigValidationError: 验证失败时抛出
    """
    if service not in SERVICE_VALIDATION_RULES:
        raise ConfigValidationError(
            message=f"不支持的服务: {service}",
            error_code=ErrorCode.SERVICE_NOT_FOUND
        )
    
    rules = SERVICE_VALIDATION_RULES[service]
    
    # 检查必填字段
    for field in rules["required_fields"]:
        if not config.get(field):
            raise ConfigValidationError(
                message=f"缺少必填字段: {field}",
                field=field,
                error_code=ErrorCode.REQUIRED_FIELD_MISSING
            )


class APIConfigRequest(BaseModel):
    """API配置请求"""
    service: str = Field(..., description="服务名称: juhe/jina/dify")
    api_key: str = Field("", description="API密钥")
    api_secret: Optional[str] = Field(None, description="API密钥（可选）")
    agent_id: Optional[str] = Field(None, description="智能体ID（Dify专用）")
    base_url: Optional[str] = Field(None, description="API基础URL（可选）")
    
    @validator('service')
    def validate_service(cls, v):
        if v not in SUPPORTED_SERVICES:
            raise ValueError(f"不支持的服务: {v}，支持的服务: {', '.join(SUPPORTED_SERVICES)}")
        return v


class APIConfigTestRequest(BaseModel):
    """API配置测试请求"""
    service: str = Field(..., description="服务名称")
    api_key: str = Field(..., description="API密钥")
    
    @validator('service')
    def validate_service(cls, v):
        if v not in SUPPORTED_SERVICES:
            raise ValueError(f"不支持的服务: {v}")
        return v


@router.get("/services")
async def get_supported_services():
    """获取支持的服务列表"""
    services = [
        {
            "id": "juhe",
            "name": "聚合数据",
            "description": "提供微博、知乎、百度等平台的热搜数据",
            "required_fields": ["api_key"],
            "optional_fields": []
        },
        {
            "id": "jina",
            "name": "Jina Reader",
            "description": "AI智能网页内容提取服务",
            "required_fields": [],
            "optional_fields": ["api_key"]
        },
        {
            "id": "dify",
            "name": "Dify智能体",
            "description": "AI内容优化和分析服务",
            "required_fields": ["api_key"],
            "optional_fields": ["agent_id"]
        }
    ]
    
    return APIResponse.success(
        message="获取服务列表成功",
        data=services
    ).to_dict()


@router.get("/{service}")
async def get_api_config(
    service: str,
    config_manager: ConfigManager = Depends(get_config_manager)
):
    """
    获取指定服务的API配置
    
    - **service**: 服务名称 (juhe/jina/dify)
    """
    try:
        # 验证服务名称
        if service not in SUPPORTED_SERVICES:
            return APIResponse.error(
                message=f"不支持的服务: {service}",
                error_code=ErrorCode.SERVICE_NOT_FOUND
            ).to_dict()
        
        # 获取当前用户ID
        user_id = None
        try:
            from backend.middleware.no_auth_middleware import get_current_user
            default_user = get_current_user()
            user_id = default_user.get("id")
        except:
            pass
        
        config = await config_manager.get_api_config(service, user_id=user_id)
        
        if not config or not config.get("api_key"):
            return APIResponse.success(
                message="未配置",
                data={
                    "service": service,
                    "configured": False
                }
            ).to_dict()
        
        # 隐藏敏感信息
        safe_config = {
            "service": service,
            "configured": True,
            "api_key_masked": generate_masked_key(config.get("api_key")),
            "base_url": config.get("base_url"),
            "agent_id": config.get("agent_id"),
            "enabled": config.get("enabled", False),
            "total_calls": config.get("total_calls", 0),
            "total_cost": config.get("total_cost", 0.0)
        }
        
        return APIResponse.success(
            message="获取配置成功",
            data=safe_config
        ).to_dict()
        
    except Exception as e:
        logger.error(f"获取API配置失败: {str(e)}")
        return APIResponse.error(
            message=f"获取配置失败: {str(e)}",
            error_code=ErrorCode.INTERNAL_ERROR
        ).to_dict()


@router.post("")
async def save_api_config(
    request: APIConfigRequest,
    config_manager: ConfigManager = Depends(get_config_manager)
):
    """
    保存API配置
    
    - **service**: 服务名称
    - **api_key**: API密钥
    - **api_secret**: API密钥（可选）
    - **agent_id**: 智能体ID（Dify专用）
    - **base_url**: API基础URL（可选）
    """
    try:
        # 获取当前用户ID
        user_id = None
        try:
            from backend.middleware.no_auth_middleware import get_current_user
            default_user = get_current_user()
            user_id = default_user.get("id")
        except:
            pass
        
        if not user_id:
            return APIResponse.error(
                message="未授权：无法获取用户信息",
                error_code=ErrorCode.UNAUTHORIZED
            ).to_dict()
        
        # 构建配置数据
        config_data = {
            "api_key": request.api_key if request.api_key else "",
            "enabled": True
        }
        
        if request.api_secret:
            config_data["api_secret"] = request.api_secret
        
        if request.agent_id:
            config_data["agent_id"] = request.agent_id
        
        if request.base_url:
            config_data["base_url"] = request.base_url
        
        # 验证配置（Jina允许空密钥）
        try:
            validate_service_config(request.service, config_data)
        except ConfigValidationError as e:
            return APIResponse.error(
                message=e.message,
                error_code=e.error_code,
                data={"field": e.field} if e.field else None
            ).to_dict()
        
        # 保存配置
        success = await config_manager.update_api_config(request.service, config_data, user_id=user_id)
        
        if success:
            return APIResponse.success(
                message=f"{request.service} API配置保存成功"
            ).to_dict()
        else:
            return APIResponse.error(
                message="配置保存失败",
                error_code=ErrorCode.CONFIG_SAVE_FAILED
            ).to_dict()
            
    except ConfigValidationError as e:
        return APIResponse.error(
            message=e.message,
            error_code=e.error_code
        ).to_dict()
    except Exception as e:
        logger.error(f"保存API配置失败: {str(e)}")
        return APIResponse.error(
            message=f"保存配置失败: {str(e)}",
            error_code=ErrorCode.INTERNAL_ERROR
        ).to_dict()


@router.post("/test")
async def test_api_config(
    request: APIConfigTestRequest,
    config_manager: ConfigManager = Depends(get_config_manager)
):
    """
    测试API配置
    
    - **service**: 服务名称
    - **api_key**: API密钥
    """
    try:
        # 验证API密钥
        result = await config_manager.validate_api_key(request.service, request.api_key)
        
        if result.valid:
            return APIResponse.success(
                message=result.message,
                data={
                    "valid": True,
                    "service": request.service
                }
            ).to_dict()
        else:
            return APIResponse.error(
                message=result.message,
                error_code=ErrorCode.INVALID_API_KEY,
                data={
                    "valid": False,
                    "service": request.service
                }
            ).to_dict()
        
    except Exception as e:
        logger.error(f"测试API配置失败: {str(e)}")
        return APIResponse.error(
            message=f"测试失败: {str(e)}",
            error_code=ErrorCode.SERVICE_UNAVAILABLE,
            data={
                "valid": False,
                "service": request.service
            }
        ).to_dict()


@router.post("/test/{service}")
async def test_saved_api_config(
    service: str,
    config_manager: ConfigManager = Depends(get_config_manager)
):
    """
    测试已保存的API配置（使用数据库中的真实密钥）
    
    - **service**: 服务名称 (juhe/jina/dify)
    
    Returns:
        测试结果包含验证状态和时间戳
    """
    try:
        # 验证服务名称
        if service not in SUPPORTED_SERVICES:
            return APIResponse.error(
                message=f"不支持的服务: {service}",
                error_code=ErrorCode.SERVICE_NOT_FOUND
            ).to_dict()
        
        # 获取当前用户ID
        user_id = None
        try:
            from backend.middleware.no_auth_middleware import get_current_user
            default_user = get_current_user()
            user_id = default_user.get("id")
        except:
            pass
        
        if not user_id:
            return APIResponse.error(
                message="未授权：无法获取用户信息",
                error_code=ErrorCode.UNAUTHORIZED
            ).to_dict()
        
        # 从数据库读取真实API配置
        config = await config_manager.get_api_config(service, user_id=user_id)
        
        if not config or not config.get("api_key"):
            return APIResponse.error(
                message=f"{service} 服务未配置API密钥",
                error_code=ErrorCode.CONFIG_NOT_FOUND,
                data={
                    "valid": False,
                    "service": service,
                    "test_time": datetime.now().isoformat()
                }
            ).to_dict()
        
        # 使用真实密钥验证
        api_key = config.get("api_key")
        result = await config_manager.validate_api_key(service, api_key)
        
        if result.valid:
            return APIResponse.success(
                message=result.message,
                data={
                    "valid": True,
                    "service": service,
                    "test_time": datetime.now().isoformat()
                }
            ).to_dict()
        else:
            return APIResponse.error(
                message=result.message,
                error_code=ErrorCode.INVALID_API_KEY,
                data={
                    "valid": False,
                    "service": service,
                    "test_time": datetime.now().isoformat()
                }
            ).to_dict()
        
    except Exception as e:
        logger.error(f"测试已保存的API配置失败: {str(e)}")
        return APIResponse.error(
            message=f"测试失败: {str(e)}",
            error_code=ErrorCode.SERVICE_UNAVAILABLE,
            data={
                "valid": False,
                "service": service,
                "test_time": datetime.now().isoformat()
            }
        ).to_dict()


@router.delete("/{service}")
async def delete_api_config(
    service: str,
    config_manager: ConfigManager = Depends(get_config_manager)
):
    """
    删除API配置
    
    - **service**: 服务名称
    """
    try:
        # 验证服务名称
        if service not in SUPPORTED_SERVICES:
            return APIResponse.error(
                message=f"不支持的服务: {service}",
                error_code=ErrorCode.SERVICE_NOT_FOUND
            ).to_dict()
        
        success = await config_manager.update_api_config(service, {})
        
        if success:
            return APIResponse.success(
                message=f"{service} API配置已删除"
            ).to_dict()
        else:
            return APIResponse.error(
                message="配置删除失败",
                error_code=ErrorCode.CONFIG_DELETE_FAILED
            ).to_dict()
            
    except Exception as e:
        logger.error(f"删除API配置失败: {str(e)}")
        return APIResponse.error(
            message=f"删除配置失败: {str(e)}",
            error_code=ErrorCode.INTERNAL_ERROR
        ).to_dict()


@router.get("")
async def list_api_configs(
    config_manager: ConfigManager = Depends(get_config_manager)
):
    """获取所有API配置状态"""
    try:
        # 获取当前用户ID
        user_id = None
        try:
            from backend.middleware.no_auth_middleware import get_current_user
            default_user = get_current_user()
            user_id = default_user.get("id")
        except:
            pass
        
        services = ["juhe", "jina", "dify"]
        configs = []
        
        for service in services:
            config = await config_manager.get_api_config(service, user_id=user_id)
            
            configs.append({
                "service": service,
                "configured": bool(config and config.get("api_key")),
                "enabled": config.get("enabled", False) if config else False
            })
        
        return APIResponse.success(
            message="获取配置列表成功",
            data=configs
        ).to_dict()
        
    except Exception as e:
        logger.error(f"获取API配置列表失败: {str(e)}")
        return APIResponse.error(
            message=f"获取配置列表失败: {str(e)}",
            error_code=ErrorCode.INTERNAL_ERROR
        ).to_dict()
