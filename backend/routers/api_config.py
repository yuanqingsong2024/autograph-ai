"""
API配置管理路由
管理数据采集系统的API密钥和配置
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
import logging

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
        config = await config_manager.get_api_config(service)
        
        if not config:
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
            "api_key_masked": config.get("api_key", "")[:8] + "****" if config.get("api_key") else None,
            "base_url": config.get("base_url"),
            "agent_id": config.get("agent_id")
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
        # 构建配置数据
        config_data = {
            "api_key": request.api_key
        }
        
        if request.api_secret:
            config_data["api_secret"] = request.api_secret
        
        if request.agent_id:
            config_data["agent_id"] = request.agent_id
        
        if request.base_url:
            config_data["base_url"] = request.base_url
        
        # 保存配置
        success = await config_manager.update_api_config(request.service, config_data)
        
        if success:
            return {
                "status": "success",
                "message": f"{request.service} API配置保存成功"
            }
        else:
            raise HTTPException(status_code=500, detail="配置保存失败")
            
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
            "status": "success" if result.is_valid else "error",
            "message": result.message,
            "data": {
                "valid": result.is_valid,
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
        services = ["juhe", "jina", "dify"]
        configs = []
        
        for service in services:
            config = await config_manager.get_api_config(service)
            
            configs.append({
                "service": service,
                "configured": bool(config and config.get("api_key")),
                "api_key_masked": config.get("api_key", "")[:8] + "****" if config and config.get("api_key") else None
            })
        
        return {
            "status": "success",
            "data": configs
        }
        
    except Exception as e:
        logger.error(f"获取API配置列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
