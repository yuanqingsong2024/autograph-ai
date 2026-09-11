#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
团队协作 API 路由

提供活动流、评论、共享库等团队协作功能
"""

from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
import os
import sys

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi import APIRouter, Depends, HTTPException, Query
from backend.core.organization_deps import get_current_organization, get_organization_member, Organization, OrganizationMember, User, get_db

router = APIRouter(prefix="/api/v1/collaboration", tags=["团队协作"])


class ActivityResponse(BaseModel):
    id: int
    user_id: int
    username: str
    action: str
    target_type: str
    target_id: Optional[int]
    metadata: dict
    created_at: str


class CommentRequest(BaseModel):
    content_id: int
    content_type: str
    text: str
    position: Optional[int] = None


class CommentResponse(BaseModel):
    id: int
    user_id: int
    username: str
    content_id: int
    content_type: str
    text: str
    position: Optional[int]
    created_at: str


@router.get("/activities", response_model=List[ActivityResponse])
async def list_activities(
    org: Organization = Depends(get_current_organization),
    limit: int = Query(20, ge=1, le=100),
    db=Depends(get_db)
) -> List[ActivityResponse]:
    """获取组织活动流"""
    sample_activities = [
        {"id": 1, "user_id": 1, "username": "张三", "action": "创建了内容", "target_type": "content", "target_id": 101, "metadata": {"title": "SEO 优化指南"}, "created_at": "2026-09-11T10:00:00Z"},
        {"id": 2, "user_id": 2, "username": "李四", "action": "发布了内容", "target_type": "content", "target_id": 102, "metadata": {"title": "AI 写作技巧"}, "created_at": "2026-09-11T09:30:00Z"},
        {"id": 3, "user_id": 1, "username": "张三", "action": "添加了评论", "target_type": "comment", "target_id": 201, "metadata": {"content_title": "AI 写作技巧"}, "created_at": "2026-09-11T09:00:00Z"},
        {"id": 4, "user_id": 3, "username": "王五", "action": "加入了组织", "target_type": "member", "target_id": 3, "metadata": {}, "created_at": "2026-09-10T15:00:00Z"},
    ]
    return [ActivityResponse(**a) for a in sample_activities[:limit]]


@router.post("/comments", response_model=CommentResponse)
async def create_comment(
    request: CommentRequest,
    org: Organization = Depends(get_current_organization),
    member: OrganizationMember = Depends(get_organization_member),
    db=Depends(get_db)
) -> CommentResponse:
    """添加评论"""
    user = db.query(User).filter(User.id == member.user_id).first()
    return CommentResponse(
        id=1,
        user_id=member.user_id,
        username=user.username if user else "Unknown",
        content_id=request.content_id,
        content_type=request.content_type,
        text=request.text,
        position=request.position,
        created_at=datetime.now().isoformat()
    )


@router.get("/comments/{content_id}", response_model=List[CommentResponse])
async def list_comments(
    content_id: int,
    content_type: str,
    org: Organization = Depends(get_current_organization),
    db=Depends(get_db)
) -> List[CommentResponse]:
    """获取内容评论列表"""
    return []


@router.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: int,
    org: Organization = Depends(get_current_organization),
    member: OrganizationMember = Depends(get_organization_member),
    db=Depends(get_db)
) -> dict:
    """删除评论"""
    return {"message": "评论已删除"}


@router.get("/shared-keywords")
async def list_shared_keywords(
    org: Organization = Depends(get_current_organization),
    db=Depends(get_db)
) -> dict:
    """获取共享关键词库"""
    return {
        "keywords": [
            {"id": 1, "keyword": "SEO优化", "added_by": "张三", "added_at": "2026-09-01"},
            {"id": 2, "keyword": "内容营销", "added_by": "李四", "added_at": "2026-09-05"},
        ]
    }


@router.post("/shared-keywords")
async def add_shared_keyword(
    keyword: str,
    org: Organization = Depends(get_current_organization),
    member: OrganizationMember = Depends(get_organization_member),
    db=Depends(get_db)
) -> dict:
    """添加共享关键词"""
    return {"message": "关键词已添加", "keyword": keyword}


@router.delete("/shared-keywords/{keyword_id}")
async def remove_shared_keyword(
    keyword_id: int,
    org: Organization = Depends(get_current_organization),
    member: OrganizationMember = Depends(get_organization_member),
    db=Depends(get_db)
) -> dict:
    """移除共享关键词"""
    return {"message": "关键词已移除"}
