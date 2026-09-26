#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Admin 鉴权单元测试（AG-GAP-004）

- 普通 JWT 用户 → 403
- 管理员 → /api/v1/admin/users 200
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from backend.middleware.auth_middleware import get_current_user
from backend.routers import admin as admin_router


@pytest.fixture
def admin_app():
    app = FastAPI()
    app.include_router(admin_router.router)
    return app


def test_normal_user_forbidden(admin_app):
    """普通用户访问管理员接口应 403"""
    admin_app.dependency_overrides[get_current_user] = lambda: {
        "id": 2,
        "username": "normal",
        "email": "u@example.com",
        "role": "user",
        "permissions": ["read", "write"],
        "is_admin": "false",
    }
    client = TestClient(admin_app)
    resp = client.get("/api/v1/admin/users")
    assert resp.status_code == 403
    admin_app.dependency_overrides.clear()


def test_admin_user_list_ok(admin_app):
    """管理员可列出用户"""
    admin_app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "admin",
        "email": "a@example.com",
        "role": "admin",
        "permissions": ["read", "write", "admin"],
        "is_admin": "true",
    }

    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.username = "admin"
    mock_user.email = "a@example.com"
    mock_user.organization_id = None
    mock_user.is_active = "true"
    mock_user.created_at = None
    mock_user.last_login = None

    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_db.query.return_value = mock_query
    mock_query.filter.return_value = mock_query
    mock_query.offset.return_value = mock_query
    mock_query.limit.return_value = mock_query
    mock_query.all.return_value = [mock_user]

    with patch.object(admin_router, "SessionLocal", return_value=mock_db):
        client = TestClient(admin_app)
        resp = client.get("/api/v1/admin/users")

    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert data[0]["username"] == "admin"
    admin_app.dependency_overrides.clear()


def test_is_admin_bool_true_allowed(admin_app):
    """is_admin=True（bool）也应视为管理员"""
    admin_app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "admin",
        "role": "user",  # role 未映射时仍看 is_admin
        "permissions": [],
        "is_admin": True,
    }

    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_db.query.return_value = mock_query
    mock_query.filter.return_value = mock_query
    mock_query.offset.return_value = mock_query
    mock_query.limit.return_value = mock_query
    mock_query.all.return_value = []

    with patch.object(admin_router, "SessionLocal", return_value=mock_db):
        client = TestClient(admin_app)
        resp = client.get("/api/v1/admin/users")

    assert resp.status_code == 200
    admin_app.dependency_overrides.clear()
