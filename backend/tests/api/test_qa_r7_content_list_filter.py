"""QA R7 BUG-039：GET /api/v1/content/list 只有一个（带筛选）实现，各筛选条件生效。"""
import uuid

from backend.core.database_config import db_manager

from ._seed import ensure_user


def _mk(title, status, platform):
    ensure_user(1)
    return db_manager.execute_insert(
        "INSERT INTO generated_content (user_id, title, content, status, platform, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [1, title, "body", status, platform])


def test_single_list_route(app):
    paths = [r for r in app.routes if getattr(r, "path", "") == "/api/v1/content/list" and "GET" in r.methods]
    assert len(paths) == 1 and paths[0].endpoint.__name__ == "get_content_list_filtered"


def test_list_filters(client):
    k = uuid.uuid4().hex[:8]
    a = _mk(f"{k}-a", "published", "zhihu")
    b = _mk(f"{k}-b", "draft", "wechat")

    def ids(**params):
        r = client.get("/api/v1/content/list", params={"keyword": k, **params})
        assert r.status_code == 200, r.text
        return {i["id"] for i in r.json()["data"]["items"]}

    assert ids() == {a, b}
    assert ids(status="published") == {a}
    assert ids(platform="wechat") == {b}
    tag = client.post("/api/v1/content/tags", params={"name": f"t-{k}"}).json()["data"]["id"]
    assert client.put(f"/api/v1/content/contents/{b}/tags", params={"tag_ids": [tag]}).status_code == 200
    assert ids(tag_id=tag) == {b}
    r = client.get("/api/v1/content/list", params={"keyword": k, "tag_id": tag})
    assert r.json()["data"]["items"][0]["tags"][0]["id"] == tag
