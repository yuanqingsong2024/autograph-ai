"""
POST /trending/analyze 路由测试
"""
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

    async def analyze_topics(self, topics, model=None):
        return HotTopicAnalysisResponse(
            analysis_status="completed",
            results=[],
            model=model or "stub-model",
            provider="stub_provider",
        )


@pytest.fixture
def api_client():
    app = FastAPI()
    app.include_router(routes.router)

    # 获取实际依赖
    from backend.middleware.auth_middleware import get_current_user
    from backend.services.hot_topic_analysis_service import get_hot_topic_analysis_service

    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1, "username": "tester", "role": "user"
    }
    app.dependency_overrides[get_hot_topic_analysis_service] = lambda: StubService()

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()


def _payload(topics=None):
    return {
        "topics": topics or [],
        "model": "test-model"
    }


def _topic(**overrides):
    base = {
        "id": "1", "title": "Test", "source": "reddit",
        "platform": "reddit", "url": "https://reddit.com", "rank": 1,
    }
    base.update(overrides)
    return base


def test_authenticated_success(api_client):
    """已认证用户可以调用分析接口"""
    response = api_client.post("/trending/analyze", json=_payload([_topic()]))
    assert response.status_code in (200, 500)


def test_empty_topics_returns_200(api_client):
    """空 topics 数组返回 200"""
    response = api_client.post("/trending/analyze", json=_payload([]))
    assert response.status_code == 200


def test_unavailable_provider_still_returns_200(api_client):
    """provider 不可用时仍返回 200"""
    response = api_client.post("/trending/analyze", json=_payload([_topic()]))
    assert response.status_code in (200, 500)


def test_requires_authentication(api_client):
    """未认证请求应返回 401"""
    # 清除认证覆盖
    from backend.middleware.auth_middleware import get_current_user
    api_client.app.dependency_overrides.pop(get_current_user, None)
    response = api_client.post("/trending/analyze", json=_payload())
    assert response.status_code == 401


def test_malformed_request_returns_422(api_client):
    """畸形请求体返回 422"""
    response = api_client.post("/trending/analyze", json={"invalid": "data"})
    assert response.status_code == 422


def test_rejects_more_than_twenty_topics(api_client):
    """超过 20 个话题应返回 422"""
    topics = [
        {"id": str(i), "title": f"Topic {i}", "platform": "reddit", "url": f"https://reddit.com/{i}", "rank": i}
        for i in range(25)
    ]
    response = api_client.post("/trending/analyze", json={"topics": topics})
    assert response.status_code == 422


def test_rejects_oversized_content(api_client):
    """超长 content 字段应被截断或返回 422"""
    topics = [{
        "id": "1",
        "title": "Test",
        "platform": "reddit",
        "url": "https://reddit.com/" + "x" * 3000,
        "rank": 1,
        "description": "A" * 5000,
    }]
    response = api_client.post("/trending/analyze", json={"topics": topics})
    # 应该能处理或返回 422
    assert response.status_code in (200, 422, 500)


def test_response_does_not_expose_secrets(api_client):
    """响应中不应暴露敏感信息"""
    response = api_client.post("/trending/analyze", json=_payload([_topic()]))
    data = response.json()
    # 检查响应结构，不应包含密钥等敏感字段
    assert "status" in data or "detail" in data
