#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
实时数据流 API 路由

提供 SEO/GEO 实时数据推送能力
"""

import os
import sys
import json
from typing import Dict, Any, List
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.core.organization_deps import get_current_organization, Organization

router = APIRouter(prefix="/api/v1/realtime", tags=["实时数据"])


class SEUpdateResponse(BaseModel):
    type: str
    data: List[Dict[str, Any]]
    timestamp: str


@router.get("/keywords")
async def get_keyword_updates(
    org: Organization = Depends(get_current_organization)
) -> Dict[str, Any]:
    """获取关键词最新更新"""
    return {
        "type": "keyword_updates",
        "data": [
            {"keyword": "SEO优化", "position": 5, "change": "+2"},
            {"keyword": "内容营销", "position": 8, "change": "-1"},
            {"keyword": "AI写作", "position": 3, "change": "+1"},
        ],
        "timestamp": "2026-09-11T12:00:00Z",
    }


@router.get("/geo-score")
async def get_geo_score_updates(
    org: Organization = Depends(get_current_organization)
) -> Dict[str, Any]:
    """获取 GEO 分数最新更新"""
    return {
        "type": "geo_score_update",
        "data": {
            "score": 72,
            "breakdown": {
                "answer_block": 75,
                "self_containment": 68,
                "structure": 72,
                "statistics": 80,
                "authority": 65,
            },
        },
        "timestamp": "2026-09-11T12:00:00Z",
    }


@router.get("/traffic")
async def get_traffic_updates(
    org: Organization = Depends(get_current_organization)
) -> Dict[str, Any]:
    """获取流量最新更新"""
    return {
        "type": "traffic_update",
        "data": {
            "total_visits": 45230,
            "organic_visits": 32150,
            "direct_visits": 8540,
            "referral_visits": 4540,
            "change_percent": 12.5,
        },
        "timestamp": "2026-09-11T12:00:00Z",
    }


@router.get("/alerts")
async def get_realtime_alerts(
    org: Organization = Depends(get_current_organization),
    limit: int = Query(10, ge=1, le=50)
) -> Dict[str, Any]:
    """获取实时告警"""
    return {
        "type": "alerts",
        "data": [
            {"id": 1, "severity": "warning", "message": "关键词 'SEO技巧' 排名下降 5 位"},
            {"id": 2, "severity": "info", "message": "新内容已被 AI 搜索引擎收录"},
            {"id": 3, "severity": "success", "message": "GEO 分数提升 3 分"},
        ][:limit],
        "timestamp": "2026-09-11T12:00:00Z",
    }
