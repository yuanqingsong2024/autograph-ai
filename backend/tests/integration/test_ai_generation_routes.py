#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI生成路由集成测试

覆盖低耦合查询接口、模型列表接口以及受控的内容生成成功/失败路径。
"""

from fastapi import FastAPI
import httpx
import pytest

from backend.routers import ai_generation


class MockAdapter:
    """AI 适配器 mock"""

    def __init__(self, display_name="Mock Model", provider="mock_provider"):
        self._display_name = display_name
        self._provider = provider

    def get_model_info(self):
        return {
            "display_name": self._display_name,
            "provider": self._provider,
        }


class MockModelManager:
    """模型管理器 mock"""

    def __init__(self, adapters=None, default_model="mock-model"):
        self.adapters = adapters or {"mock-model": MockAdapter()}
        self.default_model = default_model

    async def generate_text(self, prompt, model=None, max_tokens=2000, temperature=0.7, user_id=None):
        return {
            "content": "<h2>生成内容</h2><p>这是AI生成的正文。</p>",
            "tokens_used": 128,
            "input_tokens": 64,
            "output_tokens": 64,
            "cost": 0.12,
            "provider": "mock_provider",
            "model": model or self.default_model,
        }

    def get_available_models(self):
        return [
            {"name": "mock-model", "provider": "mock_provider"},
            {"name": "mock-model-2", "provider": "mock_provider"},
        ]


@pytest.fixture
async def client():
    """创建 AI 生成测试应用"""
    app = FastAPI()
    app.include_router(ai_generation.router, prefix="/api/ai-generation")
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, app


class TestAIGenerationRoutesIntegration:
    """AI 生成路由集成测试"""

    @pytest.mark.asyncio
    async def test_health_check(self, client, monkeypatch):
        """测试 AI 生成健康检查"""
        http_client, _ = client

        monkeypatch.setattr(ai_generation, "get_model_manager", lambda: MockModelManager())

        response = await http_client.get("/api/ai-generation/health")

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["message"] == "AI生成服务正常"
        assert body["models_loaded"] == 1
        assert body["default_model"] == "mock-model"

    @pytest.mark.asyncio
    async def test_get_content_list_success(self, client, monkeypatch):
        """测试获取生成内容列表"""
        http_client, app = client

        async def override_current_user():
            return {"id": 11}

        def mock_execute_query(query, params):
            if "COUNT(*) as count FROM generated_content" in query:
                return [{"count": 2}]
            if "FROM generated_content" in query and "LIMIT ? OFFSET ?" in query:
                return [
                    {
                        "id": 1,
                        "title": "文章A",
                        "content": "内容A" * 100,
                        "content_type": "article",
                        "word_count": 500,
                        "status": "completed",
                        "tags": "article,wechat,professional",
                        "created_at": "2026-06-04 09:00:00",
                        "updated_at": "2026-06-04 09:10:00",
                    },
                    {
                        "id": 2,
                        "title": "文章B",
                        "content": "短内容",
                        "content_type": "post",
                        "word_count": 20,
                        "status": "draft",
                        "tags": "post,weibo,casual",
                        "created_at": "2026-06-04 10:00:00",
                        "updated_at": "2026-06-04 10:05:00",
                    },
                ]
            return []

        app.dependency_overrides[ai_generation.get_current_user] = override_current_user
        monkeypatch.setattr(ai_generation.db_manager, "execute_query", mock_execute_query)

        response = await http_client.get("/api/ai-generation/list", params={"page": 1, "page_size": 20})

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["total"] == 2
        assert body["data"]["page"] == 1
        assert body["data"]["page_size"] == 20
        assert len(body["data"]["items"]) == 2
        assert body["data"]["items"][0]["title"] == "文章A"
        assert body["data"]["items"][0]["content"].endswith("...")

    @pytest.mark.asyncio
    async def test_get_generation_stats_success(self, client, monkeypatch):
        """测试获取生成统计"""
        http_client, app = client

        async def override_current_user():
            return {"id": 12}

        def mock_execute_query(query, params):
            if "COUNT(*) as total_generated" in query:
                return [{"total_generated": 10, "completed": 7, "drafts": 3, "total_words": 9000}]
            if "today_count" in query:
                return [{"today_count": 4}]
            return []

        app.dependency_overrides[ai_generation.get_current_user] = override_current_user
        monkeypatch.setattr(ai_generation.db_manager, "execute_query", mock_execute_query)
        monkeypatch.setattr(
            ai_generation,
            "get_model_manager",
            lambda: MockModelManager(
                adapters={"mock-model": MockAdapter(), "mock-model-2": MockAdapter("模型2", "provider2")},
                default_model="mock-model",
            ),
        )

        response = await http_client.get("/api/ai-generation/stats")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["total"] == 10
        assert body["data"]["completed"] == 7
        assert body["data"]["today"] == 4
        assert len(body["data"]["models"]) == 2

    @pytest.mark.asyncio
    async def test_get_content_types_success(self, client):
        """测试获取内容类型列表"""
        http_client, _ = client

        response = await http_client.get("/api/ai-generation/config/types")

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert any(item["value"] == "article" for item in body["data"])
        assert any(item["value"] == "script" for item in body["data"])

    @pytest.mark.asyncio
    async def test_get_styles_success(self, client):
        """测试获取写作风格列表"""
        http_client, _ = client

        response = await http_client.get("/api/ai-generation/config/styles")

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert any(item["value"] == "professional" for item in body["data"])
        assert any(item["value"] == "marketing" for item in body["data"])

    @pytest.mark.asyncio
    async def test_get_models_success(self, client, monkeypatch):
        """测试获取可用模型列表"""
        http_client, app = client

        async def override_current_user():
            return {"id": 13}

        app.dependency_overrides[ai_generation.get_current_user] = override_current_user
        monkeypatch.setattr(
            ai_generation,
            "get_model_manager",
            lambda: MockModelManager(
                adapters={"mock-model": MockAdapter(), "mock-model-2": MockAdapter("模型2", "provider2")},
                default_model="mock-model",
            ),
        )

        response = await http_client.get("/api/ai-generation/models")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["default_model"] == "mock-model"
        assert body["data"]["total"] == 2

    @pytest.mark.asyncio
    async def test_generate_content_success(self, client, monkeypatch):
        """测试内容生成成功路径"""
        http_client, app = client

        async def override_current_user():
            return {"id": 21, "role": "admin", "tenant_id": 1}

        monkeypatch.setattr(ai_generation, "get_model_manager", lambda: MockModelManager())
        monkeypatch.setattr(
            ai_generation.db_manager,
            "execute_query",
            lambda query, params=None: [{"id": 888}],
        )
        monkeypatch.setattr(ai_generation.db_manager, "execute_update", lambda query, params: 1)
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.post(
            "/api/ai-generation/generate",
            json={
                "title": "测试主题",
                "content_type": "article",
                "style": "professional",
                "platform": "wechat",
                "max_tokens": 1000,
                "temperature": 0.5,
            },
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["message"] == "内容生成成功"
        assert body["data"]["status"] == "completed"
        assert body["data"]["provider"] == "mock_provider"
        assert body["data"]["approval_status"] == "approved"

    @pytest.mark.asyncio
    async def test_generate_content_no_models_available(self, client, monkeypatch):
        """测试没有可用模型时返回503"""
        http_client, app = client

        async def override_current_user():
            return {"id": 22, "role": "editor", "tenant_id": 1}

        class EmptyModelManager(MockModelManager):
            def __init__(self):
                super().__init__()
                self.adapters = {}
                self.default_model = None

        monkeypatch.setattr(ai_generation, "get_model_manager", lambda: EmptyModelManager())
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.post(
            "/api/ai-generation/generate",
            json={"title": "测试主题"},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 503
        assert "暂无可用的AI模型" in response.json()["detail"]
