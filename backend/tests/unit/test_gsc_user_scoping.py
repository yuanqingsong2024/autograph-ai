#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P2 决策 49 串号回归用例（@qa，独立文件避免与 @backend A 层在途改动交织）。

覆盖缺陷：GSC 路由层若调用【无参全局凭据】，用户 A 会拿到用户 B 的站点/状态。
- 旧形态：init_gsc_client 写全局单例 ⇒ A 调 /status 后 B 调 /sites 拿到 A 的站点。
- 修复形态：/sites 与 /status 按 user_id 调 get_gsc_client_safe(user_id)。

真实断言（TestClient 真实路由装配）：
- A(user 7) 调 /sites、/status ⇒ 拿到 A 自己的站点
- B(user 8) 调 /sites、/status ⇒ 必须拿到 B 自己的站点（⛔ 不得出现 A 的站点）
mock 仅替代 Google 网络客户端（get_gsc_client_safe）；身份、路由、依赖解析全真实。

变异验证：把 get_gsc_client_safe 改为全局共享客户端 ⇒ 本用例必须红（已实证）。
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers import gsc_auth


class _ScopedFakeClient:
    """按 user_id 隔离的假 GSC 客户端：list_sites 返回该用户自己的站点。"""

    def __init__(self, user_id):
        self.user_id = int(user_id)

    async def list_sites(self):
        return [{"site_url": f"https://user-{self.user_id}.example/", "permission_level": "siteOwner"}]


def test_two_users_gsc_sites_and_status_are_user_scoped(monkeypatch):
    """决策49串号回归：A 的站点不得泄露给 B（TestClient 真实路由装配）。"""
    app = FastAPI()
    app.include_router(gsc_auth.router)
    active_user = {"id": 7, "role": "user", "username": "u7"}

    monkeypatch.setattr(
        "backend.services.google_search_console.get_gsc_client_safe",
        lambda user_id: _ScopedFakeClient(user_id),
    )
    app.dependency_overrides[get_current_user] = lambda: active_user

    with TestClient(app, raise_server_exceptions=False) as client:
        # A(user 7)：/sites 与 /status 只能返回 A 自己的站点
        a_sites = client.get("/api/v1/gsc/sites")
        a_status = client.get("/api/v1/gsc/status")
        assert a_sites.status_code == 200
        assert a_status.status_code == 200
        assert a_sites.json()[0]["site_url"] == "https://user-7.example/"
        assert a_status.json()["sites"][0]["site_url"] == "https://user-7.example/"

        # 切到 B(user 8)：必须拿 B 自己的站点，⛔ 不得出现 A 的站点
        active_user.update({"id": 8, "username": "u8"})
        b_sites = client.get("/api/v1/gsc/sites")
        b_status = client.get("/api/v1/gsc/status")
        assert b_sites.status_code == 200
        assert b_status.status_code == 200
        assert b_sites.json()[0]["site_url"] == "https://user-8.example/"
        assert b_status.json()["sites"][0]["site_url"] == "https://user-8.example/"
        assert "https://user-7.example/" not in b_sites.text
        assert "https://user-7.example/" not in b_status.text