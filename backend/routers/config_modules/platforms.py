"""
平台配置模块
管理各平台的账户配置
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
import logging

from backend.models.schemas import BaseResponse
from backend.middleware.no_auth_middleware import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/platform", response_model=BaseResponse)
@router.get("/getPlatformConfig", response_model=BaseResponse)  # 前端期望的路径
async def get_platform_config(current_user: dict = Depends(get_current_user)):
    """获取平台配置"""
    try:
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        platform_service = SQLitePlatformConfigService()
        config_data = platform_service.get_user_platform_configs(current_user["id"])
        
        return BaseResponse(
            message="获取平台配置成功",
            data=config_data
        )
        
    except Exception as e:
        logger.error(f"专门的平台配置路由异常: {e}")
        raise HTTPException(status_code=500, detail=f"获取平台配置失败: {str(e)}")

@router.post("/platform", response_model=BaseResponse)
async def save_platform_config(
    config_data: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """保存平台配置"""
    try:
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        platform_service = SQLitePlatformConfigService()
        results = []
        
        # 遍历每个平台的配置
        for platform_key, platform_config in config_data.items():
            if platform_key in ["platforms", "summary"]:
                continue
                
            try:
                result = platform_service.save_platform_config(
                    current_user["id"], platform_key, platform_config
                )
                results.append(result)
            except Exception as e:
                results.append({
                    "platform": platform_key,
                    "success": False,
                    "error": str(e)
                })
        
        success_count = sum(1 for r in results if r.get("success", True))
        
        return BaseResponse(
            message=f"平台配置保存完成，成功: {success_count}/{len(results)}",
            data={
                "results": results,
                "success_count": success_count,
                "total_count": len(results)
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存平台配置失败: {str(e)}")
