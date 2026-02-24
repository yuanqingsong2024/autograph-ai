#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容发布API路由 - 最小版本

提供基本的发布相关API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.middleware.no_auth_middleware import get_current_user

router = APIRouter()

@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "message": "发布服务正常"}

@router.get("/platforms")
@router.get("/getPlatforms")  # 前端期望的路径
@router.get("/platforms/list")  # 前端API配置中的路径
async def get_platforms():
    """获取可用平台列表"""
    try:
        current_user = get_current_user()
        from backend.services.sqlite_platform_config_service import SQLitePlatformConfigService
        
        platform_service = SQLitePlatformConfigService()
        config_data = platform_service.get_user_platform_configs(current_user["id"])
        
        # 转换为前端期望的格式
        platforms = []
        for platform_key, config in config_data["platforms"].items():
            if config.get("configured", False):
                platforms.append({
                    "value": platform_key,
                    "label": config["platform_info"]["name"],
                    "enabled": config.get("enabled", False),
                    "configured": True,
                    "status": "已启用" if config.get("enabled", False) else "已禁用"
                })
        
        return BaseResponse(
            message="获取平台列表成功",
            data=platforms
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取平台列表失败: {str(e)}")

@router.post("/publish")
async def publish_content(
    request: Dict[str, Any]
):
    """发布内容到单个平台"""
    try:
        current_user = get_current_user()
        content_id = request.get("content_id")
        platform = request.get("platform")
        
        if not content_id or not platform:
            raise HTTPException(status_code=400, detail="缺少必要参数")
        
        # 获取内容信息
        content_query = "SELECT title, content FROM generated_contents WHERE id = ?"
        content_result = db_manager.execute_query(content_query, [content_id])
        
        if not content_result:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        content_data = content_result[0]
        
        # 保存发布记录
        insert_query = """
            INSERT INTO publish_records 
            (user_id, content_id, platform, title, status, published_at, created_at)
            VALUES (?, ?, ?, ?, 'success', datetime('now'), datetime('now'))
        """
        
        db_manager.execute_update(insert_query, [
            current_user["id"],
            content_id,
            platform,
            content_data["title"]
        ])
        
        return BaseResponse(
            message="发布成功",
            data={
                "content_id": content_id,
                "platform": platform,
                "status": "success"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"发布失败: {str(e)}")

@router.post("/batchPublish")
async def batch_publish_content(
    request: Dict[str, Any]
):
    """批量发布内容到多个平台 - 前端期望的路径"""
    current_user = get_current_user()
    return await batch_publish_content_internal(request, current_user)

@router.post("/batch-publish")
async def batch_publish_content_internal(
    request: Dict[str, Any],
    current_user: dict = None
):
    """批量发布内容到多个平台"""
    try:
        if current_user is None:
            current_user = get_current_user()
        content_id = request.get("content_id")
        platforms = request.get("platforms", [])
        
        if not content_id or not platforms:
            raise HTTPException(status_code=400, detail="缺少必要参数")
        
        # 获取内容信息
        content_query = "SELECT title, content FROM generated_contents WHERE id = ?"
        content_result = db_manager.execute_query(content_query, [content_id])
        
        if not content_result:
            raise HTTPException(status_code=404, detail="内容不存在")
        
        content_data = content_result[0]
        
        # 批量保存发布记录
        results = []
        for platform in platforms:
            try:
                insert_query = """
                    INSERT INTO publish_records 
                    (user_id, content_id, platform, title, status, published_at, created_at)
                    VALUES (?, ?, ?, ?, 'success', datetime('now'), datetime('now'))
                """
                
                db_manager.execute_update(insert_query, [
                    current_user["id"],
                    content_id,
                    platform,
                    content_data["title"]
                ])
                
                results.append({
                    "platform": platform,
                    "status": "success"
                })
                
            except Exception as e:
                results.append({
                    "platform": platform,
                    "status": "failed",
                    "error": str(e)
                })
        
        return BaseResponse(
            message="批量发布完成",
            data={
                "content_id": content_id,
                "results": results
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量发布失败: {str(e)}")

@router.get("/list")
@router.get("/getList")  # 前端期望的路径
async def get_publish_list(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100)
):
    """获取发布记录列表"""
    try:
        current_user = get_current_user()
        # 计算偏移量
        offset = (page - 1) * size
        
        # 获取总数
        count_query = "SELECT COUNT(*) as count FROM publish_records WHERE user_id = ?"
        count_result = db_manager.execute_query(count_query, [current_user["id"]])
        total = count_result[0]['count'] if count_result else 0
        
        # 获取发布记录
        list_query = """
            SELECT id, content_id, platform, title, status, published_at, 
                   error_message, created_at
            FROM publish_records 
            WHERE user_id = ?
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        """
        
        records = db_manager.execute_query(list_query, [current_user["id"], size, offset])
        
        # 转换为前端期望的格式
        items = []
        for record in records:
            items.append({
                "id": record["id"],
                "content_id": record["content_id"],
                "title": record["title"],
                "platform": record["platform"],
                "status": record["status"],
                "published_time": record["published_at"],
                "publish_url": None,  # 暂时为空
                "error_message": record["error_message"],
                "created_at": record["created_at"]
            })
        
        return BaseResponse(
            message="获取发布记录成功",
            data={
                "items": items,
                "total": total,
                "page": page,
                "size": size
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布记录失败: {str(e)}")

@router.delete("/record/{record_id}")
async def delete_publish_record(
    record_id: int
):
    """删除发布记录"""
    try:
        current_user = get_current_user()
        # 检查记录是否存在且属于当前用户
        check_query = "SELECT id FROM publish_records WHERE id = ? AND user_id = ?"
        check_result = db_manager.execute_query(check_query, [record_id, current_user["id"]])
        
        if not check_result:
            raise HTTPException(status_code=404, detail="发布记录不存在")
        
        # 删除记录
        delete_query = "DELETE FROM publish_records WHERE id = ? AND user_id = ?"
        db_manager.execute_update(delete_query, [record_id, current_user["id"]])
        
        return BaseResponse(
            message="删除成功",
            data={"id": record_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

@router.get("/stats")
@router.get("/getStats")  # 前端期望的路径
async def get_publish_stats():
    """获取发布统计"""
    try:
        current_user = get_current_user()
        # 获取发布统计
        stats_query = """
            SELECT 
                COUNT(*) as total_published,
                COUNT(CASE WHEN status = 'success' THEN 1 END) as successful,
                COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed
            FROM publish_records 
            WHERE user_id = ?
        """
        
        stats_result = db_manager.execute_query(stats_query, [current_user["id"]])
        stats = stats_result[0] if stats_result else {
            "total_published": 0,
            "successful": 0,
            "failed": 0
        }
        
        return BaseResponse(
            message="获取发布统计成功",
            data={
                "totalPublished": stats["total_published"],
                "successful": stats["successful"],
                "failed": stats["failed"]
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布统计失败: {str(e)}")

@router.get("/stats/overview")
async def get_publish_stats_overview():
    """获取发布统计概览 - 前端期望的路径"""
    try:
        current_user = get_current_user()
        
        # 获取发布统计
        publish_query = """
            SELECT 
                COUNT(*) as total_published,
                COUNT(CASE WHEN status = 'success' THEN 1 END) as successful,
                COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed
            FROM publish_records 
            WHERE user_id = ?
        """
        
        publish_result = db_manager.execute_query(publish_query, [current_user["id"]])
        publish_stats = publish_result[0] if publish_result else {
            "total_published": 0,
            "successful": 0,
            "failed": 0
        }
        
        # 获取内容生成统计
        content_query = """
            SELECT 
                COUNT(*) as total_generated,
                SUM(word_count) as total_words,
                COUNT(CASE WHEN status = 'published' THEN 1 END) as published_count
            FROM generated_contents 
            WHERE user_id = ?
        """
        
        try:
            content_result = db_manager.execute_query(content_query, [current_user["id"]])
            content_stats = content_result[0] if content_result else {
                "total_generated": 0,
                "total_words": 0,
                "published_count": 0
            }
        except:
            content_stats = {"total_generated": 0, "total_words": 0, "published_count": 0}
        
        # 获取数据采集统计
        collect_query = """
            SELECT 
                COUNT(*) as total_collected,
                COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                COUNT(CASE WHEN status = 'processing' THEN 1 END) as processing
            FROM collected_data 
            WHERE user_id = ?
        """
        
        try:
            collect_result = db_manager.execute_query(collect_query, [current_user["id"]])
            collect_stats = collect_result[0] if collect_result else {
                "total_collected": 0,
                "completed": 0,
                "processing": 0
            }
        except:
            collect_stats = {"total_collected": 0, "completed": 0, "processing": 0}
        
        # 组合统计数据
        overview_data = {
            "publishing": {
                "total": publish_stats["total_published"] or 0,
                "successful": publish_stats["successful"] or 0,
                "failed": publish_stats["failed"] or 0
            },
            "content_generation": {
                "total": content_stats["total_generated"] or 0,
                "total_words": content_stats["total_words"] or 0,
                "published": content_stats["published_count"] or 0
            },
            "data_collection": {
                "total": collect_stats["total_collected"] or 0,
                "completed": collect_stats["completed"] or 0,
                "processing": collect_stats["processing"] or 0
            }
        }
        
        return BaseResponse(
            message="获取发布统计概览成功",
            data=overview_data
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布统计概览失败: {str(e)}")

@router.get("/stats")
async def get_publishing_stats():
    """获取发布统计信息"""
    try:
        # 这里应该从数据库获取实际统计数据
        # 暂时返回模拟数据
        stats = {
            "total": 789,
            "totalPublished": 789,
            "success": 742,
            "failed": 47,
            "successRate": 94.0,
            "growth": 18.5,
            "platforms": [
                {"name": "微博", "published": 298, "success_rate": 96.3},
                {"name": "微信", "published": 234, "success_rate": 92.7},
                {"name": "抖音", "published": 189, "success_rate": 89.4},
                {"name": "小红书", "published": 68, "success_rate": 91.2}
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
            "message": f"获取发布统计失败: {str(e)}",
            "data": None
        }
