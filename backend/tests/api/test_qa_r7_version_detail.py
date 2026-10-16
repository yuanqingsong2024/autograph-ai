"""QA R7 BUG-037：版本详情的 is_published/is_current 等为 NULL 时不应 500；新建版本写 is_published=0。"""
from backend.core.database_config import db_manager

from ._seed import ensure_user


def _content():
    ensure_user(1)
    return db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, status, created_at, updated_at) "
        "VALUES (?, ?, ?, 'draft', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [1, "d", "x"])


def test_detail_after_create_has_is_published_false(client):
    cid = _content()
    assert client.post("/api/v1/versions/create", json={"content_id": cid, "title": "t", "content": "x"}).status_code == 200
    row = db_manager.execute_query("SELECT is_published FROM content_versions WHERE content_id = ?", [cid])
    assert row[0]["is_published"] in (0, False)
    r = client.get(f"/api/v1/versions/detail/{cid}/1")
    assert r.status_code == 200, r.text
    assert r.json()["is_published"] is False and r.json()["is_current"] is True


def test_detail_tolerates_null_columns(client):
    cid = _content()
    db_manager.execute_update(
        "INSERT INTO content_versions (content_id, version, title, content, created_at) VALUES (?, 1, 't', 'x', ?)",
        [cid, "2026-10-17T00:00:00"])
    r = client.get(f"/api/v1/versions/detail/{cid}/1")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["is_published"] is False and body["is_current"] is False
    assert body["word_count"] == 0 and body["changed_fields"] == []
