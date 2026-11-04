"""QA-1016 R1 BUG-016 回归（R1-02）：端点 5xx 失败时退还已扣配额，成功才计入。"""
import asyncio

from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.middleware.quota_middleware import require_quota, resolve_quota_subject
from backend.services.quota_engine import get_quota_engine

FEATURE = "ai_generation"
USER = {"id": 424242, "role": "user", "username": "quota_refund"}


def _app():
    app = FastAPI()

    @app.post("/fail")
    async def fail(q=Depends(require_quota(FEATURE))):
        raise HTTPException(status_code=503, detail="暂无可用的AI模型")

    @app.post("/bad")
    async def bad(q=Depends(require_quota(FEATURE))):
        raise HTTPException(status_code=400, detail="参数错误")

    from pydantic import BaseModel

    class Body(BaseModel):
        name: str

    @app.post("/needs-body")
    async def needs_body(body: Body, q=Depends(require_quota(FEATURE))):
        return {"ok": True}

    @app.post("/ok")
    async def ok(q=Depends(require_quota(FEATURE))):
        return {"ok": True}

    async def user():
        return USER

    app.dependency_overrides[get_current_user] = user
    return app


def _used():
    subject = resolve_quota_subject(USER["id"], USER)
    usage = asyncio.run(get_quota_engine().get_usage(subject=subject.key, plan=subject.plan, feature=FEATURE))
    return usage["used"]


def test_5xx_refunds_and_success_consumes():
    client = TestClient(_app(), raise_server_exceptions=False)
    before = _used()
    assert client.post("/fail").status_code == 503
    assert client.post("/fail").status_code == 503
    assert _used() == before
    assert client.post("/ok").status_code == 200
    assert _used() == before + 1


def test_4xx_business_error_refunds():
    """R2 BUG-019：4xx 业务错误未提供服务，同样退还。"""
    client = TestClient(_app(), raise_server_exceptions=False)
    before = _used()
    assert client.post("/bad").status_code == 400
    assert _used() == before


def test_request_validation_422_refunds():
    client = TestClient(_app(), raise_server_exceptions=False)
    before = _used()
    assert client.post("/needs-body", json={}).status_code == 422
    assert _used() == before


def test_agent_chat_three_404_leave_usage_zero():
    """R2 BUG-019（QA 用例）：agent_chat 连续 3 次会话不存在 404，用量仍为 0/10。

    agent_chat free 档口径 2026-11-04 由 20 调整为 10。
    """
    from fastapi import FastAPI
    feature = "agent_chat"
    user = {"id": 515151, "role": "user", "username": "agent_404"}
    app = FastAPI()

    @app.post("/msg")
    async def msg(q=Depends(require_quota(feature))):
        raise HTTPException(status_code=404, detail={"error_code": "AGENT_SESSION_NOT_FOUND", "message": "x"})

    async def u():
        return user

    app.dependency_overrides[get_current_user] = u
    client = TestClient(app, raise_server_exceptions=False)
    for _ in range(3):
        assert client.post("/msg").status_code == 404
    subject = resolve_quota_subject(user["id"], user)
    usage = asyncio.run(get_quota_engine().get_usage(subject=subject.key, plan=subject.plan, feature=feature))
    assert usage["used"] == 0
    assert usage["limit"] == 10
