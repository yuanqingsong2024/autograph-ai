#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
统计API路由 - 最小版本

提供基本的统计相关API接口
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
import sys
import os
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user

router = APIRouter()

@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {"status": "ok", "message": "统计服务正常"}

@router.get("/getUserStats")
@router.get("/user")  # 前端期望的路径
async def get_user_stats(current_user: dict = Depends(get_current_user)):
    """获取用户统计信息"""
    try:
        # 初始化统计数据，使用前端期望的字段名
        user_stats = {
            "dataCollectionCount": 0,
            "aiGenerationCount": 0, 
            "publishedCount": 0,
            "draftCount": 0
        }
        
        # 获取数据采集统计
        try:
            collect_query = """
                SELECT COUNT(*) as count
                FROM collected_contents 
                WHERE 1=1
            """
            collect_result = db_manager.execute_query(collect_query)
            if collect_result:
                user_stats["dataCollectionCount"] = collect_result[0]["count"] or 0
        except Exception as e:
            user_stats["dataCollectionCount"] = 0
        
        # 获取AI生成统计
        try:
            ai_query = """
                SELECT COUNT(*) as count
                FROM generated_contents 
                WHERE 1=1
            """
            ai_result = db_manager.execute_query(ai_query)
            if ai_result:
                user_stats["aiGenerationCount"] = ai_result[0]["count"] or 0
        except Exception as e:
            user_stats["aiGenerationCount"] = 0
        
        # 获取已发布统计
        try:
            published_query = """
                SELECT COUNT(*) as count
                FROM generated_contents 
                WHERE status = 'published'
            """
            published_result = db_manager.execute_query(published_query)
            if published_result:
                user_stats["publishedCount"] = published_result[0]["count"] or 0
        except Exception as e:
            user_stats["publishedCount"] = 0
        
        # 获取草稿统计
        try:
            draft_query = """
                SELECT COUNT(*) as count
                FROM generated_contents 
                WHERE status = 'draft' OR status IS NULL
            """
            draft_result = db_manager.execute_query(draft_query)
            if draft_result:
                user_stats["draftCount"] = draft_result[0]["count"] or 0
        except Exception as e:
            user_stats["draftCount"] = 0
        
        return BaseResponse(
            message="获取用户统计成功",
            data=user_stats
        )
        
    except Exception as e:
        # 返回默认值作为降级策略
        return BaseResponse(
            message="获取用户统计成功（降级数据）",
            data={
                "dataCollectionCount": 0,
                "aiGenerationCount": 0,
                "publishedCount": 0,
                "draftCount": 0
            }
        )

