"""
存储管理路由
提供存储服务健康状态和统计信息接口
"""

from fastapi import APIRouter, Query, HTTPException, Depends
from typing import Optional, Dict, Any
from datetime import datetime
import logging
import os

from backend.middleware.auth_middleware import get_current_user
from backend.services.storage.size_utils import format_size as _format_size

logger = logging.getLogger(__name__)
router = APIRouter()


# 存储后端类型的可读标签（供文件列表「存储」列展示，不暴露技术字段名）
_STORAGE_TYPE_LABELS: Dict[str, str] = {
    "local": "本地存储",
    "minio": "MinIO 对象存储",
}


def _storage_label(storage_type: Optional[str]) -> str:
    """把存储后端类型码翻译成可读文案，未知类型原样兜底。"""
    if not storage_type:
        return "未知存储"
    return _STORAGE_TYPE_LABELS.get(storage_type, storage_type)


def format_size(num_bytes: Optional[int]) -> str:
    """带单位可读大小；实现统一收敛在 size_utils，路由层引用避免重复。"""
    return _format_size(num_bytes)


def _normalize_file_record(raw: Dict[str, Any]) -> Dict[str, Any]:
    """把存储后端返回的原始文件信息规范化为前端可直接渲染的字段。

    前端 StorageConfig.vue 文件列表列绑定的是 name / size / storage，
    而后端原来只返回 file_path / size(裸字节) / storage_type，
    导致文件名列、存储列空白、大小列是无单位裸数字。
    这里统一补齐 name（文件名）、storage（可读存储位置）、size（带单位），
    同时保留原始 file_path / size_bytes / storage_type 以兼容旧消费方。
    """
    file_path = str(raw.get("file_path") or raw.get("object_name") or "")
    size_bytes = raw.get("size", raw.get("file_size"))
    storage_type = raw.get("storage_type")
    return {
        "name": os.path.basename(file_path) or file_path,
        "size": format_size(size_bytes),
        "size_bytes": size_bytes,
        "storage": _storage_label(storage_type),
        "storage_type": storage_type,
        "file_path": file_path,
        "last_modified": raw.get("last_modified"),
        "url": raw.get("url"),
    }

# 全局存储管理器实例
_storage_manager = None


def get_storage_manager():
    """
    获取存储管理器实例（单例模式）
    
    Returns:
        StorageManager实例
    """
    global _storage_manager
    if _storage_manager is None:
        try:
            from backend.services.storage.storage_manager import StorageManager
            _storage_manager = StorageManager()
            logger.info("Storage manager initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize storage manager: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to initialize storage manager: {str(e)}"
            )
    return _storage_manager


