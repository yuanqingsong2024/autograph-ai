"""QA-1016 BUG-013 回归（WR-02）：配额用尽返回 429 QUOTA_EXCEEDED，而不是 500。"""

from fastapi import APIRouter
from fastapi.testclient import TestClient

from backend.core.exceptions import QuotaExceededError


def test_backend_quota_error_is_mapped_to_429():
    from backend.main import app

    r = APIRouter()

    @r.get("/__qa1016_quota")
    async def _boom():
        raise QuotaExceededError(quota_type="ai_generation", limit=3, current=3)

    app.include_router(r)
    try:
        resp = TestClient(app, raise_server_exceptions=False).get("/__qa1016_quota")
    finally:
        app.router.routes[:] = [x for x in app.router.routes if getattr(x, "path", "") != "/__qa1016_quota"]
    assert resp.status_code == 429
    body = resp.json()
    assert body["error_code"] == "QUOTA_EXCEEDED"
    assert body["data"]["quota_type"] == "ai_generation"
