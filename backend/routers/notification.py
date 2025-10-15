#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
通知消息API路由
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, desc

from backend.core.database import Notification, get_async_db
from models.schemas import NotificationCreate, NotificationResponse
from middleware.auth_middleware import get_current_user, get_current_user_optional

security = HTTPBearer()

router = APIRouter(
    prefix="/notifications",
    tags=["notifications"],
    responses={404: {"description": "Not found"}},
)

# 创建通知消息
@router.post("/", response_model=NotificationResponse)
async def create_notification(
    notification: NotificationCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """创建新的通知消息"""
    # 检查权限（可选，如果只允许管理员创建通知）
    if current_user["is_admin"] != "true" and notification.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="没有权限为其他用户创建通知")
    
    # 使用原生SQL插入通知
    insert_query = """
    INSERT INTO notifications (user_id, title, content, type, is_read, created_at, updated_at)
    VALUES (:user_id, :title, :content, :type, 'false', NOW(), NOW())
    RETURNING id, user_id, title, content, type, is_read, created_at, updated_at
    """
    
    result = await db.execute(text(insert_query), {
        "user_id": notification.user_id,
        "title": notification.title,
        "content": notification.content,
        "type": notification.type
    })
    await db.commit()
    
    notification_data = result.fetchone()
    return {
        "id": notification_data.id,
        "user_id": notification_data.user_id,
        "title": notification_data.title,
        "content": notification_data.content,
        "type": notification_data.type,
        "is_read": notification_data.is_read,
        "created_at": notification_data.created_at,
        "updated_at": notification_data.updated_at
    }

# 获取当前用户的通知消息列表
@router.get("/", response_model=List[NotificationResponse])
async def get_notifications(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    is_read: Optional[bool] = Query(None, description="是否已读筛选"),
    type: Optional[str] = Query(None, description="通知类型筛选"),
    db: AsyncSession = Depends(get_async_db),
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """获取当前用户的通知消息列表"""
    # 测试阶段允许未登录访问：未登录则返回全站通知列表（分页）
    query_str = "SELECT * FROM notifications"
    params = {}
    conditions = []
    
    if current_user:
        conditions.append("user_id = :user_id")
        params["user_id"] = current_user["id"]
    if is_read is not None:
        conditions.append("is_read = :is_read")
        params["is_read"] = str(is_read).lower()
    if type is not None:
        conditions.append("type = :type")
        params["type"] = type
    
    if conditions:
        query_str += " WHERE " + " AND ".join(conditions)
    
    # 计算分页参数
    skip = (page - 1) * page_size
    query_str += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
    params["limit"] = page_size
    params["offset"] = skip
    
    result = await db.execute(text(query_str), params)
    notifications = result.fetchall()
    
    # 手动构建响应对象
    result_items = []
    for notification in notifications:
        result_items.append({
            "id": notification.id,
            "user_id": notification.user_id,
            "title": notification.title,
            "content": notification.content,
            "type": notification.type,
            "is_read": notification.is_read,
            "created_at": notification.created_at,
            "updated_at": notification.updated_at
        })
    
    return result_items

# 标记通知为已读
@router.put("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """标记通知为已读"""
    # 查询通知
    query_str = "SELECT * FROM notifications WHERE id = :notification_id AND user_id = :user_id"
    result = await db.execute(text(query_str), {
        "notification_id": notification_id,
        "user_id": current_user["id"]
    })
    notification = result.fetchone()
    
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在或无权访问")
    
    # 更新通知状态
    update_query = """
    UPDATE notifications SET is_read = 'true', updated_at = NOW()
    WHERE id = :notification_id AND user_id = :user_id
    RETURNING id, user_id, title, content, type, is_read, created_at, updated_at
    """
    
    result = await db.execute(text(update_query), {
        "notification_id": notification_id,
        "user_id": current_user["id"]
    })
    await db.commit()
    
    updated_notification = result.fetchone()
    return {
        "id": updated_notification.id,
        "user_id": updated_notification.user_id,
        "title": updated_notification.title,
        "content": updated_notification.content,
        "type": updated_notification.type,
        "is_read": updated_notification.is_read,
        "created_at": updated_notification.created_at,
        "updated_at": updated_notification.updated_at
    }

# 标记所有通知为已读
@router.put("/read-all", response_model=dict)
async def mark_all_notifications_read(
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """标记所有通知为已读"""
    update_query = """
    UPDATE notifications SET is_read = 'true', updated_at = NOW()
    WHERE user_id = :user_id AND is_read = 'false'
    """
    
    await db.execute(text(update_query), {"user_id": current_user["id"]})
    await db.commit()
    
    return {"success": True, "message": "所有通知已标记为已读"}

# 删除通知
@router.delete("/{notification_id}", response_model=dict)
async def delete_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: dict = Depends(get_current_user)
):
    """删除通知"""
    # 查询通知
    query_str = "SELECT * FROM notifications WHERE id = :notification_id AND user_id = :user_id"
    result = await db.execute(text(query_str), {
        "notification_id": notification_id,
        "user_id": current_user["id"]
    })
    notification = result.fetchone()
    
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在或无权访问")
    
    # 删除通知
    delete_query = "DELETE FROM notifications WHERE id = :notification_id AND user_id = :user_id"
    await db.execute(text(delete_query), {
        "notification_id": notification_id,
        "user_id": current_user["id"]
    })
    await db.commit()
    
    return {"success": True, "message": "通知已删除"}

# 通知统计
@router.get("/stats", response_model=dict)
async def get_notification_stats(
    db: AsyncSession = Depends(get_async_db),
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """通知统计"""
    # 测试阶段允许未登录访问：未登录则统计全站数据
    if current_user:
        total_query = "SELECT COUNT(*) as count FROM notifications WHERE user_id = :user_id"
        total_result = await db.execute(text(total_query), {"user_id": current_user["id"]})
        total_count = total_result.fetchone().count
        
        unread_query = "SELECT COUNT(*) as count FROM notifications WHERE user_id = :user_id AND is_read = 'false'"
        unread_result = await db.execute(text(unread_query), {"user_id": current_user["id"]})
        unread_count = unread_result.fetchone().count
    else:
        total_query = "SELECT COUNT(*) as count FROM notifications"
        total_result = await db.execute(text(total_query))
        total_count = total_result.fetchone().count
        
        unread_query = "SELECT COUNT(*) as count FROM notifications WHERE is_read = 'false'"
        unread_result = await db.execute(text(unread_query))
        unread_count = unread_result.fetchone().count
    
    return {
        "success": True,
        "data": {
            "total": total_count,
            "unread": unread_count,
            "read": total_count - unread_count
        }
    }