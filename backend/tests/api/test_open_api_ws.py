import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers import open_api, ws


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(open_api.router, prefix="/api/v1/open/v1")
    app.include_router(ws.router)
    return TestClient(app)


def test_open_api_health_requires_authentication(client):
    response = client.get("/api/v1/open/v1/health")
    assert response.status_code in (401, 403)


def test_open_api_health_returns_status_for_authenticated_user(client, monkeypatch):
    async def user():
        return {"id": 7, "username": "tester"}

    app = client.app
    app.dependency_overrides[open_api.get_current_user] = user
    response = client.get("/api/v1/open/v1/health")
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "ok"
    assert response.json()["data"]["redis"]["enabled"] is True
    assert response.json()["data"]["redis"]["available"] is False


def test_websocket_handshake_and_ping(client):
    with client.websocket_connect("/ws") as websocket:
        assert websocket.receive_json() == {"type": "ready"}
        websocket.send_json({"type": "ping"})
        assert websocket.receive_json() == {"type": "pong"}


@pytest.mark.asyncio
async def test_redis_listener_gracefully_disables_when_redis_unavailable(monkeypatch):
    from backend.services.ws_manager import WSManager

    class BrokenRedis:
        async def ping(self):
            raise ConnectionError("unavailable")

    async def broken_instance():
        raise ConnectionError("unavailable")

    monkeypatch.setattr("backend.services.ws_manager.RedisManager.get_instance", broken_instance)
    manager = WSManager()
    assert await manager.start_redis_listener() is False
    assert manager.redis_available is False
