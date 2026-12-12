#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R2d · 推广效果监测 500（C-S3）与仪表盘追踪计数（N1）。

**C-S3**：切「效果监测」页签报 500「发生未知错误」，指标全 0。
根因（实测定位）：`GET /api/v1/geo-promotion/monitoring/schedules` 里
`service.repository.list_schedules(...)` 返回 **list**，路由却按 `(items, total)`
解包 ⇒ `ValueError: too many values to unpack` ⇒ 未捕获 ⇒ 500。
`MonitoringWorkspace.onMounted` 只调这一个接口 ⇒ 切页签即 500。

**N1**：`/geo/dashboard` 追踪总数显示 0，实际有 1 个追踪器。
根因：`/geo/dashboard/overview` 的 `summary` 恒为 `{}`（只有 TODO 注释），
从未接真实数据源 ⇒ 追踪计数恒落到 0，与 `/geo-promotion/ai-trackers` 的
`total` 口径不同源。

**变异鉴别力（变异 → 打红 → 还原转绿）**
- 变异 A：`GEOMonitoringRepository.list_schedules` 改回 `return items`
  （只返回 list）⇒ `test_schedules_returns_paged_payload` 打红
  （路由解包 ValueError ⇒ 500）→ 还原转绿。
- 变异 B：删掉路由里的 `except Exception` 兜底 + 仓储改回 list
  ⇒ `test_schedules_query_failure_is_not_500` 打红（500）→ 还原转绿。
- 变异 C：`GeoAIVisibilityRepository.list_trackers` 的 total 改回
  「另一套过滤条件」（如忽略 campaign_id）⇒
  `test_dashboard_tracker_total_matches_list` 打红 → 还原转绿。
- 变异 D：`/geo/dashboard/overview` 的 summary 改回 `{}`
  ⇒ `test_dashboard_tracker_total_matches_list` 打红 → 还原转绿。

测试卫生：SQLite 内存库（全量建表），独占 user_id 段 997_762_xxx，不触网。
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base
from backend.models.geo_trusted_models import (
    GEOAITracker,
    GEOMonitoringSchedule,
)
from backend.repositories.geo_monitoring_repository import GEOMonitoringRepository
from backend.routers.geo_dashboard import router as dashboard_router
from backend.routers.geo_promotion_business import router as business_router
from backend.routers.geo_ai_visibility import router as ai_visibility_router

OWNER = 997_762_001
PROMO_PREFIX = "/api/v1/geo-promotion"


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()

    app = FastAPI()
    app.include_router(business_router, prefix=PROMO_PREFIX)
    app.include_router(ai_visibility_router, prefix=PROMO_PREFIX)
    app.include_router(dashboard_router)
    app.dependency_overrides[get_current_user] = lambda: {"id": OWNER, "role": "user"}

    def _db():
        yield session

    app.dependency_overrides[get_db] = _db
    c = TestClient(app, raise_server_exceptions=False)
    c.app.state.test_session = session
    yield c
    session.close()
    engine.dispose()


def _seed_schedule(session, *, name_id: int) -> int:
    now = datetime.now(timezone.utc)
    session.add(
        GEOMonitoringSchedule(
            user_id=OWNER,
            campaign_id=1,
            asset_version_id=name_id,
            baseline_run_id=name_id,
            question_set_id=1,
            source_types=["model_api"],
            interval_rule="every_7_days",
            timezone="Asia/Shanghai",
            next_run_at=now,
            status="active",
        )
    )
    session.commit()
    return name_id


def _seed_tracker(session, *, name: str, campaign_id: int = 1) -> int:
    tracker = GEOAITracker(
        user_id=OWNER,
        campaign_id=campaign_id,
        brand_profile_id=1,
        name=name,
        engines={"schema_version": 1, "engines": ["own_model_api"]},
        schedule_interval="weekly",
        enabled=True,
    )
    session.add(tracker)
    session.commit()
    return tracker.id


# ---------------------------------------------------------------------------
# C-S3：监测计划列表不得 500
# ---------------------------------------------------------------------------


def test_schedules_returns_paged_payload(client):
    """正常路径：200 + (items, total) 分页结构 + degraded=false。"""
    session = client.app.state.test_session
    _seed_schedule(session, name_id=901)
    _seed_schedule(session, name_id=902)

    resp = client.get(f"{PROMO_PREFIX}/monitoring/schedules", params={"campaign_id": 1})

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert data["degraded"] is False
    assert data["degraded_reason"] is None


