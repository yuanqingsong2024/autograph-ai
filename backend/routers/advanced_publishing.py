"""
高级发布功能 API
包含查封规避、调度发布、发布历史等功能
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from backend.middleware.auth_middleware import get_current_user
from backend.models.schemas import BaseResponse
from backend.services.ban_avoidance import (
    get_ban_avoidance_service,
    PlatformType,
    RiskLevel,
)
from backend.services.publish_scheduler import (
    get_publish_scheduler,
    PublishStatus,
    ScheduleStatus,
)


router = APIRouter(prefix="/api/v1/publishing", tags=["高级发布"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class RiskCheckRequest(BaseModel):
    """风险检测请求"""
    content: str
    platform: str  # weibo, zhihu, xiaohongshu, douyin, wechat


class RiskCheckResponse(BaseModel):
    """风险检测响应"""
    risk_level: str
    score: int
    issues: List[str]
    suggestions: List[str]


class AvoidanceRequest(BaseModel):
    """规避处理请求"""
    content: str
    platform: str


class AvoidanceResponse(BaseModel):
    """规避处理响应"""
    modified_content: str
    applied_strategies: List[str]


class ScheduleRequest(BaseModel):
    """调度发布请求"""
    platform: str
    content: str
    title: Optional[str] = None
    scheduled_time: Optional[datetime] = None


class BatchScheduleRequest(BaseModel):
    """批量调度请求"""
    name: str = "批量发布"
    tasks: List[ScheduleRequest]


class PublishHistoryResponse(BaseModel):
    """发布历史响应"""
    history: List[dict]


# =============================================================================
# 查封规避端点
# =============================================================================

@router.get("/platforms")
async def get_platform_limits():
    """获取平台限制信息"""
    service = get_ban_avoidance_service()
    return {
        "platforms": [
            {
                "value": p.value,
                "label": p.value,
                "daily_limit": limits["daily_limit"],
                "hourly_limit": limits["hourly_limit"],
                "min_interval_minutes": limits["min_interval_minutes"],
            }
            for p, limits in service.platform_limits.items()
        ]
    }


@router.post("/risk-check", response_model=BaseResponse)
async def check_content_risk(
    request: RiskCheckRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    检测内容风险
    
    分析内容是否存在敏感词、AI 生成痕迹、重复度等问题，
    评估发布风险等级并提供规避建议。
    """
    try:
        platform = PlatformType(request.platform)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {request.platform}")
    
    service = get_ban_avoidance_service()
    result = service.check_risk(request.content, platform)
    
    return BaseResponse(
        message="风险检测完成",
        data={
            "risk_level": result.risk_level.value,
            "score": result.score,
            "issues": result.issues,
            "suggestions": result.suggestions,
        }
    )


@router.post("/apply-avoidance", response_model=BaseResponse)
async def apply_avoidance_strategies(
    request: AvoidanceRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    应用规避策略
    
    自动处理内容中的敏感词、链接等问题，
    生成更安全的发布内容。
    """
    try:
        platform = PlatformType(request.platform)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {request.platform}")
    
    service = get_ban_avoidance_service()
    modified_content, strategies = service.apply_avoidance(request.content, platform)
    
    return BaseResponse(
        message="规避策略应用完成",
        data={
            "modified_content": modified_content,
            "applied_strategies": strategies,
        }
    )


@router.get("/schedule-recommendation", response_model=BaseResponse)
async def get_schedule_recommendation(
    platform: str,
    count: int = 5,
    current_user: dict = Depends(get_current_user)
):
    """
    获取发布排期建议
    
    根据平台限制生成安全的发布时间推荐。
    """
    try:
        p = PlatformType(platform)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")
    
    service = get_ban_avoidance_service()
    schedule = service.get_posting_schedule(p, count)
    
    return BaseResponse(
        message="排期建议生成成功",
        data={
            "schedule": [t.isoformat() for t in schedule],
            "platform": platform,
            "count": count,
        }
    )


# =============================================================================
# 调度发布端点
# =============================================================================

@router.post("/schedule", response_model=BaseResponse)
async def schedule_publish(
    request: ScheduleRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    调度单个发布任务
    
    - **platform**: 目标平台
    - **content**: 发布内容
    - **title**: 标题（可选）
    - **scheduled_time**: 计划发布时间（可选，不填则立即发布）
    """
    try:
        p = PlatformType(request.platform)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {request.platform}")
    
    scheduler = get_publish_scheduler()
    task_id = await scheduler.schedule_single(
        platform=request.platform,
        content=request.content,
        title=request.title,
        scheduled_time=request.scheduled_time
    )
    
    return BaseResponse(
        message="发布任务已创建",
        data={"task_id": task_id}
    )


@router.post("/schedule-batch", response_model=BaseResponse)
async def schedule_batch_publish(
    request: BatchScheduleRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    批量调度发布任务
    
    一次提交多个平台的发布任务，系统会自动
    根据各平台限制安排发布时间。
    """
    # 验证平台
    for task in request.tasks:
        try:
            PlatformType(task.platform)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"不支持的平台: {task.platform}")
    
    scheduler = get_publish_scheduler()
    tasks_data = [
        {
            "platform": t.platform,
            "content": t.content,
            "title": t.title,
            "scheduled_time": t.scheduled_time
        }
        for t in request.tasks
    ]
    job_id = await scheduler.schedule_batch(tasks_data, request.name)
    
    return BaseResponse(
        message="批量发布任务已创建",
        data={"job_id": job_id, "task_count": len(request.tasks)}
    )


@router.get("/status/{task_id}", response_model=BaseResponse)
async def get_task_status(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """获取任务状态"""
    scheduler = get_publish_scheduler()
    status = scheduler.get_task_status(task_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return BaseResponse(message="获取成功", data=status)


@router.get("/job/{job_id}", response_model=BaseResponse)
async def get_job_status(
    job_id: str,
    current_user: dict = Depends(get_current_user)
):
    """获取任务组状态"""
    scheduler = get_publish_scheduler()
    status = scheduler.get_job_status(job_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="任务组不存在")
    
    return BaseResponse(message="获取成功", data=status)


@router.delete("/cancel/{task_id}", response_model=BaseResponse)
async def cancel_task(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """取消发布任务"""
    scheduler = get_publish_scheduler()
    success = scheduler.cancel_task(task_id)
    
    if not success:
        raise HTTPException(status_code=400, detail="无法取消任务（可能已完成或不存在）")
    
    return BaseResponse(message="任务已取消")


@router.delete("/cancel-job/{job_id}", response_model=BaseResponse)
async def cancel_job(
    job_id: str,
    current_user: dict = Depends(get_current_user)
):
    """取消任务组"""
    scheduler = get_publish_scheduler()
    success = scheduler.cancel_job(job_id)
    
    if not success:
        raise HTTPException(status_code=400, detail="无法取消任务组")
    
    return BaseResponse(message="任务组已取消")


@router.get("/history", response_model=BaseResponse)
async def get_publish_history(
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    """获取发布历史"""
    scheduler = get_publish_scheduler()
    history = scheduler.list_history(limit)
    
    return BaseResponse(message="获取成功", data={"history": history})


@router.get("/pending", response_model=BaseResponse)
async def get_pending_tasks(
    current_user: dict = Depends(get_current_user)
):
    """获取待执行任务列表"""
    scheduler = get_publish_scheduler()
    pending = scheduler.list_pending_tasks()
    
    return BaseResponse(message="获取成功", data={"pending": pending})
