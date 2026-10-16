"""QA R7：EXPLAIN 扫描发现的问题的端点/查询级回归（SQLite+PG）。"""
import re
import uuid

from backend.core.database_config import db_manager

from ._seed import ensure_user


def test_brand_add_persists_sentiment_and_stats(client):
    ensure_user(1)
    brand = f"b-{uuid.uuid4().hex[:8]}"
    for s in ("positive", "positive", "negative"):
        r = client.post("/api/v1/geo/brand/add", json={"brand_name": brand, "platform": "chatgpt", "sentiment": s})
        assert r.status_code == 200, r.text
    r = client.get("/api/v1/geo/brand/stats", params={"brand_name": brand})
    assert r.status_code == 200, r.text
    row = r.json()["data"]["by_platform"][0]
    assert row["mention_count"] == 3 and row["positive_count"] == 2 and row["negative_count"] == 1


def test_ai_model_config_create_and_update_booleans(client):
    name = f"m-{uuid.uuid4().hex[:6]}"
    r = client.post("/api/v1/configs/ai/models",
                    json={"model_name": name, "provider": "openai", "is_default": True, "is_enabled": True})
    assert r.status_code == 200, r.text
    r = client.put(f"/api/v1/configs/ai/models/{name}", json={"is_enabled": False, "is_default": True})
    assert r.status_code == 200, r.text
    row = db_manager.execute_query("SELECT is_enabled, is_default, is_available FROM ai_model_configs WHERE model_name = ?", [name])[0]
    assert not row["is_enabled"] and row["is_default"] and row["is_available"]


def test_scheduled_audit_active_filter_matches_string_values():
    ensure_user(1)
    for active in ("true", "false"):
        db_manager.execute_update(
            "INSERT INTO scheduled_audits (user_id, name, url, domain, schedule_type, is_active, next_run_at, created_at) "
            "VALUES (?, ?, 'https://e.com', 'e.com', 'daily', ?, '2000-01-01 00:00:00', CURRENT_TIMESTAMP)",
            [1, f"sa-{active}-{uuid.uuid4().hex[:4]}", active])
    rows = db_manager.execute_query(
        "SELECT name FROM scheduled_audits WHERE LOWER(is_active) IN ('true', '1') "
        "AND next_run_at <= CURRENT_TIMESTAMP AND name LIKE 'sa-%'")
    names = [r["name"] for r in rows]
    assert names and all(n.startswith("sa-true") for n in names)


def test_portability_scan_patterns_catch_samples():
    from tests.unit.test_qa_r4_sql_portability import PATTERN, PATTERN_CS
    bad = ["SELECT substr(created_at, 1, 10)", "WHERE date(created_at) = date('now')", "strftime('%Y', x)",
           "julianday(a)", "ifnull(a, 0)", "group_concat(x)", "SELECT name FROM sqlite_master",
           "INSERT OR REPLACE INTO t", "SELECT changes()"]
    for s in bad:
        assert PATTERN.search(s), s
    assert PATTERN_CS.search("id INTEGER PRIMARY KEY AUTOINCREMENT")
    for ok in ["now.strftime('%Y-%m-%d')", "Column(Integer, autoincrement=True)", "path.glob('*.md')"]:
        assert not PATTERN.search(ok) and not PATTERN_CS.search(ok), ok
