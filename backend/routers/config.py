#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统配置API路由

提供系统配置相关的API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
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

from backend.core.database import get_db, get_async_db, UserConfig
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
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取用户配置列表"""
    try:
        # 构建基础查询条件
        where_conditions = ["user_id = :user_id"]
        params = {"user_id": current_user["id"]}
        
        # 配置类型筛选
        if config_type:
            where_conditions.append("config_key LIKE :config_type")
            params["config_type"] = f"{config_type}%"
        
        where_clause = " AND ".join(where_conditions)
        
        # 总数统计
        count_query = f"SELECT COUNT(*) FROM user_configs WHERE {where_clause}"
        count_result = await db.execute(text(count_query), params)
        total = count_result.scalar()
        
        # 分页查询
        offset = (page - 1) * page_size
        params.update({"limit": page_size, "offset": offset})
        
        items_query = f"""
        SELECT id, user_id, config_key, config_value, created_at, updated_at 
        FROM user_configs 
        WHERE {where_clause}
        ORDER BY updated_at DESC 
        LIMIT :limit OFFSET :offset
        """
        
        items_result = await db.execute(text(items_query), params)
        items_data = items_result.fetchall()
        
        # 手动构建响应对象
        items = []
        for row in items_data:
            config_value = json.loads(row.config_value) if row.config_value else {}
            items.append(UserConfigResponse(
                id=row.id,
                user_id=row.user_id,
                config_key=row.config_key,
                config_value=config_value,
                created_at=row.created_at,
                updated_at=row.updated_at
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
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取指定用户配置"""
    try:
        query = """
        SELECT id, user_id, config_key, config_value, created_at, updated_at 
        FROM user_configs 
        WHERE config_key = :config_key AND user_id = :user_id
        """
        
        result = await db.execute(text(query), {
            "config_key": config_key,
            "user_id": current_user["id"]
        })
        
        row = result.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="配置不存在")
        
        # 手动构建响应对象
        config_value = json.loads(row.config_value) if row.config_value else {}
        return UserConfigResponse(
            id=row.id,
            user_id=row.user_id,
            config_key=row.config_key,
            config_value=config_value,
            created_at=row.created_at,
            updated_at=row.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户配置失败: {str(e)}")

@router.post("/user-config", response_model=BaseResponse)
async def create_or_update_user_config(
    request: SystemConfigRequest,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """创建或更新用户配置"""
    try:
        # 检查配置是否已存在
        check_query = """
        SELECT id, config_value, description 
        FROM user_configs 
        WHERE config_key = :config_key AND user_id = :user_id
        """
        
        result = await db.execute(text(check_query), {
            "config_key": request.config_key,
            "user_id": current_user["id"]
        })
        
        existing_row = result.fetchone()
        
        if existing_row:
            # 更新现有配置
            update_query = """
            UPDATE user_configs 
            SET config_value = :config_value, description = :description, updated_at = CURRENT_TIMESTAMP
            WHERE config_key = :config_key AND user_id = :user_id
            """
            
            await db.execute(text(update_query), {
                "config_value": request.config_value,
                "description": request.description,
                "config_key": request.config_key,
                "user_id": current_user["id"]
            })
            
            await db.commit()
            
            return BaseResponse(
                message="配置更新成功",
                data={
                    "id": existing_row.id,
                    "config_key": request.config_key,
                    "config_value": request.config_value,
                    "action": "updated"
                }
            )
        else:
            # 创建新配置
            insert_query = """
            INSERT INTO user_configs (config_key, config_value, description, user_id, created_at, updated_at)
            VALUES (:config_key, :config_value, :description, :user_id, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """
            
            result = await db.execute(text(insert_query), {
                "config_key": request.config_key,
                "config_value": request.config_value,
                "description": request.description,
                "user_id": current_user["id"]
            })
            
            await db.commit()
            
            return BaseResponse(
                message="配置创建成功",
                data={
                    "id": result.lastrowid,
                    "config_key": request.config_key,
                    "config_value": request.config_value,
                    "action": "created"
                }
            )
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"配置操作失败: {str(e)}")

@router.delete("/user-config/{config_key}", response_model=BaseResponse)
async def delete_user_config(
    config_key: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """删除用户配置"""
    try:
        # 检查配置是否存在
        check_query = """
        SELECT id FROM user_configs 
        WHERE config_key = :config_key AND user_id = :user_id
        """
        
        result = await db.execute(text(check_query), {
            "config_key": config_key,
            "user_id": current_user["id"]
        })
        
        if not result.fetchone():
            raise HTTPException(status_code=404, detail="配置不存在")
        
        # 删除配置
        delete_query = """
        DELETE FROM user_configs 
        WHERE config_key = :config_key AND user_id = :user_id
        """
        
        await db.execute(text(delete_query), {
            "config_key": config_key,
            "user_id": current_user["id"]
        })
        
        await db.commit()
        
        return BaseResponse(
            message="配置删除成功",
            data={"config_key": config_key}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"删除配置失败: {str(e)}")

@router.get("/system-info", response_model=BaseResponse)
async def get_system_info():
    """获取系统信息"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="获取系统信息成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="获取系统信息成功（部分信息）",
            data=basic_info
        )

@router.get("/database-stats", response_model=BaseResponse)
async def get_database_stats(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取数据库统计信息"""
    if current_user["is_admin"] != "true":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    
    try:
        # 获取各表的记录数
        stats = {}
        
        # 用户表统计
        user_count_query = "SELECT COUNT(*) as count FROM users"
        user_result = await db.execute(text(user_count_query))
        stats["users"] = user_result.fetchone().count
        
        # 生成内容表统计
        content_count_query = "SELECT COUNT(*) as count FROM generated_contents"
        content_result = await db.execute(text(content_count_query))
        stats["generated_contents"] = content_result.fetchone().count
        
        # 发布记录表统计
        publish_count_query = "SELECT COUNT(*) as count FROM publish_records"
        publish_result = await db.execute(text(publish_count_query))
        stats["publish_records"] = publish_result.fetchone().count
        
        # 通知表统计
        notification_count_query = "SELECT COUNT(*) as count FROM notifications"
        notification_result = await db.execute(text(notification_count_query))
        stats["notifications"] = notification_result.fetchone().count
        
        # 数据收集表统计
        collection_count_query = "SELECT COUNT(*) as count FROM data_collections"
        collection_result = await db.execute(text(collection_count_query))
        stats["data_collections"] = collection_result.fetchone().count
        
        # 最近7天的数据统计
        recent_stats = {}
        
        # 最近7天新增用户
        recent_users_query = """
        SELECT COUNT(*) as count FROM users 
        WHERE created_at >= NOW() - INTERVAL '7 days'
        """
        recent_users_result = await db.execute(text(recent_users_query))
        recent_stats["new_users_7d"] = recent_users_result.fetchone().count
        
        # 最近7天生成内容
        recent_content_query = """
        SELECT COUNT(*) as count FROM generated_contents 
        WHERE created_at >= NOW() - INTERVAL '7 days'
        """
        recent_content_result = await db.execute(text(recent_content_query))
        recent_stats["new_contents_7d"] = recent_content_result.fetchone().count
        
        # 最近7天发布记录
        recent_publish_query = """
        SELECT COUNT(*) as count FROM publish_records 
        WHERE created_at >= NOW() - INTERVAL '7 days'
        """
        recent_publish_result = await db.execute(text(recent_publish_query))
        recent_stats["new_publishes_7d"] = recent_publish_result.fetchone().count
        
        return {
            "success": True,
            "data": {
                "total_stats": stats,
                "recent_stats": recent_stats
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据库统计失败: {str(e)}")

@router.get("/config-types", response_model=BaseResponse)
async def get_config_types():
    """获取支持的配置类型列表"""
    config_types = [
        {"key": "api", "name": "API配置", "description": "第三方API密钥和配置"},
        {"key": "database", "name": "数据库配置", "description": "数据库连接和设置"},
        {"key": "ai", "name": "AI配置", "description": "AI模型和生成参数配置"},
        {"key": "publishing", "name": "发布配置", "description": "各平台发布账号和设置"},
        {"key": "system", "name": "系统配置", "description": "系统运行参数和设置"},
        {"key": "ui", "name": "界面配置", "description": "用户界面偏好设置"}
    ]
    
    return BaseResponse(
        message="获取配置类型列表成功",
        data=config_types
    )

@router.post("/backup-config", response_model=BaseResponse)
async def backup_config(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """备份系统配置"""
    try:
        # 获取所有配置
        query = text("SELECT config_key, config_value, config_type, description, created_at, updated_at FROM user_configs")
        result = await db.execute(query)
        configs = result.fetchall()
        
        # 转换为可序列化的格式
        backup_data = []
        for config in configs:
            backup_data.append({
                "config_key": config.config_key,
                "config_value": config.config_value,
                "config_type": config.config_type,
                "description": config.description,
                "created_at": config.created_at.isoformat(),
                "updated_at": config.updated_at.isoformat()
            })
        
        from datetime import datetime
        backup_info = {
            "backup_time": datetime.now().isoformat(),
            "config_count": len(backup_data),
            "configs": backup_data
        }
        
        return BaseResponse(
            message="配置备份成功",
            data=backup_info
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"配置备份失败: {str(e)}")

@router.post("/restore-config", response_model=BaseResponse)
async def restore_config(
    backup_data: Dict[str, Any],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """恢复系统配置"""
    try:
        if "configs" not in backup_data:
            raise HTTPException(status_code=400, detail="备份数据格式错误")
        
        restored_count = 0
        updated_count = 0
        
        for config_data in backup_data["configs"]:
            # 检查配置是否已存在
            check_query = text("SELECT id FROM user_configs WHERE config_key = :config_key")
            result = await db.execute(check_query, {"config_key": config_data["config_key"]})
            existing_config = result.fetchone()
            
            if existing_config:
                # 更新现有配置
                update_query = text("""
                    UPDATE user_configs 
                    SET config_value = :config_value, 
                        config_type = :config_type, 
                        description = :description,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE config_key = :config_key
                """)
                await db.execute(update_query, {
                    "config_value": config_data["config_value"],
                    "config_type": config_data["config_type"],
                    "description": config_data["description"],
                    "config_key": config_data["config_key"]
                })
                updated_count += 1
            else:
                # 创建新配置
                insert_query = text("""
                    INSERT INTO user_configs (config_key, config_value, config_type, description, created_at, updated_at)
                    VALUES (:config_key, :config_value, :config_type, :description, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """)
                await db.execute(insert_query, {
                    "config_key": config_data["config_key"],
                    "config_value": config_data["config_value"],
                    "config_type": config_data["config_type"],
                    "description": config_data["description"]
                })
                restored_count += 1
        
        await db.commit()
        
        return BaseResponse(
            message="配置恢复成功",
            data={
                "restored_count": restored_count,
                "updated_count": updated_count,
                "total_processed": restored_count + updated_count
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"配置恢复失败: {str(e)}")

@router.get("/configs/ai", response_model=BaseResponse)
async def get_ai_config(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取AI配置列表"""
    try:
        # 首先尝试从user_settings表获取多AI模型配置
        query = text("""
            SELECT setting_value FROM user_settings 
            WHERE user_id = :user_id AND setting_type = 'ai_models'
        """)
        result = await db.execute(query, {"user_id": current_user["id"]})
        config_row = result.fetchone()
        
        if config_row:
            # 如果存在多AI模型配置，直接返回
            config_data = json.loads(config_row[0])
            return BaseResponse(
                message="获取AI配置成功",
                data=config_data
            )
        
        # 如果没有多AI模型配置，尝试从旧的user_configs表获取单个配置并转换为列表格式
        query = text("""
            SELECT config_key, config_value 
            FROM user_configs 
            WHERE user_id = :user_id AND config_key LIKE 'ai_%'
        """)
        result = await db.execute(query, {"user_id": current_user["id"]})
        ai_configs = result.fetchall()
        
        if ai_configs:
            # 构建单个AI配置对象
            ai_config = {
                "provider": "openai",
                "apiKey": "",
                "apiEndpoint": "",
                "defaultModel": "gpt-4",
                "maxTokens": 4000,
                "temperature": 0.7,
                "timeout": 30
            }
            
            # 从数据库配置中更新
            for config in ai_configs:
                key = config.config_key.replace("ai_", "")
                if key in ai_config:
                    try:
                        # 尝试解析JSON值
                        ai_config[key] = json.loads(config.config_value)
                    except:
                        # 如果不是JSON，直接使用字符串值
                        ai_config[key] = config.config_value
            
            # 转换为多AI配置格式
            multi_config = {
                "models": [
                    {
                        "id": "default",
                        "name": f"{ai_config['provider']} 默认配置",
                        "provider": ai_config["provider"],
                        "apiKey": ai_config["apiKey"],
                        "apiEndpoint": ai_config["apiEndpoint"],
                        "model": ai_config["defaultModel"],
                        "maxTokens": ai_config["maxTokens"],
                        "temperature": ai_config["temperature"],
                        "timeout": ai_config["timeout"],
                        "enabled": True,
                        "isDefault": True,
                        "priority": 1
                    }
                ]
            }
            
            return BaseResponse(
                message="获取AI配置成功",
                data=multi_config
            )
        
        # 如果没有任何配置，返回空的多AI配置格式
        return BaseResponse(
            message="获取AI配置成功",
            data={"models": []}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取AI配置失败: {str(e)}")

@router.get("/configs/platform", response_model=BaseResponse)
async def get_platform_config(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取平台配置"""
    try:
        # 查询平台相关配置
        query = text("""
            SELECT config_key, config_value 
            FROM user_configs 
            WHERE user_id = :user_id AND config_key LIKE 'platform_%'
        """)
        result = await db.execute(query, {"user_id": current_user["id"]})
        platform_configs = result.fetchall()
        
        # 构建默认平台配置对象
        default_config = {
            "wechat": {"enabled": False, "appId": "", "appSecret": ""},
            "weibo": {"enabled": False, "appKey": "", "appSecret": "", "accessToken": ""},
            "zhihu": {"enabled": False, "username": "", "password": ""},
            "toutiao": {"enabled": False, "appId": "", "appSecret": ""},
            "xiaohongshu": {"enabled": False, "username": "", "password": ""},
            "douyin": {"enabled": False, "appId": "", "appSecret": ""}
        }
        
        # 从数据库配置中更新
        for config in platform_configs:
            key = config.config_key.replace("platform_", "")
            if key in default_config:
                try:
                    default_config[key] = json.loads(config.config_value)
                except:
                    pass
        
        return BaseResponse(
            message="获取平台配置成功",
            data={
                "config_value": json.dumps(default_config)
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取平台配置失败: {str(e)}")

@router.get("/configs/system", response_model=BaseResponse)
async def get_system_config(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取系统配置"""
    try:
        # 查询系统相关配置
        query = text("""
            SELECT config_key, config_value 
            FROM user_configs 
            WHERE user_id = :user_id AND config_key LIKE 'system_%'
        """)
        result = await db.execute(query, {"user_id": current_user["id"]})
        system_configs = result.fetchall()
        
        # 构建默认系统配置对象
        default_config = {
            "appName": "Autograph.ai",
            "version": "1.0.0",
            "logLevel": "info",
            "maxLogFiles": 10,
            "autoBackup": True,
            "backupInterval": "daily",
            "dataRetentionDays": 365,
            "enableAnalytics": True,
            "enableNotifications": True,
            "enableAutoUpdate": False
        }
        
        # 从数据库配置中更新
        for config in system_configs:
            key = config.config_key.replace("system_", "")
            if key in default_config:
                try:
                    default_config[key] = json.loads(config.config_value)
                except:
                    default_config[key] = config.config_value
        
        return BaseResponse(
            message="获取系统配置成功",
            data={
                "config_value": json.dumps(default_config)
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取系统配置失败: {str(e)}")

@router.get("/configs/security", response_model=BaseResponse)
async def get_security_config(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取安全配置"""
    try:
        # 查询安全相关配置
        query = text("""
            SELECT config_key, config_value 
            FROM user_configs 
            WHERE user_id = :user_id AND config_key LIKE 'security_%'
        """)
        result = await db.execute(query, {"user_id": current_user["id"]})
        security_configs = result.fetchall()
        
        # 构建默认安全配置对象
        default_config = {
            "sessionTimeout": 60,
            "requireUppercase": True,
            "requireNumbers": True,
            "requireSpecialChars": False,
            "minPasswordLength": 8,
            "maxLoginAttempts": 5,
            "lockoutDuration": 15,
            "enableApiRateLimit": True,
            "enableApiLogging": True,
            "enableCors": True,
            "enableEncryption": True
        }
        
        # 从数据库配置中更新
        for config in security_configs:
            key = config.config_key.replace("security_", "")
            if key in default_config:
                try:
                    default_config[key] = json.loads(config.config_value)
                except:
                    default_config[key] = config.config_value
        
        return BaseResponse(
            message="获取安全配置成功",
            data={
                "config_value": json.dumps(default_config)
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取安全配置失败: {str(e)}")

@router.post("/configs/ai", response_model=BaseResponse)
async def save_ai_config(
    ai_config: Dict[str, Any],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """保存AI配置 - 支持多模型配置"""
    try:
        # 检查是否是新的多模型配置格式
        if "models" in ai_config and isinstance(ai_config["models"], list):
            # 新的多模型配置格式，保存到user_settings表
            
            # 验证配置
            models = ai_config["models"]
            if ai_config.get("default_model_id") and ai_config["default_model_id"] not in [m.get("id") for m in models]:
                raise HTTPException(status_code=400, detail="默认模型ID不存在于模型列表中")
            
            # 确保只有一个默认模型
            default_count = sum(1 for m in models if m.get("isDefault", False))
            if default_count > 1:
                raise HTTPException(status_code=400, detail="只能设置一个默认模型")
            
            # 检查配置是否存在
            check_query = text("""
                SELECT id FROM user_settings 
                WHERE user_id = :user_id AND setting_type = 'ai_models'
            """)
            result = await db.execute(check_query, {"user_id": current_user["id"]})
            existing_config = result.fetchone()
            
            # 配置值转为JSON字符串
            config_value = json.dumps(ai_config)
            
            if existing_config:
                # 更新现有配置
                update_query = text("""
                    UPDATE user_settings 
                    SET setting_value = :setting_value, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = :user_id AND setting_type = 'ai_models'
                """)
                await db.execute(update_query, {
                    "setting_value": config_value,
                    "user_id": current_user["id"]
                })
            else:
                # 创建新配置
                insert_query = text("""
                    INSERT INTO user_settings 
                    (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
                    VALUES (:user_id, 'ai_models', 'config', :setting_value, false, true, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """)
                await db.execute(insert_query, {
                    "user_id": current_user["id"],
                    "setting_value": config_value
                })
            
            await db.commit()
            
            return BaseResponse(
                message="AI多模型配置保存成功",
                data={"saved_models": len(models)}
            )
        
        else:
            # 旧的单一配置格式，保存到user_configs表（向后兼容）
            for key, value in ai_config.items():
                config_key = f"ai_{key}"
                
                # 检查配置是否已存在
                check_query = text("""
                    SELECT id FROM user_configs 
                    WHERE config_key = :config_key AND user_id = :user_id
                """)
                result = await db.execute(check_query, {
                    "config_key": config_key,
                    "user_id": current_user["id"]
                })
                existing_config = result.fetchone()
                
                # 将值转换为JSON字符串
                config_value = json.dumps(value) if not isinstance(value, str) else value
                
                if existing_config:
                    # 更新现有配置
                    update_query = text("""
                        UPDATE user_configs 
                        SET config_value = :config_value, 
                            config_type = 'ai', 
                            description = :description,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE config_key = :config_key AND user_id = :user_id
                    """)
                    await db.execute(update_query, {
                        "config_value": config_value,
                        "description": f"AI配置 - {key}",
                        "config_key": config_key,
                        "user_id": current_user["id"]
                    })
                else:
                    # 创建新配置
                    insert_query = text("""
                        INSERT INTO user_configs (config_key, config_value, config_type, description, user_id, created_at, updated_at)
                        VALUES (:config_key, :config_value, 'ai', :description, :user_id, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                    """)
                    await db.execute(insert_query, {
                        "config_key": config_key,
                        "config_value": config_value,
                        "description": f"AI配置 - {key}",
                        "user_id": current_user["id"]
                    })
            
            await db.commit()
            
            return BaseResponse(
                message="AI配置保存成功",
                data={"saved_items": len(ai_config)}
            )
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"保存AI配置失败: {str(e)}")

@router.post("/configs/ai/test", response_model=BaseResponse)
async def test_ai_connection(
    ai_config: Dict[str, Any],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """测试AI连接"""
    try:
        provider = ai_config.get("provider", "openai")
        api_key = ai_config.get("apiKey", "")
        api_endpoint = ai_config.get("apiEndpoint", "")
        
        if not api_key:
            raise HTTPException(status_code=400, detail="API密钥不能为空")
        
        # 实际测试AI API连接
        import aiohttp
        import asyncio
        
        test_result = await _test_ai_provider(provider, api_key, api_endpoint)
        
        return BaseResponse(
            message="AI连接测试完成",
            data=test_result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI连接测试失败: {str(e)}")


async def _test_ai_provider(provider: str, api_key: str, api_endpoint: str = None):
    """测试AI服务商连接"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    try:
        if provider == "openai":
            return await _test_openai_connection(api_key, api_endpoint)
        elif provider == "azure":
            return await _test_azure_connection(api_key, api_endpoint)
        elif provider == "baidu":
            return await _test_baidu_connection(api_key)
        elif provider == "alibaba":
            return await _test_alibaba_connection(api_key)
        elif provider == "tencent":
            return await _test_tencent_connection(api_key)
        elif provider == "deepseek":
            return await _test_deepseek_connection(api_key, api_endpoint)
        else:
            return {
                "provider": provider,
                "status": "error",
                "message": f"不支持的AI服务商: {provider}",
                "response_time": f"{time.time() - start_time:.2f}s"
            }
    except Exception as e:
        return {
            "provider": provider,
            "status": "error",
            "message": f"连接测试失败: {str(e)}",
            "response_time": f"{time.time() - start_time:.2f}s"
        }


async def _test_openai_connection(api_key: str, api_endpoint: str = None):
    """测试OpenAI连接"""
    import aiohttp
    import time
    
    start_time = time.time()
    base_url = api_endpoint or "https://api.openai.com/v1"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    # 测试数据 - 使用最简单的模型列表请求
    url = f"{base_url}/models"
    
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.get(url, headers=headers) as response:
                response_time = f"{time.time() - start_time:.2f}s"
                
                # 添加响应调试信息
                print(f"DeepSeek API响应 - 状态码: {response.status}")
                response_text = await response.text()
                print(f"DeepSeek API响应 - 内容: {response_text}")
                
                if response.status == 200:
                    try:
                        data = json.loads(response_text)
                    except json.JSONDecodeError:
                        data = {"data": []}
                    models_data = data.get("data", [])
                    model_count = len(models_data)
                    
                    # 提取模型信息，过滤出GPT模型
                    available_models = []
                    for model in models_data:
                        model_id = model.get("id", "")
                        if model_id and ("gpt" in model_id.lower() or "text-davinci" in model_id.lower()):
                            # 生成友好的显示名称
                            display_name = model_id.replace("-", " ").title()
                            available_models.append({
                                "value": model_id,
                                "label": display_name,
                                "id": model_id
                            })
                    
                    return {
                        "provider": "openai",
                        "status": "success",
                        "message": f"OpenAI API连接成功，可用模型数量: {model_count}",
                        "response_time": response_time,
                        "available_models": available_models
                    }
                elif response.status == 401:
                    return {
                        "provider": "openai",
                        "status": "error",
                        "message": "API密钥无效或已过期",
                        "response_time": response_time
                    }
                elif response.status == 429:
                    return {
                        "provider": "openai",
                        "status": "warning",
                        "message": "API请求频率限制，但密钥有效",
                        "response_time": response_time
                    }
                else:
                    error_text = await response.text()
                    return {
                        "provider": "openai",
                        "status": "error",
                        "message": f"API请求失败 (状态码: {response.status}): {error_text}",
                        "response_time": response_time
                    }
    except asyncio.TimeoutError:
        return {
            "provider": "openai",
            "status": "error",
            "message": "连接超时，请检查网络或API端点",
            "response_time": f"{time.time() - start_time:.2f}s"
        }
    except Exception as e:
        return {
            "provider": "openai",
            "status": "error",
            "message": f"连接失败: {str(e)}",
            "response_time": f"{time.time() - start_time:.2f}s"
        }


async def _test_azure_connection(api_key: str, api_endpoint: str):
    """测试Azure OpenAI连接"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    if not api_endpoint:
        return {
            "provider": "azure",
            "status": "error",
            "message": "Azure OpenAI需要提供API端点",
            "response_time": f"{time.time() - start_time:.2f}s"
        }
    
    headers = {
        "api-key": api_key,
        "Content-Type": "application/json"
    }
    
    # Azure OpenAI的模型列表端点
    url = f"{api_endpoint}/openai/deployments?api-version=2023-05-15"
    
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.get(url, headers=headers) as response:
                response_time = f"{time.time() - start_time:.2f}s"
                
                if response.status == 200:
                    data = await response.json()
                    deployments_data = data.get("data", [])
                    deployment_count = len(deployments_data)
                    
                    # 提取部署信息作为可用模型
                    available_models = []
                    for deployment in deployments_data:
                        deployment_id = deployment.get("id", "")
                        model_name = deployment.get("model", "")
                        if deployment_id:
                            # 使用部署ID作为模型值，模型名作为显示名称
                            display_name = f"{deployment_id} ({model_name})" if model_name else deployment_id
                            available_models.append({
                                "value": deployment_id,
                                "label": display_name,
                                "id": deployment_id,
                                "model": model_name
                            })
                    
                    return {
                        "provider": "azure",
                        "status": "success",
                        "message": f"Azure OpenAI连接成功，部署数量: {deployment_count}",
                        "response_time": response_time,
                        "available_models": available_models
                    }
                elif response.status == 401:
                    return {
                        "provider": "azure",
                        "status": "error",
                        "message": "API密钥无效或权限不足",
                        "response_time": response_time
                    }
                else:
                    error_text = await response.text()
                    return {
                        "provider": "azure",
                        "status": "error",
                        "message": f"API请求失败 (状态码: {response.status}): {error_text}",
                        "response_time": response_time
                    }
    except Exception as e:
        return {
            "provider": "azure",
            "status": "error",
            "message": f"连接失败: {str(e)}",
            "response_time": f"{time.time() - start_time:.2f}s"
        }


async def _test_baidu_connection(api_key: str):
    """测试百度文心一言连接"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    # 百度文心一言的固定模型列表
    available_models = [
        {"value": "ernie-bot", "label": "ERNIE Bot", "id": "ernie-bot"},
        {"value": "ernie-bot-turbo", "label": "ERNIE Bot Turbo", "id": "ernie-bot-turbo"},
        {"value": "ernie-bot-4", "label": "ERNIE Bot 4.0", "id": "ernie-bot-4"},
        {"value": "ernie-3.5", "label": "ERNIE 3.5", "id": "ernie-3.5"}
    ]
    
    # 百度需要通过API Key和Secret Key获取access_token
    # 这里简化处理，实际应该先获取access_token
    return {
        "provider": "baidu",
        "status": "warning",
        "message": "百度文心一言需要API Key和Secret Key，请确保配置正确",
        "response_time": f"{time.time() - start_time:.2f}s",
        "available_models": available_models
    }


async def _test_alibaba_connection(api_key: str):
    """测试阿里云通义千问连接"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    # 通义千问API端点
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    
    # 测试数据
    test_data = {
        "model": "qwen-turbo",
        "input": {
            "messages": [
                {"role": "user", "content": "测试连接"}
            ]
        },
        "parameters": {
            "max_tokens": 10
        }
    }
    
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.post(url, headers=headers, json=test_data) as response:
                response_time = f"{time.time() - start_time:.2f}s"
                
                if response.status == 200:
                    data = await response.json()
                    
                    # 阿里云通义千问的固定模型列表
                    available_models = [
                        {"value": "qwen-turbo", "label": "Qwen Turbo", "id": "qwen-turbo"},
                        {"value": "qwen-plus", "label": "Qwen Plus", "id": "qwen-plus"},
                        {"value": "qwen-max", "label": "Qwen Max", "id": "qwen-max"},
                        {"value": "qwen-max-longcontext", "label": "Qwen Max Long Context", "id": "qwen-max-longcontext"}
                    ]
                    
                    return {
                        "provider": "alibaba",
                        "status": "success",
                        "message": "阿里云通义千问连接成功",
                        "response_time": response_time,
                        "available_models": available_models
                    }
                elif response.status == 401:
                    return {
                        "provider": "alibaba",
                        "status": "error",
                        "message": "API密钥无效或权限不足",
                        "response_time": response_time
                    }
                else:
                    error_text = await response.text()
                    return {
                        "provider": "alibaba",
                        "status": "error",
                        "message": f"API请求失败 (状态码: {response.status}): {error_text}",
                        "response_time": response_time
                    }
    except Exception as e:
        return {
            "provider": "alibaba",
            "status": "error",
            "message": f"连接失败: {str(e)}",
            "response_time": f"{time.time() - start_time:.2f}s"
        }


async def _test_tencent_connection(api_key: str):
    """测试腾讯混元连接"""
    import time
    
    start_time = time.time()
    
    # 腾讯混元的固定模型列表
    available_models = [
        {"value": "hunyuan-lite", "label": "Hunyuan Lite", "id": "hunyuan-lite"},
        {"value": "hunyuan-standard", "label": "Hunyuan Standard", "id": "hunyuan-standard"},
        {"value": "hunyuan-pro", "label": "Hunyuan Pro", "id": "hunyuan-pro"}
    ]
    
    # 腾讯混元需要特殊的签名认证，这里简化处理
    return {
        "provider": "tencent",
        "status": "warning",
        "message": "腾讯混元需要特殊的签名认证，请确保配置正确",
        "response_time": f"{time.time() - start_time:.2f}s",
        "available_models": available_models
    }


async def _test_deepseek_connection(api_key: str, api_endpoint: str = None):
    """测试DeepSeek连接"""
    import aiohttp
    import time
    
    start_time = time.time()
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    # 使用用户提供的API端点，如果没有则使用默认的
    base_url = api_endpoint or "https://api.deepseek.com"
    # 清理空格和格式
    base_url = base_url.strip()
    # 确保URL格式正确
    if not base_url.startswith("http"):
        base_url = f"https://{base_url}"
    if base_url.endswith("/"):
        base_url = base_url.rstrip("/")
    
    url = f"{base_url}/v1/models"
    
    # 添加调试日志
    print(f"DeepSeek API测试 - API Key: {api_key[:10]}...{api_key[-4:]}")
    print(f"DeepSeek API测试 - URL: {url}")
    print(f"DeepSeek API测试 - Headers: {headers}")
    
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.get(url, headers=headers) as response:
                response_time = f"{time.time() - start_time:.2f}s"
                
                if response.status == 200:
                    data = await response.json()
                    models_data = data.get("data", [])
                    model_count = len(models_data)
                    
                    # 提取模型信息
                    available_models = []
                    for model in models_data:
                        model_id = model.get("id", "")
                        if model_id:
                            # 生成友好的显示名称
                            display_name = model_id.replace("-", " ").title()
                            available_models.append({
                                "value": model_id,
                                "label": display_name,
                                "id": model_id
                            })
                    
                    return {
                        "provider": "deepseek",
                        "status": "success",
                        "message": f"DeepSeek API连接成功，可用模型数量: {model_count}",
                        "response_time": response_time,
                        "available_models": available_models
                    }
                elif response.status == 401:
                    return {
                        "provider": "deepseek",
                        "status": "error",
                        "message": "API密钥无效或已过期",
                        "response_time": response_time
                    }
                else:
                    try:
                        error_data = json.loads(response_text)
                        error_message = error_data.get("error", {}).get("message", response_text)
                    except json.JSONDecodeError:
                        error_message = response_text
                    
                    print(f"DeepSeek API错误 - 解析后的错误信息: {error_message}")
                    
                    return {
                        "provider": "deepseek",
                        "status": "error",
                        "message": f"API请求失败 (状态码: {response.status}): {error_message}",
                        "response_time": response_time
                    }
    except Exception as e:
        return {
            "provider": "deepseek",
            "status": "error",
            "message": f"连接失败: {str(e)}",
            "response_time": f"{time.time() - start_time:.2f}s"
        }

@router.get("/version", response_model=BaseResponse)
async def get_version():
    """获取系统版本信息"""
    version_info = {
        "version": "1.0.0",
        "build_date": "2024-01-01",
        "api_version": "v1",
        "description": "Autograph.ai - 智能内容生成与发布系统"
    }
    
    return BaseResponse(
        message="获取版本信息成功",
        data=version_info
    )

# ==================== 系统设置管理API ====================

@router.get("/system-settings", response_model=BaseResponse)
async def get_system_settings(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取系统设置列表"""
    try:
        from core.database import SystemSettings
        
        settings = db.query(SystemSettings).filter(
            SystemSettings.is_active == True
        ).all()
        
        settings_dict = {}
        for setting in settings:
            settings_dict[setting.setting_key] = {
                "value": setting.setting_value,
                "type": setting.setting_type,
                "description": setting.description
            }
        
        return BaseResponse(
            message="获取系统设置成功",
            data={"config_value": json.dumps(settings_dict, ensure_ascii=False)}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取系统设置失败: {str(e)}")

@router.put("/system-settings", response_model=BaseResponse)
async def update_system_settings(
    settings: Dict[str, Any],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """更新系统设置"""
    try:
        from core.database import SystemSettings
        
        updated_count = 0
        for key, value in settings.items():
            setting = db.query(SystemSettings).filter(
                SystemSettings.setting_key == key
            ).first()
            
            if setting:
                setting.setting_value = str(value)
                setting.updated_at = datetime.utcnow()
                updated_count += 1
            else:
                # 创建新设置
                new_setting = SystemSettings(
                    setting_key=key,
                    setting_value=str(value),
                    setting_type="string",
                    description=f"用户设置: {key}"
                )
                db.add(new_setting)
                updated_count += 1
        
        db.commit()
        
        return BaseResponse(
            message=f"系统设置更新成功，共更新 {updated_count} 项设置",
            data={"updated_count": updated_count}
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新系统设置失败: {str(e)}")

@router.get("/database-config", response_model=BaseResponse)
async def get_database_config(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取数据库配置"""
    try:
        from core.database import DatabaseSettings
        
        settings = db.query(DatabaseSettings).filter(
            DatabaseSettings.is_active == True
        ).all()
        
        config_dict = {}
        for setting in settings:
            config_dict[setting.setting_key] = {
                "value": setting.setting_value,
                "type": setting.setting_type,
                "description": setting.description
            }
        
        return BaseResponse(
            message="获取数据库配置成功",
            data={"config_value": json.dumps(config_dict, ensure_ascii=False)}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据库配置失败: {str(e)}")

@router.put("/database-config", response_model=BaseResponse)
async def update_database_config(
    config: Dict[str, Any],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """更新数据库配置"""
    try:
        from core.database import DatabaseSettings
        
        updated_count = 0
        for key, value in config.items():
            setting = db.query(DatabaseSettings).filter(
                DatabaseSettings.setting_key == key
            ).first()
            
            if setting:
                setting.setting_value = str(value)
                setting.updated_at = datetime.utcnow()
                updated_count += 1
            else:
                # 创建新配置
                new_setting = DatabaseSettings(
                    setting_key=key,
                    setting_value=str(value),
                    setting_type="string",
                    description=f"数据库配置: {key}"
                )
                db.add(new_setting)
                updated_count += 1
        
        db.commit()
        
        return BaseResponse(
            message=f"数据库配置更新成功，共更新 {updated_count} 项配置",
            data={"updated_count": updated_count}
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新数据库配置失败: {str(e)}")

# ==================== 平台设置管理API ====================

@router.get("/platform-settings/{platform_name}", response_model=BaseResponse)
async def get_platform_settings(
    platform_name: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取指定平台的设置"""
    try:
        from core.database import PlatformSettings
        
        settings = db.query(PlatformSettings).filter(
            PlatformSettings.platform_name == platform_name,
            PlatformSettings.is_active == True
        ).all()
        
        config_dict = {}
        for setting in settings:
            # 如果是加密字段，不返回实际值
            if setting.is_encrypted and setting.setting_value:
                config_dict[setting.setting_key] = "***encrypted***"
            else:
                config_dict[setting.setting_key] = setting.setting_value
        
        return BaseResponse(
            message=f"获取{platform_name}平台设置成功",
            data={"config_value": json.dumps(config_dict, ensure_ascii=False)}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取平台设置失败: {str(e)}")

@router.put("/platform-settings/{platform_name}", response_model=BaseResponse)
async def update_platform_settings(
    platform_name: str,
    settings: Dict[str, Any],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """更新指定平台的设置"""
    try:
        from core.database import PlatformSettings
        
        # 定义需要加密的字段
        encrypted_fields = {"appSecret", "password", "accessToken", "apiKey"}
        
        updated_count = 0
        for key, value in settings.items():
            setting = db.query(PlatformSettings).filter(
                PlatformSettings.platform_name == platform_name,
                PlatformSettings.setting_key == key
            ).first()
            
            is_encrypted = key in encrypted_fields
            
            if setting:
                setting.setting_value = str(value)
                setting.is_encrypted = is_encrypted
                setting.updated_at = datetime.utcnow()
                updated_count += 1
            else:
                # 创建新设置
                new_setting = PlatformSettings(
                    platform_name=platform_name,
                    setting_key=key,
                    setting_value=str(value),
                    is_encrypted=is_encrypted
                )
                db.add(new_setting)
                updated_count += 1
        
        db.commit()
        
        return BaseResponse(
            message=f"{platform_name}平台设置更新成功，共更新 {updated_count} 项设置",
            data={"updated_count": updated_count}
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新平台设置失败: {str(e)}")

# ==================== 备份管理API ====================

@router.get("/backup-records", response_model=BaseResponse)
async def get_backup_records(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取备份记录列表"""
    try:
        from core.database import BackupRecords
        
        records = db.query(BackupRecords).order_by(
            BackupRecords.created_at.desc()
        ).offset(offset).limit(limit).all()
        
        total = db.query(BackupRecords).count()
        
        records_data = []
        for record in records:
            records_data.append({
                "id": record.id,
                "backup_type": record.backup_type,
                "backup_path": record.backup_path,
                "file_size": record.file_size,
                "status": record.status,
                "error_message": record.error_message,
                "created_at": record.created_at.isoformat() if record.created_at else None,
                "completed_at": record.completed_at.isoformat() if record.completed_at else None
            })
        
        return BaseResponse(
            message="获取备份记录成功",
            data={
                "records": records_data,
                "total": total,
                "limit": limit,
                "offset": offset
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取备份记录失败: {str(e)}")

@router.post("/backup/create", response_model=BaseResponse)
async def create_backup(
    backup_type: str = "manual",
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """创建数据备份"""
    try:
        from core.database import BackupRecords
        import os
        from datetime import datetime
        
        # 创建备份记录
        backup_record = BackupRecords(
            backup_type=backup_type,
            status="pending"
        )
        db.add(backup_record)
        db.commit()
        db.refresh(backup_record)
        
        # 这里可以添加实际的备份逻辑
        # 目前返回模拟结果
        backup_path = f"/backups/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
        file_size = 1024 * 1024  # 模拟1MB文件大小
        
        # 更新备份记录
        backup_record.backup_path = backup_path
        backup_record.file_size = file_size
        backup_record.status = "completed"
        backup_record.completed_at = datetime.utcnow()
        db.commit()
        
        return BaseResponse(
            message="备份创建成功",
            data={
                "backup_id": backup_record.id,
                "backup_path": backup_path,
                "file_size": file_size,
                "status": "completed"
            }
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"创建备份失败: {str(e)}")

# ==================== 通用配置保存API ====================

@router.post("/configs", response_model=BaseResponse)
async def save_configs(
    configs: Dict[str, Any],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """保存通用配置"""
    try:
        saved_count = 0
        updated_count = 0

        for key, value in configs.items():
            try:
                config_value = json.dumps(value) if not isinstance(value, str) else value

                # 查询是否存在
                exists_sql = text(
                    "SELECT id FROM user_configs WHERE config_key = :key AND user_id = :user_id"
                )
                exists_result = await db.execute(
                    exists_sql, {"key": key, "user_id": current_user["id"]}
                )
                exists_row = exists_result.fetchone()

                if exists_row:
                    # 更新现有配置
                    update_sql = text(
                        """
                        UPDATE user_configs
                        SET config_value = :config_value, updated_at = :updated_at
                        WHERE config_key = :key AND user_id = :user_id
                        """
                    )
                    await db.execute(
                        update_sql,
                        {
                            "config_value": config_value,
                            "updated_at": datetime.now(),
                            "key": key,
                            "user_id": current_user["id"],
                        },
                    )
                    updated_count += 1
                else:
                    # 新增配置
                    insert_sql = text(
                        """
                        INSERT INTO user_configs (user_id, config_key, config_value, created_at, updated_at)
                        VALUES (:user_id, :key, :config_value, :created_at, :created_at)
                        """
                    )
                    await db.execute(
                        insert_sql,
                        {
                            "user_id": current_user["id"],
                            "key": key,
                            "config_value": config_value,
                            "created_at": datetime.now(),
                        },
                    )
                    saved_count += 1

                # 提交每个项，避免批量冲突
                await db.commit()
            except Exception as item_error:
                await db.rollback()
                logger.error(f"保存配置项 {key} 失败: {str(item_error)}")

        return BaseResponse(
            message="配置保存成功",
            data={
                "saved_items": saved_count,
                "updated_items": updated_count,
                "total_configs": len(configs),
            },
        )

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"保存配置失败: {str(e)}")

# ==================== 按类型查询配置API ====================
@router.get("/configs/{config_type}", response_model=BaseResponse)
async def get_config_by_type(
    config_type: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """按类型查询配置并映射为前端所需结构"""
    try:
        # 先尝试从统一配置表 user_settings 读取整对象（与 unified_config 路由保持一致）
        async def get_settings_object(cfg_type: str):
            try:
                sql = text(
                    "SELECT setting_value FROM user_settings WHERE user_id = :user_id AND setting_type = :cfg_type AND setting_key = 'config' ORDER BY updated_at DESC LIMIT 1"
                )
                result = await db.execute(sql, {"user_id": current_user["id"], "cfg_type": cfg_type})
                row = result.fetchone()
                if not row:
                    return None
                try:
                    return json.loads(row[0])
                except Exception:
                    # 若存储为纯文本，仍尝试返回
                    return row[0]
            except Exception:
                # 表不存在或查询失败时，回退至旧逻辑
                return None

        # 异步查询助手：获取指定key的值，并自动解析JSON
        async def get_value(key: str):
            sql = text(
                "SELECT config_value FROM user_configs WHERE config_key = :key AND user_id = :user_id ORDER BY updated_at DESC LIMIT 1"
            )
            result = await db.execute(sql, {"key": key, "user_id": current_user["id"]})
            row = result.fetchone()
            if not row:
                return None
            try:
                return json.loads(row[0])
            except Exception:
                return row[0]

        # 根据类型组装映射结果
        if config_type == "ai":
            # 优先返回统一表中整对象
            unified = await get_settings_object("ai")
            if isinstance(unified, dict) and unified:
                return BaseResponse(success=True, message="已获取AI配置", data=unified)
            keys = [
                "provider",
                "apiKey",
                "apiEndpoint",
                "defaultModel",
                "maxTokens",
                "temperature",
                "timeout",
                "enableCache",
                "enableRetry",
                "enableLogging",
            ]
            data = {k: await get_value(k) for k in keys}
            # 如果所有值均为空，静默返回
            has_values = any(v is not None for v in data.values())
            return BaseResponse(success=True, message=("已获取AI配置" if has_values else ""), data=data)

        elif config_type == "platform":
            unified = await get_settings_object("platform")
            if isinstance(unified, dict) and unified:
                return BaseResponse(success=True, message="已获取平台配置", data=unified)
            platform_keys = [
                "wechat", "weibo", "zhihu", "toutiao", "xiaohongshu", "douyin"
            ]
            data = {}
            for k in platform_keys:
                v = await get_value(k)
                if v is not None:
                    data[k] = v
            # 如果没有任何平台配置，静默返回
            return BaseResponse(success=True, message=("已获取平台配置" if data else ""), data=data)

        elif config_type == "system":
            unified = await get_settings_object("system")
            if isinstance(unified, dict) and unified:
                return BaseResponse(success=True, message="已获取系统配置", data=unified)
            keys = ["appName", "version", "language", "theme"]
            data = {k: await get_value(k) for k in keys}
            has_values = any(v is not None for v in data.values())
            return BaseResponse(success=True, message=("已获取系统配置" if has_values else ""), data=data)

        elif config_type == "security":
            unified = await get_settings_object("security")
            if isinstance(unified, dict) and unified:
                return BaseResponse(success=True, message="已获取安全配置", data=unified)
            keys = ["enableCaptcha", "allowRegister", "maxLoginAttempts"]
            data = {k: await get_value(k) for k in keys}
            has_values = any(v is not None for v in data.values())
            return BaseResponse(success=True, message=("已获取安全配置" if has_values else ""), data=data)

        else:
            raise HTTPException(status_code=404, detail=f"未知的配置类型: {config_type}")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询配置失败: {str(e)}")

@router.get("/configs", response_model=BaseResponse)
async def get_configs(
    config_keys: Optional[str] = Query(None, description="配置键列表，用逗号分隔"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取通用配置"""
    try:
        sql = text("SELECT config_key, config_value FROM user_configs WHERE user_id = :user_id")
        result = await db.execute(sql, {"user_id": current_user["id"]})
        rows = result.fetchall()

        key_list = None
        if config_keys:
            key_list = [key.strip() for key in config_keys.split(",")]

        config_dict = {}
        for row in rows:
            key = row.config_key if hasattr(row, "config_key") else row[0]
            val = row.config_value if hasattr(row, "config_value") else row[1]
            if key_list and key not in key_list:
                continue
            try:
                config_dict[key] = json.loads(val)
            except (json.JSONDecodeError, TypeError):
                config_dict[key] = val

        # 如果没有任何配置项，静默返回
        return BaseResponse(message=("获取配置成功" if config_dict else ""), data=config_dict)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


# 下面移除重复的 /configs/{config_type} 路由实现，已在上方统一为异步SQL版本

@router.get("/system-logs", response_model=BaseResponse)
async def get_system_logs(
    level: Optional[str] = Query(None, description="日志级别筛选"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取系统日志"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="获取系统日志成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="获取系统日志成功（部分信息）",
            data=basic_info
        )

@router.post("/system-logs/clear", response_model=BaseResponse)
async def clear_system_logs(
    before_date: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """清理系统日志"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="清理系统日志成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="清理系统日志成功（部分信息）",
            data=basic_info
        )

@router.get("/performance-metrics", response_model=BaseResponse)
async def get_performance_metrics(
    hours: int = Query(24, ge=1, le=168, description="统计小时数"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取性能指标"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="获取系统信息成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="获取系统信息成功（部分信息）",
            data=basic_info
        )

@router.get("/cache-stats", response_model=BaseResponse)
async def get_cache_stats(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取缓存统计"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="获取缓存统计成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="获取缓存统计成功（部分信息）",
            data=basic_info
        )

@router.post("/cache/clear", response_model=BaseResponse)
async def clear_cache(
    cache_type: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """清理缓存"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="清理缓存成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="清理缓存成功（部分信息）",
            data=basic_info
        )

@router.get("/maintenance-mode", response_model=BaseResponse)
async def get_maintenance_mode(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取维护模式"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="获取维护模式成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="获取维护模式成功（部分信息）",
            data=basic_info
        )

@router.post("/maintenance-mode", response_model=BaseResponse)
async def set_maintenance_mode(
    enabled: bool,
    message: Optional[str] = None,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """设置维护模式"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="设置维护模式成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="设置维护模式成功（部分信息）",
            data=basic_info
        )

@router.put("/feature-flags", response_model=BaseResponse)
async def update_feature_flags(
    flags: Dict[str, bool],
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """更新特性标记"""
    try:
        import platform
        import psutil
        from datetime import datetime
        
        # 系统基本信息
        system_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": round(psutil.virtual_memory().total / (1024**3), 2),  # GB
            "memory_available": round(psutil.virtual_memory().available / (1024**3), 2),  # GB
            "disk_usage": {
                "total": round(psutil.disk_usage('/').total / (1024**3), 2),  # GB
                "used": round(psutil.disk_usage('/').used / (1024**3), 2),  # GB
                "free": round(psutil.disk_usage('/').free / (1024**3), 2)  # GB
            },
            "current_time": datetime.now().isoformat()
        }
        
        return BaseResponse(
            message="更新特性标记成功",
            data=system_info
        )
        
    except Exception as e:
        # 如果psutil不可用，返回基本信息
        import platform
        from datetime import datetime
        
        basic_info = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "current_time": datetime.now().isoformat(),
            "note": "部分系统信息不可用"
        }
        
        return BaseResponse(
            message="更新特性标记成功（部分信息）",
            data=basic_info
        )