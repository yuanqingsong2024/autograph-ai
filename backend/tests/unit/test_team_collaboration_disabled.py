#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""AG-GAP-009: 团队协作未持久化时不返回演示数据，写操作 503"""

from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.core.organization_deps import get_db
from backend.routers import team_collaboration


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(team_collaboration.router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "u",
        "role": "user",
        "permissions": [],
        "is_admin": "false",
    }
    app.dependency_overrides[get_db] = lambda: MagicMock()
    return TestClient(app)


def test_status_disabled(client):
    resp = client.get("/api/v1/collaboration/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["enabled"] is False
    assert body["product_entry_visible"] is False


def test_activities_empty_no_demo_names(client):
    resp = client.get("/api/v1/collaboration/activities")
    assert resp.status_code == 200
    assert resp.json() == []
    assert "张三" not in resp.text
    assert "SEO 优化指南" not in resp.text


def test_shared_keywords_empty(client):
    resp = client.get("/api/v1/collaboration/shared-keywords")
    assert resp.status_code == 200
    body = resp.json()
    assert body["keywords"] == []
    assert "SEO优化" not in resp.text


def test_create_comment_not_available(client):
    resp = client.post(
        "/api/v1/collaboration/comments",
        json={"content_id": 1, "content_type": "content", "text": "hi"},
    )
    assert resp.status_code == 503
    detail = resp.json()["detail"]
    assert detail["code"] == "FEATURE_NOT_AVAILABLE"
