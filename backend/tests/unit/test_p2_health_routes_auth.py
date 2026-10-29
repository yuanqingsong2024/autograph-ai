#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P2 零鉴权回归：5 条 health/状态路由必须匿名 401（防未来回退摘除鉴权）。

背景（编排方 2026-10-29 18:45 派单）：5 条路由已由 @backend 挂
`Depends(get_current_user)`，实跑匿名均 401；但此前 backend/tests/** 对这 5 条
零引用 ⇒ 若将来有人删掉 Depends，现有测试不会红。

判据（⛔ 铁律③：必须自建 app 且【不 override】get_current_user）：
- conftest 的 autouse override 会返回 mock_user ⇒ 匿名也 200 ⇒ 用例永绿 ⇒ 零鉴别力
- 因此本文件独立建 app、不注入身份 ⇒ 匿名请求走真实鉴权 ⇒ 401
- get_current_user 真实来源 = backend.middleware.auth_middleware.get_current_user
  （⛔ 不是 backend.core.auth —— 那会 ModuleNotFoundError）

路由 prefix 对齐 backend/main.py 实际注册（batch 无前缀，其余带各自前缀）。
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers import batch_operations, notification, publishing, statistics, crawler_management

#: 5 条受护路由（匿名必须 401）
PROTECTED_HEALTH_ROUTES = [
    "/api/v1/batch/health",            # batch_operations.py:513
    "/api/v1/notification/health",     # notification.py:42
    "/api/v1/publishing/health",       # publishing.py:30
    "/api/v1/statistics/health",       # statistics.py:24
    "/api/v1/data-collection/",        # crawler_management.py:486
]


def _build_unauth_app() -> FastAPI:
    """自建 app：挂 5 个 router，⛔ 不 override get_current_user ⇒ 鉴权真实生效。"""
    app = FastAPI()
    # batch_operations.py:22 router 自带 prefix="/batch"；main.py:833 再挂 API_PREFIX=/api/v1
    # ⇒ 对齐 main 的 include：batch 挂 prefix="/api/v1"（合成 /api/v1/batch/health）
    app.include_router(batch_operations.router, prefix="/api/v1")
    app.include_router(notification.router, prefix="/api/v1/notification")
    app.include_router(publishing.router, prefix="/api/v1/publishing")
    app.include_router(statistics.router, prefix="/api/v1/statistics")
    app.include_router(crawler_management.router, prefix="/api/v1/data-collection")
    return app


@pytest.mark.parametrize("path", PROTECTED_HEALTH_ROUTES)
def test_protected_health_route_requires_auth_401(path):
    """每条受护 health/状态路由匿名请求必须 401（真实鉴权，无 override）。"""
    app = _build_unauth_app()
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get(path)
    assert response.status_code == 401, (
        f"⛔ {path} 匿名应 401，实际 {response.status_code} —— "
        "鉴权被移除或未生效（回归！）"
    )