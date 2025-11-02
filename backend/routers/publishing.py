#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容发布API路由

提供内容发布相关的API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import List, Optional, Dict, Any
import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database import get_async_db, PublishRecord, GeneratedContent
from models.schemas import (
    BaseResponse, ErrorResponse,
    PublishRecordCreate, PublishRecordResponse, PublishRecordList,
    PublishRequest, BatchPublishRequest
)
from middleware.auth_middleware import get_current_user

# 导入原有的发布模块
try:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../modules'))
    from publishing.publisher import (
        MultiPlatformPublisher, PublishConfig, PublishStatus,
        create_publisher
    )
except ImportError:
    MultiPlatformPublisher = None
    PublishConfig = None
    PublishStatus = None
    create_publisher = None

router = APIRouter()

# 全局发布器实例
publisher_manager = None

def get_publisher_manager():
    """获取发布器管理器"""
    global publisher_manager
    if publisher_manager is None and MultiPlatformPublisher:
        publisher_manager = MultiPlatformPublisher()
        # 初始化支持的平台
        platforms = ['wechat', 'weibo', 'zhihu', 'toutiao', 'xiaohongshu']
        for platform in platforms:
            try:
                platform_publisher = create_publisher(platform)
                publisher_manager.add_platform(platform, platform_publisher)
            except Exception as e:
                print(f"初始化平台 {platform} 失败: {e}")
    return publisher_manager

@router.get("/health", response_model=BaseResponse)
async def health_check():
    """健康检查"""
    return BaseResponse(message="内容发布服务正常")

