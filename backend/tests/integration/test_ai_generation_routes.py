#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI生成路由集成测试

覆盖低耦合查询接口、模型列表接口以及受控的内容生成成功/失败路径。
"""

import sys
from unittest.mock import MagicMock

# Mock limiter 以避免 Redis 依赖 - 必须在导入 ai_generation 之前执行
class MockLimiter:
    """Mock 限流器，始终返回成功"""
    def limit(self, *args, **kwargs):
        def decorator(func):
            return func
        return decorator

# 在 backend.core.limiter 被导入之前就注入 mock
sys.modules['backend.core.limiter'] = type(sys)('backend.core.limiter')
sys.modules['backend.core.limiter'].limiter = MockLimiter()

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

    async def chat(self, messages, model=None, max_tokens=800, temperature=0.7, user_id=None):
        return {
            "content": "cinematic lighting, ultra detailed, 8k, masterpiece",
            "provider": "mock_provider",
            "model": model or self.default_model,
        }

    def get_available_models(self):
        return [
            {"name": "mock-model", "provider": "mock_provider"},
            {"name": "mock-model-2", "provider": "mock_provider"},
        ]


class _StubGenerator:
    """替身内容生成器，复刻 backend ContentGenerator 对路由暴露的契约。

    路由 /generate 经薄壳化后调用 get_content_generator()，本桩包装一个
    MockModelManager，复用其 generate_text 返回，并暴露 has_available_model()
    供 503 预检，从而无需触发真实 ai_model_manager 的 import 链。
    """

    def __init__(self, model_manager):
        self._manager = model_manager

    def has_available_model(self):
        return bool(getattr(self._manager, "adapters", None))

    @property
    def default_model(self):
        return getattr(self._manager, "default_model", None)

    async def generate(self, content_type="article", style="professional", platform="wechat",
                       title="", additional_requirements="", source_content="",
                       brand_context="",
                       *, model=None, max_tokens=2000, temperature=0.7, user_id=None):
        result = await self._manager.generate_text(
            prompt="(stub)", model=model, max_tokens=max_tokens,
            temperature=temperature, user_id=user_id,
        )
        return {
            "success": True,
            "content": result.get("content", ""),
            "tokens_used": result.get("tokens_used", 0),
            "input_tokens": result.get("input_tokens", 0),
            "output_tokens": result.get("output_tokens", 0),
            "cost": result.get("cost", 0.0),
            "provider": result.get("provider", "unknown"),
            "model": result.get("model", "unknown"),
        }

    async def optimize_image_prompt(self, original_prompt, *, model=None, user_id=None):
        result = await self._manager.chat(
            messages=[
                {"role": "system", "content": "..."},
                {"role": "user", "content": f"需要优化的提示词目标：\n{original_prompt}"}
            ],
            model=model, max_tokens=800, temperature=0.7, user_id=user_id,
        )
        return {
            "success": True,
            "optimized_prompt": result.get("content", "").strip(),
            "provider": result.get("provider", "unknown"),
            "model": result.get("model", "unknown"),
        }

    async def generate_image(self, prompt, size="1024x1024", quality="standard", n=1,
                            *, model=None, user_id=None):
        result = await self._manager.generate_image(
            prompt=prompt, size=size, quality=quality, n=n,
            model=model, user_id=user_id,
        )
        return result  # 透传

    def get_styles(self):
        return [{"value": "professional", "label": "专业", "description": "x"}]

    def get_content_types(self):
        return [{"value": "article", "label": "文章", "description": "x"}]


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

        monkeypatch.setattr(
            ai_generation, "get_content_generator",
            lambda: _StubGenerator(MockModelManager()),
        )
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

        monkeypatch.setattr(
            ai_generation, "get_content_generator",
            lambda: _StubGenerator(EmptyModelManager()),
        )
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.post(
            "/api/ai-generation/generate",
            json={"title": "测试主题"},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 503
        assert "暂无可用的AI模型" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_delete_content_not_found(self, client, monkeypatch):
        """测试删除不存在的生成内容"""
        http_client, app = client

        async def override_current_user():
            return {"id": 31}

        app.dependency_overrides[ai_generation.get_current_user] = override_current_user
        monkeypatch.setattr(ai_generation.db_manager, "execute_query", lambda query, params: [])

        response = await http_client.delete("/api/ai-generation/content/999")

        app.dependency_overrides.clear()

        assert response.status_code == 404
        assert response.json()["detail"] == "内容不存在"

    @pytest.mark.asyncio
    async def test_save_content_version_success(self, client, monkeypatch):
        """测试保存内容版本成功"""
        http_client, app = client

        async def override_current_user():
            return {"id": 32, "role": "editor"}

        def mock_execute_query(query, params):
            if "SELECT id FROM generated_content" in query:
                return [{"id": 12}]
            return []

        updates = []

        def mock_execute_update(query, params):
            updates.append((query, params))
            return 1

        app.dependency_overrides[ai_generation.get_current_user] = override_current_user
        monkeypatch.setattr(ai_generation.db_manager, "execute_query", mock_execute_query)
        monkeypatch.setattr(ai_generation.db_manager, "execute_update", mock_execute_update)

        response = await http_client.post(
            "/api/ai-generation/content/12/versions",
            json={
                "content": "这是新的版本内容",
                "title": "新标题",
                "summary": "摘要",
                "version_name": "手动保存版本",
                "is_auto_save": False,
            },
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["version_name"] == "手动保存版本"
        assert len(updates) == 2
        assert "INSERT INTO document_versions" in updates[0][0]
        # 路由实际更新主表 generated_contents 的 content/title（非旧测试断言的 generated_content + approval_status）
        assert "UPDATE generated_contents SET content = ?" in updates[1][0]
        assert updates[1][1] == ["这是新的版本内容", "新标题", 12]

    @pytest.mark.asyncio
    async def test_get_content_versions_success(self, client, monkeypatch):
        """测试获取内容历史版本成功"""
        http_client, app = client

        async def override_current_user():
            return {"id": 33}

        def mock_execute_query(query, params):
            if "SELECT id FROM generated_content" in query:
                return [{"id": 8}]
            if "FROM document_versions" in query:
                return [
                    {
                        "id": 101,
                        "version_name": "版本1",
                        "content": "A" * 120,
                        "title": "标题1",
                        "summary": "摘要1",
                        "saved_at": "2026-06-04 12:00:00",
                        "is_auto_save": 0,
                    },
                    {
                        "id": 102,
                        "version_name": "自动保存",
                        "content": "短内容",
                        "title": "标题2",
                        "summary": "摘要2",
                        "saved_at": "2026-06-04 12:05:00",
                        "is_auto_save": 1,
                    },
                ]
            return []

        app.dependency_overrides[ai_generation.get_current_user] = override_current_user
        monkeypatch.setattr(ai_generation.db_manager, "execute_query", mock_execute_query)

        response = await http_client.get("/api/ai-generation/content/8/versions")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert len(body["data"]) == 2
        assert body["data"][0]["version_name"] == "版本1"
        assert body["data"][0]["content_preview"].endswith("...")
        assert body["data"][1]["is_auto_save"] is True

    # 注：原 test_get_pending_approvals_success / test_approve_content_success /
    # test_reject_content_success 三个用例针对 pending_approvals / approve / reject
    # 端点与 get_current_admin_user 依赖编写，但这些端点与依赖在当前路由中已不存在
    # （属历史遗留的死测试），故移除。

    @pytest.mark.asyncio
    async def test_get_content_detail_success(self, client, monkeypatch):
        """测试获取内容详情成功"""
        http_client, app = client

        async def override_current_user():
            return {"id": 51}

        monkeypatch.setattr(
            ai_generation.db_manager,
            "execute_query",
            lambda query, params: [{
                "id": 77,
                "title": "详情标题",
                "content": "完整正文内容",
                "content_type": "article",
                "word_count": 1234,
                "status": "completed",
                "tags": "article,wechat,professional",
                "created_at": "2026-06-04 12:00:00",
                "updated_at": "2026-06-04 12:10:00",
            }],
        )
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.get("/api/ai-generation/content/77")

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["id"] == 77
        assert body["data"]["title"] == "详情标题"
        assert body["data"]["word_count"] == 1234

    @pytest.mark.asyncio
    async def test_get_content_detail_not_found(self, client, monkeypatch):
        """测试获取不存在内容详情"""
        http_client, app = client

        async def override_current_user():
            return {"id": 52}

        monkeypatch.setattr(ai_generation.db_manager, "execute_query", lambda query, params: [])
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.get("/api/ai-generation/content/999")

        app.dependency_overrides.clear()

        assert response.status_code == 404
        assert response.json()["detail"] == "内容不存在"

    @pytest.mark.asyncio
    async def test_optimize_prompt_success(self, client, monkeypatch):
        """测试优化提示词成功"""
        http_client, app = client

        async def override_current_user():
            return {"id": 61}

        stub_gen = _StubGenerator(MockModelManager())
        monkeypatch.setattr(ai_generation, "get_content_generator", lambda: stub_gen)
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.post(
            "/api/ai-generation/prompt/optimize",
            json={"original_prompt": "一辆红色跑车停在海边", "model": "mock-model"},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["original_prompt"] == "一辆红色跑车停在海边"
        assert "cinematic lighting" in body["data"]["optimized_prompt"]
        assert body["data"]["provider"] == "mock_provider"

    @pytest.mark.asyncio
    async def test_optimize_prompt_missing_original_prompt(self, client):
        """测试优化提示词缺少原始提示词"""
        http_client, app = client

        async def override_current_user():
            return {"id": 62}

        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.post("/api/ai-generation/prompt/optimize", json={})

        app.dependency_overrides.clear()

        assert response.status_code == 400
        assert response.json()["detail"] == "原始提示词不能为空"

    @pytest.mark.asyncio
    async def test_optimize_prompt_model_failure(self, client, monkeypatch):
        """测试优化提示词时模型调用失败（SDK 返回 success=False）"""
        http_client, app = client

        async def override_current_user():
            return {"id": 63}

        class FailingStubGenerator:
            def has_available_model(self):
                return True

            async def optimize_image_prompt(self, original_prompt, *, model=None, user_id=None):
                return {"success": False, "error": "mock chat failed"}

        monkeypatch.setattr(
            ai_generation, "get_content_generator",
            lambda: FailingStubGenerator()
        )
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.post(
            "/api/ai-generation/prompt/optimize",
            json={"original_prompt": "未来城市夜景"},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 502
        assert "优化失败" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_generate_image_success(self, client, monkeypatch):
        """测试图片生成成功"""
        http_client, app = client

        async def override_current_user():
            return {"id": 71}

        class ImageStubGenerator:
            def has_available_model(self):
                return True

            @property
            def default_model(self):
                return "mock-image-model"

            async def generate_image(self, prompt, size, quality, n, *, model=None, user_id=None):
                return {
                    "data": [{"url": f"https://example.com/{prompt[:10]}"}],
                    "provider": "mock_provider",
                    "model": model or self.default_model,
                }

        monkeypatch.setattr(
            ai_generation, "get_content_generator",
            lambda: ImageStubGenerator()
        )
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.post(
            "/api/ai-generation/generate-image",
            json={"prompt": "一只可爱的猫", "size": "512x512", "n": 1},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["data"]["provider"] == "mock_provider"
        assert body["data"]["model"] == "mock-image-model"
        assert len(body["data"]["images"]) == 1
        assert "url" in body["data"]["images"][0]

    @pytest.mark.asyncio
    async def test_task_status_rejects_other_user(self, client):
        """任务状态查询不得泄露其他用户的任务结果。"""
        http_client, app = client
        ai_generation._ai_tasks_store["owned-task"] = {
            "status": "completed", "user_id": 72, "result": {"images": []}
        }

        async def owner():
            return {"id": 99}

        app.dependency_overrides[ai_generation.get_current_user] = owner
        response = await http_client.get("/api/ai-generation/task/owned-task")
        app.dependency_overrides.clear()
        ai_generation._ai_tasks_store.pop("owned-task", None)

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_generate_image_no_models(self, client, monkeypatch):
        """测试图片生成无可用模型返回 503"""
        http_client, app = client

        async def override_current_user():
            return {"id": 72}

        class NoModelStubGenerator:
            def has_available_model(self):
                return False

        monkeypatch.setattr(
            ai_generation, "get_content_generator",
            lambda: NoModelStubGenerator()
        )
        app.dependency_overrides[ai_generation.get_current_user] = override_current_user

        response = await http_client.post(
            "/api/ai-generation/generate-image",
            json={"prompt": "一只可爱的猫"},
        )

        app.dependency_overrides.clear()

        assert response.status_code == 503
        assert "暂无可用的AI模型" in response.json()["detail"]
