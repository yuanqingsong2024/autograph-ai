#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
推荐系统 API - 空实现

为保持前端兼容性，返回空数据
"""

from fastapi import APIRouter, Depends
from typing import List, Dict, Any
from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/v1/recommendations", tags=["推荐系统"])


@router.get("/categories")
async def get_categories(current_user: dict = Depends(get_current_user)) -> BaseResponse:
    """获取推荐分类 - 空实现"""
    return BaseResponse(
        success=True,
        data={"categories": [], "total": 0}
    )


@router.get("/trending")
async def get_trending_topics(
    limit: int = 8,
    refresh: bool = False,
    current_user: dict = Depends(get_current_user)
) -> BaseResponse:
    """获取热门话题 - 空实现"""
    return BaseResponse(
        success=True,
        data={"topics": [], "total": 0}
    )


@router.get("/content")
async def get_recommended_content(
    category: str = None,
    limit: int = 10,
    current_user: dict = Depends(get_current_user)
) -> BaseResponse:
    """获取推荐内容 - 空实现"""
    return BaseResponse(
        success=True,
        data={"items": [], "total": 0}
    )
