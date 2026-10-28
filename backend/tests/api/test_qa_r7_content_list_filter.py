"""QA R7 BUG-039：GET /api/v1/content/list 只有一个（带筛选）实现，各筛选条件生效。"""
import uuid

from backend.core.database_config import db_manager

from ._seed import ensure_user


def _mk(title, status, platform):
    ensure_user(1)
    return db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, status, platform, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [1, title, "body", status, platform])


def test_list_route_is_filtered_version(client):
    """QA R7 BUG-046: 行为断言（不依赖 FastAPI 路由内省 API）：/list 必须应用筛选并返回 tags 字段。"""
    k = uuid.uuid4().hex[:8]
    a = _mk(f"{k}-only", "pending", "xiaohongshu")
    _mk(f"{k}-other", "draft", "xiaohongshu")
    r = client.get("/api/v1/content/list", params={"keyword": k, "status": "pending"})
    assert r.status_code == 200, r.text
    items = r.json()["data"]["items"]
    assert [i["id"] for i in items] == [a]  # 未筛选版本会把两条都返回
    assert "tags" in items[0]  # 只有筛选版本返回 tags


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
