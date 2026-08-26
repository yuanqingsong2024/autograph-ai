#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
模板路由集成测试

覆盖模板分类、列表、详情、创建、更新和删除接口，
以及认证边界、所有权校验、管理员对系统模板的管控、排序参数防注入。
"""

from datetime import datetime

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import templates


class TestTemplateRoutesIntegration:
    """模板路由集成测试"""

    @pytest.fixture
    def test_client(self, monkeypatch):
        """创建隔离测试客户端并 mock 数据库与认证（默认已登录的普通用户）"""
        app = FastAPI()
        app.include_router(templates.router)

        template_row = {
            "id": 1,
            "name": "小红书种草模板",
            "description": "用于生成种草笔记",
            "template_content": "标题：{title}\n正文：{content}",
            "variables": '["title", "content"]',
            "platform": "xiaohongshu",
            "content_type": "social",
            "style": "casual",
            "usage_count": 3,
            "is_active": 1,
            "is_system": 0,
            "created_by": 1,
            "created_at": datetime(2025, 1, 1).isoformat(),
            "updated_at": datetime(2025, 1, 2).isoformat(),
        }

        def mock_execute_query(query, params=None):
            if "GROUP BY content_type" in query:
                return [{"content_type": "social", "count": 2}]
            if "SELECT COUNT(*) as total" in query:
                return [{"total": 1}]
            if "SELECT id, is_system, created_by, is_active" in query:
                # 用于 _check_template_ownership
                tid = params[0] if params else 1
                if tid == 1:
                    return [{"id": 1, "is_system": 0, "created_by": 1, "is_active": 1}]
                if tid == 999:
                    return []
                return [{"id": tid, "is_system": 0, "created_by": 2, "is_active": 1}]
            if "SELECT id, name, description" in query and "WHERE id = ?" not in query:
                return [template_row]
            if "WHERE id = ?" in query:
                template_id = params[0] if params else 1
                return [template_row] if template_id == 1 else []
            return []

        def mock_execute_update(query, params=None):
            return 1

        class MockTemplateService:
            async def create_template(self, **kwargs):
                return {
                    "id": 2,
                    "name": kwargs["name"],
                    "variables": kwargs["variables"],
                }

        monkeypatch.setattr(templates.db_manager, "execute_query", mock_execute_query)
        monkeypatch.setattr(templates.db_manager, "execute_update", mock_execute_update)
        monkeypatch.setattr(templates, "template_service", MockTemplateService())

        # 默认已登录的普通用户
        async def mock_get_current_user():
            return {
                "id": 1,
                "username": "testuser",
                "email": "test@example.com",
                "role": "user",
                "permissions": ["read", "write"],
            }

        async def mock_get_current_user_optional():
            return {
                "id": 1,
                "username": "testuser",
                "email": "test@example.com",
                "role": "user",
                "permissions": ["read", "write"],
            }

        app.dependency_overrides[templates.get_current_user] = mock_get_current_user
        app.dependency_overrides[templates.get_current_user_optional] = mock_get_current_user_optional

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

    @pytest.fixture
    def unauthorized_client(self, monkeypatch):
        """未登录客户端 — 覆盖 get_current_user 抛出 401"""
        app = FastAPI()
        app.include_router(templates.router)

        from fastapi import HTTPException

        async def mock_get_current_user():
            raise HTTPException(status_code=401, detail="请先登录")

        async def mock_get_current_user_optional():
            return None

        app.dependency_overrides[templates.get_current_user] = mock_get_current_user
        app.dependency_overrides[templates.get_current_user_optional] = mock_get_current_user_optional

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

    @pytest.fixture
    def admin_client(self, monkeypatch):
        """管理员客户端"""
        app = FastAPI()
        app.include_router(templates.router)

        template_row = {
            "id": 1,
            "name": "小红书种草模板",
            "description": "用于生成种草笔记",
            "template_content": "标题：{title}\n正文：{content}",
            "variables": '["title", "content"]',
            "platform": "xiaohongshu",
            "content_type": "social",
            "style": "casual",
            "usage_count": 3,
            "is_active": 1,
            "is_system": 0,
            "created_by": 1,
            "created_at": datetime(2025, 1, 1).isoformat(),
            "updated_at": datetime(2025, 1, 2).isoformat(),
        }

        def mock_execute_query(query, params=None):
            if "SELECT COUNT(*) as total" in query:
                return [{"total": 1}]
            if "SELECT id, is_system, created_by, is_active" in query:
                tid = params[0] if params else 1
                if tid == 1:
                    return [{"id": 1, "is_system": 1, "created_by": 1, "is_active": 1}]
                return [{"id": tid, "is_system": 0, "created_by": 2, "is_active": 1}]
            if "SELECT id, name, description" in query and "WHERE id = ?" not in query:
                return [template_row]
            if "WHERE id = ?" in query:
                template_id = params[0] if params else 1
                return [template_row] if template_id == 1 else []
            return []

        def mock_execute_update(query, params=None):
            return 1

        monkeypatch.setattr(templates.db_manager, "execute_query", mock_execute_query)
        monkeypatch.setattr(templates.db_manager, "execute_update", mock_execute_update)

        async def mock_admin_user():
            return {
                "id": 1,
                "username": "admin",
                "email": "admin@example.com",
                "role": "admin",
                "permissions": ["read", "write", "admin"],
            }

        async def mock_get_current_user_optional():
            return {
                "id": 1,
                "username": "admin",
                "email": "admin@example.com",
                "role": "admin",
                "permissions": ["read", "write", "admin"],
            }

        app.dependency_overrides[templates.get_current_user] = mock_admin_user
        app.dependency_overrides[templates.get_current_user_optional] = mock_get_current_user_optional

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

    # ============================
    # 公开接口 — 无需认证
    # ============================

    @pytest.mark.asyncio
    async def test_get_categories_success(self, test_client):
        """测试获取模板分类成功"""
        response = await test_client.get("/api/v1/templates/categories")
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 200
        assert data["message"] == "获取分类成功"
        assert any(item["value"] == "social" and item["count"] == 2 for item in data["data"])

    @pytest.mark.asyncio
    async def test_get_templates_success(self, test_client):
        """测试获取模板列表成功"""
        response = await test_client.get("/api/v1/templates/list?search=种草&limit=10&offset=0")
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 200
        assert data["data"]["total"] == 1
        assert data["data"]["templates"][0]["name"] == "小红书种草模板"

    @pytest.mark.asyncio
    async def test_get_template_success(self, test_client):
        """测试获取模板详情成功"""
        response = await test_client.get("/api/v1/templates/1")
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 200
        assert data["data"]["id"] == 1
        assert data["data"]["content_type"] == "social"

    @pytest.mark.asyncio
    async def test_get_template_not_found(self, test_client):
        """测试获取不存在模板返回 404"""
        response = await test_client.get("/api/v1/templates/999")
        assert response.status_code == 404
        assert "模板不存在" in response.json()["detail"]

    # ============================
    # 排序参数防注入
    # ============================

    @pytest.mark.asyncio
    async def test_get_templates_invalid_sort_by_returns_400(self, test_client):
        """测试非法排序字段返回 400"""
        response = await test_client.get(
            "/api/v1/templates/list",
            params={"sort_by": "malicious_column; DROP TABLE content_templates--"},
        )
        assert response.status_code == 400
        assert "不支持的排序字段" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_get_templates_invalid_sort_order_returns_400(self, test_client):
        """测试非法排序方向返回 400"""
        response = await test_client.get(
            "/api/v1/templates/list",
            params={"sort_order": "MALICIOUS"},
        )
        assert response.status_code == 400
        assert "不支持的排序方向" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_get_templates_valid_sort_by_name(self, test_client):
        """测试合法的 sort_by=name 正常工作"""
        response = await test_client.get(
            "/api/v1/templates/list",
            params={"sort_by": "name", "sort_order": "asc"},
        )
        assert response.status_code == 200
        assert response.json()["code"] == 200

    # ============================
    # 创建模板 — 需要认证
    # ============================

    @pytest.mark.asyncio
    async def test_create_template_success(self, test_client):
        """测试创建模板成功"""
        response = await test_client.post(
            "/api/v1/templates",
            json={
                "name": "新模板",
                "description": "新模板说明",
                "template_content": "{topic} 的内容",
                "variables": ["topic"],
                "platform": "wechat",
                "content_type": "article",
                "style": "formal",
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 200
        assert data["data"]["id"] == 2
        assert data["data"]["name"] == "新模板"

    @pytest.mark.asyncio
    async def test_create_template_unauthorized_returns_401(self, unauthorized_client):
        """测试未登录创建模板返回 401"""
        response = await unauthorized_client.post(
            "/api/v1/templates",
            json={
                "name": "新模板",
                "description": "新模板说明",
                "template_content": "{topic} 的内容",
                "variables": ["topic"],
            },
        )
        assert response.status_code == 401

    # ============================
    # 更新模板 — 需要认证 + 所有权
    # ============================

    @pytest.mark.asyncio
    async def test_update_template_success(self, test_client):
        """测试更新模板成功（自己是创建者）"""
        response = await test_client.put(
            "/api/v1/templates/1",
            json={"name": "更新后的模板", "is_active": True},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 200
        assert data["message"] == "更新模板成功"

    @pytest.mark.asyncio
    async def test_update_template_without_fields(self, test_client):
        """测试更新模板时未提供字段"""
        response = await test_client.put("/api/v1/templates/1", json={})
        assert response.status_code == 400
        assert "没有要更新的字段" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_update_template_unauthorized_returns_401(self, unauthorized_client):
        """测试未登录更新模板返回 401"""
        response = await unauthorized_client.put(
            "/api/v1/templates/1",
            json={"name": "更新后的模板"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_update_template_not_found_returns_404(self, test_client, monkeypatch):
        """测试更新不存在的模板返回 404"""
        # 覆盖 mock 让 _check_template_ownership 返回空
        original_mock = templates.db_manager.execute_query

        def mock_query_not_found(query, params=None):
            if "SELECT id, is_system, created_by, is_active" in query:
                return []
            return original_mock(query, params)

        monkeypatch.setattr(templates.db_manager, "execute_query", mock_query_not_found)

        response = await test_client.put(
            "/api/v1/templates/999",
            json={"name": "不存在的模板"},
        )
        assert response.status_code == 404
        assert "模板不存在" in response.json()["detail"]

    # ============================
    # 删除模板 — 需要认证 + 所有权
    # ============================

    @pytest.mark.asyncio
    async def test_delete_template_success(self, test_client):
        """测试删除模板成功（自己是创建者）"""
        response = await test_client.delete("/api/v1/templates/1")
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 200
        assert data["message"] == "删除模板成功"

    @pytest.mark.asyncio
    async def test_delete_template_unauthorized_returns_401(self, unauthorized_client):
        """测试未登录删除模板返回 401"""
        response = await unauthorized_client.delete("/api/v1/templates/1")
        assert response.status_code == 401

    # ============================
    # 系统模板 — 仅管理员可操作
    # ============================

    @pytest.mark.asyncio
    async def test_update_system_template_as_non_admin_returns_403(self, test_client, monkeypatch):
        """测试普通用户更新系统模板返回 403"""
        # 覆盖 mock 让 _check_template_ownership 返回 is_system=1
        original_mock = templates.db_manager.execute_query

        def mock_query_system_template(query, params=None):
            if "SELECT id, is_system, created_by, is_active" in query:
                return [{"id": 1, "is_system": 1, "created_by": 1, "is_active": 1}]
            return original_mock(query, params)

        monkeypatch.setattr(templates.db_manager, "execute_query", mock_query_system_template)

        response = await test_client.put(
            "/api/v1/templates/1",
            json={"name": "更新系统模板"},
        )
        assert response.status_code == 403
        assert "系统模板仅管理员可操作" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_delete_system_template_as_non_admin_returns_403(self, test_client, monkeypatch):
        """测试普通用户删除系统模板返回 403"""
        original_mock = templates.db_manager.execute_query

        def mock_query_system_template(query, params=None):
            if "SELECT id, is_system, created_by, is_active" in query:
                return [{"id": 1, "is_system": 1, "created_by": 1, "is_active": 1}]
            return original_mock(query, params)

        monkeypatch.setattr(templates.db_manager, "execute_query", mock_query_system_template)

        response = await test_client.delete("/api/v1/templates/1")
        assert response.status_code == 403
        assert "系统模板仅管理员可操作" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_admin_update_system_template_success(self, admin_client):
        """测试管理员更新系统模板成功"""
        response = await admin_client.put(
            "/api/v1/templates/1",
            json={"name": "管理员更新系统模板"},
        )
        assert response.status_code == 200
        assert response.json()["code"] == 200

    @pytest.mark.asyncio
    async def test_admin_delete_system_template_success(self, admin_client):
        """测试管理员删除系统模板成功"""
        response = await admin_client.delete("/api/v1/templates/1")
        assert response.status_code == 200
        assert response.json()["code"] == 200

    # ============================
    # 用户模板 — 非创建者无权操作
    # ============================

    @pytest.mark.asyncio
    async def test_update_other_users_template_returns_403(self, test_client, monkeypatch):
        """测试普通用户更新其他人的模板返回 403"""
        original_mock = templates.db_manager.execute_query

        def mock_query_other_user(query, params=None):
            if "SELECT id, is_system, created_by, is_active" in query:
                # created_by=2，而当前用户是 id=1
                return [{"id": 1, "is_system": 0, "created_by": 2, "is_active": 1}]
            return original_mock(query, params)

        monkeypatch.setattr(templates.db_manager, "execute_query", mock_query_other_user)

        response = await test_client.put(
            "/api/v1/templates/1",
            json={"name": "更新别人的模板"},
        )
        assert response.status_code == 403
        assert "无权操作此模板" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_delete_other_users_template_returns_403(self, test_client, monkeypatch):
        """测试普通用户删除其他人的模板返回 403"""
        original_mock = templates.db_manager.execute_query

        def mock_query_other_user(query, params=None):
            if "SELECT id, is_system, created_by, is_active" in query:
                return [{"id": 1, "is_system": 0, "created_by": 2, "is_active": 1}]
            return original_mock(query, params)

        monkeypatch.setattr(templates.db_manager, "execute_query", mock_query_other_user)

        response = await test_client.delete("/api/v1/templates/1")
        assert response.status_code == 403
        assert "无权操作此模板" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_admin_update_other_users_template_success(self, admin_client, monkeypatch):
        """测试管理员可以更新其他用户的模板"""
        # 管理员客户端的内置 mock 默认 created_by=2 且 is_system=0，管理员可以操作
        response = await admin_client.put(
            "/api/v1/templates/1",
            json={"name": "管理员更新用户模板"},
        )
        assert response.status_code == 200
        assert response.json()["code"] == 200