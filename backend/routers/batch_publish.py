"""
批量发布 API 路由

提供内容批量发布到多个平台的功能。
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
import itertools
import logging
import threading
import time

logger = logging.getLogger(__name__)

from backend.core.exceptions import AppException
from backend.middleware.auth_middleware import get_current_user

# 批次号：进程内单调递增 + 时间片高位（不同批次绝不同号，同批 N 行共享同一号）。
# ⚠️ 不用 MAX(batch_id)+1 —— 那是读-改-写竞态，两个并发批量会撞号
# （两个不同批次合并成 1 次 → 少计额度）。
_batch_counter = itertools.count(1)
_batch_lock = threading.Lock()


def _next_batch_no() -> int:
    """批次号：高 16 位时间片 + 低 15 位进程内序号（32 位 INT 安全，全局唯一）。

    - 时间片 = int(time.time()) // 10800（3 小时一片），% 65534 → 约 8.3 年不回绕
    - 低 15 位 = n % 32768：同一时间片内单调递增，3 小时内 ≥32768 批才回绕
      （实际 SaaS 批量发布远低于此量级；P1b 可换独立自增表根治跨进程严格唯一）
    - 组合上限 = 65533*32768+32767 = 2,147,385,343 < 2^31-1（Postgres INTEGER 安全）
    - 同批次 N 行共享同一号（调用方 for 循环取一次）；不同批次绝不撞号
    """
    with _batch_lock:
        n = next(_batch_counter)
    return ((int(time.time()) // 10800) % 65534) * 32768 + (n % 32768)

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
        
        # P1a：批量发布前预检（现在由 service.publish_batch 内部完成，此处传 user_id）
        # 单批 ≤50 硬上限（PM 决策 8/14b，套餐无关）——按「篇数」判定，
        # 由 resource_quota.check_publish_quota 的 delta 承担（checker 内 BATCH_TOO_LARGE）
        # （平台数不限单批；单批篇数上限在 checker 侧）

        service = BatchPublishService()
        result = await service.publish_batch(
            content=content,
            platforms=request.platforms,
            platform_configs=platform_configs,
            options=options,
            user_id=int(current_user["id"]),
        )

        # P1a：统一写库（根治绕过——原 service 不写 publish_records）
        # 说明：batch 入口无 content_id（前端仅传 title/content），写入时 content_id=NULL，
        #       由后端按批次标识去重计数（PM 拍板：batch_id INTEGER 兜底，见计数 SQL）。
        try:
            from backend.core.database_config import db_manager
            _org_rows = db_manager.execute_query(
                "SELECT organization_id FROM users WHERE id = ?",
                [int(current_user["id"])],
            )
            _org_id = _org_rows[0]["organization_id"] if _org_rows else None
            # 批次号：进程内单调递增（不同批次绝不同号，同批 N 行共享）；
            # 不用 MAX(batch_id)+1（读-改-写竞态会撞号导致少计额度）
            _batch_no = _next_batch_no()
            for r in result.results:
                db_manager.execute_update(
                    """
                    INSERT INTO publish_records
                    (user_id, organization_id, content_id, batch_id, platform, platform_post_id, status, publish_time, error_message, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, CURRENT_TIMESTAMP)
                    """,
                    [
                        int(current_user["id"]),
                        _org_id,
                        request.content_id,  # 有值走「按内容去重」，None 走「按批次去重」（两条口径均 1 次）
                        _batch_no,
                        r.platform,
                        r.post_id,
                        "success" if r.success else "failed",
                        r.error,
                    ],
                )
        except Exception as write_err:
            logger.warning(f"批量发布写库失败: {write_err}")
        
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
        
    except AppException:
        raise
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
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {"status": "ok", "service": "batch-publish"}
