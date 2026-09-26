#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
实时数据快照 API 路由

说明（AG-GAP-007 / AG-GAP-012）:
- 本路由为 **快照轮询（snapshot polling）**，不是 SSE / WebSocket 推送。
- 无真实排名/流量数据源时返回空态，禁止硬编码样例指标（如 total_visits: 45230）。
- 真正的 StreamingResponse SSE 仍属规划中，见 PRODUCT_ROADMAP / DEVELOPMENT_TASKS。
"""

import os
import sys
from datetime import datetime, timezone
from typing import Dict, Any, List

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.middleware.auth_middleware import get_current_user
from backend.core.database import get_db
from backend.models.db_models import SavedKeyword

router = APIRouter(prefix="/api/v1/realtime", tags=["实时数据（快照轮询）"])

DELIVERY_MODE = "snapshot_polling"  # not SSE


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class SEUpdateResponse(BaseModel):
    type: str
    data: List[Dict[str, Any]]
    timestamp: str
    delivery: str = DELIVERY_MODE


def _user_saved_keyword_snapshots(db: Session, user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
    """返回用户已保存关键词快照（无排名字段时仅返回 keyword）。"""
    try:
        rows = (
            db.query(SavedKeyword)
            .filter(SavedKeyword.user_id == user_id)
            .order_by(SavedKeyword.created_at.desc())
            .limit(limit)
            .all()
        )
    except Exception:
        return []
    out = []
    for r in rows:
        if not r.keyword:
            continue
        item: Dict[str, Any] = {"keyword": r.keyword}
        if r.search_volume is not None:
            item["search_volume"] = r.search_volume
        if r.difficulty is not None:
            item["difficulty"] = r.difficulty
        out.append(item)
    return out


@router.get("/keywords")
async def get_keyword_updates(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """获取关键词最新快照（轮询用；非 SSE）"""
    data = _user_saved_keyword_snapshots(db, current_user["id"])
    return {
        "type": "keyword_updates",
        "data": data,
        "timestamp": _now_iso(),
        "delivery": DELIVERY_MODE,
    }


@router.get("/geo-score")
async def get_geo_score_updates(
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """获取 GEO 分数快照；无实时订阅源时 data 为 null。"""
    _ = current_user
    return {
        "type": "geo_score_update",
        "data": None,
        "timestamp": _now_iso(),
        "delivery": DELIVERY_MODE,
        "message": "无实时 GEO 推送源；请使用 /api/v1/geo 分析接口获取评分",
    }


@router.get("/traffic")
async def get_traffic_updates(
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    获取流量快照。

    GSCSnapshot 按 property_url 存储、无 user_id 隔离，
    在未绑定用户属性前不返回伪造访问量（data=null）。
    """
    _ = current_user
    return {
        "type": "traffic_update",
        "data": None,
        "timestamp": _now_iso(),
        "delivery": DELIVERY_MODE,
        "message": "无已绑定的 GSC 流量快照；请接入 GSC 后再查询",
    }


@router.get("/alerts")
async def get_realtime_alerts(
    current_user: dict = Depends(get_current_user),
    limit: int = Query(10, ge=1, le=50),
) -> Dict[str, Any]:
    """获取实时告警快照；无接入源时返回空列表。"""
    _ = current_user
    return {
        "type": "alerts",
        "data": [],
        "timestamp": _now_iso(),
        "delivery": DELIVERY_MODE,
        "limit": limit,
    }


@router.get("/meta")
async def get_realtime_meta(
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    """说明本路由交付模式，避免前端误当作 SSE。"""
    _ = current_user
    return {
        "delivery": DELIVERY_MODE,
        "sse_available": False,
        "websocket_available": False,
        "recommended_client": "HTTP GET polling",
        "endpoints": ["/keywords", "/geo-score", "/traffic", "/alerts"],
    }
