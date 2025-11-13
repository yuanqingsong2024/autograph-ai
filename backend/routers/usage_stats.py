"""
使用统计和配额管理路由
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta

from services.usage_tracker import get_usage_tracker

router = APIRouter(prefix="/api/usage", tags=["usage-stats"])


# Pydantic 模型
class SetQuotaRequest(BaseModel):
    daily_limit: Optional[int] = None
    monthly_limit: Optional[int] = None
    daily_cost_limit: Optional[float] = None
    monthly_cost_limit: Optional[float] = None
    alert_threshold: Optional[float] = None
    is_active: Optional[bool] = None


# 依赖注入
def get_current_user_id() -> int:
    # 临时返回固定用户ID（实际应该从JWT token获取）
    return 1


@router.get("/stats")
async def get_usage_stats(
    days: int = Query(default=30, ge=1, le=365),
    user_id: int = Depends(get_current_user_id)
):
    """
    获取使用统计
    
    - **days**: 统计天数（默认30天）
    """
    try:
        tracker = get_usage_tracker()
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        stats = await tracker.get_user_stats(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date
        )
        
        return {
            "success": True,
            "data": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计失败: {str(e)}")


@router.get("/quota")
async def check_quota(
    user_id: int = Depends(get_current_user_id)
):
    """
    检查配额使用情况
    """
    try:
        tracker = get_usage_tracker()
        
        quota_status = await tracker.check_quota(user_id=user_id)
        
        return {
            "success": True,
            "data": quota_status
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"检查配额失败: {str(e)}")


@router.post("/quota")
async def set_quota(
    request: SetQuotaRequest,
    user_id: int = Depends(get_current_user_id)
):
    """
    设置配额限制
    
    - **daily_limit**: 每日token限制
    - **monthly_limit**: 每月token限制
    - **daily_cost_limit**: 每日成本限制（元）
    - **monthly_cost_limit**: 每月成本限制（元）
    - **alert_threshold**: 预警阈值（0-1）
    - **is_active**: 是否启用配额限制
    """
    try:
        tracker = get_usage_tracker()
        
        quota = await tracker.set_quota(
            user_id=user_id,
            daily_limit=request.daily_limit,
            monthly_limit=request.monthly_limit,
            daily_cost_limit=request.daily_cost_limit,
            monthly_cost_limit=request.monthly_cost_limit,
            alert_threshold=request.alert_threshold,
            is_active=request.is_active
        )
        
        return {
            "success": True,
            "data": quota,
            "message": "配额设置成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设置配额失败: {str(e)}")


@router.get("/summary")
async def get_usage_summary(
    user_id: int = Depends(get_current_user_id)
):
    """
    获取使用摘要（今日、本周、本月）
    """
    try:
        tracker = get_usage_tracker()
        
        now = datetime.now()
        
        # 今日统计
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_stats = await tracker.get_user_stats(
            user_id=user_id,
            start_date=today_start,
            end_date=now
        )
        
        # 本周统计
        week_start = now - timedelta(days=now.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        week_stats = await tracker.get_user_stats(
            user_id=user_id,
            start_date=week_start,
            end_date=now
        )
        
        # 本月统计
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_stats = await tracker.get_user_stats(
            user_id=user_id,
            start_date=month_start,
            end_date=now
        )
        
        return {
            "success": True,
            "data": {
                "today": today_stats['total'],
                "this_week": week_stats['total'],
                "this_month": month_stats['total']
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取摘要失败: {str(e)}")


@router.get("/cost-analysis")
async def get_cost_analysis(
    days: int = Query(default=30, ge=1, le=365),
    user_id: int = Depends(get_current_user_id)
):
    """
    获取成本分析
    
    - **days**: 分析天数
    """
    try:
        tracker = get_usage_tracker()
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        stats = await tracker.get_user_stats(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # 计算平均成本
        total_cost = stats['total']['cost']
        total_requests = stats['total']['requests']
        avg_cost_per_request = total_cost / total_requests if total_requests > 0 else 0
        
        # 按模型成本排序
        models_by_cost = sorted(
            stats['by_model'],
            key=lambda x: x['cost'],
            reverse=True
        )
        
        # 预测本月成本
        days_in_month = (datetime.now().replace(day=1, month=datetime.now().month % 12 + 1) - 
                        datetime.now().replace(day=1)).days
        days_passed = datetime.now().day
        daily_avg_cost = total_cost / days if days > 0 else 0
        predicted_monthly_cost = daily_avg_cost * days_in_month
        
        return {
            "success": True,
            "data": {
                "total_cost": total_cost,
                "avg_cost_per_request": round(avg_cost_per_request, 4),
                "daily_avg_cost": round(daily_avg_cost, 2),
                "predicted_monthly_cost": round(predicted_monthly_cost, 2),
                "models_by_cost": models_by_cost[:5],  # 前5个最贵的模型
                "cost_trend": stats['daily']
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"成本分析失败: {str(e)}")
