#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""AG-GAP-012: Open API 仅为实验 health，不宣称 GA"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import open_api


def test_open_api_health_experimental():
    app = FastAPI()
    app.include_router(open_api.router, prefix="/api/v1/open/v1")
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "u",
        "role": "user",
        "permissions": [],
        "is_admin": "false",
    }
    client = TestClient(app)
    resp = client.get("/api/v1/open/v1/health")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["ga"] is False
    assert data["open_api_status"] == "experimental"
    assert data["available_endpoints"] == ["GET /api/v1/open/v1/health"]
