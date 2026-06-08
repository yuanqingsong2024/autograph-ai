#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
模板路由集成测试

覆盖模板分类、列表、详情、创建、更新和删除接口。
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
        """创建隔离测试客户端并 mock 数据库与模板服务"""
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

        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        )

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
    async def test_update_template_success(self, test_client):
        """测试更新模板成功"""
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
    async def test_delete_template_success(self, test_client):
        """测试删除模板成功"""
        response = await test_client.delete("/api/v1/templates/1")
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 200
        assert data["message"] == "删除模板成功"
