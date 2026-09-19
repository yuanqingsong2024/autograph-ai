"""
营销生成路由集成测试

ASGITransport 挂载 marketing 路由，override get_current_user，
monkeypatch 服务单例为 FakeService（确定性返回），验证 HTTP 契约。
"""
import json

import httpx
import pytest
from fastapi import FastAPI

from backend.services import brand_profile_service, marketing_service
from backend.routers import marketing


class FakeMarketingService:
    """确定性营销服务桩，绕开真实模型。"""

    def __init__(self):
        self.last_brand_context = None
        self.last_user_id = None

    def has_available_model(self):
        return True

    async def generate_headlines(self, topic, audience="", formula_ids=None,
                                 brand_context="", n_per_formula=1, **kwargs):
        self.last_brand_context = brand_context
        self.last_user_id = kwargs.get("user_id")
        return {
            "success": True,
            "items": [
                {"formula_id": "never_again", "formula": "再也不用 {bad_thing}",
                 "headline": f"再也不用为 {topic} 发愁", "rationale": "清晰 > 聪明"}
            ],
            "fallback": False, "model": "fake", "provider": "fake",
        }

    async def generate_hooks(self, topic, segment="", motivation="", format="", n=8, **kwargs):
        return {
            "success": True,
            "items": [
                {"move_id": "curiosity", "move": "好奇心缺口", "headline": topic,
                 "opening_line": "第一段", "golden_sentence": "金句", "rationale": "r"}
            ],
            "fallback": False, "model": "fake", "provider": "fake",
        }

    async def generate_marketing_article(self, topic, title_hint="", narrative="human-action",
                                         psychology_tags=None, brand_context="", **kwargs):
        return {
            "success": True,
            "title": title_hint or topic,
            "content": "<h2>第一拍</h2><p>你是不是又在发愁？立即查看。</p>",
            "rationale": [{"anchor": "第一拍", "why": "w", "principle": "p"}],
            "fallback": False, "model": "fake", "provider": "fake",
        }

    def quality_check(self, content, title="", customer_language=None):
        return {
            "score": 82.0, "grade": "good",
            "breakdown": {"rules": {}, "narrative": {}, "llm": None},
            "suggestions": [], "issues": [],
        }

    async def quality_check_with_llm(self, content, title="", customer_language=None):
        result = self.quality_check(content, title, customer_language)
        result["breakdown"]["llm"] = {"now_you_can": "pass", "title": title}
        return result


@pytest.fixture
def client(monkeypatch):
    fake = FakeMarketingService()
    monkeypatch.setattr(marketing_service, "get_marketing_service", lambda: fake)
    monkeypatch.setattr(brand_profile_service, "get_active_context", lambda user_id: "品牌上下文X")
    # 免鉴权 + 免真实品牌档案查询
    class _FakeDb:
        def execute_query(self, *a, **k):
            return []

    monkeypatch.setattr(brand_profile_service, "db_manager", _FakeDb())

    app = FastAPI()
    app.include_router(marketing.router)

    async def override_current_user():
        return {"id": 42}

    app.dependency_overrides[marketing.get_current_user] = override_current_user
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver")


class TestMarketingRoutes:
    @pytest.mark.asyncio
    async def test_headlines_endpoint(self, client, monkeypatch):
        monkeypatch.setattr(marketing, "_require_service", marketing_service.get_marketing_service)
        async with client:
            resp = await client.post(
                "/api/v1/marketing/headlines",
                json={"topic": "内容增长", "formula_ids": ["never_again"]},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["success"] is True
            items = body["data"]["items"]
            assert items[0]["headline"]
            assert items[0]["rationale"]

    @pytest.mark.asyncio
    async def test_headlines_injects_brand_context(self, client, monkeypatch):
        service = marketing_service.get_marketing_service()
        monkeypatch.setattr(marketing, "_require_service", lambda: service)
        async with client:
            await client.post("/api/v1/marketing/headlines", json={"topic": "t"})
            assert service.last_brand_context == "品牌上下文X"
            assert service.last_user_id == 42

    @pytest.mark.asyncio
    async def test_hooks_endpoint(self, client, monkeypatch):
        monkeypatch.setattr(marketing, "_require_service", marketing_service.get_marketing_service)
        async with client:
            resp = await client.post(
                "/api/v1/marketing/hooks",
                json={"topic": "流量下滑", "n": 3},
            )
            assert resp.status_code == 200
            item = resp.json()["data"]["items"][0]
            assert item["headline"] and item["opening_line"] and item["golden_sentence"]

    @pytest.mark.asyncio
    async def test_articles_endpoint(self, client, monkeypatch):
        monkeypatch.setattr(marketing, "_require_service", marketing_service.get_marketing_service)
        async with client:
            resp = await client.post(
                "/api/v1/marketing/articles",
                json={"topic": "增长", "title_hint": "别再焦虑", "psychology_tags": ["social_proof"]},
            )
            assert resp.status_code == 200
            data = resp.json()["data"]
            assert data["title"] == "别再焦虑"
            assert "<h2>" in data["content"]
            assert data["rationale"] == [{"anchor": "第一拍", "why": "w", "principle": "p"}]
            # 生成后自动质检：conversion 块存在且含 score/grade
            assert "conversion" in data
            assert data["conversion"]["score"] == 82.0
            assert data["conversion"]["grade"] == "good"

    @pytest.mark.asyncio
    async def test_quality_check_endpoint(self, client, monkeypatch):
        monkeypatch.setattr(marketing, "_require_service", marketing_service.get_marketing_service)
        async with client:
            resp = await client.post(
                "/api/v1/marketing/quality-check",
                json={"content": "好的内容，立即查看。", "title": "标题"},
            )
            assert resp.status_code == 200
            data = resp.json()["data"]
            assert data["score"] == 82.0
            assert data["grade"] == "good"
            assert "suggestions" in data

    @pytest.mark.asyncio
    async def test_quality_check_with_llm(self, client, monkeypatch):
        monkeypatch.setattr(marketing, "_require_service", marketing_service.get_marketing_service)
        async with client:
            resp = await client.post(
                "/api/v1/marketing/quality-check",
                json={"content": "内容", "title": "标题", "use_llm": True},
            )
            assert resp.status_code == 200
            assert resp.json()["data"]["breakdown"]["llm"]["now_you_can"] == "pass"

    @pytest.mark.asyncio
    async def test_no_model_returns_503(self, client, monkeypatch):
        class NoModelService(FakeMarketingService):
            def has_available_model(self):
                return False

        no_model = NoModelService()
        monkeypatch.setattr(marketing_service, "get_marketing_service", lambda: no_model)
        async with client:
            resp = await client.post("/api/v1/marketing/headlines", json={"topic": "t"})
            assert resp.status_code == 503

    @pytest.mark.asyncio
    async def test_invalid_payload_returns_422(self, client):
        async with client:
            resp = await client.post("/api/v1/marketing/hooks", json={})
            assert resp.status_code == 422