"""QA-1016 回归：BUG-011（F14-02/03）422 返回校验错误码；BUG-002（AG-09）保留路由给出的业务错误码。"""
from fastapi import APIRouter, HTTPException
from fastapi.testclient import TestClient

PATHS = ("/__qa1016_422", "/__qa1016_404dict")


def _client():
    from backend.main import app

    r = APIRouter()

    @r.get(PATHS[0])
    async def _v():
        raise HTTPException(status_code=422, detail="user_verified 需要提供证据")

    @r.get(PATHS[1])
    async def _d():
        raise HTTPException(status_code=404, detail={"error_code": "AGENT_SESSION_NOT_FOUND", "message": "会话不存在"})

    app.include_router(r)
    return app, TestClient(app, raise_server_exceptions=False)


def test_422_uses_validation_code_and_dict_detail_keeps_code():
    app, client = _client()
    try:
        r1 = client.get(PATHS[0])
        r2 = client.get(PATHS[1])
    finally:
        app.router.routes[:] = [x for x in app.router.routes if getattr(x, "path", "") not in PATHS]
    assert r1.status_code == 422
    assert r1.json()["error_code"] == "VALIDATION_FAILED"
    assert r2.status_code == 404
    assert r2.json()["error_code"] == "AGENT_SESSION_NOT_FOUND"
    assert r2.json()["message"] == "会话不存在"
