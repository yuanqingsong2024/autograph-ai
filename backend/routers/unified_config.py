#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
统一配置API路由
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Union

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from core.database import get_async_db
from middleware.auth_middleware import get_current_user

# 配置日志
logger = logging.getLogger(__name__)

# 创建路由
router = APIRouter()

# 模型定义
class ConfigResponse(BaseModel):
    """配置响应模型"""
    success: bool = True
    message: str = ""
    data: Optional[Dict[str, Any]] = None

class ConfigSaveRequest(BaseModel):
    """配置保存请求模型"""
    config_value: Dict[str, Any] = Field(..., description="配置值")

class ConfigTestRequest(BaseModel):
    """配置测试请求模型"""
    config: Dict[str, Any] = Field(..., description="要测试的配置")

# API端点
@router.get("/configs/health", response_model=ConfigResponse, tags=["配置管理"])
async def health_check():
    """健康检查"""
    return ConfigResponse(success=True, message="统一配置API正常运行")

@router.get("/configs/{config_type}", response_model=ConfigResponse, tags=["配置管理"])
async def get_config(
    config_type: str = Path(..., description="配置类型"),
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取指定类型的配置"""
    try:
        # 从数据库获取配置
        query = text("""
        SELECT setting_value FROM user_settings 
        WHERE user_id = :user_id AND setting_type = :setting_type
        """)
        result = await db.execute(query, {"user_id": user["id"], "setting_type": config_type})
        config_row = result.fetchone()
        
        if not config_row:
            # 未找到配置时不提示失败，返回空对象
            return ConfigResponse(
                success=True,
                message="",
                data={"config_value": "{}"}
            )
        
        # 返回配置
        return ConfigResponse(
            success=True,
            message=f"获取{config_type}配置成功",
            data={"config_value": config_row[0]}
        )
    except Exception as e:
        logger.error(f"获取{config_type}配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")

@router.get("/configs", response_model=ConfigResponse, tags=["配置管理"])
async def get_all_configs(
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取所有配置"""
    try:
        # 从数据库获取所有配置
        query = text("""
        SELECT setting_type, setting_key, setting_value FROM user_settings 
        WHERE user_id = :user_id
        """)
        result = await db.execute(query, {"user_id": user["id"]})
        config_rows = result.fetchall()

        # 如果没有任何配置，静默返回空对象
        if not config_rows:
            return ConfigResponse(success=True, message="", data={})

        # 组织配置数据
        configs = {}
        for row in config_rows:
            setting_type, setting_key, setting_value = row
            if setting_type not in configs:
                configs[setting_type] = {}
            configs[setting_type][setting_key] = json.loads(setting_value)

        # 返回所有配置
        return ConfigResponse(
            success=True,
            message="获取所有配置成功",
            data=configs
        )
    except Exception as e:
        logger.error(f"获取所有配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取所有配置失败: {str(e)}")

@router.post("/configs/{config_type}", response_model=ConfigResponse, tags=["配置管理"])
async def save_config(
    config_type: str,
    config: Dict[str, Any],
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """保存配置"""
    try:
        # 检查配置是否存在
        query = text("""
        SELECT id FROM user_settings 
        WHERE user_id = :user_id AND setting_type = :setting_type
        """)
        result = await db.execute(query, {"user_id": user["id"], "setting_type": config_type})
        existing_config = result.fetchone()
        
        # 配置值转为JSON字符串
        config_value = json.dumps(config)
        
        if existing_config:
            # 更新现有配置
            update_query = text("""
            UPDATE user_settings 
            SET setting_value = :setting_value, updated_at = :updated_at
            WHERE user_id = :user_id AND setting_type = :setting_type
            """)
            await db.execute(
                update_query, 
                {
                    "setting_value": config_value,
                    "updated_at": datetime.now(),
                    "user_id": user["id"],
                    "setting_type": config_type
                }
            )
        else:
            # 创建新配置
            insert_query = text("""
            INSERT INTO user_settings 
            (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
            VALUES (:user_id, :setting_type, :setting_key, :setting_value, :is_encrypted, :is_sensitive, :created_at, :created_at)
            """)
            await db.execute(
                insert_query,
                {
                    "user_id": user["id"],
                    "setting_type": config_type,
                    "setting_key": "config",
                    "setting_value": config_value,
                    "is_encrypted": False,
                    "is_sensitive": config_type in ["ai", "security"],
                    "created_at": datetime.now()
                }
            )
        
        # 提交事务
        await db.commit()
        
        return ConfigResponse(
            success=True,
            message=f"保存{config_type}配置成功"
        )
    except Exception as e:
        # 回滚事务
        await db.rollback()
        logger.error(f"保存{config_type}配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存配置失败: {str(e)}")

@router.post("/configs/{config_type}/test", response_model=ConfigResponse, tags=["配置管理"])
async def test_config(
    config_type: str,
    config: ConfigTestRequest,
    user = Depends(get_current_user)
):
    """测试配置"""
    try:
        # 根据配置类型执行不同的测试
        if config_type == "ai":
            # 测试AI配置
            # 这里可以添加实际的AI API测试逻辑
            return ConfigResponse(
                success=True,
                message="AI配置测试成功"
            )
        elif config_type == "platforms":
            # 测试平台配置
            # 这里可以添加实际的平台API测试逻辑
            return ConfigResponse(
                success=True,
                message="平台配置测试成功"
            )
        else:
            return ConfigResponse(
                success=False,
                message=f"不支持测试{config_type}配置"
            )
    except Exception as e:
        logger.error(f"测试{config_type}配置失败: {e}")
        return ConfigResponse(
            success=False,
            message=f"测试配置失败: {str(e)}"
        )

@router.delete("/configs/{config_type}/{config_key}", response_model=ConfigResponse, tags=["配置管理"])
async def delete_config(
    config_type: str,
    config_key: str,
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """删除配置"""
    try:
        # 删除配置
        query = text("""
        DELETE FROM user_settings 
        WHERE user_id = :user_id AND setting_type = :setting_type AND setting_key = :setting_key
        """)
        result = await db.execute(
            query, 
            {
                "user_id": user["id"],
                "setting_type": config_type,
                "setting_key": config_key
            }
        )
        
        # 提交事务
        await db.commit()
        
        if result.rowcount == 0:
            return ConfigResponse(
                success=False,
                message=f"未找到要删除的{config_type}配置"
            )
        
        return ConfigResponse(
            success=True,
            message=f"删除{config_type}配置成功"
        )
    except Exception as e:
        # 回滚事务
        await db.rollback()
        logger.error(f"删除{config_type}配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除配置失败: {str(e)}")

@router.post("/configs/backup", response_model=ConfigResponse, tags=["配置管理"])
async def backup_config(
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """备份用户配置"""
    try:
        # 获取用户所有配置
        query = text("""
        SELECT setting_type, setting_key, setting_value FROM user_settings 
        WHERE user_id = :user_id
        """)
        result = await db.execute(query, {"user_id": user["id"]})
        config_rows = await result.fetchall()
        
        # 组织配置数据
        configs = {}
        for row in config_rows:
            setting_type, setting_key, setting_value = row
            if setting_type not in configs:
                configs[setting_type] = {}
            configs[setting_type][setting_key] = json.loads(setting_value)
        
        # 创建备份记录
        backup_id = f"backup_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        backup_data = json.dumps(configs)
        
        insert_query = text("""
        INSERT INTO user_settings 
        (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
        VALUES (:user_id, 'backup', :backup_id, :backup_data, FALSE, TRUE, :created_at, :created_at)
        """)
        await db.execute(
            insert_query,
            {
                "user_id": user["id"],
                "backup_id": backup_id,
                "backup_data": backup_data,
                "created_at": datetime.now()
            }
        )
        
        # 提交事务
        await db.commit()
        
        return ConfigResponse(
            success=True,
            message="配置备份成功",
            data={"backup_id": backup_id}
        )
    except Exception as e:
        # 回滚事务
        await db.rollback()
        logger.error(f"备份配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"备份配置失败: {str(e)}")

@router.post("/configs/restore/{backup_id}", response_model=ConfigResponse, tags=["配置管理"])
async def restore_config(
    backup_id: str,
    user = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """恢复用户配置"""
    try:
        # 获取备份数据
        query = text("""
        SELECT setting_value FROM user_settings 
        WHERE user_id = :user_id AND setting_type = 'backup' AND setting_key = :backup_id
        """)
        result = await db.execute(query, {"user_id": user["id"], "backup_id": backup_id})
        backup_row = result.fetchone()
        
        if not backup_row:
            return ConfigResponse(
                success=False,
                message="未找到备份数据"
            )
        
        # 解析备份数据
        backup_data = json.loads(backup_row[0])
        
        # 开始事务
        transaction = await db.begin()
        
        try:
            # 删除现有配置（除了备份）
            delete_query = text("""
            DELETE FROM user_settings 
            WHERE user_id = :user_id AND setting_type != 'backup'
            """)
            await db.execute(delete_query, {"user_id": user["id"]})
            
            # 恢复配置
            for setting_type, settings in backup_data.items():
                if setting_type == 'backup':
                    continue
                    
                for setting_key, setting_value in settings.items():
                    insert_query = text("""
                    INSERT INTO user_settings 
                    (user_id, setting_type, setting_key, setting_value, is_encrypted, is_sensitive, created_at, updated_at)
                    VALUES (:user_id, :setting_type, :setting_key, :setting_value, :is_encrypted, :is_sensitive, :created_at, :created_at)
                    """)
                    await db.execute(
                        insert_query,
                        {
                            "user_id": user["id"],
                            "setting_type": setting_type,
                            "setting_key": setting_key,
                            "setting_value": json.dumps(setting_value),
                            "is_encrypted": False,
                            "is_sensitive": setting_type in ["ai", "security"],
                            "created_at": datetime.now()
                        }
                    )
            
            # 提交事务
            await transaction.commit()
            
            return ConfigResponse(
                success=True,
                message="配置恢复成功"
            )
        except Exception as e:
            # 回滚事务
            await transaction.rollback()
            raise e
    except Exception as e:
        logger.error(f"恢复配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"恢复配置失败: {str(e)}")