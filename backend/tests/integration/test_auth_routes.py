#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
认证路由集成测试

使用轻量 FastAPI 应用挂载 auth 路由，并通过内存假数据库替身
验证注册、登录、令牌校验、登出和用户资料查询主流程。
"""

from datetime import datetime

import httpx
import pytest
from fastapi import FastAPI

from backend.routers import auth as auth_router


class FakeDBManager:
    """用于认证路由集成测试的内存数据库替身。"""

    def __init__(self):
        self.users = []
        self.next_id = 1

    def execute_query(self, query, params=None):
        normalized = " ".join(query.split()).lower()
        params = params or []

        if "where username = ? or email = ?" in normalized:
            login_value = params[0]
            email_value = params[1]
            return [
                user.copy()
                for user in self.users
                if user["username"] == login_value or user["email"] == email_value
            ]

        if "where username = ?" in normalized and "select id, username, email, created_at" in normalized:
            username = params[0]
            return [
                {
                    "id": user["id"],
                    "username": user["username"],
                    "email": user["email"],
                    "created_at": user["created_at"],
                }
                for user in self.users
                if user["username"] == username
            ]

        if "where id = ?" in normalized and "select id, username, email, is_admin from users" in normalized:
            user_id = params[0]
            return [
                {
                    "id": user["id"],
                    "username": user["username"],
                    "email": user["email"],
                    "is_admin": user["is_admin"],
                }
                for user in self.users
                if user["id"] == user_id
            ]

        if "where id = ?" in normalized and "full_name" in normalized:
            user_id = params[0]
            return [
                {
                    "id": user["id"],
                    "username": user["username"],
                    "email": user["email"],
                    "full_name": user["full_name"],
                    "avatar_url": user["avatar_url"],
                    "bio": user["bio"],
                    "is_admin": user["is_admin"],
                    "created_at": user["created_at"],
                    "last_login": user["last_login"],
                }
                for user in self.users
                if user["id"] == user_id
            ]

        return []

    def execute_update(self, query, params=None):
        normalized = " ".join(query.split()).lower()
        params = params or []

        if normalized.startswith("insert into users"):
            username, email, password_hash, full_name = params
            user = {
                "id": self.next_id,
                "username": username,
                "email": email,
                "password_hash": password_hash,
                "full_name": full_name,
                "is_active": "true",
                "is_admin": "false",
                "created_at": datetime.now().isoformat(),
                "last_login": None,
                "avatar_url": None,
                "bio": None,
            }
            self.users.append(user)
            self.next_id += 1
            return 1

        if normalized.startswith("update users set last_login"):
            user_id = params[0]
            for user in self.users:
                if user["id"] == user_id:
                    user["last_login"] = datetime.now().isoformat()
                    return 1
            return 0

        return 0


@pytest.fixture
def fake_db():
    """提供隔离的假数据库。"""
    return FakeDBManager()


@pytest.fixture
async def auth_client(monkeypatch, fake_db):
    """创建只挂载认证路由的轻量异步测试客户端。"""
    monkeypatch.setattr(auth_router, "db_manager", fake_db)

    app = FastAPI()
    app.include_router(auth_router.router, prefix="/auth")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


@pytest.fixture
async def registered_user(auth_client):
    """预注册一个测试用户。"""
    payload = {
        "username": "route_user",
        "email": "route_user@example.com",
        "password": "RoutePass123!",
        "confirm_password": "RoutePass123!",
    }
    response = await auth_client.post("/auth/register", json=payload)
    assert response.status_code == 200
    return payload


class TestAuthRoutesIntegration:
    """认证主流程集成测试。"""

    @pytest.mark.asyncio
    async def test_health_check(self, auth_client):
        """健康检查应返回成功状态。"""
        response = await auth_client.get("/auth/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok", "message": "认证服务正常"}

    @pytest.mark.asyncio
    async def test_register_success(self, auth_client, fake_db):
        """注册成功后应返回 token 和用户信息。"""
        payload = {
            "username": "new_user",
            "email": "new_user@example.com",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
        }

        response = await auth_client.post("/auth/register", json=payload)

        assert response.status_code == 200
        body = response.json()
        assert body["access_token"]
        assert body["token_type"] == "bearer"
        assert body["user"]["username"] == payload["username"]
        assert body["user"]["email"] == payload["email"]
        assert body["user"]["role"] == "user"
        assert len(fake_db.users) == 1

    @pytest.mark.asyncio
    async def test_register_rejects_password_mismatch(self, auth_client):
        """两次密码不一致时应返回 400。"""
        payload = {
            "username": "bad_user",
            "email": "bad_user@example.com",
            "password": "StrongPass123!",
            "confirm_password": "Mismatch123!",
        }

        response = await auth_client.post("/auth/register", json=payload)

        assert response.status_code == 400
        assert response.json()["detail"] == "两次输入的密码不一致"

    @pytest.mark.asyncio
    async def test_register_rejects_duplicate_username(self, auth_client, registered_user):
        """重复用户名注册应失败。"""
        payload = {
            "username": registered_user["username"],
            "email": "another@example.com",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
        }

        response = await auth_client.post("/auth/register", json=payload)

        assert response.status_code == 400
        assert response.json()["detail"] == "用户名已存在"

    @pytest.mark.asyncio
    async def test_login_success(self, auth_client, registered_user):
        """注册后的用户应能成功登录。"""
        response = await auth_client.post(
            "/auth/login",
            json={
                "username": registered_user["username"],
                "password": registered_user["password"],
            },
        )

        assert response.status_code == 200
        body = response.json()
        assert body["access_token"]
        assert body["user"]["username"] == registered_user["username"]
        assert body["user"]["permissions"] == ["read", "write"]

    @pytest.mark.asyncio
    async def test_login_rejects_wrong_password(self, auth_client, registered_user):
        """密码错误时应返回 401。"""
        response = await auth_client.post(
            "/auth/login",
            json={
                "username": registered_user["username"],
                "password": "WrongPassword!",
            },
        )

        assert response.status_code == 401
        assert response.json()["detail"] == "用户名或密码错误"

    @pytest.mark.asyncio
    async def test_verify_token_by_query_param(self, auth_client, registered_user):
        """应支持通过查询参数校验 token。"""
        login_response = await auth_client.post(
            "/auth/login",
            json={
                "username": registered_user["username"],
                "password": registered_user["password"],
            },
        )
        token = login_response.json()["access_token"]

        response = await auth_client.get(f"/auth/verify-token?token={token}")

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["valid"] is True
        assert body["data"]["user"]["username"] == registered_user["username"]

    @pytest.mark.asyncio
    async def test_verify_token_by_authorization_header(self, auth_client, registered_user):
        """应支持通过 Authorization 头校验 token。"""
        login_response = await auth_client.post(
            "/auth/login",
            json={
                "username": registered_user["username"],
                "password": registered_user["password"],
            },
        )
        token = login_response.json()["access_token"]

        response = await auth_client.get(
            "/auth/verify-token",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["data"]["valid"] is True
        assert body["data"]["user"]["email"] == registered_user["email"]

    @pytest.mark.asyncio
    async def test_verify_token_post(self, auth_client, registered_user):
        """POST 方式校验 token 应返回统一响应。"""
        login_response = await auth_client.post(
            "/auth/login",
            json={
                "username": registered_user["username"],
                "password": registered_user["password"],
            },
        )
        token = login_response.json()["access_token"]

        response = await auth_client.post("/auth/verify-token", json={"token": token})

        assert response.status_code == 200
        body = response.json()
        assert body["message"] == "令牌验证成功"
        assert body["data"]["user"]["role"] == "user"

    @pytest.mark.asyncio
    async def test_verify_token_requires_token(self, auth_client):
        """缺少 token 时应返回 422。"""
        response = await auth_client.get("/auth/verify-token")

        assert response.status_code == 422
        assert "缺少token参数" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_logout_success(self, auth_client):
        """登出接口应始终成功。"""
        response = await auth_client.post("/auth/logout")

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["message"] == "登出成功"
        assert body["data"]["success"] is True

    @pytest.mark.asyncio
    async def test_get_user_profile_success(self, auth_client, registered_user, fake_db):
        """应能按用户 ID 获取用户资料。"""
        user_id = fake_db.users[0]["id"]

        response = await auth_client.get(f"/auth/user/profile?user_id={user_id}")

        assert response.status_code == 200
        body = response.json()
        assert body["message"] == "获取用户资料成功"
        assert body["data"]["username"] == registered_user["username"]
        assert body["data"]["role"] == "user"

    @pytest.mark.asyncio
    async def test_get_user_profile_returns_404_for_missing_user(self, auth_client):
        """不存在的用户资料查询应返回 404。"""
        response = await auth_client.get("/auth/user/profile?user_id=9999")

        assert response.status_code == 404
        assert response.json()["detail"] == "用户不存在"
