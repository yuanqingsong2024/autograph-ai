"""
API密钥管理路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List

from services.api_key_manager import get_api_key_manager

router = APIRouter(prefix="/api/keys", tags=["api-keys"])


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
def get_current_user_id() -> int:
    # 临时返回固定用户ID（实际应该从JWT token获取）
    return 1


@router.post("/save")
async def save_api_key(
    request: SaveAPIKeyRequest,
    user_id: int = Depends(get_current_user_id)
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
            user_id=user_id,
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
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")


@router.get("/list")
async def list_api_keys(
    provider: Optional[str] = None,
    user_id: int = Depends(get_current_user_id)
):
    """
    获取用户的API密钥列表
    
    - **provider**: 提供商（可选，不指定则返回所有）
    """
    try:
        manager = get_api_key_manager()
        
        keys = await manager.list_api_keys(
            user_id=user_id,
            provider=provider
        )
        
        return {
            "success": True,
            "data": {
                "keys": keys,
                "total": len(keys)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取列表失败: {str(e)}")


@router.get("/{key_id}")
async def get_api_key(
    key_id: int,
    user_id: int = Depends(get_current_user_id)
):
    """
    获取指定的API密钥详情（不返回实际密钥值）
    
    - **key_id**: 密钥ID
    """
    try:
        manager = get_api_key_manager()
        
        # 获取密钥信息（不包含实际密钥）
        keys = await manager.list_api_keys(user_id=user_id)
        key_info = next((k for k in keys if k['id'] == key_id), None)
        
        if not key_info:
            raise HTTPException(status_code=404, detail="密钥不存在")
        
        return {
            "success": True,
            "data": key_info
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.delete("/{key_id}")
async def delete_api_key(
    key_id: int,
    user_id: int = Depends(get_current_user_id)
):
    """
    删除API密钥
    
    - **key_id**: 密钥ID
    """
    try:
        manager = get_api_key_manager()
        
        success = await manager.delete_api_key(
            user_id=user_id,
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
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.post("/set-default")
async def set_default_key(
    request: SetDefaultKeyRequest,
    user_id: int = Depends(get_current_user_id)
):
    """
    设置默认密钥
    
    - **key_id**: 密钥ID
    """
    try:
        manager = get_api_key_manager()
        
        success = await manager.set_default_key(
            user_id=user_id,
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
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设置失败: {str(e)}")


@router.get("/providers/list")
async def get_providers():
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
