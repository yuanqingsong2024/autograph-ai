"""
批量发布 API 路由

提供内容批量发布到多个平台的功能。
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from backend.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/v1/batch-publish", tags=["批量发布"])


class BatchPublishOptions(BaseModel):
    publish_draft: bool = True
    scheduled_time: Optional[str] = None
    adaptive_content: bool = True


class BatchPublishRequest(BaseModel):
    content_id: Optional[int] = None
    title: str = Field(..., min_length=1, description="内容标题")
    content: str = Field(..., min_length=1, description="内容正文")
    summary: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    platforms: list[str] = Field(..., min_length=1, description="目标平台列表")
    options: Optional[BatchPublishOptions] = None


class PlatformPublishResult(BaseModel):
    platform: str
    success: bool
    post_id: Optional[str] = None
    url: Optional[str] = None
    error: Optional[str] = None


class BatchPublishResponse(BaseModel):
    batch_id: str
    status: str
    total: int
    success_count: int
    failed_count: int
    results: list[PlatformPublishResult]
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    errors: list[str] = []


class ContentPreview(BaseModel):
    platform: str
    title: str
    content: str
    warnings: list[str] = []


@router.post("/publish", response_model=dict)
async def batch_publish(
    request: BatchPublishRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    批量发布内容到多个平台
    
    - content_id: 内容ID（可选，用于关联已有内容）
    - title: 内容标题
    - content: 内容正文
    - platforms: 目标平台列表 ["wechat", "weibo", "xiaohongshu"]
    - options: 发布选项
    """
    try:
        from backend.services.batch_publish_service import (
            BatchPublishService,
            BatchOptions
        )
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        from datetime import datetime
        
        # 获取用户平台配置
        config_service = SQLitePlatformConfigService()
        configs = config_service.get_user_platform_configs(current_user["id"])
        platform_configs = configs.get("platforms", {})
        
        # 构建内容数据
        content = {
            "title": request.title,
            "content": request.content,
            "summary": request.summary,
            "tags": request.tags,
            "image_urls": request.image_urls
        }
        
        # 构建发布选项
        options = None
        if request.options:
            options = BatchOptions(
                publish_draft=request.options.publish_draft,
                scheduled_time=datetime.fromisoformat(request.options.scheduled_time) if request.options.scheduled_time else None,
                adaptive_content=request.options.adaptive_content
            )
        
        # 执行批量发布
        service = BatchPublishService()
        result = await service.publish_batch(
            content=content,
            platforms=request.platforms,
            platform_configs=platform_configs,
            options=options
        )
        
        # QA R2 BUG-020: 顶层 success 与批次状态一致（整批失败时为 False）
        return {
            "success": result.status.value != "failed",
            "data": BatchPublishResponse(
                batch_id=result.batch_id,
                status=result.status.value,
                total=result.total,
                success_count=result.success_count,
                failed_count=result.failed_count,
                results=[
                    PlatformPublishResult(
                        platform=r.platform,
                        success=r.success,
                        post_id=r.post_id,
                        url=r.url,
                        error=r.error
                    ) for r in result.results
                ],
                started_at=result.started_at.isoformat() if result.started_at else None,
                completed_at=result.completed_at.isoformat() if result.completed_at else None,
                errors=result.errors
            ).model_dump()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量发布失败: {str(e)}")


class PreviewRequest(BaseModel):
    title: str = Field(..., min_length=1, description="内容标题")
    content: str = Field(..., min_length=1, description="内容正文")
    summary: Optional[str] = None
    platforms: list[str] = Field(..., min_length=1, description="目标平台列表")


@router.post("/preview", response_model=dict)
async def preview_adapted_content(
    request: PreviewRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    预览各平台适配后的内容
    
    用于发布前查看内容在各平台的显示效果。
    """
    try:
        from backend.services.batch_publish_service import BatchPublishService
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        # 获取配置
        config_service = SQLitePlatformConfigService()
        configs = config_service.get_user_platform_configs(current_user["id"])
        platform_configs = configs.get("platforms", {})
        
        # 预览
        service = BatchPublishService()
        results = await service.preview_adapted_content(
            content={"title": request.title, "content": request.content, "summary": request.summary},
            platforms=request.platforms,
            platform_configs=platform_configs
        )
        
        return {
            "success": True,
            "data": {
                "previews": [
                    ContentPreview(
                        platform=platform,
                        title=data.get("title", ""),
                        content=data.get("content", ""),
                        warnings=data.get("warnings", [])
                    ).model_dump() for platform, data in results.items()
                ]
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"预览失败: {str(e)}")


@router.get("/platforms", response_model=dict)
async def get_publish_platforms(
    current_user: dict = Depends(get_current_user)
):
    """
    获取支持的发布平台及配置状态
    """
    try:
        from backend.services.publishers.publisher_factory import PublisherFactory
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        # 获取用户配置
        config_service = SQLitePlatformConfigService()
        configs = config_service.get_user_platform_configs(current_user["id"])
        platform_configs = configs.get("platforms", {})
        
        # 获取支持的平台
        supported = PublisherFactory.get_supported_platforms()
        
        platforms = []
        for platform in supported:
            config = platform_configs.get(platform, {})
            platforms.append({
                "id": platform,
                "name": _get_platform_name(platform),
                "configured": config.get("configured", False),
                "limits": _get_platform_limits(platform)
            })
        
        return {
            "success": True,
            "data": {"platforms": platforms}
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取平台列表失败: {str(e)}")


def _get_platform_name(platform: str) -> str:
    """获取平台显示名称"""
    names = {
        "wechat": "微信公众号",
        "weibo": "微博",
        "xiaohongshu": "小红书",
        "toutiao": "今日头条",
    }
    return names.get(platform, platform)


def _get_platform_limits(platform: str) -> dict:
    """获取平台限制"""
    from backend.services.publishers.content_adapter import ContentAdapter
    
    adapter = ContentAdapter()
    # get_platform_info 返回 dict，不需要 asdict
    return adapter.get_platform_info(platform)


@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "batch-publish"}
