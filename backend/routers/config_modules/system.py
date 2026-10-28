"""
系统信息模块
包含系统信息、数据库信息和健康检查
"""
from fastapi import APIRouter, HTTPException, Depends
from backend.middleware.auth_middleware import get_current_user
from datetime import datetime
import platform
import logging

from backend.core.database_config import db_manager, get_database_info
from backend.models.schemas import BaseResponse

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    return {"status": "ok", "time": datetime.now().isoformat()}

@router.get("/system/info", response_model=BaseResponse)
async def get_system_info(current_user: dict = Depends(get_current_user)):
    """获取系统信息"""
    try:
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "database_type": db_manager.db_type.upper()
        }
        
        # 尝试获取更多系统信息
        try:
            import psutil
            system_info.update({
                "cpu_count": psutil.cpu_count(),
                "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
                "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            })
        except ImportError:
            system_info["note"] = "部分系统信息不可用（psutil未安装）"
        
        return BaseResponse(
            message="获取系统信息成功",
            data=system_info
        )
        
    except Exception as e:
        return BaseResponse(
            message="获取系统信息失败",
            data={"error": str(e)}
        )

@router.get("/database-info", response_model=BaseResponse)
async def get_database_info_endpoint(current_user: dict = Depends(get_current_user)):
    """获取数据库信息"""
    try:
        db_info = get_database_info()
        
        # 获取数据库统计
        try:
            if db_info['is_sqlite']:
                tables_result = db_manager.execute_query("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")  # sql-portability: sqlite-branch
            else:
                # QA R7: PostgreSQL 也返回真实统计（原先固定为 0）
                tables_result = db_manager.execute_query("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            table_count = len(tables_result)

            config_result = db_manager.execute_query("SELECT COUNT(*) as count FROM user_configs")
            config_count = config_result[0]['count'] if config_result else 0

            content_result = db_manager.execute_query("SELECT COUNT(*) as count FROM generated_contents")
            content_count = content_result[0]['count'] if content_result else 0
            
            db_info.update({
                "table_count": table_count,
                "config_count": config_count,
                "content_count": content_count
            })
            
        except Exception as e:
            db_info["stats_error"] = str(e)
        
        return BaseResponse(
            message="获取数据库信息成功",
            data=db_info
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据库信息失败: {str(e)}")
