#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统配置API路由

提供系统配置相关的API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import sys
import os
import json

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from core.database import get_db, UserConfig
from models.schemas import (
    BaseResponse, ErrorResponse,
    UserConfigCreate, UserConfigResponse, UserConfigList,
    SystemConfigRequest, DatabaseStatsResponse
)
from routers.auth import get_current_user_from_token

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
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取用户配置列表"""
    try:
        query = db.query(UserConfig).filter(UserConfig.user_id == current_user["id"])
        
        # 配置类型筛选
        if config_type:
            query = query.filter(UserConfig.config_key.like(f"{config_type}%"))
        
        # 总数统计
        total = query.count()
        
        # 分页查询
        offset = (page - 1) * page_size
        items = query.order_by(UserConfig.updated_at.desc()).offset(offset).limit(page_size).all()
        
        return UserConfigList(
            items=[UserConfigResponse.from_orm(item) for item in items],
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户配置失败: {str(e)}")

@router.get("/user-config/{config_key}", response_model=UserConfigResponse)
async def get_user_config(
    config_key: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取指定用户配置"""
    try:
        config = db.query(UserConfig).filter(
            UserConfig.config_key == config_key,
            UserConfig.user_id == current_user["id"]
        ).first()
        if not config:
            raise HTTPException(status_code=404, detail="配置不存在")
        
        return UserConfigResponse.from_orm(config)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户配置失败: {str(e)}")

@router.post("/user-config", response_model=BaseResponse)
async def create_or_update_user_config(
    request: SystemConfigRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """创建或更新用户配置"""
    try:
        # 检查配置是否已存在
        existing_config = db.query(UserConfig).filter(
            UserConfig.config_key == request.config_key,
            UserConfig.user_id == current_user["id"]
        ).first()
        
        if existing_config:
            # 更新现有配置
            existing_config.config_value = request.config_value
            existing_config.description = request.description
            db.commit()
            db.refresh(existing_config)
            
            return BaseResponse(
                message="配置更新成功",
                data={
                    "id": existing_config.id,
                    "config_key": existing_config.config_key,
                    "config_value": existing_config.config_value,
                    "action": "updated"
                }
            )
        else:
            # 创建新配置
            new_config = UserConfig(
                config_key=request.config_key,
                config_value=request.config_value,
                description=request.description,
                user_id=current_user["id"]  # 添加用户ID
            )
            db.add(new_config)
            db.commit()
            db.refresh(new_config)
            
            return BaseResponse(
                message="配置创建成功",
                data={
                    "id": new_config.id,
                    "config_key": new_config.config_key,
                    "config_value": new_config.config_value,
                    "action": "created"
                }
            )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"配置操作失败: {str(e)}")

@router.delete("/user-config/{config_key}", response_model=BaseResponse)
async def delete_user_config(
    config_key: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """删除用户配置"""
    try:
        config = db.query(UserConfig).filter(
            UserConfig.config_key == config_key,
            UserConfig.user_id == current_user["id"]
        ).first()
        if not config:
            raise HTTPException(status_code=404, detail="配置不存在")
        
        db.delete(config)
        db.commit()
        
        return BaseResponse(message="配置删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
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
    db: Session = Depends(get_db)
):
    """获取数据库统计信息"""
    try:
        from core.database import CollectedData, GeneratedContent, PublishRecord
        
        # 统计各表数据量
        stats = {
            "collected_data_count": db.query(CollectedData).count(),
            "generated_content_count": db.query(GeneratedContent).count(),
            "publish_record_count": db.query(PublishRecord).count(),
            "user_config_count": db.query(UserConfig).count()
        }
        
        # 最近数据统计（最近7天）
        from datetime import datetime, timedelta
        week_ago = datetime.now() - timedelta(days=7)
        
        recent_stats = {
            "recent_collected_data": db.query(CollectedData).filter(
                CollectedData.created_at >= week_ago
            ).count(),
            "recent_generated_content": db.query(GeneratedContent).filter(
                GeneratedContent.created_at >= week_ago
            ).count(),
            "recent_publish_record": db.query(PublishRecord).filter(
                PublishRecord.created_at >= week_ago
            ).count()
        }
        
        return BaseResponse(
            message="获取数据库统计成功",
            data={
                "total_stats": stats,
                "recent_stats": recent_stats,
                "stats_time": datetime.now().isoformat()
            }
        )
        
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
    db: Session = Depends(get_db)
):
    """备份系统配置"""
    try:
        # 获取所有配置
        configs = db.query(UserConfig).all()
        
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
    db: Session = Depends(get_db)
):
    """恢复系统配置"""
    try:
        if "configs" not in backup_data:
            raise HTTPException(status_code=400, detail="备份数据格式错误")
        
        restored_count = 0
        updated_count = 0
        
        for config_data in backup_data["configs"]:
            # 检查配置是否已存在
            existing_config = db.query(UserConfig).filter(
                UserConfig.config_key == config_data["config_key"]
            ).first()
            
            if existing_config:
                # 更新现有配置
                existing_config.config_value = config_data["config_value"]
                existing_config.config_type = config_data["config_type"]
                existing_config.description = config_data["description"]
                updated_count += 1
            else:
                # 创建新配置
                new_config = UserConfig(
                    config_key=config_data["config_key"],
                    config_value=config_data["config_value"],
                    config_type=config_data["config_type"],
                    description=config_data["description"]
                )
                db.add(new_config)
                restored_count += 1
        
        db.commit()
        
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
        db.rollback()
        raise HTTPException(status_code=500, detail=f"配置恢复失败: {str(e)}")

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