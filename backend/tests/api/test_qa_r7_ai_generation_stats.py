"""QA R7 BUG-045：/ai-generation/stats 与 /getList 统计同一张表（generated_contents），且无 date('now')。"""
from datetime import datetime, timedelta, timezone

import pytest

from backend.core.database_config import db_manager
from backend.middleware.auth_middleware import get_current_user

from ._seed import ensure_user


@pytest.fixture
def fresh_user(app):
    from uuid import uuid4
    uid = ensure_user(800000 + uuid4().int % 90000)

    async def _u():
        return {"id": uid, "role": "user", "tenant_id": 1, "username": f"u{uid}"}
    saved = app.dependency_overrides.get(get_current_user)
    app.dependency_overrides[get_current_user] = _u
    yield uid
    app.dependency_overrides[get_current_user] = saved


def test_stats_match_list(client, fresh_user):
    uid = fresh_user
    now = datetime.now(timezone.utc).replace(microsecond=0)
    rows = [("completed", 100, now), ("completed", 50, now), ("draft", 10, now - timedelta(days=3))]
    for st, wc, ts in rows:
        s = ts.strftime("%Y-%m-%d %H:%M:%S")
        db_manager.execute_insert(
            "INSERT INTO generated_contents (user_id, title, content, word_count, status, created_at, updated_at) "
            "VALUES (?, 't', 'c', ?, ?, ?, ?)", [uid, wc, st, s, s])
    # BUG-040：统一后只有 generated_contents；软删行不应计入 list/stats（list 过滤 is_deleted）
    gone = db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, word_count, status, is_deleted, created_at, updated_at) "
        "VALUES (?, 'x', 'y', 1, 'draft', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [uid])
    assert gone

    st = client.get("/api/v1/ai-generation/stats")
    assert st.status_code == 200, st.text
    stats = st.json()["data"]
    lst = client.get("/api/v1/ai-generation/getList").json()["data"]
    assert stats["total"] == lst["total"] == 3
    assert stats["completed"] == 2 and stats["drafts"] == 1 and stats["totalWords"] == 160
    assert stats["today"] == 2
