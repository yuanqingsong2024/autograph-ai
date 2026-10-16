"""QA R7 BUG-044：/statistics/overview|growth|content 走 Depends 鉴权（无 token 401），并返回真实数据（SQLite+PG）。"""
import pytest

from backend.core.database_config import db_manager
from backend.middleware.auth_middleware import get_current_user

from ._seed import ensure_user

PATHS = ["/api/v1/statistics/overview", "/api/v1/statistics/growth",
         "/api/v1/statistics/getGrowthStats", "/api/v1/statistics/content"]


@pytest.mark.parametrize("path", PATHS)
def test_requires_auth(app, client, path):
    saved = app.dependency_overrides.pop(get_current_user, None)
    try:
        r = client.get(path)
        assert r.status_code in (401, 403), (path, r.status_code, r.text[:200])
    finally:
        if saved is not None:
            app.dependency_overrides[get_current_user] = saved


def _uid():
    from uuid import uuid4
    return 900000 + (uuid4().int % 90000)


@pytest.fixture
def stats_user(app):
    uid = _uid()
    ensure_user(uid)

    async def _u():
        return {"id": uid, "role": "user", "tenant_id": 1, "username": f"st{uid}"}
    saved = app.dependency_overrides.get(get_current_user)
    app.dependency_overrides[get_current_user] = _u
    yield uid
    app.dependency_overrides[get_current_user] = saved


def test_stats_reflect_real_data(client, stats_user):
    uid = stats_user
    for wc, st, ct in ((100, "published", "article"), (50, "draft", "article"), (30, "draft", "post")):
        db_manager.execute_insert(
            "INSERT INTO generated_contents (user_id, title, content, content_type, word_count, status, created_at, updated_at) "
            "VALUES (?, 't', 'c', ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [uid, ct, wc, st])
    gc = db_manager.execute_insert(
        "INSERT INTO generated_content (user_id, title, content, created_at, updated_at) "
        "VALUES (?, 't', 'c', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [uid])
    for plat in ("zhihu", "zhihu", "wechat"):
        db_manager.execute_update(
            "INSERT INTO publish_records (user_id, content_id, platform, status, created_at) "
            "VALUES (?, ?, ?, 'success', CURRENT_TIMESTAMP)", [uid, gc, plat])

    ov = client.get("/api/v1/statistics/overview").json()["data"]
    assert ov["content_generation"] == {"total": 3, "total_words": 180, "published": 1}
    assert ov["publishing"]["total"] == 3 and ov["publishing"]["successful"] == 3

    gr = client.get("/api/v1/statistics/growth").json()["data"]
    assert gr["content_generation"]["week_count"] == 3 and gr["publishing"]["week_count"] == 3

    ct = client.get("/api/v1/statistics/content").json()["data"]
    assert ct["basic"]["total_content"] == 3 and ct["basic"]["draft_count"] == 2
    assert ct["by_type"]["article"]["count"] == 2
    assert ct["by_platform"] == {"zhihu": 2, "wechat": 1}
    assert sum(t["count"] for t in ct["trend"]) == 3
