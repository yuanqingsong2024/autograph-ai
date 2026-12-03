"""
监控路由
提供监控指标和健康检查接口
"""

from fastapi import APIRouter, Query, Depends
from backend.middleware.auth_middleware import get_current_user
from typing import Optional, Dict, Any
from datetime import datetime
import logging
import psutil
import os

from sqlalchemy import text

from backend.core.monitoring import get_monitoring_service
from backend.core.database import engine

logger = logging.getLogger(__name__)
router = APIRouter()


def _check_minio_health() -> dict:
    """检查 MinIO 存储连通性。

    三态口径（R3）：必须区分「未配置/禁用」与「故障」——
    - disabled：部署未启用对象存储（MINIO_ENABLED=false），属环境未配置，
      不是服务故障，不得报成 unhealthy（否则把「没接」伪装成「坏了」）；
    - healthy：已启用且能列出桶；
    - unhealthy：已启用但探测失败（连接/凭证/权限等真实故障）。
    """
    try:
        from backend.core.minio_client import minio_client
    except Exception as e:  # 客户端模块本身加载失败 ⇒ 存储不可用
        return {"status": "unhealthy", "error": str(e)}
    # 未启用（环境未配置）⇒ disabled，前端显示「未配置」而非「异常」
    if not getattr(minio_client, "enabled", False):
        return {"status": "disabled", "error": "MinIO 未启用 (MINIO_ENABLED=false)"}
    client = getattr(minio_client, "client", None)
    if not client:
        # 已声明启用但客户端未初始化成功 ⇒ 真实故障
        return {
            "status": "unhealthy",
            "error": f"MinIO 客户端未初始化 endpoint={getattr(minio_client, 'endpoint', '')}",
        }
    try:
        # 尝试列出桶（极轻量操作）
        list(client.list_buckets())
        return {"status": "healthy", "error": None}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

def check_database_health() -> tuple[bool, Optional[str]]:
    """
    检查数据库连接健康状态
    
    Returns:
        (健康状态, 错误信息)
    """
    try:
        # 使用 SQLAlchemy 引擎执行简单查询
        # 注意：SQLAlchemy 2.0 下 execute 必须接收可执行对象，
        # 裸字符串会抛 "Not an executable object"（探测器自身错误，非数据库故障），
        # 故用 text() 包装，与本仓其它位置（如 test_database.py）写法对齐。
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, None
    except Exception as e:
        return False, str(e)


def check_redis_health() -> tuple[bool, Optional[str]]:
    """
    检查 Redis 连接健康状态
    
    Returns:
        (健康状态, 错误信息)
    """
    # Redis 缓存已禁用
    return False, "Redis 缓存已禁用"


