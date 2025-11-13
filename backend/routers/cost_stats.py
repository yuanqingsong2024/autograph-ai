"""
成本统计路由
提供数据采集成本的查询、报告和告警功能
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from enum import Enum
import logging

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
    """成本告警配置"""
    enabled: bool = Field(True, description="是否启用告警")
    daily_threshold: float = Field(10.0, description="日成本阈值（元）")
    monthly_threshold: float = Field(100.0, description="月成本阈值（元）")
    alert_email: Optional[str] = Field(None, description="告警邮箱")


# 模拟成本数据存储（实际应该使用数据库）
_cost_records: List[Dict[str, Any]] = []
_alert_config: CostAlertConfig = CostAlertConfig()


@router.get("/summary")
async def get_cost_summary(
    time_range: TimeRange = Query(TimeRange.TODAY, description="时间范围"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期")
):
    """
    获取成本汇总
    
    - **time_range**: 时间范围 (today/week/month/custom)
    - **start_date**: 自定义开始日期
    - **end_date**: 自定义结束日期
    """
    try:
        # 计算时间范围
        now = datetime.now()
        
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
        
        # 筛选记录
        filtered_records = [
            r for r in _cost_records
            if start <= datetime.fromisoformat(r["timestamp"]) <= end
        ]
        
        # 计算统计
        total_cost = sum(r["cost"] for r in filtered_records)
        total_calls = len(filtered_records)
        
        # 按服务统计
        service_stats = {}
        for record in filtered_records:
            service = record["service"]
            if service not in service_stats:
                service_stats[service] = {
                    "calls": 0,
                    "cost": 0.0
                }
            service_stats[service]["calls"] += 1
            service_stats[service]["cost"] += record["cost"]
        
        # 按平台统计
        platform_stats = {}
        for record in filtered_records:
            platform = record.get("platform", "unknown")
            if platform not in platform_stats:
                platform_stats[platform] = {
                    "calls": 0,
                    "cost": 0.0
                }
            platform_stats[platform]["calls"] += 1
            platform_stats[platform]["cost"] += record["cost"]
        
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
    except Exception as e:
        logger.error(f"获取成本汇总失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trend")
async def get_cost_trend(
    days: int = Query(7, ge=1, le=90, description="天数")
):
    """
    获取成本趋势
    
    - **days**: 查询天数 (1-90)
    """
    try:
        now = datetime.now()
        start = now - timedelta(days=days)
        
        # 筛选记录
        filtered_records = [
            r for r in _cost_records
            if start <= datetime.fromisoformat(r["timestamp"]) <= now
        ]
        
        # 按日期分组
        daily_costs = {}
        for record in filtered_records:
            date = datetime.fromisoformat(record["timestamp"]).date().isoformat()
            if date not in daily_costs:
                daily_costs[date] = {
                    "date": date,
                    "cost": 0.0,
                    "calls": 0
                }
            daily_costs[date]["cost"] += record["cost"]
            daily_costs[date]["calls"] += 1
        
        # 转换为列表并排序
        trend_data = sorted(daily_costs.values(), key=lambda x: x["date"])
        
        return {
            "status": "success",
            "data": {
                "days": days,
                "trend": trend_data
            }
        }
        
    except Exception as e:
        logger.error(f"获取成本趋势失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/report")
async def generate_cost_report(
    month: Optional[str] = Query(None, description="月份 (YYYY-MM)")
):
    """
    生成成本报告
    
    - **month**: 月份，默认为当前月
    """
    try:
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
        
        # 筛选记录
        filtered_records = [
            r for r in _cost_records
            if start <= datetime.fromisoformat(r["timestamp"]) <= end
        ]
        
        # 统计
        total_cost = sum(r["cost"] for r in filtered_records)
        total_calls = len(filtered_records)
        
        # 服务详情
        service_details = {}
        for record in filtered_records:
            service = record["service"]
            if service not in service_details:
                service_details[service] = {
                    "service_name": service,
                    "total_calls": 0,
                    "total_cost": 0.0,
                    "platforms": {}
                }
            
            service_details[service]["total_calls"] += 1
            service_details[service]["total_cost"] += record["cost"]
            
            platform = record.get("platform", "unknown")
            if platform not in service_details[service]["platforms"]:
                service_details[service]["platforms"][platform] = {
                    "calls": 0,
                    "cost": 0.0
                }
            service_details[service]["platforms"][platform]["calls"] += 1
            service_details[service]["platforms"][platform]["cost"] += record["cost"]
        
        # 检查预算状态
        budget_status = "normal"
        if total_cost >= _alert_config.monthly_threshold:
            budget_status = "exceeded"
        elif total_cost >= _alert_config.monthly_threshold * 0.8:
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
                    "budget_threshold": _alert_config.monthly_threshold,
                    "budget_usage_percent": round((total_cost / _alert_config.monthly_threshold) * 100, 2) if _alert_config.monthly_threshold > 0 else 0,
                    "budget_status": budget_status
                },
                "service_details": list(service_details.values()),
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"月份格式错误，应为YYYY-MM: {str(e)}")
    except Exception as e:
        logger.error(f"生成成本报告失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts")
async def get_cost_alerts():
    """获取成本告警"""
    try:
        alerts = []
        
        # 检查今日成本
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_records = [
            r for r in _cost_records
            if datetime.fromisoformat(r["timestamp"]) >= today_start
        ]
        today_cost = sum(r["cost"] for r in today_records)
        
        if today_cost >= _alert_config.daily_threshold:
            alerts.append({
                "level": CostAlertLevel.CRITICAL,
                "type": "daily_threshold",
                "message": f"今日成本已达到 {today_cost:.2f} 元，超过阈值 {_alert_config.daily_threshold:.2f} 元",
                "timestamp": now.isoformat()
            })
        elif today_cost >= _alert_config.daily_threshold * 0.8:
            alerts.append({
                "level": CostAlertLevel.WARNING,
                "type": "daily_threshold",
                "message": f"今日成本已达到 {today_cost:.2f} 元，接近阈值 {_alert_config.daily_threshold:.2f} 元",
                "timestamp": now.isoformat()
            })
        
        # 检查月度成本
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_records = [
            r for r in _cost_records
            if datetime.fromisoformat(r["timestamp"]) >= month_start
        ]
        month_cost = sum(r["cost"] for r in month_records)
        
        if month_cost >= _alert_config.monthly_threshold:
            alerts.append({
                "level": CostAlertLevel.CRITICAL,
                "type": "monthly_threshold",
                "message": f"本月成本已达到 {month_cost:.2f} 元，超过阈值 {_alert_config.monthly_threshold:.2f} 元",
                "timestamp": now.isoformat()
            })
        elif month_cost >= _alert_config.monthly_threshold * 0.8:
            alerts.append({
                "level": CostAlertLevel.WARNING,
                "type": "monthly_threshold",
                "message": f"本月成本已达到 {month_cost:.2f} 元，接近阈值 {_alert_config.monthly_threshold:.2f} 元",
                "timestamp": now.isoformat()
            })
        
        return {
            "status": "success",
            "data": {
                "alerts": alerts,
                "alert_count": len(alerts),
                "config": {
                    "enabled": _alert_config.enabled,
                    "daily_threshold": _alert_config.daily_threshold,
                    "monthly_threshold": _alert_config.monthly_threshold
                }
            }
        }
        
    except Exception as e:
        logger.error(f"获取成本告警失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alert-config")
async def get_alert_config():
    """获取告警配置"""
    return {
        "status": "success",
        "data": _alert_config.dict()
    }


@router.post("/alert-config")
async def update_alert_config(config: CostAlertConfig):
    """
    更新告警配置
    
    - **enabled**: 是否启用告警
    - **daily_threshold**: 日成本阈值
    - **monthly_threshold**: 月成本阈值
    - **alert_email**: 告警邮箱
    """
    try:
        global _alert_config
        _alert_config = config
        
        logger.info(f"告警配置已更新: {config.dict()}")
        
        return {
            "status": "success",
            "message": "告警配置已更新",
            "data": config.dict()
        }
        
    except Exception as e:
        logger.error(f"更新告警配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/record")
async def record_cost(
    service: str,
    cost: float,
    platform: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
):
    """
    记录成本（内部接口）
    
    - **service**: 服务名称
    - **cost**: 成本金额
    - **platform**: 平台名称
    - **metadata**: 额外元数据
    """
    try:
        record = {
            "service": service,
            "cost": cost,
            "platform": platform or "unknown",
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat()
        }
        
        _cost_records.append(record)
        
        logger.info(f"成本记录已添加: {service} - {cost:.4f} 元")
        
        return {
            "status": "success",
            "message": "成本记录已添加"
        }
        
    except Exception as e:
        logger.error(f"记录成本失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/estimate")
async def estimate_cost(
    service: str = Query(..., description="服务名称"),
    platform_count: int = Query(1, ge=1, description="平台数量"),
    items_per_platform: int = Query(10, ge=1, description="每平台采集数量"),
    use_ai_optimization: bool = Query(False, description="是否使用AI优化")
):
    """
    估算采集成本
    
    - **service**: 服务名称
    - **platform_count**: 平台数量
    - **items_per_platform**: 每个平台采集数量
    - **use_ai_optimization**: 是否使用AI优化
    """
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
        
    except Exception as e:
        logger.error(f"估算成本失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/records")
async def clear_cost_records():
    """清空成本记录（仅用于测试）"""
    try:
        global _cost_records
        record_count = len(_cost_records)
        _cost_records = []
        
        logger.info(f"已清空 {record_count} 条成本记录")
        
        return {
            "status": "success",
            "message": f"已清空 {record_count} 条成本记录"
        }
        
    except Exception as e:
        logger.error(f"清空成本记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
