#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
团队协作 API 路由（AG-GAP-009）

持久化模型尚未落地（无 org 隔离活动流/评论/共享关键词表）。
产品策略：入口不可见 + 本路由返回空态 / 503 FEATURE_NOT_AVAILABLE，
禁止 sample_activities、「张三」等演示数据；重启后也不会假落库。

协同编辑 WebSocket（/ws/collaboration）为独立 Yjs 通道，不在本文件范围。
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from backend.middleware.auth_middleware import get_current_user
from backend.core.organization_deps import get_db

router = APIRouter(prefix="/api/v1/collaboration", tags=["团队协作（未开放）"])

FEATURE_CODE = "FEATURE_NOT_AVAILABLE"
FEATURE_MESSAGE = "团队协作尚未开放：持久化与组织隔离未实现，产品入口已隐藏"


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


def _not_available() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={
            "code": FEATURE_CODE,
            "message": FEATURE_MESSAGE,
            "persistable": False,
            "product_entry_visible": False,
        },
    )


@router.get("/status")
async def collaboration_status(current_user: dict = Depends(get_current_user)) -> dict:
    """产品/前端可探测：协作功能是否开放。"""
    _ = current_user
    return {
        "enabled": False,
        "code": FEATURE_CODE,
        "message": FEATURE_MESSAGE,
        "product_entry_visible": False,
    }


@router.get("/activities", response_model=List[ActivityResponse])
async def list_activities(
    current_user: dict = Depends(get_current_user),
    limit: int = Query(20, ge=1, le=100),
    db=Depends(get_db),
) -> List[ActivityResponse]:
    """活动流：未开放时返回空列表（不返回演示数据）。"""
    _ = (current_user, limit, db)
    return []


@router.post("/comments", response_model=CommentResponse)
async def create_comment(
    request: CommentRequest,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
) -> CommentResponse:
    """评论写入未持久化，拒绝假成功。"""
    _ = (request, current_user, db)
    raise _not_available()


@router.get("/comments/{content_id}", response_model=List[CommentResponse])
async def list_comments(
    content_id: int,
    content_type: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
) -> List[CommentResponse]:
    _ = (content_id, content_type, current_user, db)
    return []


@router.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: int,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
) -> dict:
    _ = (comment_id, current_user, db)
    raise _not_available()


@router.get("/shared-keywords")
async def list_shared_keywords(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
) -> dict:
    """共享关键词：空列表，无硬编码样例。"""
    _ = (current_user, db)
    return {"keywords": [], "enabled": False, "code": FEATURE_CODE}


@router.post("/shared-keywords")
async def add_shared_keyword(
    keyword: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
) -> dict:
    _ = (keyword, current_user, db)
    raise _not_available()


@router.delete("/shared-keywords/{keyword_id}")
async def remove_shared_keyword(
    keyword_id: int,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
) -> dict:
    _ = (keyword_id, current_user, db)
    raise _not_available()
