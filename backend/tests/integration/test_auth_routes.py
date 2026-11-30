#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
认证路由集成测试

使用最小 FastAPI 应用挂载 auth 路由，
通过 mock db_manager 隔离真实数据库与主应用复杂启动逻辑。
"""

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import auth


@pytest.fixture
async def client():
    """创建仅包含认证路由的异步测试客户端"""
    app = FastAPI()
    app.include_router(auth.router, prefix="/api/auth")
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


class TestAuthRouteIntegration:
    """认证路由集成测试"""

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """测试认证健康检查接口"""
        response = await client.get("/api/auth/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok", "message": "认证服务正常"}

    @pytest.mark.asyncio
    async def test_register_success(self, client, monkeypatch):
        """测试成功注册用户"""
        def mock_execute_query(query, params):
            if "WHERE username = ? OR email = ?" in query:
                return []
            if "SELECT id, username, email, created_at FROM users WHERE username = ?" in query:
                return [{
                    "id": 101,
                    "username": params[0],
                    "email": "newuser@example.com",
                    "created_at": "2026-06-04T10:00:00",
                }]
            return []

        monkeypatch.setattr(auth.db_manager, "execute_query", mock_execute_query)
        monkeypatch.setattr(auth.db_manager, "execute_update", lambda query, params: 1)

        payload = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        }

        response = await client.post("/api/auth/register", json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == "newuser"
        assert data["user"]["role"] == "user"
        assert isinstance(data["access_token"], str)
        assert data["access_token"]

    @pytest.mark.asyncio
    async def test_register_password_mismatch(self, client):
        """测试注册时两次密码不一致"""
        response = await client.post(
            "/api/auth/register",
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "Password123!",
                "confirm_password": "Mismatch123!",
            },
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "两次输入的密码不一致"

    @pytest.mark.asyncio
    async def test_login_success(self, client, monkeypatch):
        """测试成功登录"""
        password = "Password123!"
        password_hash = auth.hash_password(password)

        def mock_execute_query(query, params):
            if "FROM users" in query and "WHERE username = ? OR email = ?" in query:
                return [{
                    "id": 7,
                    "username": "demo_user",
                    "email": "demo@example.com",
                    "password_hash": password_hash,
                    "is_admin": "false",
                    "is_active": "true",
                    "last_login": None,
                }]
            return []

        monkeypatch.setattr(auth.db_manager, "execute_query", mock_execute_query)
        monkeypatch.setattr(auth.db_manager, "execute_update", lambda query, params: 1)

        response = await client.post(
            "/api/auth/login",
            json={"username": "demo_user", "password": password},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["token_type"] == "bearer"
        assert data["user"]["id"] == 7
        assert data["user"]["username"] == "demo_user"
        assert data["user"]["permissions"] == ["read", "write"]
        assert isinstance(data["access_token"], str)
        assert data["access_token"]

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client, monkeypatch):
        """测试登录失败返回401"""
        monkeypatch.setattr(auth.db_manager, "execute_query", lambda query, params: [])

        response = await client.post(
            "/api/auth/login",
            json={"username": "missing", "password": "wrong"},
        )

        assert response.status_code == 401
        assert response.json()["detail"] == "用户名或密码错误"

    @pytest.mark.asyncio
    async def test_verify_token_with_authorization_header(self, client, monkeypatch):
        """测试通过 Authorization 请求头验证令牌"""
        token = auth.create_access_token({
            "sub": "9",
            "username": "verify_user",
            "email": "verify@example.com",
            "role": "user",
        })

        monkeypatch.setattr(
            auth.db_manager,
            "execute_query",
            lambda query, params: [{
                "id": 9,
                "username": "verify_user",
                "email": "verify@example.com",
                "is_admin": "false",
            }],
        )

        response = await client.get(
            "/api/auth/verify-token",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["valid"] is True
        assert data["data"]["user"]["id"] == 9

    @pytest.mark.asyncio
    async def test_verify_token_missing_token(self, client):
        """测试缺少 token 时返回422"""
        response = await client.get("/api/auth/verify-token")

        assert response.status_code == 422
        assert "缺少token参数" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_verify_token_post_success(self, client, monkeypatch):
        """测试 POST 方式验证令牌"""
        token = auth.create_access_token({
            "sub": "12",
            "username": "post_verify_user",
            "email": "post@example.com",
            "role": "admin",
        })

        monkeypatch.setattr(
            auth.db_manager,
            "execute_query",
            lambda query, params: [{
                "id": 12,
                "username": "post_verify_user",
                "email": "post@example.com",
                "is_admin": "true",
            }],
        )

        response = await client.post("/api/auth/verify-token", json={"token": token})

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["valid"] is True
        assert data["data"]["user"]["role"] == "admin"
        assert data["data"]["user"]["permissions"] == ["read", "write", "admin"]

    @pytest.mark.asyncio
    async def test_logout_success(self, client):
        """测试登出接口"""
        response = await client.post("/api/auth/logout")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "登出成功"
        assert data["data"]["success"] is True

    @pytest.mark.asyncio
    async def test_get_user_profile_success(self, client, monkeypatch):
        """测试获取指定用户资料"""
        monkeypatch.setattr(
            auth.db_manager,
            "execute_query",
            lambda query, params: [{
                "id": 21,
                "username": "profile_user",
                "email": "profile@example.com",
                "full_name": "Profile User",
                "avatar_url": "https://example.com/avatar.png",
                "bio": "个人简介",
                "is_admin": "false",
                "created_at": "2026-06-04T10:00:00",
                "last_login": "2026-06-04T12:00:00",
            }],
        )

        token = auth.create_access_token({
            "sub": "21",
            "username": "profile_user",
            "email": "profile@example.com",
            "role": "user",
        })
        response = await client.get(
            "/api/auth/user/profile",
            params={"user_id": 21},
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == 21
        assert data["data"]["username"] == "profile_user"
        assert data["data"]["role"] == "user"

    @pytest.mark.asyncio
    async def test_get_user_info_success(self, client, monkeypatch):
        """测试获取当前登录用户信息"""
        token = auth.create_access_token({
            "sub": "31",
            "username": "current_user",
            "email": "current@example.com",
            "role": "admin",
        })

        monkeypatch.setattr(
            auth.db_manager,
            "execute_query",
            lambda query, params: [{
                "id": 31,
                "username": "current_user",
                "email": "current@example.com",
                "full_name": "Current User",
                "avatar_url": None,
                "bio": "当前用户简介",
                "is_admin": "true",
                "created_at": "2026-06-04T10:00:00",
                "last_login": "2026-06-04T12:00:00",
            }],
        )

        response = await client.get(
            "/api/auth/user-info",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == 31
        assert data["data"]["role"] == "admin"
        assert data["data"]["permissions"] == ["read", "write", "admin"]
