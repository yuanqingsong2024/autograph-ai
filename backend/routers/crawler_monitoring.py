"""
爬虫监控API路由
提供爬虫健康度、告警信息和日志查询接口
"""
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging

from backend.middleware.auth_middleware import get_current_user
from backend.services.crawlers.health_monitor import get_health_monitor_manager
from backend.services.crawlers.alert_notifier import get_alert_notifier_manager, AlertLevel
from backend.services.crawlers.log_query_service import (
    get_log_query_service,
    LogQueryParams,
    LogLevel,
    LogAction
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/crawler-monitoring", tags=["crawler-monitoring"])


@router.get("/health")
async def get_health_status(platform: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """
    获取爬虫健康状态
    
    Args:
        platform: 平台名称（可选，不指定则返回所有平台）
    
    Returns:
        健康状态信息
    """
    try:
        manager = get_health_monitor_manager()
        
        if platform:
            # 获取单个平台的健康状态
            monitor = manager.get_monitor(platform)
            health_status = monitor.get_health_status()
            
            return {
                "success": True,
                "data": health_status.to_dict()
            }
        else:
            # 获取所有平台的健康状态
            all_status = manager.get_all_health_status()
            
            return {
                "success": True,
                "data": {
                    platform: status.to_dict()
                    for platform, status in all_status.items()
                }
            }
    
    except Exception as e:
        logger.error(f"获取健康状态失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics")
async def get_metrics(platform: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """
    获取爬虫监控指标
    
    Args:
        platform: 平台名称（可选，不指定则返回所有平台）
    
    Returns:
        监控指标信息
    """
    try:
        manager = get_health_monitor_manager()
        
        if platform:
            # 获取单个平台的指标
            monitor = manager.get_monitor(platform)
            summary = monitor.get_summary()
            
            return {
                "success": True,
                "data": summary
            }
        else:
            # 获取所有平台的指标
            all_summaries = manager.get_all_summaries()
            
            return {
                "success": True,
                "data": all_summaries
            }
    
    except Exception as e:
        logger.error(f"获取监控指标失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts/active")
async def get_active_alerts(platform: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """
    获取活跃的告警
    
    Args:
        platform: 平台名称（可选，不指定则返回所有平台）
    
    Returns:
        活跃告警列表
    """
    try:
        alert_manager = get_alert_notifier_manager()
        
        if platform:
            # 获取单个平台的活跃告警
            notifier = alert_manager.get_notifier(platform)
            alerts = notifier.get_active_alerts()
            
            return {
                "success": True,
                "data": [alert.to_dict() for alert in alerts]
            }
        else:
            # 获取所有平台的活跃告警
            all_alerts = alert_manager.get_all_active_alerts()
            
            return {
                "success": True,
                "data": {
                    platform: [alert.to_dict() for alert in alerts]
                    for platform, alerts in all_alerts.items()
                }
            }
    
    except Exception as e:
        logger.error(f"获取活跃告警失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts/history")
async def get_alert_history(
    platform: str,
    limit: int = Query(default=100, ge=1, le=1000),
    alert_level: Optional[str] = None,
    current_user: dict = Depends(get_current_user)):
    """
    获取告警历史
    
    Args:
        platform: 平台名称
        limit: 返回数量限制
        alert_level: 过滤告警级别（info, warning, error, critical）
    
    Returns:
        告警历史列表
    """
    try:
        alert_manager = get_alert_notifier_manager()
        notifier = alert_manager.get_notifier(platform)
        
        # 解析告警级别
        level = None
        if alert_level:
            try:
                level = AlertLevel(alert_level.lower())
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"无效的告警级别: {alert_level}"
                )
        
        # 获取告警历史
        alerts = notifier.get_alert_history(limit=limit, alert_level=level)
        
        return {
            "success": True,
            "data": [alert.to_dict() for alert in alerts]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取告警历史失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: str, current_user: dict = Depends(get_current_user)):
    """
    解决告警
    
    Args:
        alert_id: 告警ID
    
    Returns:
        操作结果
    """
    try:
        # 从alert_id中提取平台名称
        # alert_id格式: platform_rule_id_timestamp
        parts = alert_id.split('_')
        if len(parts) < 3:
            raise HTTPException(status_code=400, detail="无效的告警ID")
        
        platform = parts[0]
        
        # 获取通知器并解决告警
        alert_manager = get_alert_notifier_manager()
        notifier = alert_manager.get_notifier(platform)
        notifier.resolve_alert(alert_id)
        
        return {
            "success": True,
            "message": f"告警 {alert_id} 已解决"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"解决告警失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics")
async def get_statistics(current_user: dict = Depends(get_current_user)):
    """
    获取爬虫统计信息
    
    Returns:
        统计信息
    """
    try:
        health_manager = get_health_monitor_manager()
        alert_manager = get_alert_notifier_manager()
        
        # 获取所有平台的健康状态
        all_status = health_manager.get_all_health_status()
        
        # 统计各状态的平台数量
        status_counts = {
            'healthy': 0,
            'degraded': 0,
            'unhealthy': 0
        }
        
        for status in all_status.values():
            status_counts[status.status] = status_counts.get(status.status, 0) + 1
        
        # 获取活跃告警数量
        all_alerts = alert_manager.get_all_active_alerts()
        total_alerts = sum(len(alerts) for alerts in all_alerts.values())
        
        # 按级别统计告警
        alert_level_counts = {
            'info': 0,
            'warning': 0,
            'error': 0,
            'critical': 0
        }
        
        for alerts in all_alerts.values():
            for alert in alerts:
                level = alert.alert_level.value
                alert_level_counts[level] = alert_level_counts.get(level, 0) + 1
        
        return {
            "success": True,
            "data": {
                "total_platforms": len(all_status),
                "status_counts": status_counts,
                "total_active_alerts": total_alerts,
                "alert_level_counts": alert_level_counts,
                "unhealthy_platforms": health_manager.get_unhealthy_platforms(),
                "degraded_platforms": health_manager.get_degraded_platforms(),
                "timestamp": datetime.now().isoformat()
            }
        }
    
    except Exception as e:
        logger.error(f"获取统计信息失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reset")
async def reset_metrics(platform: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    """
    重置监控指标
    
    Args:
        platform: 平台名称（可选，不指定则重置所有平台）
    
    Returns:
        操作结果
    """
    try:
        manager = get_health_monitor_manager()
        
        if platform:
            # 重置单个平台
            monitor = manager.get_monitor(platform)
            monitor.reset_metrics()
            
            return {
                "success": True,
                "message": f"{platform} 监控指标已重置"
            }
        else:
            # 重置所有平台
            manager.reset_all_metrics()
            
            return {
                "success": True,
                "message": "所有平台的监控指标已重置"
            }
    
    except Exception as e:
        logger.error(f"重置监控指标失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))



# ==================== 日志查询接口 ====================

@router.get("/logs/query")
async def query_logs(
    platform: Optional[str] = Query(None, description="平台名称"),
    start_time: Optional[str] = Query(None, description="开始时间 (ISO格式)"),
    end_time: Optional[str] = Query(None, description="结束时间 (ISO格式)"),
    log_level: Optional[str] = Query(None, description="日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)"),
    action: Optional[str] = Query(None, description="动作类型 (fetch, parse, validate, cache, all)"),
    status: Optional[str] = Query(None, description="状态 (success, failure, warning)"),
    keyword: Optional[str] = Query(None, description="关键词搜索"),
    limit: int = Query(default=100, ge=1, le=1000, description="返回数量限制"),
    offset: int = Query(default=0, ge=0, description="偏移量"),
    current_user: dict = Depends(get_current_user)):
    """
    查询爬虫日志
    
    支持多种过滤条件：
    - 平台名称
    - 时间范围
    - 日志级别
    - 动作类型
    - 状态
    - 关键词搜索
    
    Returns:
        日志列表和总数
    """
    try:
        # 解析时间参数
        start_dt = None
        end_dt = None
        
        if start_time:
            try:
                start_dt = datetime.fromisoformat(start_time)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的开始时间格式: {start_time}")
        
        if end_time:
            try:
                end_dt = datetime.fromisoformat(end_time)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的结束时间格式: {end_time}")
        
        # 解析日志级别
        level = None
        if log_level:
            try:
                level = LogLevel(log_level.upper())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的日志级别: {log_level}")
        
        # 解析动作类型
        action_enum = None
        if action:
            try:
                action_enum = LogAction(action.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的动作类型: {action}")
        
        # 构建查询参数
        params = LogQueryParams(
            platform=platform,
            start_time=start_dt,
            end_time=end_dt,
            log_level=level,
            action=action_enum,
            status=status,
            keyword=keyword,
            limit=limit,
            offset=offset
        )
        
        # 执行查询
        log_service = get_log_query_service()
        logs, total = log_service.query_logs(params)
        
        return {
            "success": True,
            "data": {
                "logs": [log.to_dict() for log in logs],
                "total": total,
                "limit": limit,
                "offset": offset,
                "query_params": params.to_dict()
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询日志失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs/analyze")
async def analyze_logs(
    platform: Optional[str] = Query(None, description="平台名称"),
    start_time: Optional[str] = Query(None, description="开始时间 (ISO格式)"),
    end_time: Optional[str] = Query(None, description="结束时间 (ISO格式)"),
    log_level: Optional[str] = Query(None, description="日志级别"),
    action: Optional[str] = Query(None, description="动作类型"),
    status: Optional[str] = Query(None, description="状态"),
    keyword: Optional[str] = Query(None, description="关键词搜索"),
    current_user: dict = Depends(get_current_user)):
    """
    分析爬虫日志
    
    提供日志统计分析，包括：
    - 日志级别分布
    - 动作类型分布
    - 状态分布
    - 错误类型统计
    - 平均执行时长
    - 成功率
    - Top错误列表
    
    Returns:
        日志分析结果
    """
    try:
        # 解析时间参数
        start_dt = None
        end_dt = None
        
        if start_time:
            try:
                start_dt = datetime.fromisoformat(start_time)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的开始时间格式: {start_time}")
        
        if end_time:
            try:
                end_dt = datetime.fromisoformat(end_time)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的结束时间格式: {end_time}")
        
        # 解析日志级别
        level = None
        if log_level:
            try:
                level = LogLevel(log_level.upper())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的日志级别: {log_level}")
        
        # 解析动作类型
        action_enum = None
        if action:
            try:
                action_enum = LogAction(action.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的动作类型: {action}")
        
        # 构建查询参数
        params = LogQueryParams(
            platform=platform,
            start_time=start_dt,
            end_time=end_dt,
            log_level=level,
            action=action_enum,
            status=status,
            keyword=keyword,
            limit=999999,  # 分析需要所有日志
            offset=0
        )
        
        # 执行分析
        log_service = get_log_query_service()
        analysis = log_service.analyze_logs(params)
        
        return {
            "success": True,
            "data": analysis.to_dict()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"分析日志失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs/recent-errors")
async def get_recent_errors(
    platform: Optional[str] = Query(None, description="平台名称"),
    hours: int = Query(default=24, ge=1, le=168, description="时间范围（小时）"),
    limit: int = Query(default=50, ge=1, le=500, description="返回数量限制"),
    current_user: dict = Depends(get_current_user)):
    """
    获取最近的错误日志
    
    Args:
        platform: 平台名称（可选）
        hours: 时间范围（小时，默认24小时）
        limit: 返回数量限制
    
    Returns:
        最近的错误日志列表
    """
    try:
        log_service = get_log_query_service()
        errors = log_service.get_recent_errors(
            platform=platform,
            hours=hours,
            limit=limit
        )
        
        return {
            "success": True,
            "data": {
                "errors": [error.to_dict() for error in errors],
                "count": len(errors),
                "time_range_hours": hours,
                "platform": platform or "all"
            }
        }
    
    except Exception as e:
        logger.error(f"获取最近错误失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs/search-by-error-type")
async def search_by_error_type(
    error_type: str = Query(..., description="错误类型"),
    platform: Optional[str] = Query(None, description="平台名称"),
    limit: int = Query(default=50, ge=1, le=500, description="返回数量限制"),
    current_user: dict = Depends(get_current_user)):
    """
    按错误类型搜索日志
    
    Args:
        error_type: 错误类型（如 HTTPError, ParseError等）
        platform: 平台名称（可选）
        limit: 返回数量限制
    
    Returns:
        匹配的错误日志列表
    """
    try:
        log_service = get_log_query_service()
        logs = log_service.search_by_error_type(
            error_type=error_type,
            platform=platform,
            limit=limit
        )
        
        return {
            "success": True,
            "data": {
                "logs": [log.to_dict() for log in logs],
                "count": len(logs),
                "error_type": error_type,
                "platform": platform or "all"
            }
        }
    
    except Exception as e:
        logger.error(f"按错误类型搜索失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs/performance-stats")
async def get_performance_stats(
    platform: str = Query(..., description="平台名称"),
    hours: int = Query(default=24, ge=1, le=168, description="时间范围（小时）"),
    current_user: dict = Depends(get_current_user)):
    """
    获取性能统计
    
    Args:
        platform: 平台名称
        hours: 时间范围（小时，默认24小时）
    
    Returns:
        性能统计信息，包括：
        - 总请求数
        - 平均执行时长
        - 最小/最大执行时长
        - 成功率
    """
    try:
        log_service = get_log_query_service()
        stats = log_service.get_performance_stats(
            platform=platform,
            hours=hours
        )
        
        return {
            "success": True,
            "data": stats
        }
    
    except Exception as e:
        logger.error(f"获取性能统计失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs/platforms")
async def get_log_platforms(current_user: dict = Depends(get_current_user)):
    """
    获取所有有日志记录的平台列表
    
    Returns:
        平台名称列表
    """
    try:
        log_service = get_log_query_service()
        platforms = log_service._get_all_platforms()
        
        return {
            "success": True,
            "data": {
                "platforms": platforms,
                "count": len(platforms)
            }
        }
    
    except Exception as e:
        logger.error(f"获取平台列表失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
