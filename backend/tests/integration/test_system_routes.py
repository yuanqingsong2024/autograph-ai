#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统级路由集成测试

覆盖主应用中的健康检查与系统信息接口。
"""

import httpx
import pytest
import sys
import types


if "ypy_websocket.websocket_server" not in sys.modules:
    ypy_websocket_module = types.ModuleType("ypy_websocket")
    websocket_server_module = types.ModuleType("ypy_websocket.websocket_server")

    class WebsocketServer:
        """测试环境用 websocket stub"""

        def __init__(self, *args, **kwargs):
            self.args = args
            self.kwargs = kwargs

        async def serve(self, websocket):
            return None

    websocket_server_module.WebsocketServer = WebsocketServer
    sys.modules["ypy_websocket"] = ypy_websocket_module
    sys.modules["ypy_websocket.websocket_server"] = websocket_server_module


from main import app
import main


@pytest.fixture
async def client():
    """创建主应用异步测试客户端（已鉴权：override get_current_user）

    ⚠️ P2 零鉴权批次⑤：main.app 的 `/` 与 `/api/system/info` 已加
    `Depends(get_current_user)`（@backend 落地，正确安全改动）→ 未 override
    会 401。照 conftest auth_user_override 范式提供身份；yield 后清理
    override 防污染其他用 main.app 的测试。
    """
    from backend.middleware.auth_middleware import get_current_user

    def _override():
        return {
            "id": 1,
            "username": "tester",
            "email": "tester@example.com",
            "role": "user",
            "permissions": ["read", "write"],
        }

    app.dependency_overrides[get_current_user] = _override
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
        follow_redirects=False,
    ) as client:
        yield client
    app.dependency_overrides.pop(get_current_user, None)


class TestSystemRoutesIntegration:
    """系统级路由集成测试"""

    @pytest.mark.asyncio
    async def test_root_endpoint_success(self, client):
        """测试根路径接口"""
        response = await client.get("/")

        assert response.status_code == 200
        assert response.json() == {"message": "Welcome to Autograph AI API"}

    @pytest.mark.asyncio
    async def test_health_check_when_database_connected(self, client, monkeypatch):
        """测试数据库正常时健康检查接口"""
        monkeypatch.setattr(main.db_manager, "test_connection", lambda: True)

        response = await client.get("/api/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["version"] == "1.0.0"
        assert data["database"] == "connected"
        assert "uptime_seconds" in data
        assert data["message"] == "Autograph AI API is running"

    @pytest.mark.asyncio
    async def test_health_check_when_database_disconnected(self, client, monkeypatch):
        """测试数据库异常时健康检查接口"""
        monkeypatch.setattr(main.db_manager, "test_connection", lambda: False)

        response = await client.get("/api/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["database"] == "disconnected"

    @pytest.mark.asyncio
    async def test_system_info_success(self, client, monkeypatch):
        """测试系统信息接口"""
        monkeypatch.setattr(main.db_manager, "db_type", "sqlite", raising=False)

        response = await client.get("/api/system/info")

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["backend_version"] == "1.0.0"
        assert body["data"]["database_type"] == "sqlite"
        assert "python_version" in body["data"]
        assert "platform" in body["data"]
        assert "environment" in body["data"]
        assert "start_time" in body["data"]
        assert body["data"]["uptime"] == "运行中"

    @pytest.mark.asyncio
    async def test_system_routes_not_redirected_by_compat_middleware(self, client):
        """测试系统接口不会被版本兼容中间件错误重定向"""
        health_response = await client.get("/api/health")
        info_response = await client.get("/api/system/info")

        assert health_response.status_code == 200
        assert info_response.status_code == 200
        assert "location" not in health_response.headers
        assert "location" not in info_response.headers

    @pytest.mark.asyncio
    async def test_old_api_path_redirects_to_v1(self, client):
        """测试旧版 API 路径会被重定向到 /api/v1"""
        response = await client.get("/api/auth/health")

        assert response.status_code == 307
        assert response.headers["location"] == "/api/v1/auth/health"

    @pytest.mark.asyncio
    async def test_old_api_path_preserves_query_string(self, client):
        """测试旧版 API 路径重定向时保留查询参数"""
        response = await client.get("/api/publishing/list?page=2&size=10")

        assert response.status_code == 307
        assert response.headers["location"] == "/api/v1/publishing/list?page=2&size=10"

    @pytest.mark.asyncio
    async def test_v1_path_is_not_redirected_again(self, client):
        """测试 /api/v1/* 路径不会被再次重定向"""
        response = await client.get("/api/v1/non-existent-endpoint")

        assert response.status_code == 404
        assert "location" not in response.headers
