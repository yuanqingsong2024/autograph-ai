"""
API密钥管理路由
"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List
import logging

from backend.services.api_key_manager import get_api_key_manager
from backend.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/v1/keys", tags=["api-keys"])
security = HTTPBearer()
logger = logging.getLogger(__name__)


# Pydantic 模型
class SaveAPIKeyRequest(BaseModel):
    provider: str  # qwen, wenxin, zhipu
    key_name: str
    api_key: str
    secret_key: Optional[str] = None
    is_default: bool = False


class SetDefaultKeyRequest(BaseModel):
    key_id: int


# 依赖注入
# 认证依赖通过 JWT Token 获取当前用户，已移除硬编码 user_id=1 的安全漏洞

@router.post("/save")
async def save_api_key(
    request: SaveAPIKeyRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    保存API密钥
    
    - **provider**: 提供商（qwen, wenxin, zhipu）
    - **key_name**: 密钥名称
    - **api_key**: API密钥
    - **secret_key**: Secret密钥（文心一言需要）
    - **is_default**: 是否设为默认
    """
    try:
        manager = get_api_key_manager()
        
        result = await manager.save_api_key(
            user_id=current_user["id"],
            provider=request.provider,
            key_name=request.key_name,
            api_key=request.api_key,
            secret_key=request.secret_key,
            is_default=request.is_default
        )
        
        return {
            "success": True,
            "data": result,
            "message": "API密钥保存成功"
        }
    except Exception:
        logger.exception("保存 API 密钥失败: user_id=%s", current_user.get("id"))
        raise HTTPException(status_code=500, detail="保存密钥失败")


@router.get("/list")
async def list_api_keys(
    provider: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户的API密钥列表
    
    - **provider**: 提供商（可选，不指定则返回所有）
    """
    try:
        manager = get_api_key_manager()
        
        keys = await manager.list_api_keys(
            user_id=current_user["id"],
            provider=provider
        )
        
        return {
            "success": True,
            "data": {
                "keys": keys,
                "total": len(keys)
            }
        }
    except Exception:
        logger.exception("获取 API 密钥列表失败: user_id=%s", current_user.get("id"))
        raise HTTPException(status_code=500, detail="获取密钥列表失败")


@router.get("/{key_id}")
async def get_api_key(
    key_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    获取指定的API密钥详情（不返回实际密钥值）
    
    - **key_id**: 密钥ID
    """
    try:
        manager = get_api_key_manager()
        
        # 按当前用户和密钥 ID 查询；列表接口只返回脱敏元数据
        keys = await manager.list_api_keys(user_id=current_user["id"])
        key_info = next((key for key in keys if key["id"] == key_id), None)

        if not key_info:
            raise HTTPException(status_code=404, detail="密钥不存在")

        return {
            "success": True,
            "data": key_info
        }
    except HTTPException:
        raise
    except Exception:
        logger.exception("获取 API 密钥失败: key_id=%s, user_id=%s", key_id, current_user.get("id"))
        raise HTTPException(status_code=500, detail="获取密钥失败")


@router.delete("/{key_id}")
async def delete_api_key(
    key_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    删除API密钥
    
    - **key_id**: 密钥ID
    """
    try:
        manager = get_api_key_manager()
        
        success = await manager.delete_api_key(
            user_id=current_user["id"],
            key_id=key_id
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="密钥不存在")
        
        return {
            "success": True,
            "message": "密钥删除成功"
        }
    except HTTPException:
        raise
    except Exception:
        logger.exception("删除 API 密钥失败: key_id=%s, user_id=%s", key_id, current_user.get("id"))
        raise HTTPException(status_code=500, detail="删除密钥失败")


@router.post("/set-default")
async def set_default_key(
    request: SetDefaultKeyRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    设置默认密钥
    
    - **key_id**: 密钥ID
    """
    try:
        manager = get_api_key_manager()
        
        success = await manager.set_default_key(
            user_id=current_user["id"],
            key_id=request.key_id
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="密钥不存在")
        
        return {
            "success": True,
            "message": "默认密钥设置成功"
        }
    except HTTPException:
        raise
    except Exception:
        logger.exception("设置默认 API 密钥失败: key_id=%s, user_id=%s", request.key_id, current_user.get("id"))
        raise HTTPException(status_code=500, detail="设置默认密钥失败")


@router.get("/providers/list")
async def get_providers(current_user: dict = Depends(get_current_user)):
    """获取支持的提供商列表"""
    providers = [
        {
            "name": "qwen",
            "display_name": "通义千问",
            "requires_secret": False,
            "description": "阿里云DashScope平台"
        },
        {
            "name": "wenxin",
            "display_name": "文心一言",
            "requires_secret": True,
            "description": "百度千帆大模型平台"
        },
        {
            "name": "zhipu",
            "display_name": "智谱AI",
            "requires_secret": False,
            "description": "智谱开放平台"
        }
    ]
    
    return {
        "success": True,
        "data": {
            "providers": providers,
            "total": len(providers)
        }
    }
