"""
定时审计 API 路由

提供定时自动执行网站审计的功能。
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from backend.services.scheduled_audit_service import ScheduledAuditService
except ImportError:
    from services.scheduled_audit_service import ScheduledAuditService

router = APIRouter(prefix="/api/v1/scheduled-audits", tags=["定时审计"])


# =============================================================================
# 请求/响应模型
# =============================================================================

class CreateScheduledAuditRequest(BaseModel):
    """创建定时审计请求"""
    name: str = Field(..., description="任务名称", min_length=1, max_length=200)
    url: str = Field(..., description="网站 URL")
    max_pages: int = Field(default=50, ge=1, le=500, description="最大页面数")
    schedule_type: str = Field(default="daily", pattern="^(daily|weekly|monthly)$", description="调度类型")


class UpdateScheduledAuditRequest(BaseModel):
    """更新定时审计请求"""
    name: Optional[str] = Field(None, description="任务名称")
    max_pages: Optional[int] = Field(None, ge=1, le=500, description="最大页面数")
    schedule_type: Optional[str] = Field(None, pattern="^(daily|weekly|monthly)$", description="调度类型")
    is_active: Optional[bool] = Field(None, description="是否启用")


# =============================================================================
# API 端点
# =============================================================================

@router.post("/", response_model=dict)
async def create_scheduled_audit(
    request: CreateScheduledAuditRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    创建定时审计任务

    - **name**: 任务名称
    - **url**: 网站 URL
    - **max_pages**: 最大页面数（默认 50）
    - **schedule_type**: 调度类型（daily/weekly/monthly）
    """
    try:
        service = ScheduledAuditService()
        task = await service.create_scheduled_audit(
            user_id=current_user["id"],
            url=request.url,
            name=request.name,
            max_pages=request.max_pages,
            schedule_type=request.schedule_type
        )

        return {
            "success": True,
            "data": {
                "id": task.id,
                "name": task.name,
                "url": task.url,
                "domain": task.domain,
                "schedule_type": task.schedule_type,
                "max_pages": task.max_pages,
                "is_active": task.is_active,
                "next_run_at": task.next_run_at.isoformat() if task.next_run_at else None,
                "created_at": task.created_at.isoformat() if task.created_at else None,
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建定时任务失败: {str(e)}")


@router.get("/", response_model=dict)
async def list_scheduled_audits(
    is_active: Optional[bool] = Query(None, description="筛选启用状态"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取定时审计任务列表
    """
    try:
        service = ScheduledAuditService()
        tasks = await service.list_scheduled_audits(
            user_id=current_user["id"],
            is_active=is_active
        )

        return {
            "success": True,
            "data": {
                "tasks": [
                    {
                        "id": task.id,
                        "name": task.name,
                        "url": task.url,
                        "domain": task.domain,
                        "schedule_type": task.schedule_type,
                        "max_pages": task.max_pages,
                        "is_active": task.is_active,
                        "last_run_at": task.last_run_at.isoformat() if task.last_run_at else None,
                        "next_run_at": task.next_run_at.isoformat() if task.next_run_at else None,
                        "run_count": task.run_count,
                    }
                    for task in tasks
                ],
                "total": len(tasks)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取任务列表失败: {str(e)}")


@router.get("/{task_id}", response_model=dict)
async def get_scheduled_audit(
    task_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    获取定时审计任务详情
    """
    try:
        service = ScheduledAuditService()
        task = await service.get_scheduled_audit(
            task_id=task_id,
            user_id=current_user["id"]
        )

        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")

        return {
            "success": True,
            "data": {
                "id": task.id,
                "name": task.name,
                "url": task.url,
                "domain": task.domain,
                "schedule_type": task.schedule_type,
                "max_pages": task.max_pages,
                "is_active": task.is_active,
                "last_run_at": task.last_run_at.isoformat() if task.last_run_at else None,
                "next_run_at": task.next_run_at.isoformat() if task.next_run_at else None,
                "run_count": task.run_count,
                "created_at": task.created_at.isoformat() if task.created_at else None,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取任务详情失败: {str(e)}")


@router.put("/{task_id}", response_model=dict)
async def update_scheduled_audit(
    task_id: int,
    request: UpdateScheduledAuditRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    更新定时审计任务
    """
    try:
        service = ScheduledAuditService()
        task = await service.update_scheduled_audit(
            task_id=task_id,
            user_id=current_user["id"],
            name=request.name,
            schedule_type=request.schedule_type,
            max_pages=request.max_pages,
            is_active=request.is_active
        )

        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")

        return {
            "success": True,
            "data": {
                "id": task.id,
                "name": task.name,
                "schedule_type": task.schedule_type,
                "max_pages": task.max_pages,
                "is_active": task.is_active,
                "next_run_at": task.next_run_at.isoformat() if task.next_run_at else None,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新任务失败: {str(e)}")


@router.delete("/{task_id}", response_model=dict)
async def delete_scheduled_audit(
    task_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    删除定时审计任务
    """
    try:
        service = ScheduledAuditService()
        success = await service.delete_scheduled_audit(
            task_id=task_id,
            user_id=current_user["id"]
        )

        if not success:
            raise HTTPException(status_code=404, detail="任务不存在")

        return {
            "success": True,
            "message": "任务已删除"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除任务失败: {str(e)}")


@router.post("/{task_id}/run", response_model=dict)
async def run_scheduled_audit_now(
    task_id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    立即执行定时审计任务
    """
    try:
        service = ScheduledAuditService()

        # 验证任务归属
        task = await service.get_scheduled_audit(task_id, current_user["id"])
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")

        # 执行任务
        result = await service.execute_scheduled_audit(task_id)

        if not result.get("success"):
            raise HTTPException(status_code=500, detail=result.get("error", "执行失败"))

        return {
            "success": True,
            "data": {
                "task_id": task_id,
                "report_id": result.get("report_id"),
                "run_id": result.get("run_id"),
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"执行任务失败: {str(e)}")


@router.get("/{task_id}/history", response_model=dict)
async def get_task_history(
    task_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    """
    获取任务执行历史
    """
    try:
        service = ScheduledAuditService()
        history = await service.get_task_history(
            task_id=task_id,
            user_id=current_user["id"],
            limit=limit
        )

        return {
            "success": True,
            "data": {
                "runs": [
                    {
                        "id": run.id,
                        "status": run.status,
                        "started_at": run.started_at.isoformat() if run.started_at else None,
                        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                        "seo_score_before": run.seo_score_before,
                        "seo_score_after": run.seo_score_after,
                        "geo_score_before": run.geo_score_before,
                        "geo_score_after": run.geo_score_after,
                        "issues_count_before": run.issues_count_before,
                        "issues_count_after": run.issues_count_after,
                        "error_message": run.error_message,
                    }
                    for run in history
                ],
                "total": len(history)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取执行历史失败: {str(e)}")
