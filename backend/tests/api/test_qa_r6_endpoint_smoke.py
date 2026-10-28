"""QA R6：受影响路由的端点级冒烟/集成测试（SQLite 与 PostgreSQL 均跑，PG 用 AG_TEST_DATABASE_URL）。

覆盖 BUG-031（PUT 内容标签 500）、BUG-032（read-all/clear-all 的 changes()）、BUG-033（document_versions 外键）、
BUG-036（创建标签返回真实 id）以及 BUG-030/034/035 涉及的表所对应的接口。
"""
import uuid

import pytest

from backend.core.database_config import db_manager


@pytest.fixture(autouse=True)
def _ensure_user_1():
    """确保用户 1 存在（endpoint smoke 依赖）。

    注意：本 fixture 种 id=1 的 user，但**不带 organization_id 列**（默认 NULL）——
    避免污染 `test_quota_subject_user_isolation`（期望 user:1 无组织）。
    teardown 对称清理自己种的行（用专属 username 标记 `smoke_user_1` 精确删除，
    不误删其他测试创建的同 id 行），防止会话级临时库残留。
    """
    created = False
    if not db_manager.execute_query("SELECT id FROM users WHERE id = ?", [1]):
        uname = "smoke_user_1"
        db_manager.execute_update(
            "INSERT INTO users (id, username, email, password_hash, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
            [1, uname, f"{uname}@example.com", "x"],
        )
        created = True
        if db_manager.db_type == "postgresql":  # 显式 id 插入后推进序列，避免后续自增撞主键
            db_manager.execute_query(
                "SELECT setval(pg_get_serial_sequence('users', 'id'), (SELECT MAX(id) FROM users))")
    yield
    if created:
        # 对称清理：只删自己种的行（username 精确标记），不动其他测试的数据
        db_manager.execute_update(
            "DELETE FROM users WHERE id = 1 AND username = 'smoke_user_1'"
        )


def _ok(resp):
    assert resp.status_code == 200, (resp.status_code, resp.text[:500])
    return resp.json()


def test_create_tag_returns_real_id_and_put_content_tags(client):
    # BUG-036
    name = f"tag-{uuid.uuid4().hex[:8]}"
    body = _ok(client.post("/api/v1/content/tags", params={"name": name, "color": "#FF5722"}))
    tag_id = body["data"]["id"]
    assert isinstance(tag_id, int) and tag_id > 0
    row = db_manager.execute_query("SELECT name FROM content_tags WHERE id = ?", [tag_id])
    assert row and row[0]["name"] == name

    # BUG-031：PUT /contents/{id}/tags 真正走端点 + ON CONFLICT
    cid = db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, status, created_at, updated_at) "
        "VALUES (?, ?, ?, 'draft', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [1, "t", "c"])
    _ok(client.put(f"/api/v1/content/contents/{cid}/tags", params={"tag_ids": [tag_id, tag_id]}))
    _ok(client.put(f"/api/v1/content/contents/{cid}/tags", params={"tag_ids": [tag_id]}))  # 再替换一次
    links = db_manager.execute_query(
        "SELECT tag_id FROM content_tag_relations WHERE content_id = ?", [cid])
    assert [r["tag_id"] for r in links] == [tag_id]
    _ok(client.get("/api/v1/content/tags"))


def test_notifications_read_all_and_clear_all_counts(client):
    for i in range(2):
        _ok(client.post("/api/v1/notification/create", json={"title": f"t{i}", "content": "c"}))
    r = _ok(client.put("/api/v1/notification/read-all"))
    assert r.get("data", {}).get("updated_count", 2) >= 2, r
    r = _ok(client.delete("/api/v1/notification/clear-all"))
    assert r.get("data", {}).get("deleted_count", 2) >= 2, r
    assert not db_manager.execute_query("SELECT id FROM notifications WHERE user_id = ?", [1])


def test_ai_generation_versions_bug033(client):
    cid = db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, status, created_at, updated_at) "
        "VALUES (?, ?, ?, 'draft', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [1, "gc", "body"])
    _ok(client.post(f"/api/v1/ai-generation/content/{cid}/versions", json={"content": "draft v1"}))
    body = _ok(client.get(f"/api/v1/ai-generation/content/{cid}/versions"))
    assert "draft v1" in str(body)
    _ok(client.get(f"/api/v1/ai-generation/content/{cid}"))
    _ok(client.get("/api/v1/ai-generation/getList"))


def test_versions_create_and_history(client):
    cid = db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, status, created_at, updated_at) "
        "VALUES (?, ?, ?, 'draft', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [1, "v", "x"])
    _ok(client.post("/api/v1/versions/create", json={"content_id": cid, "title": "v1", "content": "x"}))
    body = _ok(client.get(f"/api/v1/versions/history/{cid}"))
    assert "v1" in str(body)


@pytest.mark.parametrize("path", [
    "/api/v1/templates/categories",
    "/api/v1/templates/list",
    "/api/v1/recommendations/categories",
    "/api/v1/recommendations/content",
    "/api/v1/user/activities",
    "/api/v1/user/statistics",
    "/api/v1/user/profile",
    "/api/v1/user/preferences",
    "/api/v1/statistics/user",
    "/api/v1/statistics/overview",
    "/api/v1/statistics/content",
    "/api/v1/statistics/growth",
    "/api/v1/dashboard/summary",
    "/api/v1/keywords/quick-wins/top-opportunities",
    "/api/v1/notification/list",
    "/api/v1/notification/stats",
])
def test_affected_get_routes_no_500(client, path):
    resp = client.get(path)
    assert resp.status_code < 500, (path, resp.status_code, resp.text[:500])