@router.post("/publish", response_model=BaseResponse)
async def publish_content(
    request: PublishRequest,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """发布内容到指定平台"""
    try:
        if not MultiPlatformPublisher:
            raise HTTPException(status_code=500, detail="发布模块未正确加载")
        
        # 获取要发布的内容（添加用户隔离）
        query = """
        SELECT id, title, content, content_type, created_at, updated_at
        FROM generated_content 
        WHERE id = :content_id AND user_id = :user_id
        """
        result = await db.execute(text(query), {"content_id": request.content_id, "user_id": current_user["id"]})
        content = result.fetchone()
        
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在或无权访问")
        
        # 获取发布器管理器
        manager = get_publisher_manager()
        if not manager:
            raise HTTPException(status_code=500, detail="发布器初始化失败")
        
        # 创建发布配置
        publish_config = PublishConfig(
            platform=request.platform,
            content=content.content,
            title=content.title,
            scheduled_time=request.scheduled_time
        )
        
        # 执行发布
        result = await manager.publish(publish_config)
        
        # 保存发布记录
        insert_query = """
        INSERT INTO publish_records (content_id, platform, status, platform_post_id, error_message, 
                                   publish_time, user_id, created_at)
        VALUES (:content_id, :platform, :status, :platform_post_id, :error_message, 
                :publish_time, :user_id, :created_at)
        """
        
        now = datetime.utcnow()
        await db.execute(text(insert_query), {
            "content_id": request.content_id,
            "platform": request.platform,
            "status": result.status.value if result.status else "pending",
            "platform_post_id": result.url,
            "error_message": result.error_message,
            "publish_time": result.published_time,
            "user_id": current_user["id"],
            "created_at": now
        })
        await db.commit()
        
        return BaseResponse(
            success=True,
            message="发布任务已创建",
            data={
                "status": result.status.value if result.status else "pending",
                "url": result.url,
                "error": result.error_message
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"发布失败: {str(e)}")

@router.post("/batch-publish", response_model=BaseResponse)
async def batch_publish_content(
    request: BatchPublishRequest,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """批量发布内容到多个平台"""
    try:
        if not MultiPlatformPublisher:
            raise HTTPException(status_code=500, detail="发布模块未正确加载")
        
        # 获取要发布的内容（添加用户隔离）
        query = """
        SELECT id, title, content, content_type, created_at, updated_at
        FROM generated_content 
        WHERE id = :content_id AND user_id = :user_id
        """
        result = await db.execute(text(query), {"content_id": request.content_id, "user_id": current_user["id"]})
        content = result.fetchone()
        
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在或无权访问")
        
        # 获取发布器管理器
        manager = get_publisher_manager()
        if not manager:
            raise HTTPException(status_code=500, detail="发布器初始化失败")
        
        results = []
        now = datetime.utcnow()
        
        # 批量发布到各个平台
        for platform in request.platforms:
            try:
                # 创建发布配置
                publish_config = PublishConfig(
                    platform=platform,
                    content=content.content,
                    title=content.title,
                    scheduled_time=request.scheduled_time
                )
                
                # 执行发布
                publish_result = await manager.publish(publish_config)
                
                # 保存发布记录
                insert_query = """
                INSERT INTO publish_records (content_id, platform, status, platform_post_id, error_message, 
                                           publish_time, user_id, created_at)
                VALUES (:content_id, :platform, :status, :platform_post_id, :error_message, 
                        :publish_time, :user_id, :created_at)
                """
                
                await db.execute(text(insert_query), {
                    "content_id": request.content_id,
                    "platform": platform,
                    "status": publish_result.status.value if publish_result.status else "pending",
                    "platform_post_id": publish_result.url,
                    "error_message": publish_result.error_message,
                    "publish_time": publish_result.published_time,
                    "user_id": current_user["id"],
                    "created_at": now
                })
                
                results.append({
                    "platform": platform,
                    "status": publish_result.status.value if publish_result.status else "pending",
                    "url": publish_result.url,
                    "error": publish_result.error_message
                })
                
            except Exception as e:
                results.append({
                    "platform": platform,
                    "status": "failed",
                    "url": None,
                    "error": str(e)
                })
        
        await db.commit()
        
        return BaseResponse(
            success=True,
            message="批量发布任务已创建",
            data={
                "results": results
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"批量发布失败: {str(e)}")

@router.get("/list")
async def get_publish_records(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(10, ge=1, le=100, description="每页数量"),
    status: Optional[str] = Query(None, description="发布状态筛选"),
    platform: Optional[str] = Query(None, description="平台筛选"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取发布记录列表"""
    try:
        # 构建查询条件
        conditions = ["user_id = :user_id"]
        params = {"user_id": current_user["id"]}
        
        if status:
            conditions.append("status = :status")
            params["status"] = status
            
        if platform:
            conditions.append("platform = :platform")
            params["platform"] = platform
            
        if start_date:
            conditions.append("created_at >= :start_date")
            params["start_date"] = start_date
            
        if end_date:
            conditions.append("created_at <= :end_date")
            params["end_date"] = end_date
        
        where_clause = " AND ".join(conditions)
        
        # 获取总数
        count_query = f"SELECT COUNT(*) as count FROM publish_records WHERE {where_clause}"
        count_result = await db.execute(text(count_query), params)
        total = count_result.fetchone().count
        
        # 分页查询
        offset = (page - 1) * size
        query = f"""
        SELECT id, content_id, platform, status, platform_post_id, error_message, 
               publish_time, created_at
        FROM publish_records 
        WHERE {where_clause}
        ORDER BY created_at DESC 
        LIMIT :limit OFFSET :offset
        """
        params.update({"limit": size, "offset": offset})
        
        result = await db.execute(text(query), params)
        records = result.fetchall()
        
        # 手动构建响应对象
        result_items = []
        for record in records:
            result_items.append({
                "id": record.id,
                "content_id": record.content_id,
                "platform": record.platform,
                "status": record.status,
                "publish_url": record.platform_post_id,
                "error_message": record.error_message,
                "scheduled_time": None,
                "published_time": record.publish_time.isoformat() if record.publish_time else None,
                "created_at": record.created_at.isoformat() if record.created_at else None,
                "updated_at": None
            })
        
        return {
            "success": True,
            "message": "获取发布记录成功",
            "data": {
                "items": result_items,
                "total": total,
                "page": page,
                "size": size,
                "pages": (total + size - 1) // size
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布记录失败: {str(e)}")

@router.get("/{record_id}")
async def get_publish_record(
    record_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取单个发布记录详情"""
    try:
        query = """
        SELECT id, content_id, platform, status, platform_post_id, error_message, 
               publish_time, created_at
        FROM publish_records 
        WHERE id = :record_id AND user_id = :user_id
        """
        result = await db.execute(text(query), {"record_id": record_id, "user_id": current_user["id"]})
        record = result.fetchone()
        
        if not record:
            raise HTTPException(status_code=404, detail="发布记录不存在")
        
        return {
            "success": True,
            "message": "获取发布记录详情成功",
            "data": {
                "id": record.id,
                "content_id": record.content_id,
                "platform": record.platform,
                "status": record.status,
                "publish_url": record.platform_post_id,
                "error_message": record.error_message,
                "scheduled_time": None,
                "published_time": record.publish_time.isoformat() if record.publish_time else None,
                "created_at": record.created_at.isoformat() if record.created_at else None,
                "updated_at": None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布记录详情失败: {str(e)}")

@router.delete("/delete/{record_id}")
async def delete_publish_record(
    record_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """删除发布记录"""
    try:
        # 检查记录是否存在
        check_query = "SELECT id FROM publish_records WHERE id = :record_id AND user_id = :user_id"
        check_result = await db.execute(text(check_query), {"record_id": record_id, "user_id": current_user["id"]})
        if not check_result.fetchone():
            raise HTTPException(status_code=404, detail="发布记录不存在")
        
        # 删除记录
        delete_query = "DELETE FROM publish_records WHERE id = :record_id AND user_id = :user_id"
        await db.execute(text(delete_query), {"record_id": record_id, "user_id": current_user["id"]})
        await db.commit()
        
        return {
            "success": True,
            "message": "发布记录删除成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"删除发布记录失败: {str(e)}")

@router.get("/stats/overview", response_model=BaseResponse)
async def get_publish_stats_detailed(
    days: int = Query(30, ge=1, le=365, description="统计天数"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取发布统计概览（详细版）"""
    try:
        from datetime import datetime, timedelta
        
        # 计算时间范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 今日发布数
        today_query = """
        SELECT COUNT(*) as count 
        FROM publish_records 
        WHERE user_id = :user_id 
        AND DATE(created_at) = CURRENT_DATE
        """
        today_result = await db.execute(text(today_query), {"user_id": current_user["id"]})
        today_count = today_result.fetchone().count
        
        # 本月发布数
        month_query = """
        SELECT COUNT(*) as count 
        FROM publish_records 
        WHERE user_id = :user_id 
        AND EXTRACT(YEAR FROM created_at) = EXTRACT(YEAR FROM CURRENT_DATE)
        AND EXTRACT(MONTH FROM created_at) = EXTRACT(MONTH FROM CURRENT_DATE)
        """
        month_result = await db.execute(text(month_query), {"user_id": current_user["id"]})
        month_count = month_result.fetchone().count
        
        # 总发布数
        total_query = "SELECT COUNT(*) as count FROM publish_records WHERE user_id = :user_id"
        total_result = await db.execute(text(total_query), {"user_id": current_user["id"]})
        total_count = total_result.fetchone().count
        
        # 成功发布数
        success_query = """
        SELECT COUNT(*) as count 
        FROM publish_records 
        WHERE user_id = :user_id AND status = 'success'
        """
        success_result = await db.execute(text(success_query), {"user_id": current_user["id"]})
        success_count = success_result.fetchone().count
        
        # 失败发布数
        failed_query = """
        SELECT COUNT(*) as count 
        FROM publish_records 
        WHERE user_id = :user_id AND status = 'failed'
        """
        failed_result = await db.execute(text(failed_query), {"user_id": current_user["id"]})
        failed_count = failed_result.fetchone().count
        
        # 各平台发布统计
        platform_query = """
        SELECT platform, COUNT(*) as count 
        FROM publish_records 
        WHERE user_id = :user_id 
        GROUP BY platform
        """
        platform_result = await db.execute(text(platform_query), {"user_id": current_user["id"]})
        platform_stats = {}
        for row in platform_result.fetchall():
            platform_stats[row.platform] = row.count
        
        # 每日发布趋势（最近30天）
        daily_query = """
        SELECT DATE(created_at) as date, COUNT(*) as count 
        FROM publish_records 
        WHERE user_id = :user_id 
        AND created_at >= :start_date 
        GROUP BY DATE(created_at) 
        ORDER BY DATE(created_at)
        """
        daily_result = await db.execute(text(daily_query), {
            "user_id": current_user["id"], 
            "start_date": start_date
        })
        daily_stats = []
        for row in daily_result.fetchall():
            daily_stats.append({
                "date": row.date.isoformat() if row.date else None,
                "count": row.count
            })
        
        return BaseResponse(
            message="获取发布统计成功",
            data={
                "today_count": today_count,
                "month_count": month_count,
                "total_count": total_count,
                "success_count": success_count,
                "failed_count": failed_count,
                "success_rate": round(success_count / total_count * 100, 2) if total_count > 0 else 0,
                "platform_stats": platform_stats,
                "daily_stats": daily_stats
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布统计失败: {str(e)}")

@router.get("/platforms/list", response_model=BaseResponse)
async def get_supported_platforms():
    """获取支持的发布平台列表"""
    try:
        # 使用SQLite平台配置服务获取平台配置
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        platform_service = SQLitePlatformConfigService()
        config_data = platform_service.get_user_platform_configs(1)
        
        # 转换为前端需要的格式
        platforms = []
        for platform_key, platform_config in config_data["platforms"].items():
            platform_info = platform_config.get("platform_info", {})
            platforms.append({
                "value": platform_key,
                "label": platform_info.get("name", platform_key),
                "icon": "ChatDotRound" if platform_key == "wechat" else 
                       "Share" if platform_key == "weibo" else
                       "Reading" if platform_key == "zhihu" else
                       "Document" if platform_key == "toutiao" else
                       "Star" if platform_key == "xiaohongshu" else
                       "VideoPlay" if platform_key == "douyin" else
                       "VideoPlay" if platform_key == "bilibili" else
                       "VideoPlay" if platform_key == "kuaishou" else "Platform",
                "iconClass": f"{platform_key}-icon",
                "description": f"发布到{platform_info.get('name', platform_key)}",
                "enabled": platform_config.get("enabled", False),
                "configured": platform_config.get("configured", False),
                "status": platform_config.get("status", "未配置")
            })
        
        return BaseResponse(
            message="获取平台列表成功",
            data=platforms
        )
        
    except Exception as e:
        print(f"获取平台列表失败: {e}")
        # 返回默认平台列表
        default_platforms = [
            {
                "value": "wechat",
                "label": "微信公众号", 
                "icon": "ChatDotRound",
                "iconClass": "wechat-icon",
                "description": "发布到微信公众号",
                "enabled": False,
                "configured": False,
                "status": "未配置"
            },
            {
                "value": "weibo",
                "label": "新浪微博", 
                "icon": "Share",
                "iconClass": "weibo-icon",
                "description": "发布到新浪微博",
                "enabled": False,
                "configured": False,
                "status": "未配置"
            },
            {
                "value": "zhihu",
                "label": "知乎", 
                "icon": "Reading",
                "iconClass": "zhihu-icon",
                "description": "发布到知乎专栏",
                "enabled": False,
                "configured": False,
                "status": "未配置"
            }
        ]
        
        return BaseResponse(
            message="获取平台列表成功（默认）",
            data=default_platforms
        )

@router.get("/stats/overview", response_model=BaseResponse)
async def get_publish_stats(
    days: int = Query(30, ge=1, le=365, description="统计天数"),
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """获取发布统计概览"""
    try:
        from datetime import datetime, timedelta
        
        # 计算时间范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 今日发布统计
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        today_count = db.query(PublishRecord).filter(
            PublishRecord.created_at >= today_start,
            PublishRecord.created_at < today_end,
            PublishRecord.user_id == current_user["id"]
        ).count()
        
        # 本月发布统计
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_count = db.query(PublishRecord).filter(
            PublishRecord.created_at >= month_start,
            PublishRecord.user_id == current_user["id"]
        ).count()
        
        # 总发布数（添加用户ID过滤）
        total_query = db.query(PublishRecord).filter(
            PublishRecord.created_at >= start_date,
            PublishRecord.user_id == current_user["id"]  # 添加用户ID过滤
        )
        total_count = total_query.count()
        
        # 成功发布数
        success_count = total_query.filter(
            PublishRecord.status == "success"
        ).count()
        
        # 失败发布数
        failed_count = total_query.filter(
            PublishRecord.status == "failed"
        ).count()
        
        # 各平台发布数统计
        platform_stats = {}
        platforms = ['wechat', 'weibo', 'zhihu', 'toutiao', 'xiaohongshu']
        for platform in platforms:
            platform_count = total_query.filter(
                PublishRecord.platform == platform
            ).count()
            platform_success = total_query.filter(
                PublishRecord.platform == platform,
                PublishRecord.status == "success"
            ).count()
            platform_stats[platform] = {
                "total": platform_count,
                "success": platform_success,
                "success_rate": round(platform_success / platform_count * 100, 2) if platform_count > 0 else 0
            }
        
        return BaseResponse(
            message="获取发布统计成功",
            data={
                "period_days": days,
                "todayPublished": today_count,  # 今日发布数
                "monthlyPublished": month_count,  # 本月发布数
                "totalPublished": total_count,  # 总发布数
                "total_count": total_count,
                "success_count": success_count,
                "failed_count": failed_count,
                "successRate": round(success_count / total_count * 100, 2) if total_count > 0 else 0,  # 成功率
                "success_rate": round(success_count / total_count * 100, 2) if total_count > 0 else 0,
                "platform_stats": platform_stats
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布统计失败: {str(e)}")