@router.get("/overview")
async def get_overview_stats(current_user: dict = Depends(get_current_user)):  # QA R7 BUG-044
    """获取统计概览"""
    try:
        overview_stats = {}
        
        # 获取内容生成统计
        try:
            content_query = """
                SELECT 
                    COUNT(*) as total_generated,
                    SUM(word_count) as total_words,
                    COUNT(CASE WHEN status = 'published' THEN 1 END) as published_count
                FROM generated_contents 
                WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
            """
            content_result = db_manager.execute_query(content_query, [current_user["id"]])
            if content_result:
                data = content_result[0]
                overview_stats["content_generation"] = {
                    "total": data["total_generated"] or 0,
                    "total_words": data["total_words"] or 0,
                    "published": data["published_count"] or 0
                }
        except Exception:
            overview_stats["content_generation"] = {"total": 0, "total_words": 0, "published": 0}
        
        # 获取发布统计
        try:
            publish_query = """
                SELECT 
                    COUNT(*) as total_published,
                    COUNT(CASE WHEN status = 'success' THEN 1 END) as successful,
                    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed
                FROM publish_records 
                WHERE user_id = ?
            """
            publish_result = db_manager.execute_query(publish_query, [current_user["id"]])
            if publish_result:
                data = publish_result[0]
                overview_stats["publishing"] = {
                    "total": data["total_published"] or 0,
                    "successful": data["successful"] or 0,
                    "failed": data["failed"] or 0
                }
        except Exception:
            overview_stats["publishing"] = {"total": 0, "successful": 0, "failed": 0}
        
        # 获取数据采集统计
        try:
            collect_query = """
                SELECT 
                    COUNT(*) as total_collected,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'processing' THEN 1 END) as processing
                FROM collected_data 
                WHERE user_id = ?
            """
            collect_result = db_manager.execute_query(collect_query, [current_user["id"]])
            if collect_result:
                data = collect_result[0]
                overview_stats["data_collection"] = {
                    "total": data["total_collected"] or 0,
                    "completed": data["completed"] or 0,
                    "processing": data["processing"] or 0
                }
        except Exception:
            overview_stats["data_collection"] = {"total": 0, "completed": 0, "processing": 0}
        
        return BaseResponse(
            message="获取统计概览成功",
            data=overview_stats
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计概览失败: {str(e)}")

@router.get("/getGrowthStats")
@router.get("/growth")  # 前端期望的路径
async def get_growth_stats(current_user: dict = Depends(get_current_user)):  # QA R7 BUG-044
    """获取增长统计"""
    try:
        # 计算时间范围
        now = datetime.now()
        last_week = now - timedelta(days=7)
        last_month = now - timedelta(days=30)
        
        growth_stats = {}
        
        # 内容生成增长
        try:
            content_growth_query = """
                SELECT 
                    COUNT(CASE WHEN created_at >= ? THEN 1 END) as week_count,
                    COUNT(CASE WHEN created_at >= ? THEN 1 END) as month_count,
                    COUNT(*) as total_count
                FROM generated_contents 
                WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
            """
            
            content_result = db_manager.execute_query(content_growth_query, [
                last_week.isoformat(), last_month.isoformat(), current_user["id"]
            ])
            
            if content_result:
                data = content_result[0]
                week_count = data["week_count"] or 0
                month_count = data["month_count"] or 0
                total_count = data["total_count"] or 0
                
                # 计算增长率
                prev_week_count = max(1, total_count - week_count)
                prev_month_count = max(1, total_count - month_count)
                
                growth_stats["content_generation"] = {
                    "week_growth": round((week_count / prev_week_count - 1) * 100, 2) if prev_week_count > 0 else 0,
                    "month_growth": round((month_count / prev_month_count - 1) * 100, 2) if prev_month_count > 0 else 0,
                    "week_count": week_count,
                    "month_count": month_count
                }
        except Exception:
            growth_stats["content_generation"] = {
                "week_growth": 0,
                "month_growth": 0,
                "week_count": 0,
                "month_count": 0
            }
        
        # 发布增长
        try:
            publish_growth_query = """
                SELECT 
                    COUNT(CASE WHEN created_at >= ? THEN 1 END) as week_count,
                    COUNT(CASE WHEN created_at >= ? THEN 1 END) as month_count,
                    COUNT(*) as total_count
                FROM publish_records 
                WHERE user_id = ?
            """
            
            publish_result = db_manager.execute_query(publish_growth_query, [
                last_week.isoformat(), last_month.isoformat(), current_user["id"]
            ])
            
            if publish_result:
                data = publish_result[0]
                week_count = data["week_count"] or 0
                month_count = data["month_count"] or 0
                total_count = data["total_count"] or 0
                
                prev_week_count = max(1, total_count - week_count)
                prev_month_count = max(1, total_count - month_count)
                
                growth_stats["publishing"] = {
                    "week_growth": round((week_count / prev_week_count - 1) * 100, 2) if prev_week_count > 0 else 0,
                    "month_growth": round((month_count / prev_month_count - 1) * 100, 2) if prev_month_count > 0 else 0,
                    "week_count": week_count,
                    "month_count": month_count
                }
        except Exception:
            growth_stats["publishing"] = {
                "week_growth": 0,
                "month_growth": 0,
                "week_count": 0,
                "month_count": 0
            }
        
        # 数据采集增长
        try:
            collect_growth_query = """
                SELECT 
                    COUNT(CASE WHEN created_at >= ? THEN 1 END) as week_count,
                    COUNT(CASE WHEN created_at >= ? THEN 1 END) as month_count,
                    COUNT(*) as total_count
                FROM collected_data 
                WHERE user_id = ?
            """
            
            collect_result = db_manager.execute_query(collect_growth_query, [
                last_week.isoformat(), last_month.isoformat(), current_user["id"]
            ])
            
            if collect_result:
                data = collect_result[0]
                week_count = data["week_count"] or 0
                month_count = data["month_count"] or 0
                total_count = data["total_count"] or 0
                
                prev_week_count = max(1, total_count - week_count)
                prev_month_count = max(1, total_count - month_count)
                
                growth_stats["data_collection"] = {
                    "week_growth": round((week_count / prev_week_count - 1) * 100, 2) if prev_week_count > 0 else 0,
                    "month_growth": round((month_count / prev_month_count - 1) * 100, 2) if prev_month_count > 0 else 0,
                    "week_count": week_count,
                    "month_count": month_count
                }
        except Exception:
            growth_stats["data_collection"] = {
                "week_growth": 0,
                "month_growth": 0,
                "week_count": 0,
                "month_count": 0
            }
        
        return BaseResponse(
            message="获取增长统计成功",
            data=growth_stats
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取增长统计失败: {str(e)}")

@router.get("/content")
async def get_content_stats(current_user: dict = Depends(get_current_user)):  # QA R7 BUG-044
    """获取内容统计"""
    try:
        
        # 获取内容详细统计
        content_stats = {}
        
        # 基础内容统计
        try:
            basic_query = """
                SELECT 
                    COUNT(*) as total_content,
                    SUM(word_count) as total_words,
                    AVG(word_count) as avg_words,
                    COUNT(CASE WHEN status = 'published' THEN 1 END) as published_count,
                    COUNT(CASE WHEN status = 'draft' THEN 1 END) as draft_count
                FROM generated_contents 
                WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
            """
            basic_result = db_manager.execute_query(basic_query, [current_user["id"]])
            
            if basic_result:
                data = basic_result[0]
                content_stats["basic"] = {
                    "total_content": data["total_content"] or 0,
                    "total_words": data["total_words"] or 0,
                    "avg_words": round(float(data["avg_words"] or 0), 2),
                    "published_count": data["published_count"] or 0,
                    "draft_count": data["draft_count"] or 0
                }
        except Exception:
            content_stats["basic"] = {
                "total_content": 0,
                "total_words": 0,
                "avg_words": 0,
                "published_count": 0,
                "draft_count": 0
            }
        
        # 按类型统计
        try:
            type_query = """
                SELECT 
                    content_type,
                    COUNT(*) as count,
                    SUM(word_count) as words
                FROM generated_contents 
                WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
                GROUP BY content_type
            """
            type_result = db_manager.execute_query(type_query, [current_user["id"]])
            
            content_stats["by_type"] = {}
            for row in type_result:
                content_stats["by_type"][row["content_type"]] = {
                    "count": row["count"],
                    "words": row["words"] or 0
                }
        except Exception:
            content_stats["by_type"] = {}
        
        # 按平台统计
        try:
            platform_query = """
                SELECT 
                    pr.platform AS platform,
                    COUNT(*) as count
                FROM publish_records pr
                JOIN generated_contents gc ON pr.content_id = gc.id
                WHERE pr.user_id = ?
                GROUP BY pr.platform
            """
            platform_result = db_manager.execute_query(platform_query, [current_user["id"]])
            
            content_stats["by_platform"] = {}
            for row in platform_result:
                content_stats["by_platform"][row["platform"]] = row["count"]
        except Exception:
            content_stats["by_platform"] = {}
        
        # 最近7天的内容创建趋势
        try:
            trend_query = """
                SELECT 
                    DATE(created_at) as date,
                    COUNT(*) as count,
                    SUM(word_count) as words
                FROM generated_contents 
                WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL) AND created_at >= ?
                GROUP BY DATE(created_at)
                ORDER BY date
            """
            from backend.core.sql_time import utc_ago
            trend_result = db_manager.execute_query(trend_query, [current_user["id"], utc_ago(days=7)])
            
            content_stats["trend"] = []
            for row in trend_result:
                content_stats["trend"].append({
                    "date": str(row["date"])[:10] if row["date"] is not None else None,
                    "count": row["count"],
                    "words": row["words"] or 0
                })
        except Exception:
            content_stats["trend"] = []
        
        # 质量评分统计
        try:
            quality_query = """
                SELECT 
                    AVG(quality_score) as avg_quality,
                    COUNT(CASE WHEN quality_score >= 80 THEN 1 END) as high_quality,
                    COUNT(CASE WHEN quality_score >= 60 AND quality_score < 80 THEN 1 END) as medium_quality,
                    COUNT(CASE WHEN quality_score < 60 THEN 1 END) as low_quality
                FROM generated_contents 
                WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL) AND quality_score IS NOT NULL
            """
            quality_result = db_manager.execute_query(quality_query, [current_user["id"]])
            
            if quality_result and quality_result[0]["avg_quality"]:
                data = quality_result[0]
                content_stats["quality"] = {
                    "avg_quality": round(float(data["avg_quality"]), 2),
                    "high_quality": data["high_quality"] or 0,
                    "medium_quality": data["medium_quality"] or 0,
                    "low_quality": data["low_quality"] or 0
                }
            else:
                content_stats["quality"] = {
                    "avg_quality": 0,
                    "high_quality": 0,
                    "medium_quality": 0,
                    "low_quality": 0
                }
        except Exception:
            content_stats["quality"] = {
                "avg_quality": 0,
                "high_quality": 0,
                "medium_quality": 0,
                "low_quality": 0
            }
        
        return BaseResponse(
            message="获取内容统计成功",
            data=content_stats
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取内容统计失败: {str(e)}")

@router.get("/growth-stats")
async def get_growth_stats_api(current_user: dict = Depends(get_current_user)):
    """获取增长率统计信息"""
    try:
        # 这里应该从数据库计算实际增长率
        # 暂时返回模拟数据
        stats = {
            "dataGrowth": 12.5,
            "contentGrowth": 8.3,
            "publishGrowth": 15.7,
            "rateGrowth": 2.1,
            "period": "7d",
            "trends": [
                {"date": "2024-01-16", "data": 45, "content": 12, "publish": 23},
                {"date": "2024-01-17", "data": 52, "content": 15, "publish": 28},
                {"date": "2024-01-18", "data": 38, "content": 9, "publish": 19},
                {"date": "2024-01-19", "data": 67, "content": 18, "publish": 34},
                {"date": "2024-01-20", "data": 43, "content": 11, "publish": 21},
                {"date": "2024-01-21", "data": 59, "content": 16, "publish": 29},
                {"date": "2024-01-22", "data": 71, "content": 20, "publish": 37}
            ]
        }
        
        return {
            "code": 200,
            "message": "success",
            "data": stats
        }
    except Exception as e:
        return {
            "code": 500,
            "message": f"获取增长率统计失败: {str(e)}",
            "data": None
        }