def test_schedules_empty_is_zero_not_error(client):
    """无监测计划：200 + total 0（⛔ 不是 500，也不是「未知错误」）。"""
    resp = client.get(f"{PROMO_PREFIX}/monitoring/schedules", params={"campaign_id": 1})

    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["total"] == 0
    assert data["items"] == []
    assert data["degraded"] is False


def test_schedules_query_failure_is_not_500(client, monkeypatch):
    """查询意外失败：仍 200 + 空列表 + degraded=true + 可读原因（⛔ 不 500、不静默吞）。"""

    def boom(self, *args, **kwargs):
        raise RuntimeError("模拟监测计划查询故障")

    monkeypatch.setattr(GEOMonitoringRepository, "list_schedules", boom)

    resp = client.get(f"{PROMO_PREFIX}/monitoring/schedules", params={"campaign_id": 1})

    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["degraded"] is True
    assert data["items"] == []
    assert "RuntimeError" in data["degraded_reason"]
    assert "暂不可用" in data["degraded_reason"]


# ---------------------------------------------------------------------------
# N1：仪表盘追踪计数与追踪器列表同源
# ---------------------------------------------------------------------------


def test_dashboard_tracker_total_matches_list(client):
    """/geo/dashboard/overview 的 trackers.total 必须等于 /ai-trackers 的 total。"""
    session = client.app.state.test_session
    _seed_tracker(session, name="QA复验-追踪器")
    _seed_tracker(session, name="第二条追踪器")

    listed = client.get(f"{PROMO_PREFIX}/ai-trackers")
    assert listed.status_code == 200, listed.text
    list_total = listed.json()["data"]["total"]
    assert list_total == 2
    assert len(listed.json()["data"]["trackers"]) == list_total

    overview = client.get("/api/v1/geo/dashboard/overview")
    assert overview.status_code == 200, overview.text
    body = overview.json()["data"]
    assert body["summary"]["trackers"]["total"] == list_total
    assert body["data_status"]["trackers"] == "available"


def test_tracker_list_total_respects_campaign_filter(client):
    """列表 total 必须与「同一过滤条件」的 items 条数一致（⛔ 口径不得漂移）。

    变异守卫：`list_trackers` 的 total 若忽略 campaign_id（另算一套口径），
    则带筛选请求会 total=2 而 items=1 ⇒ 本用例打红。
    """
    session = client.app.state.test_session
    _seed_tracker(session, name="QA复验-追踪器", campaign_id=1)
    _seed_tracker(session, name="另一个 Campaign 的追踪器", campaign_id=2)

    filtered = client.get(f"{PROMO_PREFIX}/ai-trackers", params={"campaign_id": 1})
    assert filtered.status_code == 200, filtered.text
    data = filtered.json()["data"]
    assert len(data["trackers"]) == 1
    assert data["total"] == len(data["trackers"])

    # 不带筛选：两条都在，total 与条数仍一致
    all_rows = client.get(f"{PROMO_PREFIX}/ai-trackers")
    assert all_rows.json()["data"]["total"] == len(all_rows.json()["data"]["trackers"]) == 2

    # 仪表盘给的是「全部追踪器」计数（与不带筛选的列表同源）
    overview = client.get("/api/v1/geo/dashboard/overview")
    assert overview.json()["data"]["summary"]["trackers"]["total"] == 2


def test_dashboard_tracker_total_zero_when_no_tracker(client):
    """没有追踪器时计数是真实的 0（不是「不可用」）。"""
    overview = client.get("/api/v1/geo/dashboard/overview")

    assert overview.status_code == 200, overview.text
    body = overview.json()["data"]
    assert body["summary"]["trackers"]["total"] == 0
    assert body["data_status"]["trackers"] == "available"


def test_dashboard_tracker_count_failure_is_readable(client, monkeypatch):
    """计数失败不得整页 500，也不得写死 0 冒充真实值：total=None + 可读原因。"""

    def boom(self, user_id, *, campaign_id=None):
        raise RuntimeError("模拟计数故障")

    from backend.services.geo_ai_visibility_service import GeoAIVisibilityService

    monkeypatch.setattr(GeoAIVisibilityService, "count_trackers", boom)

    overview = client.get("/api/v1/geo/dashboard/overview")

    assert overview.status_code == 200, overview.text
    trackers = overview.json()["data"]["summary"]["trackers"]
    assert trackers["total"] is None
    assert trackers["error"]
    assert overview.json()["data"]["data_status"]["trackers"] == "not_available"
