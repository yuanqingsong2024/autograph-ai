#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
通知API路由 - 最小版本

提供基本的通知相关API接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
import sys
import os
from datetime import datetime
import json

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user


# QA R5 BUG-028: is_read 为文本列（'0'/'1'，历史数据可能是 'false'/'true'），用可移植的文本比较
UNREAD_SQL = "(is_read IS NULL OR is_read IN ('0', 'false', 'False'))"


def _is_read(value) -> bool:
    return str(value).strip().lower() in ("1", "true")


def _load_json(value):
    if not value:
        return {}
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return {}

router = APIRouter()

@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "message": "通知服务正常"}

@router.get("/list")
@router.get("/")  # 前端期望的路径 /api/notifications
async def get_notification_list(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(False, description="只显示未读通知"),
    current_user: dict = Depends(get_current_user)
):
    """获取通知列表"""
    try:
        # 构建查询条件
        where_conditions = ["user_id = ?"]
        params = [current_user["id"]]
        
        if unread_only:
            where_conditions.append(UNREAD_SQL)
        
        where_clause = " AND ".join(where_conditions)
        
        # 计算偏移量
        offset = (page - 1) * size
        
        # 获取总数
        count_query = f"SELECT COUNT(*) as count FROM notifications WHERE {where_clause}"
        count_result = db_manager.execute_query(count_query, params)
        total = count_result[0]['count'] if count_result else 0
        
        # 获取通知列表
        list_query = f"""
            SELECT id, title, content, type, is_read, priority, extra_data,
                   created_at, updated_at
            FROM notifications 
            WHERE {where_clause}
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        """
        
        notifications = db_manager.execute_query(list_query, params + [size, offset])
        
        # 转换为前端期望的格式
        items = []
        for notification in notifications:
            items.append({
                "id": notification["id"],
                "title": notification["title"],
                "content": notification["content"],
                "type": notification["type"],
                "is_read": _is_read(notification["is_read"]),
                "created_at": notification["created_at"],
                "priority": notification.get("priority") or "normal",
                "updated_at": notification.get("updated_at") or notification["created_at"],
                "extra_data": _load_json(notification.get("extra_data")),
            })
        
        return BaseResponse(
            message="获取通知列表成功",
            data={
                "items": items,
                "total": total,
                "page": page,
                "size": size,
                "unread_count": len([item for item in items if not item["is_read"]])
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取通知列表失败: {str(e)}")

@router.post("/markAsRead/{notification_id}")
async def mark_as_read(
    notification_id: int,
    current_user: dict = Depends(get_current_user)
):
    """标记通知为已读"""
    try:
        # 检查通知是否存在且属于当前用户
        check_query = "SELECT id, is_read FROM notifications WHERE id = ? AND user_id = ?"
        check_result = db_manager.execute_query(check_query, [notification_id, current_user["id"]])
        
        if not check_result:
            raise HTTPException(status_code=404, detail="通知不存在")
        
        # 更新为已读
        update_query = """
            UPDATE notifications 
            SET is_read = '1', updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
        """
        
        db_manager.execute_update(update_query, [notification_id, current_user["id"]])
        
        return BaseResponse(
            message="标记为已读成功",
            data={"id": notification_id, "is_read": True}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"标记为已读失败: {str(e)}")

@router.delete("/delete/{notification_id}")
async def delete_notification(
    notification_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除通知"""
    try:
        # 检查通知是否存在且属于当前用户
        check_query = "SELECT id FROM notifications WHERE id = ? AND user_id = ?"
        check_result = db_manager.execute_query(check_query, [notification_id, current_user["id"]])
        
        if not check_result:
            raise HTTPException(status_code=404, detail="通知不存在")
        
        # 删除通知
        delete_query = "DELETE FROM notifications WHERE id = ? AND user_id = ?"
        db_manager.execute_update(delete_query, [notification_id, current_user["id"]])
        
        return BaseResponse(
            message="删除成功",
            data={"id": notification_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

@router.put("/read-all")  # 前端期望的PUT方法
async def mark_all_as_read(current_user: dict = Depends(get_current_user)):
    """标记所有通知为已读"""
    try:
        # 更新所有未读通知为已读
        update_query = f"""
            UPDATE notifications 
            SET is_read = '1', updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ? AND {UNREAD_SQL}
        """
        
        db_manager.execute_update(update_query, [current_user["id"]])
        
        # 获取更新的数量
        count_query = "SELECT changes() as count"
        count_result = db_manager.execute_query(count_query)
        updated_count = count_result[0]["count"] if count_result else 0
        
        return BaseResponse(
            message="全部标记为已读成功",
            data={"updated_count": updated_count}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"标记全部为已读失败: {str(e)}")

@router.put("/{notification_id}/read")  # 前端期望的PUT方法
async def mark_notification_as_read(
    notification_id: int,
    current_user: dict = Depends(get_current_user)
):
    """标记单个通知为已读"""
    try:
        # 检查通知是否存在且属于当前用户
        check_query = "SELECT id, is_read FROM notifications WHERE id = ? AND user_id = ?"
        check_result = db_manager.execute_query(check_query, [notification_id, current_user["id"]])
        
        if not check_result:
            raise HTTPException(status_code=404, detail="通知不存在")
        
        # 更新为已读
        update_query = """
            UPDATE notifications 
            SET is_read = '1', updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
        """
        
        db_manager.execute_update(update_query, [notification_id, current_user["id"]])
        
        return BaseResponse(
            message="标记为已读成功",
            data={"id": notification_id, "is_read": True}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"标记为已读失败: {str(e)}")

@router.delete("/clear-all")  # 清空所有通知
async def clear_all_notifications(current_user: dict = Depends(get_current_user)):
    """清空所有通知"""
    try:
        # 删除当前用户的所有通知
        delete_query = "DELETE FROM notifications WHERE user_id = ?"
        db_manager.execute_update(delete_query, [current_user["id"]])
        
        # 获取删除的数量
        count_query = "SELECT changes() as count"
        count_result = db_manager.execute_query(count_query)
        deleted_count = count_result[0]["count"] if count_result else 0
        
        return BaseResponse(
            message="通知已全部清空",
            data={"deleted_count": deleted_count}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清空通知失败: {str(e)}")

@router.delete("/{notification_id}")  # 前端期望的DELETE方法
async def delete_single_notification(
    notification_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除单个通知"""
    try:
        # 检查通知是否存在且属于当前用户
        check_query = "SELECT id FROM notifications WHERE id = ? AND user_id = ?"
        check_result = db_manager.execute_query(check_query, [notification_id, current_user["id"]])
        
        if not check_result:
            raise HTTPException(status_code=404, detail="通知不存在")
        
        # 删除通知
        delete_query = "DELETE FROM notifications WHERE id = ? AND user_id = ?"
        db_manager.execute_update(delete_query, [notification_id, current_user["id"]])
        
        return BaseResponse(
            message="删除成功",
            data={"id": notification_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

@router.post("/create")
async def create_notification(
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """创建通知（系统内部使用）"""
    try:
        title = request.get("title", "")
        content = request.get("content", "")
        notification_type = request.get("type", "info")
        priority = request.get("priority", "normal")
        extra_data = request.get("extra_data", {})
        
        if not title or not content:
            raise HTTPException(status_code=400, detail="标题和内容不能为空")
        
        # 创建通知
        insert_query = """
            INSERT INTO notifications 
            (user_id, title, content, type, priority, is_read, extra_data, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, '0', ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """
        
        notification_id = db_manager.execute_insert(insert_query, [
            current_user["id"],
            title,
            content,
            notification_type,
            priority,
            json.dumps(extra_data)
        ])
        # QA R5 BUG-027: 同一事务 RETURNING id，替代 last_insert_rowid()
        
        return BaseResponse(
            message="通知创建成功",
            data={
                "id": notification_id,
                "title": title,
                "content": content,
                "type": notification_type,
                "priority": priority
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建通知失败: {str(e)}")

@router.get("/stats")
async def get_notification_stats(current_user: dict = Depends(get_current_user)):
    """获取通知统计"""
    try:
        # 获取通知统计
        stats_query = f"""
            SELECT 
                COUNT(*) as total_notifications,
                COUNT(CASE WHEN {UNREAD_SQL} THEN 1 END) as unread_count,
                COUNT(CASE WHEN NOT {UNREAD_SQL} THEN 1 END) as read_count,
                COUNT(CASE WHEN priority = 'high' THEN 1 END) as high_priority_count
            FROM notifications 
            WHERE user_id = ?
        """
        
        stats_result = db_manager.execute_query(stats_query, [current_user["id"]])
        stats = stats_result[0] if stats_result else {
            "total_notifications": 0,
            "unread_count": 0,
            "read_count": 0,
            "high_priority_count": 0
        }
        
        return BaseResponse(
            message="获取通知统计成功",
            data={
                "totalNotifications": stats["total_notifications"],
                "unreadCount": stats["unread_count"],
                "readCount": stats["read_count"],
                "highPriorityCount": stats["high_priority_count"]
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取通知统计失败: {str(e)}")