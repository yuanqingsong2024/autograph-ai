#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""AG-GAP-007: SEO Dashboard / Realtime 空库不返回样例假数据"""

from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.core.database import get_db
from backend.routers import seo_dashboard, realtime


@pytest.fixture
def user():
    return {
        "id": 42,
        "username": "tester",
        "email": "t@example.com",
        "role": "user",
        "permissions": ["read", "write"],
        "is_admin": "false",
    }


@pytest.fixture
def empty_db():
    db = MagicMock()
    q = MagicMock()
    db.query.return_value = q
    q.filter.return_value = q
    q.order_by.return_value = q
    q.limit.return_value = q
    q.all.return_value = []
    q.first.return_value = None
    return db


@pytest.fixture
def dashboard_client(user, empty_db):
    app = FastAPI()
    app.include_router(seo_dashboard.router)
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: empty_db
    return TestClient(app)


@pytest.fixture
def realtime_client(user, empty_db):
    app = FastAPI()
    app.include_router(realtime.router)
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: empty_db
    return TestClient(app)


def test_alerts_empty_no_sample(dashboard_client):
    resp = dashboard_client.get("/api/v1/seo/dashboard/alerts")
    assert resp.status_code == 200
    body = resp.json()
    data = body.get("data") or body
    alerts = data.get("alerts", data)
    assert alerts == [] or alerts.get("alerts") == []
    text = resp.text
    assert "XX指南" not in text
    assert "关键词密度" not in text


def test_competitor_overview_empty_no_竞品A(dashboard_client):
    resp = dashboard_client.get("/api/v1/seo/dashboard/competitor-overview")
    assert resp.status_code == 200
    text = resp.text
    assert "竞品A" not in text
    assert "example.com" not in text
    payload = resp.json().get("data") or resp.json()
    assert payload.get("total_competitors", payload) == 0 or payload["total_competitors"] == 0
    assert payload.get("top_competitor") is None


def test_score_distribution_empty(dashboard_client):
    resp = dashboard_client.get("/api/v1/seo/dashboard/score-distribution")
    assert resp.status_code == 200
    payload = resp.json().get("data") or resp.json()
    assert payload.get("distribution") == []


def test_realtime_traffic_not_fake_45230(realtime_client):
    resp = realtime_client.get("/api/v1/realtime/traffic")
    assert resp.status_code == 200
    body = resp.json()
    assert "45230" not in resp.text
    assert body.get("data") is None
    assert body.get("delivery") == "snapshot_polling"


def test_realtime_keywords_empty_or_saved_only(realtime_client):
    resp = realtime_client.get("/api/v1/realtime/keywords")
    assert resp.status_code == 200
    body = resp.json()
    assert body.get("data") == []
    assert "SEO优化" not in resp.text
    assert body.get("delivery") == "snapshot_polling"


def test_realtime_meta_documents_polling(realtime_client):
    resp = realtime_client.get("/api/v1/realtime/meta")
    assert resp.status_code == 200
    body = resp.json()
    assert body["sse_available"] is False
    assert body["delivery"] == "snapshot_polling"
