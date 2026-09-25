#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Dashboard Summary API 路由
提供 Dashboard 首页聚合数据接口
"""

from fastapi import APIRouter, Depends, Query
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import pytz

from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user
from backend.services.dashboard_summary_service import DashboardSummaryService

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/summary")
async def get_dashboard_summary(
    timezone: str = Query(default="Asia/Shanghai", description="时区"),
    week_start: Optional[str] = Query(default=None, description="自然周开始日期 (YYYY-MM-DD)"),
    force_refresh: bool = Query(default=False, description="跳过缓存重新获取"),
    current_user: dict = Depends(get_current_user),
):
    """
    Dashboard 首页聚合数据接口
    
    一次返回三个业务指标：
    1. pending_publish: 待发布内容数
    2. keyword_opportunities: 本周关键词机会
    3. geo_average_score: GEO 平均分
    
    前端刷新按钮应使用 force_refresh=true
    """
    try:
        service = DashboardSummaryService()
        
        result = await service.get_summary(
            user_id=current_user["id"],
            timezone=timezone,
            week_start_str=week_start,
            force_refresh=force_refresh,
        )
        
        return BaseResponse(
            message="获取成功",
            data=result
        )
    except Exception as e:
        return BaseResponse(
            success=True,  # 保持 200，避免首页整体失败
            message="部分数据获取失败",
            data={
                "pending_publish": {
                    "value": None,
                    "available": False,
                    "reason": str(e),
                },
                "keyword_opportunities": {
                    "value": None,
                    "available": False,
                    "reason": str(e),
                },
                "geo_average_score": {
                    "value": None,
                    "available": False,
                    "reason": str(e),
                },
                "refreshed_at": datetime.now().isoformat(),
            }
        )
