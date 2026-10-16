"""QA R5 BUG-028：POST /notification/create 在 SQLite / PG 上都成功，列表/统计/已读可用。"""
from fastapi.testclient import TestClient


def test_create_list_read_stats(app):
    with TestClient(app) as c:
        r = c.post("/api/v1/notification/create", json={
            "title": "R5", "content": "通知正文", "type": "info", "priority": "high", "extra_data": {"k": 1}})
        assert r.status_code == 200, r.text
        nid = r.json()["data"]["id"]
        assert isinstance(nid, int)
        lst = c.get("/api/v1/notification/list")
        assert lst.status_code == 200, lst.text
        item = next(i for i in lst.json()["data"]["items"] if i["id"] == nid)
        assert item["is_read"] is False and item["priority"] == "high" and item["extra_data"] == {"k": 1}
        assert c.post(f"/api/v1/notification/markAsRead/{nid}").status_code == 200
        stats = c.get("/api/v1/notification/stats")
        assert stats.status_code == 200, stats.text
