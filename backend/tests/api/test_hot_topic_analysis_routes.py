"""
POST /trending/analyze 路由测试

使用 TestClient + dependency_overrides 注入认证桩与分析服务桩，
覆盖：
- 已认证成功
- 空 topics
- provider 不可用（仍返回 HTTP 200 + unavailable）
- 畸形请求体 → 422 校验
"""
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers import trending as routes
from backend.services.hot_topic_analysis_service import (
    HotTopicAnalysisService,
    HotTopicAnalysisResponse,
)


class StubService:
    """分析服务桩，绕开真实 ContentGenerator。"""

    async def analyze(self, topics, *, model=None, user_id=None):
        return HotTopicAnalysisResponse(
            analysis_status="completed",
            results=[],
            model=model or "stub-model",
            provider="stub_provider",
        )


@pytest.fixture
def api_client():
    app = FastAPI()
    app.include_router(routes.router)  # 自带 prefix=/trending
    app.dependency_overrides[routes.get_current_user] = lambda: {
        "id": 1, "username": "tester", "role": "user"
    }
    app.dependency_overrides[routes.get_hot_topic_analysis_service] = lambda: StubService()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def _payload(topics=None):
    return {
        "topics": topics
        if topics is not None
        else [
            {
                "id": "abc",
                "title": "测试话题",
                "platform": "weibo",
                "url": "https://example.com/1",
                "rank": 1,
            }
        ]
    }


def test_authenticated_success(api_client):
    resp = api_client.post("/trending/analyze", json=_payload())
    assert resp.status_code == 200
    body = resp.json()
    assert body["analysis_status"] == "completed"
    assert body["provider"] == "stub_provider"


def test_empty_topics_returns_200(api_client):
    resp = api_client.post("/trending/analyze", json={"topics": []})
    assert resp.status_code == 200
    assert resp.json()["analysis_status"] == "completed"


def test_unavailable_provider_still_returns_200(api_client):
    api_client.app.dependency_overrides[routes.get_hot_topic_analysis_service] = (
        lambda: _UnavailableService()
    )
    resp = api_client.post("/trending/analyze", json=_payload())
    assert resp.status_code == 200
    body = resp.json()
    assert body["analysis_status"] == "unavailable"


class _UnavailableService:
    async def analyze(self, topics, *, model=None, user_id=None):
        return HotTopicAnalysisResponse(
            analysis_status="unavailable",
            results=[],
            message="AI 服务暂不可用",
        )


def test_requires_authentication(api_client):
    # 覆盖为抛 401 的依赖，验证接口确实受认证保护
    def deny():
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="请先登录")

    api_client.app.dependency_overrides[routes.get_current_user] = deny
    resp = api_client.post("/trending/analyze", json=_payload())
    assert resp.status_code == 401


def test_malformed_request_returns_422(api_client):
    # topics 缺少必填字段 title/url/rank → 422 校验
    resp = api_client.post(
        "/trending/analyze",
        json={"topics": [{"id": "abc", "platform": "weibo"}]},
    )
    assert resp.status_code == 422


def test_rejects_more_than_twenty_topics(api_client):
    topics = [_payload()["topics"][0] for _ in range(21)]
    resp = api_client.post("/trending/analyze", json=_payload(topics))
    assert resp.status_code == 422


def test_rejects_oversized_content(api_client):
    topic = dict(_payload()["topics"][0], content="x" * 8001)
    resp = api_client.post("/trending/analyze", json=_payload([topic]))
    assert resp.status_code == 422


def test_response_does_not_expose_secrets(api_client):
    resp = api_client.post("/trending/analyze", json=_payload())
    assert resp.status_code == 200
    blob = json.dumps(resp.json()).lower()
    assert "secret" not in blob
    assert "api_key" not in blob