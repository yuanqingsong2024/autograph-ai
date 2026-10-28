"""
统计和成本管理路由
合并了原有的 cost_stats.py 和 usage_stats.py
提供使用统计、成本分析、配额管理和告警功能
"""
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from enum import Enum
import logging

from backend.services.usage_tracker import get_usage_tracker, UsageTracker
from backend.middleware.auth_middleware import get_current_user_optional, get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


class TimeRange(str, Enum):
    """时间范围"""
    TODAY = "today"
    WEEK = "week"
    MONTH = "month"
    CUSTOM = "custom"


class CostAlertLevel(str, Enum):
    """告警级别"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class CostQueryRequest(BaseModel):
    """成本查询请求"""
    time_range: TimeRange = Field(TimeRange.TODAY, description="时间范围")
    start_date: Optional[str] = Field(None, description="开始日期 (YYYY-MM-DD)")
    end_date: Optional[str] = Field(None, description="结束日期 (YYYY-MM-DD)")
    service: Optional[str] = Field(None, description="服务名称筛选")


class CostAlertConfig(BaseModel):
    """成本告警配置 (简化版，兼容旧接口)"""
    enabled: bool = Field(True, description="是否启用告警")
    daily_threshold: float = Field(10.0, description="日成本阈值（元）")
    monthly_threshold: float = Field(100.0, description="月成本阈值（元）")
    alert_email: Optional[str] = Field(None, description="告警邮箱")


class SetQuotaRequest(BaseModel):
    """完整配额设置请求"""
    daily_limit: Optional[int] = None
    monthly_limit: Optional[int] = None
    daily_cost_limit: Optional[float] = None
    monthly_cost_limit: Optional[float] = None
    alert_threshold: Optional[float] = None
    is_active: Optional[bool] = None


async def get_current_user_id(current_user: Optional[dict] = Depends(get_current_user_optional)) -> int:
    """获取当前用户ID依赖 (可选认证，未登录时返回默认用户ID=1)"""
    if current_user is None:
        return 1  # 默认用户ID
    return int(current_user['id'])


# =============================================================================
# 成本统计相关端点 (原 cost_stats.py)
# =============================================================================

@router.get("/summary")
async def get_cost_summary(
    time_range: TimeRange = Query(TimeRange.TODAY, description="时间范围"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取成本汇总
    """
    user_id = int(current_user["id"])
    try:
        tracker = get_usage_tracker()
        now = datetime.now()
        
        # 计算时间范围
        if time_range == TimeRange.TODAY:
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = now
        elif time_range == TimeRange.WEEK:
            start = now - timedelta(days=7)
            end = now
        elif time_range == TimeRange.MONTH:
            start = now - timedelta(days=30)
            end = now
        elif time_range == TimeRange.CUSTOM:
            if not start_date or not end_date:
                raise HTTPException(
                    status_code=400,
                    detail="自定义时间范围需要提供start_date和end_date"
                )
            start = datetime.fromisoformat(start_date)
            end = datetime.fromisoformat(end_date)
        else:
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = now
            
        try:
            stats = await tracker.get_user_stats(
                user_id=user_id,
                start_date=start,
                end_date=end
            )
            
            total_cost = stats['total']['cost']
            total_calls = stats['total']['requests']
            
            # 转换 by_provider 数据为 service_stats
            service_stats = {}
            for item in stats['by_provider']:
                provider = item['provider']
                service_stats[provider] = {
                    "calls": item['requests'],
                    "cost": item['cost']
                }
        except Exception as e:
            logger.warning(f"UsageTracker 查询失败，使用零数据: {e}")
            total_cost = 0
            total_calls = 0
            service_stats = {}
        
        platform_stats = {} 
        
        return {
            "status": "success",
            "data": {
                "time_range": {
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                    "type": time_range
                },
                "summary": {
                    "total_cost": round(total_cost, 4),
                    "total_calls": total_calls,
                    "average_cost_per_call": round(total_cost / total_calls, 4) if total_calls > 0 else 0
                },
                "by_service": service_stats,
                "by_platform": platform_stats
            }
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"日期格式错误: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取成本汇总失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trend")
async def get_cost_trend(
    days: int = Query(7, ge=1, le=90, description="天数"),
    current_user: dict = Depends(get_current_user)
):
    """
    获取成本趋势
    """
    user_id = int(current_user["id"])
    try:
        tracker = get_usage_tracker()
        now = datetime.now()
        start = now - timedelta(days=days)
        
        stats = await tracker.get_user_stats(
            user_id=user_id,
            start_date=start,
            end_date=now
        )
        
        trend_data = []
        for day_stat in stats['daily']:
            trend_data.append({
                "date": day_stat['date'],
                "cost": day_stat['cost'],
                "calls": day_stat['requests']
            })
            
        return {
            "status": "success",
            "data": {
                "days": days,
                "trend": trend_data
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取成本趋势失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/report")
async def generate_cost_report(
    month: Optional[str] = Query(None, description="月份 (YYYY-MM)"),
    current_user: dict = Depends(get_current_user)
):
    """
    生成成本报告
    """
    user_id = int(current_user["id"])
    try:
        tracker = get_usage_tracker()
        
        # 解析月份
        if month:
            year, month_num = map(int, month.split("-"))
            start = datetime(year, month_num, 1)
        else:
            now = datetime.now()
            start = datetime(now.year, now.month, 1)
        
        # 计算月末
        if start.month == 12:
            end = datetime(start.year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end = datetime(start.year, start.month + 1, 1) - timedelta(seconds=1)
            
        stats = await tracker.get_user_stats(
            user_id=user_id,
            start_date=start,
            end_date=end
        )
        
        total_cost = stats['total']['cost']
        total_calls = stats['total']['requests']
        
        # 获取配额信息用于计算百分比
        quota_res = await tracker.check_quota(user_id)
        monthly_limit = quota_res['monthly']['cost']['limit'] if quota_res['monthly']['cost']['limit'] > 0 else 100.0
        
        # 服务详情
        service_details = []
        for item in stats['by_provider']:
            service_details.append({
                "service_name": item['provider'],
                "total_calls": item['requests'],
                "total_cost": item['cost'],
                "platforms": {} 
            })
            
        budget_status = "normal"
        if total_cost >= monthly_limit:
            budget_status = "exceeded"
        elif total_cost >= monthly_limit * 0.8:
            budget_status = "warning"
        
        return {
            "status": "success",
            "data": {
                "period": {
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                    "month": start.strftime("%Y-%m")
                },
                "summary": {
                    "total_cost": round(total_cost, 4),
                    "total_calls": total_calls,
                    "average_cost_per_call": round(total_cost / total_calls, 4) if total_calls > 0 else 0,
                    "budget_threshold": monthly_limit,
                    "budget_usage_percent": round((total_cost / monthly_limit) * 100, 2) if monthly_limit > 0 else 0,
                    "budget_status": budget_status
                },
                "service_details": service_details,
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"月份格式错误，应为YYYY-MM: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成成本报告失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts")
async def get_cost_alerts(
    current_user: dict = Depends(get_current_user)
):
    """获取成本告警"""
    user_id = int(current_user["id"])
    try:
        tracker = get_usage_tracker()
        quota_status = await tracker.check_quota(user_id)
        
        if not quota_status.get('quota_enabled', False):
             return {
                "status": "success",
                "data": {
                    "alerts": [],
                    "alert_count": 0,
                    "config": {
                        "enabled": False,
                        "daily_threshold": 0,
                        "monthly_threshold": 0
                    }
                }
            }
        
        alerts = []
        now = datetime.now()
        
        # 每日告警
        daily = quota_status['daily']['cost']
        if daily['exceeded']:
             alerts.append({
                "level": CostAlertLevel.CRITICAL,
                "type": "daily_threshold",
                "message": f"今日成本已达到 {daily['used']:.2f} 元，超过阈值 {daily['limit']:.2f} 元",
                "timestamp": now.isoformat()
            })
        elif daily['warning']:
             alerts.append({
                "level": CostAlertLevel.WARNING,
                "type": "daily_threshold",
                "message": f"今日成本已达到 {daily['used']:.2f} 元，接近阈值 {daily['limit']:.2f} 元",
                "timestamp": now.isoformat()
            })
            
        # 每月告警
        monthly = quota_status['monthly']['cost']
        if monthly['exceeded']:
             alerts.append({
                "level": CostAlertLevel.CRITICAL,
                "type": "monthly_threshold",
                "message": f"本月成本已达到 {monthly['used']:.2f} 元，超过阈值 {monthly['limit']:.2f} 元",
                "timestamp": now.isoformat()
            })
        elif monthly['warning']:
             alerts.append({
                "level": CostAlertLevel.WARNING,
                "type": "monthly_threshold",
                "message": f"本月成本已达到 {monthly['used']:.2f} 元，接近阈值 {monthly['limit']:.2f} 元",
                "timestamp": now.isoformat()
            })

        return {
            "status": "success",
            "data": {
                "alerts": alerts,
                "alert_count": len(alerts),
                "config": {
                    "enabled": quota_status['quota_enabled'],
                    "daily_threshold": daily['limit'],
                    "monthly_threshold": monthly['limit']
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取成本告警失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alert-config")
async def get_alert_config(
    current_user: dict = Depends(get_current_user)
):
    """获取告警配置 (兼容旧接口)"""
    user_id = int(current_user["id"])
    try:
        tracker = get_usage_tracker()
        quota = await tracker.set_quota(user_id)
        
        return {
            "status": "success",
            "data": {
                "enabled": quota['is_active'],
                "daily_threshold": quota['daily_cost_limit'],
                "monthly_threshold": quota['monthly_cost_limit'],
                "alert_email": ""
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alert-config")
async def update_alert_config(
    config: CostAlertConfig,
    current_user: dict = Depends(get_current_user)
):
    """更新告警配置 (兼容旧接口)"""
    try:
        tracker = get_usage_tracker()
        quota = await tracker.set_quota(
            user_id=current_user["id"],
            daily_cost_limit=config.daily_threshold,
            monthly_cost_limit=config.monthly_threshold,
            is_active=config.enabled
        )
        
        return {
            "status": "success",
            "message": "告警配置已更新",
            "data": config.dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新告警配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/record")
async def record_cost(
    service: str,
    cost: float,
    platform: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    current_user: dict = Depends(get_current_user)
):
    """记录成本（内部接口）"""
    try:
        tracker = get_usage_tracker()
        
        provider = service
        model = platform if platform else "default"
        
        await tracker.record_usage(
            user_id=current_user["id"],
            provider=provider,
            model=model,
            request_type="api_call",
            prompt_tokens=0,
            completion_tokens=0,
            cost=cost,
            status='success'
        )
        
        logger.info(f"成本记录已添加: {service} - {cost:.4f} 元")
        
        return {
            "status": "success",
            "message": "成本记录已添加"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"记录成本失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/estimate")
async def estimate_cost(
    service: str = Query(..., description="服务名称"),
    platform_count: int = Query(1, ge=1, description="平台数量"),
    items_per_platform: int = Query(10, ge=1, description="每平台采集数量"),
    use_ai_optimization: bool = Query(False, description="是否使用AI优化"),
    current_user: dict = Depends(get_current_user),
):
    """估算采集成本"""
    try:
        # 成本估算（基于实际API定价）
        cost_per_call = {
            "juhe": 0.01,  # 聚合数据约0.01元/次
            "jina": 0.001,  # Jina Reader约0.001元/次
            "dify": 0.02   # Dify约0.02元/次
        }
        
        estimated_cost = 0.0
        
        # API调用成本
        if service in cost_per_call:
            estimated_cost += cost_per_call[service] * platform_count
        
        # AI优化成本
        if use_ai_optimization:
            total_items = platform_count * items_per_platform
            estimated_cost += cost_per_call.get("dify", 0.02) * total_items
        
        return {
            "status": "success",
            "data": {
                "estimated_cost": round(estimated_cost, 4),
                "breakdown": {
                    "api_calls": platform_count,
                    "api_cost": round(cost_per_call.get(service, 0) * platform_count, 4),
                    "ai_optimization_items": platform_count * items_per_platform if use_ai_optimization else 0,
                    "ai_optimization_cost": round(cost_per_call.get("dify", 0.02) * platform_count * items_per_platform, 4) if use_ai_optimization else 0
                },
                "parameters": {
                    "service": service,
                    "platform_count": platform_count,
                    "items_per_platform": items_per_platform,
                    "use_ai_optimization": use_ai_optimization
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"估算成本失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/records")
async def clear_cost_records(current_user: dict = Depends(get_current_user)):
    """清空成本记录（不支持）"""
    raise HTTPException(status_code=403, detail="生产环境不支持清空数据库记录")


# =============================================================================
# 使用统计和配额相关端点 (从 usage_stats.py 迁移)
# =============================================================================

@router.get("/quota")
async def check_quota(
    current_user: dict = Depends(get_current_user)
):
    """检查配额使用情况"""
    user_id = int(current_user["id"])
    try:
        tracker = get_usage_tracker()
        quota_status = await tracker.check_quota(user_id=user_id)
        
        return {
            "success": True,
            "data": quota_status
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"检查配额失败: {str(e)}")


@router.post("/quota")
async def set_quota(
    request: SetQuotaRequest,
    current_user: dict = Depends(get_current_user)
):
    """设置配额限制 (完整功能)"""
    try:
        tracker = get_usage_tracker()
        
        quota = await tracker.set_quota(
            user_id=current_user["id"],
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
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设置配额失败: {str(e)}")


@router.get("/cost-analysis")
async def get_cost_analysis(
    days: int = Query(default=30, ge=1, le=365, description="分析天数"),
    current_user: dict = Depends(get_current_user)
):
    """获取成本分析 (包含预测和最贵模型)"""
    user_id = int(current_user["id"])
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
        now = datetime.now()
        days_in_month = (now.replace(day=1, month=now.month % 12 + 1) - 
                        now.replace(day=1)).days
        
        daily_avg_cost = total_cost / days if days > 0 else 0
        predicted_monthly_cost = daily_avg_cost * days_in_month
        
        return {
            "success": True,
            "data": {
                "total_cost": total_cost,
                "avg_cost_per_request": round(avg_cost_per_request, 4),
                "daily_avg_cost": round(daily_avg_cost, 2),
                "predicted_monthly_cost": round(predicted_monthly_cost, 2),
                "models_by_cost": models_by_cost[:5],
                "cost_trend": stats['daily']
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"成本分析失败: {str(e)}")


@router.get("/token-summary")
async def get_token_summary(
    current_user: dict = Depends(get_current_user)
):
    """获取Token使用摘要"""
    user_id = int(current_user["id"])
    try:
        tracker = get_usage_tracker()
        now = datetime.now()
        
        # 今日
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_stats = await tracker.get_user_stats(user_id, today_start, now)
        
        # 本周
        week_start = now - timedelta(days=now.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        week_stats = await tracker.get_user_stats(user_id, week_start, now)
        
        # 本月
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_stats = await tracker.get_user_stats(user_id, month_start, now)
        
        return {
            "success": True,
            "data": {
                "today": today_stats['total'],
                "this_week": week_stats['total'],
                "this_month": month_stats['total']
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取摘要失败: {str(e)}")
