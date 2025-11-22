"""
API配置管理路由
管理数据采集系统的API密钥和配置
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
import logging
from datetime import datetime

from backend.services.config_manager import ConfigManager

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


class APIConfigRequest(BaseModel):
    """API配置请求"""
    service: str = Field(..., description="服务名称: juhe/jina/dify")
    api_key: str = Field(..., description="API密钥")
    api_secret: Optional[str] = Field(None, description="API密钥（可选）")
    agent_id: Optional[str] = Field(None, description="智能体ID（Dify专用）")
    base_url: Optional[str] = Field(None, description="API基础URL（可选）")


class APIConfigTestRequest(BaseModel):
    """API配置测试请求"""
    service: str = Field(..., description="服务名称")
    api_key: str = Field(..., description="API密钥")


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
    
    return {
        "status": "success",
        "data": services
    }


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
            return {
                "status": "success",
                "data": {
                    "service": service,
                    "configured": False,
                    "message": "未配置"
                }
            }
        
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
        
        return {
            "status": "success",
            "data": safe_config
        }
        
    except Exception as e:
        logger.error(f"获取API配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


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
            raise HTTPException(status_code=401, detail="未授权：无法获取用户信息")
        
        # Jina Reader 特殊处理：允许空密钥（使用免费版）
        if request.service in ["jina", "jina_reader"]:
            # Jina Reader 可以保存空配置
            config_data = {
                "api_key": request.api_key if request.api_key else "",  # 允许空字符串
                "enabled": True  # 保存时自动启用
            }
        else:
            # 其他服务必须提供API密钥
            if not request.api_key:
                raise HTTPException(status_code=400, detail="API密钥不能为空")
            
            # 构建配置数据
            config_data = {
                "api_key": request.api_key,
                "enabled": True  # 保存时自动启用
            }
        
        if request.api_secret:
            config_data["api_secret"] = request.api_secret
        
        if request.agent_id:
            config_data["agent_id"] = request.agent_id
        
        if request.base_url:
            config_data["base_url"] = request.base_url
        
        # 保存配置
        success = await config_manager.update_api_config(request.service, config_data, user_id=user_id)
        
        if success:
            return {
                "status": "success",
                "message": f"{request.service} API配置保存成功"
            }
        else:
            raise HTTPException(status_code=500, detail="配置保存失败")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存API配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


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
        # 临时保存配置用于测试
        temp_config = {"api_key": request.api_key}
        
        # 验证API密钥
        result = await config_manager.validate_api_key(request.service, request.api_key)
        
        return {
            "status": "success" if result.valid else "error",
            "message": result.message,
            "data": {
                "valid": result.valid,
                "service": request.service
            }
        }
        
    except Exception as e:
        logger.error(f"测试API配置失败: {str(e)}")
        return {
            "status": "error",
            "message": f"测试失败: {str(e)}",
            "data": {
                "valid": False,
                "service": request.service
            }
        }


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
        # 获取当前用户ID
        user_id = None
        try:
            from backend.middleware.no_auth_middleware import get_current_user
            default_user = get_current_user()
            user_id = default_user.get("id")
        except:
            pass
        
        if not user_id:
            raise HTTPException(status_code=401, detail="未授权：无法获取用户信息")
        
        # 从数据库读取真实API配置
        config = await config_manager.get_api_config(service, user_id=user_id)
        
        if not config or not config.get("api_key"):
            return {
                "status": "error",
                "message": f"{service} 服务未配置API密钥",
                "data": {
                    "valid": False,
                    "service": service,
                    "test_time": datetime.now().isoformat()
                }
            }
        
        # 使用真实密钥验证
        api_key = config.get("api_key")
        result = await config_manager.validate_api_key(service, api_key)
        
        return {
            "status": "success" if result.valid else "error",
            "message": result.message,
            "data": {
                "valid": result.valid,
                "service": service,
                "test_time": datetime.now().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"测试已保存的API配置失败: {str(e)}")
        return {
            "status": "error",
            "message": f"测试失败: {str(e)}",
            "data": {
                "valid": False,
                "service": service,
                "test_time": datetime.now().isoformat()
            }
        }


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
        success = await config_manager.update_api_config(service, {})
        
        if success:
            return {
                "status": "success",
                "message": f"{service} API配置已删除"
            }
        else:
            raise HTTPException(status_code=500, detail="配置删除失败")
            
    except Exception as e:
        logger.error(f"删除API配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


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
        
        return {
            "status": "success",
            "data": configs
        }
        
    except Exception as e:
        logger.error(f"获取API配置列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
