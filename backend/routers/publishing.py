#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容发布API路由

提供内容发布相关的API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from core.database import get_db, PublishRecord, GeneratedContent
from models.schemas import (
    BaseResponse, ErrorResponse,
    PublishRecordCreate, PublishRecordResponse, PublishRecordList,
    PublishRequest, BatchPublishRequest
)

from routers.auth import get_current_user_from_token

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
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """发布内容到指定平台"""
    try:
        if not MultiPlatformPublisher:
            raise HTTPException(status_code=500, detail="发布模块未正确加载")
        
        # 获取要发布的内容（添加用户隔离）
        content = db.query(GeneratedContent).filter(
            GeneratedContent.id == request.content_id,
            GeneratedContent.user_id == current_user["id"]
        ).first()
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在或无权访问")
        
        # 获取发布器管理器
        manager = get_publisher_manager()
        if not manager:
            raise HTTPException(status_code=500, detail="发布器初始化失败")
        
        # 创建发布配置
        publish_config = PublishConfig(
            platform=request.platform,
            account_id=request.account_id or "default",
            title=content.title,
            content=content.content,
            tags=request.tags,
            cover_image=request.cover_image,
            publish_time=request.publish_time,
            is_original=request.is_original,
            allow_comment=request.allow_comment,
            visibility=request.visibility,
            category=request.category,
            location=request.location
        )
        
        # 执行发布
        result = manager.publish_to_platforms([request.platform], publish_config)
        
        # 保存发布记录
        publish_record = PublishRecord(
            content_id=request.content_id,
            platform=request.platform,
            user_id=current_user["id"],  # 添加用户ID
            platform_post_id=result.get('results', {}).get(request.platform, {}).get('post_id'),
            response_data=str(result.get('results', {}).get(request.platform, {})),
            error_message=result.get('results', {}).get(request.platform, {}).get('error'),
            publish_time=request.publish_time or datetime.now(),
            status="success" if result['success'] else "failed"
        )
        db.add(publish_record)
        db.commit()
        db.refresh(publish_record)
        
        return BaseResponse(
            message="发布成功" if result['success'] else "发布失败",
            data={
                "record_id": publish_record.id,
                "platform": request.platform,
                "status": publish_record.status,
                "post_id": publish_record.platform_post_id,
                "error": publish_record.error_message
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"发布失败: {str(e)}")

@router.post("/batch-publish", response_model=BaseResponse)
async def batch_publish_content(
    request: BatchPublishRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """批量发布内容到多个平台"""
    try:
        if not MultiPlatformPublisher:
            raise HTTPException(status_code=500, detail="发布模块未正确加载")
        
        # 获取要发布的内容（添加用户隔离）
        content = db.query(GeneratedContent).filter(
            GeneratedContent.id == request.content_id,
            GeneratedContent.user_id == current_user["id"]
        ).first()
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在或无权访问")
        
        # 获取发布器管理器
        manager = get_publisher_manager()
        if not manager:
            raise HTTPException(status_code=500, detail="发布器初始化失败")
        
        # 创建发布配置
        publish_config = PublishConfig(
            platform="batch",  # 批量发布
            account_id="default",
            title=content.title,
            content=content.content,
            tags=request.tags,
            cover_image=request.cover_image,
            publish_time=request.publish_time,
            is_original=request.is_original,
            allow_comment=request.allow_comment,
            visibility=request.visibility
        )
        
        # 执行批量发布
        result = manager.publish_to_platforms(request.platforms, publish_config)
        
        # 保存发布记录
        records = []
        for platform in request.platforms:
            platform_result = result.get('results', {}).get(platform, {})
            publish_record = PublishRecord(
                content_id=request.content_id,
                platform=platform,
                account_id="default",
                publish_status="success" if platform_result.get('success') else "failed",
                platform_post_id=platform_result.get('post_id'),
                platform_url=platform_result.get('url'),
                error_message=platform_result.get('error'),
                publish_time=request.publish_time or datetime.now(),
                tags=','.join(request.tags) if request.tags else ''
            )
            db.add(publish_record)
            records.append({
                "platform": platform,
                "status": publish_record.publish_status,
                "post_id": publish_record.platform_post_id,
                "url": publish_record.platform_url,
                "error": publish_record.error_message
            })
        
        db.commit()
        
        success_count = sum(1 for r in records if r['status'] == 'success')
        
        return BaseResponse(
            message=f"批量发布完成，成功 {success_count}/{len(request.platforms)} 个平台",
            data={
                "total_platforms": len(request.platforms),
                "success_count": success_count,
                "failed_count": len(request.platforms) - success_count,
                "results": records
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"批量发布失败: {str(e)}")

@router.get("/list", response_model=PublishRecordList)
async def get_publish_records(
    platform: Optional[str] = Query(None, description="平台筛选"),
    status: Optional[str] = Query(None, description="状态筛选"),
    content_id: Optional[int] = Query(None, description="内容ID筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取发布记录列表（仅返回当前用户的记录）"""
    try:
        # 添加用户ID过滤
        query = db.query(PublishRecord).filter(PublishRecord.user_id == current_user["id"])
        
        # 平台筛选
        if platform:
            query = query.filter(PublishRecord.platform == platform)
        
        # 状态筛选
        if status:
            query = query.filter(PublishRecord.publish_status == status)
        
        # 内容ID筛选
        if content_id:
            query = query.filter(PublishRecord.content_id == content_id)
        
        # 总数统计
        total = query.count()
        
        # 分页查询
        offset = (page - 1) * page_size
        items = query.order_by(PublishRecord.created_at.desc()).offset(offset).limit(page_size).all()
        
        return PublishRecordList(
            items=[PublishRecordResponse.from_orm(item) for item in items],
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布记录失败: {str(e)}")

@router.get("/{record_id}", response_model=PublishRecordResponse)
async def get_publish_record_detail(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """获取发布记录详情（仅允许访问当前用户的记录）"""
    try:
        item = db.query(PublishRecord).filter(
            PublishRecord.id == record_id,
            PublishRecord.user_id == current_user["id"]  # 添加用户ID过滤
        ).first()
        if not item:
            raise HTTPException(status_code=404, detail="发布记录不存在或无权访问")
        
        return PublishRecordResponse.from_orm(item)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布记录详情失败: {str(e)}")

@router.delete("/{record_id}", response_model=BaseResponse)
async def delete_publish_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user_from_token)
):
    """删除发布记录（仅允许删除当前用户的记录）"""
    try:
        item = db.query(PublishRecord).filter(
            PublishRecord.id == record_id,
            PublishRecord.user_id == current_user["id"]  # 添加用户ID过滤
        ).first()
        if not item:
            raise HTTPException(status_code=404, detail="发布记录不存在或无权访问")
        
        db.delete(item)
        db.commit()
        
        return BaseResponse(message="发布记录删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除发布记录失败: {str(e)}")

@router.get("/platforms/list", response_model=BaseResponse)
async def get_supported_platforms():
    """获取支持的发布平台列表"""
    platforms = [
        {"key": "wechat", "name": "微信公众号", "description": "发布到微信公众号"},
        {"key": "weibo", "name": "微博", "description": "发布到新浪微博"},
        {"key": "zhihu", "name": "知乎", "description": "发布到知乎专栏"},
        {"key": "toutiao", "name": "今日头条", "description": "发布到今日头条"},
        {"key": "xiaohongshu", "name": "小红书", "description": "发布到小红书"}
    ]
    
    return BaseResponse(
        message="获取平台列表成功",
        data=platforms
    )

@router.get("/stats/overview", response_model=BaseResponse)
async def get_publish_stats(
    days: int = Query(30, ge=1, le=365, description="统计天数"),
    db: Session = Depends(get_db)
):
    """获取发布统计概览"""
    try:
        from datetime import datetime, timedelta
        
        # 计算时间范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 总发布数
        total_query = db.query(PublishRecord).filter(
            PublishRecord.created_at >= start_date
        )
        total_count = total_query.count()
        
        # 成功发布数
        success_count = total_query.filter(
            PublishRecord.publish_status == "success"
        ).count()
        
        # 失败发布数
        failed_count = total_query.filter(
            PublishRecord.publish_status == "failed"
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
                PublishRecord.publish_status == "success"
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
                "total_count": total_count,
                "success_count": success_count,
                "failed_count": failed_count,
                "success_rate": round(success_count / total_count * 100, 2) if total_count > 0 else 0,
                "platform_stats": platform_stats
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布统计失败: {str(e)}")