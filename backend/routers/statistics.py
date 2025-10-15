#!/usr/bin/env python
# -*- coding: utf-8 -*-

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, and_, text
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from backend.core.database import get_async_db
from middleware.auth_middleware import get_current_user_optional
from models.schemas import NotificationResponse

router = APIRouter(prefix="/api/statistics")

@router.get("/user", response_model=Dict[str, int])
async def get_user_statistics(
    db: AsyncSession = Depends(get_async_db),
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """获取当前用户的统计数据"""
    # 测试阶段允许未登录访问：未登录则使用虚拟用户ID 0 统计
    user_id = current_user["id"] if current_user else 0
    
    # 查询数据采集数量
    result = await db.execute(
        text("SELECT COUNT(*) FROM collected_data WHERE user_id = :user_id"),
        {"user_id": user_id}
    )
    data_collection_count = result.scalar() or 0
    
    # 查询AI生成数量
    result = await db.execute(
        text("SELECT COUNT(*) FROM generated_content WHERE user_id = :user_id"),
        {"user_id": user_id}
    )
    ai_generation_count = result.scalar() or 0
    
    # 查询已发布数量
    result = await db.execute(
        text("SELECT COUNT(*) FROM publish_records WHERE user_id = :user_id AND status = 'published'"),
        {"user_id": user_id}
    )
    published_count = result.scalar() or 0
    
    # 查询草稿数量
    result = await db.execute(
        text("SELECT COUNT(*) FROM publish_records WHERE user_id = :user_id AND status = 'draft'"),
        {"user_id": user_id}
    )
    draft_count = result.scalar() or 0
    
    return {
        "dataCollectionCount": data_collection_count,
        "aiGenerationCount": ai_generation_count,
        "publishedCount": published_count,
        "draftCount": draft_count
    }

@router.get("/growth", response_model=Dict[str, Any])
async def get_content_statistics(
    db: AsyncSession = Depends(get_async_db),
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """获取当前用户的增长率统计数据"""
    user_id = current_user["id"] if current_user else 0
    
    # 计算时间范围
    now = datetime.now()
    last_month = now - timedelta(days=30)
    two_months_ago = now - timedelta(days=60)
    
    # 获取本月数据
    result = await db.execute(
        text("SELECT COUNT(*) FROM collected_data WHERE user_id = :user_id AND created_at >= :start_date"),
        {"user_id": user_id, "start_date": last_month}
    )
    current_data_collection = result.scalar() or 0
    
    result = await db.execute(
        text("SELECT COUNT(*) FROM generated_content WHERE user_id = :user_id AND created_at >= :start_date"),
        {"user_id": user_id, "start_date": last_month}
    )
    current_ai_generation = result.scalar() or 0
    
    result = await db.execute(
        text("SELECT COUNT(*) FROM publish_records WHERE user_id = :user_id AND status = 'published' AND created_at >= :start_date"),
        {"user_id": user_id, "start_date": last_month}
    )
    current_published = result.scalar() or 0
    
    # 获取上月数据
    result = await db.execute(
        text("SELECT COUNT(*) FROM collected_data WHERE user_id = :user_id AND created_at >= :start_date AND created_at < :end_date"),
        {"user_id": user_id, "start_date": two_months_ago, "end_date": last_month}
    )
    previous_data_collection = result.scalar() or 0
    
    result = await db.execute(
        text("SELECT COUNT(*) FROM generated_content WHERE user_id = :user_id AND created_at >= :start_date AND created_at < :end_date"),
        {"user_id": user_id, "start_date": two_months_ago, "end_date": last_month}
    )
    previous_ai_generation = result.scalar() or 0
    
    result = await db.execute(
        text("SELECT COUNT(*) FROM publish_records WHERE user_id = :user_id AND status = 'published' AND created_at >= :start_date AND created_at < :end_date"),
        {"user_id": user_id, "start_date": two_months_ago, "end_date": last_month}
    )
    previous_published = result.scalar() or 0
    
    # 计算增长率
    def calculate_growth_rate(current, previous):
        if previous == 0:
            return 100 if current > 0 else 0
        return round(((current - previous) / previous) * 100, 1)
    
    # 计算成功率
    result = await db.execute(
        text("SELECT COUNT(*) FROM publish_records WHERE user_id = :user_id AND status = 'published'"),
        {"user_id": user_id}
    )
    total_published = result.scalar() or 0
    
    result = await db.execute(
        text("SELECT COUNT(*) FROM publish_records WHERE user_id = :user_id"),
        {"user_id": user_id}
    )
    total_attempts = result.scalar() or 0
    
    success_rate = round((total_published / total_attempts) * 100, 1) if total_attempts > 0 else 0
    
    # 计算上月成功率
    result = await db.execute(
        text("SELECT COUNT(*) FROM publish_records WHERE user_id = :user_id AND status = 'published' AND created_at >= :start_date AND created_at < :end_date"),
        {"user_id": user_id, "start_date": two_months_ago, "end_date": last_month}
    )
    previous_published_total = result.scalar() or 0
    
    result = await db.execute(
        text("SELECT COUNT(*) FROM publish_records WHERE user_id = :user_id AND created_at >= :start_date AND created_at < :end_date"),
        {"user_id": user_id, "start_date": two_months_ago, "end_date": last_month}
    )
    previous_attempts_total = result.scalar() or 0
    
    previous_success_rate = round((previous_published_total / previous_attempts_total) * 100, 1) if previous_attempts_total > 0 else 0
    
    return {
        "dataGrowth": calculate_growth_rate(current_data_collection, previous_data_collection),
        "contentGrowth": calculate_growth_rate(current_ai_generation, previous_ai_generation),
        "publishGrowth": calculate_growth_rate(current_published, previous_published),
        "rateGrowth": round(success_rate - previous_success_rate, 1),
        "currentStats": {
            "dataCollection": current_data_collection,
            "aiGeneration": current_ai_generation,
            "published": current_published,
            "successRate": success_rate
        },
        "previousStats": {
            "dataCollection": previous_data_collection,
            "aiGeneration": previous_ai_generation,
            "published": previous_published,
            "successRate": previous_success_rate
        }
    }