@router.get("/api/v1/monitoring/health")
async def health_check(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    健康检查接口
    
    Returns:
        系统健康状态
    """
    try:
        # 检查系统资源
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # 检查数据库连接
        db_healthy, db_error = check_database_health()
        
        # 检查Redis连接
        redis_healthy, redis_error = check_redis_health()
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_mb": memory.available / (1024 * 1024),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024 * 1024 * 1024)
            },
            "services": {
                "database": {
                    "status": "healthy" if db_healthy else "unhealthy",
                    "error": db_error
                },
                "redis": {
                    "status": "disabled",
                    "enabled": False,
                    "error": redis_error
                },
                "minio": _check_minio_health()
            }
        }
        
        # 降级判定：数据库或对象存储**真实故障**才降级；对象存储「未启用/disabled」
        # 属环境未配置，不算故障，不得把整体拖成 degraded（R3 口径）。
        minio_status = health_status["services"]["minio"]["status"]
        if not db_healthy or minio_status == "unhealthy":
            health_status["status"] = "degraded"

        return health_status
    
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }


@router.get("/api/v1/monitoring/metrics")
async def get_metrics(
    service: Optional[str] = Query(None, description="服务名称过滤"),
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    获取监控指标
    
    Args:
        service: 服务名称（可选）
    
    Returns:
        监控指标数据
    """
    try:
        monitoring = get_monitoring_service()
        metrics = monitoring.get_metrics(service_name=service)
        
        return {
            "success": True,
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics
        }
    
    except Exception as e:
        logger.error(f"获取监控指标失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/api/v1/monitoring/cost-summary")
async def get_cost_summary(
    period: str = Query("month", description="时间周期: day 或 month"),
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    获取成本摘要
    
    Args:
        period: 时间周期（day 或 month）
    
    Returns:
        成本摘要数据
    """
    try:
        monitoring = get_monitoring_service()
        summary = monitoring.get_cost_summary(period=period)
        
        return {
            "success": True,
            "timestamp": datetime.now().isoformat(),
            "summary": summary
        }
    
    except Exception as e:
        logger.error(f"获取成本摘要失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/api/v1/monitoring/alerts")
async def get_alerts(
    limit: int = Query(10, description="返回数量限制", ge=1, le=100),
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    获取告警列表
    
    Args:
        limit: 返回数量限制
    
    Returns:
        告警列表
    """
    try:
        monitoring = get_monitoring_service()
        alerts = monitoring.get_alerts(limit=limit)
        
        return {
            "success": True,
            "timestamp": datetime.now().isoformat(),
            "alerts": alerts,
            "count": len(alerts)
        }
    
    except Exception as e:
        logger.error(f"获取告警列表失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/api/v1/monitoring/system-info")
async def get_system_info(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    获取系统信息
    
    Returns:
        系统信息
    """
    try:
        # CPU信息
        cpu_count = psutil.cpu_count()
        cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
        
        # 内存信息
        memory = psutil.virtual_memory()
        
        # 磁盘信息
        disk = psutil.disk_usage('/')
        
        # 进程信息
        process = psutil.Process()
        process_memory = process.memory_info()
        
        return {
            "success": True,
            "timestamp": datetime.now().isoformat(),
            "system": {
                "cpu": {
                    "count": cpu_count,
                    "percent_per_core": cpu_percent,
                    "percent_total": sum(cpu_percent) / len(cpu_percent)
                },
                "memory": {
                    "total_mb": memory.total / (1024 * 1024),
                    "available_mb": memory.available / (1024 * 1024),
                    "used_mb": memory.used / (1024 * 1024),
                    "percent": memory.percent
                },
                "disk": {
                    "total_gb": disk.total / (1024 * 1024 * 1024),
                    "used_gb": disk.used / (1024 * 1024 * 1024),
                    "free_gb": disk.free / (1024 * 1024 * 1024),
                    "percent": disk.percent
                },
                "process": {
                    "memory_rss_mb": process_memory.rss / (1024 * 1024),
                    "memory_vms_mb": process_memory.vms / (1024 * 1024),
                    "cpu_percent": process.cpu_percent(interval=1)
                }
            },
            "environment": {
                "python_version": os.sys.version,
                "platform": os.sys.platform,
                "debug_mode": os.getenv("DEBUG", "false").lower() == "true",
                "log_level": os.getenv("LOG_LEVEL", "INFO")
            }
        }
    
    except Exception as e:
        logger.error(f"获取系统信息失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


@router.post("/api/v1/monitoring/reset-metrics")
async def reset_metrics(
    period: str = Query("day", description="重置周期: day 或 month"),
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    重置监控指标（管理员功能）
    
    Args:
        period: 重置周期
    
    Returns:
        操作结果
    """
    try:
        monitoring = get_monitoring_service()
        
        if period == "day":
            monitoring.reset_daily_metrics()
            message = "每日指标已重置"
        elif period == "month":
            monitoring.reset_monthly_metrics()
            message = "每月指标已重置"
        else:
            return {
                "success": False,
                "error": "无效的周期参数，应为 'day' 或 'month'"
            }
        
        logger.info(f"管理员操作: {message}")
        
        return {
            "success": True,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"重置监控指标失败: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }
