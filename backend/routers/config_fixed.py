#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统配置API路由 - 修复版

提供系统配置相关的API接口，使用统一数据库管理器
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
import sys
import os
import json
import logging
from datetime import datetime

# 配置日志
logger = logging.getLogger(__name__)

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from models.schemas import (
    BaseResponse, ErrorResponse,
    UserConfigCreate, UserConfigResponse, UserConfigList,
    SystemConfigRequest, DatabaseStatsResponse
)
from middleware.auth_middleware import get_current_user

router = APIRouter()

@router.get("/health", response_model=BaseResponse)
async def health_check():
    """健康检查"""
    return BaseResponse(message="系统配置服务正常")

@router.get("/user-config", response_model=UserConfigList)
async def get_user_configs(
    config_type: Optional[str] = Query(None, description="配置类型筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: dict = Depends(get_current_user)
):
    """获取用户配置列表"""
    try:
        # 构建基础查询条件
        where_conditions = ["user_id = ?"]
        params = [current_user["id"]]
        
        # 配置类型筛选
        if config_type:
            where_conditions.append("config_key LIKE ?")
            params.append(f"{config_type}%")
        
        where_clause = " AND ".join(where_conditions)
        
        # 总数统计
        count_query = f"SELECT COUNT(*) as count FROM user_configs WHERE {where_clause}"
        count_result = db_manager.execute_query(count_query, params)
        total = count_result[0]['count'] if count_result else 0
        
        # 分页查询
        offset = (page - 1) * page_size
        items_query = f"""
        SELECT id, user_id, config_key, config_value, created_at, updated_at 
        FROM user_configs 
        WHERE {where_clause}
        ORDER BY updated_at DESC 
        LIMIT ? OFFSET ?
        """
        
        items_result = db_manager.execute_query(items_query, params + [page_size, offset])
        
        # 手动构建响应对象
        items = []
        for row in items_result:
            config_value = json.loads(row['config_value']) if row['config_value'] else {}
            items.append(UserConfigResponse(
                id=row['id'],
                user_id=row['user_id'],
                config_key=row['config_key'],
                config_value=config_value,
                created_at=row['created_at'],
                updated_at=row['updated_at']
            ))
        
        return UserConfigList(
            items=items,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户配置失败: {str(e)}")

@router.get("/user-config/{config_key}", response_model=UserConfigResponse)
async def get_user_config(
    config_key: str,
    current_user: dict = Depends(get_current_user)
):
    """获取指定用户配置"""
    try:
        query = """
        SELECT id, user_id, config_key, config_value, created_at, updated_at 
        FROM user_configs 
        WHERE config_key = ? AND user_id = ?
        """
        
        result = db_manager.execute_query(query, [config_key, current_user["id"]])
        
        if not result:
            raise HTTPException(status_code=404, detail="配置不存在")
        
        row = result[0]
        
        # 手动构建响应对象
        config_value = json.loads(row['config_value']) if row['config_value'] else {}
        return UserConfigResponse(
            id=row['id'],
            user_id=row['user_id'],
            config_key=row['config_key'],
            config_value=config_value,
            created_at=row['created_at'],
            updated_at=row['updated_at']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户配置失败: {str(e)}")

@router.post("/user-config", response_model=BaseResponse)
async def create_or_update_user_config(
    request: SystemConfigRequest,
    current_user: dict = Depends(get_current_user)
):
    """创建或更新用户配置"""
    try:
        # 检查配置是否已存在
        check_query = """
        SELECT id, config_value, description 
        FROM user_configs 
        WHERE config_key = ? AND user_id = ?
        """
        
        result = db_manager.execute_query(check_query, [request.config_key, current_user["id"]])
        
        if result:
            existing_row = result[0]
            # 更新现有配置
            update_query = """
            UPDATE user_configs 
            SET config_value = ?, description = ?, updated_at = datetime('now')
            WHERE config_key = ? AND user_id = ?
            """
            
            db_manager.execute_update(update_query, [
                request.config_value,
                request.description,
                request.config_key,
                current_user["id"]
            ])
            
            return BaseResponse(
                message="配置更新成功",
                data={
                    "id": existing_row['id'],
                    "config_key": request.config_key,
                    "config_value": request.config_value,
                    "action": "updated"
                }
            )
        else:
            # 创建新配置
            insert_query = """
            INSERT INTO user_configs (config_key, config_value, description, user_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
            """
            
            db_manager.execute_update(insert_query, [
                request.config_key,
                request.config_value,
                request.description,
                current_user["id"]
            ])
            
            return BaseResponse(
                message="配置创建成功",
                data={
                    "config_key": request.config_key,
                    "config_value": request.config_value,
                    "action": "created"
                }
            )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"配置操作失败: {str(e)}")

@router.delete("/user-config/{config_key}", response_model=BaseResponse)
async def delete_user_config(
    config_key: str,
    current_user: dict = Depends(get_current_user)
):
    """删除用户配置"""
    try:
        # 检查配置是否存在
        check_query = """
        SELECT id FROM user_configs 
        WHERE config_key = ? AND user_id = ?
        """
        
        result = db_manager.execute_query(check_query, [config_key, current_user["id"]])
        
        if not result:
            raise HTTPException(status_code=404, detail="配置不存在")
        
        # 删除配置
        delete_query = """
        DELETE FROM user_configs 
        WHERE config_key = ? AND user_id = ?
        """
        
        db_manager.execute_update(delete_query, [config_key, current_user["id"]])
        
        return BaseResponse(
            message="配置删除成功",
            data={"config_key": config_key}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除配置失败: {str(e)}")

@router.get("/system-info", response_model=BaseResponse)
async def get_system_info():
    """获取系统信息"""
    try:
        import platform
        from datetime import datetime
        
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

@router.get("/configs/platform", response_model=BaseResponse)
async def get_platform_config(
    current_user: dict = Depends(get_current_user)
):
    """获取平台配置"""
    try:
        print("=== 专门的平台配置路由被调用 ===")
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        platform_service = SQLitePlatformConfigService()
        config_data = platform_service.get_user_platform_configs(current_user["id"])
        
        print(f"平台配置服务返回的数据: {config_data}")
        
        return BaseResponse(
            message="获取平台配置成功",
            data=config_data
        )
        
    except Exception as e:
        print(f"专门的平台配置路由异常: {e}")
        raise HTTPException(status_code=500, detail=f"获取平台配置失败: {str(e)}")

@router.post("/configs/platform", response_model=BaseResponse)
async def save_platform_config(
    config_data: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """保存平台配置"""
    try:
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        platform_service = SQLitePlatformConfigService()
        results = []
        
        # 遍历每个平台的配置
        for platform_key, platform_config in config_data.items():
            if platform_key in ["platforms", "summary"]:
                continue
                
            try:
                result = platform_service.save_platform_config(
                    current_user["id"], platform_key, platform_config
                )
                results.append(result)
            except Exception as e:
                results.append({
                    "platform": platform_key,
                    "success": False,
                    "error": str(e)
                })
        
        success_count = sum(1 for r in results if r.get("success", True))
        
        return BaseResponse(
            message=f"平台配置保存完成，成功: {success_count}/{len(results)}",
            data={
                "results": results,
                "success_count": success_count,
                "total_count": len(results)
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存平台配置失败: {str(e)}")

@router.get("/config-types", response_model=BaseResponse)
async def get_config_types():
    """获取支持的配置类型列表"""
    config_types = [
        {"key": "api", "name": "API配置", "description": "第三方API密钥和配置"},
        {"key": "database", "name": "数据库配置", "description": "数据库连接和设置"},
        {"key": "ai", "name": "AI配置", "description": "AI模型和生成参数配置"},
        {"key": "platform", "name": "平台配置", "description": "各平台发布账号和设置"},
        {"key": "system", "name": "系统配置", "description": "系统运行参数和设置"},
        {"key": "ui", "name": "界面配置", "description": "用户界面偏好设置"}
    ]
    
    return BaseResponse(
        message="获取配置类型列表成功",
        data=config_types
    )

@router.get("/database-info", response_model=BaseResponse)
async def get_database_info():
    """获取数据库信息"""
    try:
        from backend.core.database_config import get_database_info
        
        db_info = get_database_info()
        
        # 获取数据库统计
        try:
            if db_info['is_sqlite']:
                tables_result = db_manager.execute_query("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence'")
                table_count = len(tables_result)
                
                config_result = db_manager.execute_query("SELECT COUNT(*) as count FROM user_configs")
                config_count = config_result[0]['count'] if config_result else 0
                
                content_result = db_manager.execute_query("SELECT COUNT(*) as count FROM generated_contents")
                content_count = content_result[0]['count'] if content_result else 0
                
            else:
                # PostgreSQL统计（如果需要）
                table_count = 0
                config_count = 0
                content_count = 0
            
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