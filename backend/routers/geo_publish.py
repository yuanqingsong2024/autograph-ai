"""
GEO 发布 API 路由

提供统一的内容生成、采样和发布端点。
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/v1/geo-publish", tags=["GEO 发布"])


class PublishRequest(BaseModel):
    content: str
    title: str
    platform: str = "wechat"
    metadata: Optional[dict] = None


class PublishResponse(BaseModel):
    success: bool
    post_id: Optional[str]
    url: Optional[str]
    platform: str


@router.post("/publish", response_model=BaseModel)
async def publish_content(
    request: PublishRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    发布内容到平台
    
    - content: 内容文本
    - title: 内容标题
    - platform: 目标平台（wechat/weibo/xiaohongshu）
    """
    try:
        # 导入发布服务
        from backend.services.publishers.publisher_factory import PublisherFactory
        
        publisher = PublisherFactory.get_publisher(request.platform)
        if publisher is None:
            return {
                "success": False,
                "error": f"平台 {request.platform} 暂不支持"
            }
        
        # 构建内容数据
        content_data = {
            "title": request.title,
            "content": request.content
        }
        
        # 获取平台配置
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        config_service = SQLitePlatformConfigService()
        configs = config_service.get_user_platform_configs(current_user["id"])
        platform_config = configs.get("platforms", {}).get(request.platform, {})
        
        if not platform_config.get("configured"):
            return {
                "success": False,
                "error": f"平台 {request.platform} 未配置"
            }
        
        # 发布
        result = await publisher.publish(
            content_data=content_data,
            platform_config=platform_config
        )
        
        return {
            "success": result.get("success", False),
            "post_id": result.get("post_id"),
            "url": result.get("url"),
            "platform": request.platform,
            "error": result.get("error")
        }
        
    except ImportError as e:
        raise HTTPException(status_code=500, detail=f"发布模块未安装: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"发布失败: {str(e)}")


@router.get("/platforms")
async def get_supported_platforms(
    current_user: dict = Depends(get_current_user)
):
    """获取支持的发布平台列表"""
    return {
        "success": True,
        "data": {
            "platforms": [
                {"id": "wechat", "name": "微信公众号", "status": "supported"},
                {"id": "weibo", "name": "微博", "status": "supported"},
                {"id": "xiaohongshu", "name": "小红书", "status": "supported"},
                {"id": "toutiao", "name": "今日头条", "status": "planned"},
            ]
        }
    }


@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {"status": "ok", "service": "geo-publish"}