@router.get("/api/v1/storage/health")
async def get_storage_health(
    force_check: bool = Query(False, description="是否强制刷新健康检查（绕过缓存）"),
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    获取存储服务健康状态
    
    返回MinIO和本地存储的健康状态，包括缓存信息和配置。
    
    Args:
        force_check: 是否强制刷新健康检查，绕过缓存
    
    Returns:
        存储健康状态信息
        
    Example Response:
        {
            "success": true,
            "timestamp": "2024-01-01T12:00:00",
            "health_status": {
                "overall_healthy": true,
                "strategy": "auto",
                "active_storage": "minio",
                "storages": {
                    "minio": {
                        "healthy": true,
                        "last_checked": "2024-01-01T12:00:00",
                        "cache_age_seconds": 2.5,
                        "cached": true
                    },
                    "local": {
                        "healthy": true,
                        "last_checked": "2024-01-01T12:00:00",
                        "cache_age_seconds": 1.2,
                        "cached": true
                    }
                },
                "config": {
                    "check_interval": 30,
                    "cache_duration": 10
                }
            }
        }
    """
    try:
        storage_manager = get_storage_manager()
        health_status = storage_manager.get_health_status(force_check=force_check)
        
        logger.info(
            f"Storage health check completed: overall={health_status['overall_healthy']}, "
            f"active={health_status.get('active_storage', 'none')}, force_check={force_check}"
        )
        
        return {
            "success": True,
            "timestamp": datetime.utcnow().isoformat(),
            "health_status": health_status
        }
    
    except Exception as e:
        logger.error(f"Failed to get storage health status: {e}")
        return {
            "success": False,
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
            "error_type": type(e).__name__
        }


@router.get("/api/v1/storage/stats")
async def get_storage_stats(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    获取存储使用统计信息
    
    返回各存储后端的统计信息，包括文件数量、存储大小等。
    
    Returns:
        存储统计信息
        
    Example Response:
        {
            "success": true,
            "timestamp": "2024-01-01T12:00:00",
            "stats": {
                "strategy": "auto",
                "storages": {
                    "minio": {
                        "storage_type": "minio",
                        "healthy": true,
                        "endpoint": "localhost:9000",
                        "bucket": "autograph-ai"
                    },
                    "local": {
                        "storage_type": "local",
                        "healthy": true,
                        "base_path": "backend/uploads",
                        "total_files": 42,
                        "total_size_bytes": 1048576,
                        "total_size_mb": 1.0
                    }
                }
            }
        }
    """
    try:
        storage_manager = get_storage_manager()
        stats = storage_manager.get_storage_stats()
        
        logger.info(f"Storage stats retrieved: strategy={stats.get('strategy', 'unknown')}")
        
        return {
            "success": True,
            "timestamp": datetime.utcnow().isoformat(),
            "stats": stats
        }
    
    except Exception as e:
        logger.error(f"Failed to get storage stats: {e}")
        return {
            "success": False,
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
            "error_type": type(e).__name__
        }


@router.get("/api/v1/storage/info")
async def get_storage_info(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    获取存储配置信息
    
    返回当前存储策略、配置的存储后端等信息。
    
    Returns:
        存储配置信息
        
    Example Response:
        {
            "success": true,
            "timestamp": "2024-01-01T12:00:00",
            "info": {
                "strategy": "auto",
                "available_storages": ["minio", "local"],
                "active_storage": "minio",
                "minio_configured": true,
                "local_configured": true,
                "health_check_config": {
                    "check_interval": 30,
                    "cache_duration": 10
                }
            }
        }
    """
    try:
        storage_manager = get_storage_manager()
        
        # 获取健康状态以确定活跃存储
        health_status = storage_manager.get_health_status()
        
        # 构建配置信息
        available_storages = []
        if storage_manager.minio_storage is not None:
            available_storages.append("minio")
        if storage_manager.local_storage is not None:
            available_storages.append("local")
        
        info = {
            "strategy": storage_manager.strategy.value,
            "available_storages": available_storages,
            "active_storage": health_status.get('active_storage'),
            "minio_configured": storage_manager.minio_storage is not None,
            "local_configured": storage_manager.local_storage is not None,
            "health_check_config": {
                "check_interval": storage_manager.health_monitor.check_interval,
                "cache_duration": storage_manager.health_monitor.cache_duration
            }
        }
        
        logger.info(f"Storage info retrieved: strategy={info['strategy']}, active={info['active_storage']}")
        
        return {
            "success": True,
            "timestamp": datetime.utcnow().isoformat(),
            "info": info
        }
    
    except Exception as e:
        logger.error(f"Failed to get storage info: {e}")
        return {
            "success": False,
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
            "error_type": type(e).__name__
        }


@router.post("/api/v1/storage/health/refresh")
async def refresh_storage_health(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    强制刷新存储健康状态
    
    清除健康检查缓存并执行新的健康检查。
    
    Returns:
        刷新后的健康状态
        
    Example Response:
        {
            "success": true,
            "timestamp": "2024-01-01T12:00:00",
            "message": "Storage health status refreshed",
            "health_status": {
                "overall_healthy": true,
                "storages": {...}
            }
        }
    """
    try:
        storage_manager = get_storage_manager()
        
        # 重置缓存
        storage_manager.health_monitor.reset_cache()
        
        # 强制刷新健康状态
        health_status = storage_manager.health_monitor.force_refresh(
            minio_storage=storage_manager.minio_storage,
            local_storage=storage_manager.local_storage
        )
        
        logger.info("Storage health status forcefully refreshed")
        
        return {
            "success": True,
            "timestamp": datetime.utcnow().isoformat(),
            "message": "Storage health status refreshed",
            "health_status": health_status
        }
    
    except Exception as e:
        logger.error(f"Failed to refresh storage health: {e}")
        return {
            "success": False,
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
            "error_type": type(e).__name__
        }


@router.get("/api/v1/storage/cache-info")
async def get_cache_info(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    获取健康检查缓存信息
    
    返回当前缓存状态、缓存年龄等调试信息。
    
    Returns:
        缓存信息
        
    Example Response:
        {
            "success": true,
            "timestamp": "2024-01-01T12:00:00",
            "cache_info": {
                "minio": {
                    "cached_status": true,
                    "last_check_timestamp": 1704110400.0,
                    "cache_age_seconds": 5.2,
                    "cache_valid": true
                },
                "local": {
                    "cached_status": true,
                    "last_check_timestamp": 1704110400.0,
                    "cache_age_seconds": 3.1,
                    "cache_valid": true
                },
                "config": {
                    "cache_duration": 10,
                    "check_interval": 30
                }
            }
        }
    """
    try:
        storage_manager = get_storage_manager()
        cache_info = storage_manager.health_monitor.get_cache_info()
        
        logger.debug("Storage cache info retrieved")
        
        return {
            "success": True,
            "timestamp": datetime.utcnow().isoformat(),
            "cache_info": cache_info
        }
    
    except Exception as e:
        logger.error(f"Failed to get cache info: {e}")
        return {
            "success": False,
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
            "error_type": type(e).__name__
        }


@router.get("/api/v1/storage/files")
async def list_storage_files(
    prefix: str = Query("", description="文件路径前缀过滤"),
    limit: int = Query(100, description="返回数量限制", ge=1, le=1000),
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    列出存储中的文件
    
    从活跃的存储后端列出文件。
    
    Args:
        prefix: 文件路径前缀，用于过滤
        limit: 返回的最大文件数量
    
    Returns:
        文件列表
        
    Example Response:
        {
            "success": true,
            "timestamp": "2024-01-01T12:00:00",
            "files": [
                {
                    "file_path": "avatars/1_abc123.jpg",
                    "size": 102400,
                    "last_modified": "2024-01-01T10:00:00",
                    "storage_type": "minio"
                }
            ],
            "count": 1,
            "prefix": "avatars/",
            "limit": 100
        }
    """
    try:
        storage_manager = get_storage_manager()
        raw_files = storage_manager.list_files(prefix=prefix, limit=limit)
        files = [_normalize_file_record(f) for f in raw_files]

        logger.info(f"Listed {len(files)} files with prefix '{prefix}'")

        # 汇总与文件列表同源：直接由上面同一组 normalized 记录算出，
        # 保证「文件数 / 占用空间」与下方文件清单可对账。
        total_size_bytes = sum(int(f.get("size_bytes") or 0) for f in files)
        summary = {
            "file_count": len(files),
            "total_size_bytes": total_size_bytes,
            "total_size_human": format_size(total_size_bytes),
        }

        return {
            "success": True,
            "timestamp": datetime.utcnow().isoformat(),
            "files": files,
            "summary": summary,
            "count": len(files),
            "prefix": prefix,
            "limit": limit
        }
    
    except Exception as e:
        logger.error(f"Failed to list files: {e}")
        return {
            "success": False,
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
            "error_type": type(e).__name__
        }
