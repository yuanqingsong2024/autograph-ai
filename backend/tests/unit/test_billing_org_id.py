#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""AG-GAP-005: billing org_id 解析 + 未配置错误码。"""

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from backend.middleware.auth_middleware import get_current_user
from backend.routers import billing as billing_router


@pytest.fixture
def billing_app():
    app = FastAPI()
    app.include_router(billing_router.router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 42,
        "username": "u",
        "role": "user",
    }
    yield app
    app.dependency_overrides.clear()


def test_billing_not_configured_stable_code(billing_app, monkeypatch):
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
    client = TestClient(billing_app)
    resp = client.post("/api/v1/billing/checkout", json={"plan": "pro"})
    assert resp.status_code == 503
    assert resp.json()["detail"]["error_code"] == "BILLING_NOT_CONFIGURED"


def test_resolve_org_id_from_membership():
    mock_member = MagicMock()
    mock_member.organization_id = 7
    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_db.query.return_value = mock_query
    mock_query.filter.return_value = mock_query
    mock_query.order_by.return_value = mock_query
    mock_query.first.return_value = mock_member

    with patch.object(billing_router, "SessionLocal", return_value=mock_db) if hasattr(billing_router, "SessionLocal") else patch(
        "backend.core.database.SessionLocal", return_value=mock_db
    ):
        org_id = billing_router._resolve_org_id({"id": 1})
    assert org_id == 7


def test_resolve_org_id_missing_raises():
    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_db.query.return_value = mock_query
    mock_query.filter.return_value = mock_query
    mock_query.order_by.return_value = mock_query
    mock_query.first.return_value = None

    with patch("backend.core.database.SessionLocal", return_value=mock_db):
        with pytest.raises(HTTPException) as ei:
            billing_router._resolve_org_id({"id": 99})
    assert ei.value.status_code == 400
    assert ei.value.detail["error_code"] == "ORG_REQUIRED"
