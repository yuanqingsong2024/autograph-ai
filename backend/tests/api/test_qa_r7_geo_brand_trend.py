"""QA R7 BUG-043：/geo/tracked-brands/{id}/trend 在 SQLite 与 PG 上都按日聚合（不再用 substr(timestamp)）。"""
import uuid
from datetime import datetime, timedelta, timezone

from backend.core.database_config import db_manager

from ._seed import ensure_user


def test_brand_trend_groups_by_day(client):
    ensure_user(1)
    name = f"brand-{uuid.uuid4().hex[:8]}"
    bid = db_manager.execute_insert(
        "INSERT INTO geo_tracked_brands (user_id, name, website, status) VALUES (?, ?, '', 'active')", [1, name])
    now = datetime.now(timezone.utc).replace(microsecond=0)
    d0, d1 = now - timedelta(hours=1), now - timedelta(days=1, hours=1)
    for ts in (d0, d0, d1):
        s = ts.strftime("%Y-%m-%d %H:%M:%S")
        db_manager.execute_update(
            "INSERT INTO geo_brand_mentions (user_id, brand_name, platform, mention_type, context, source_url, "
            "mentioned_at, created_at) VALUES (?, ?, 'chatgpt', 'direct', 'ctx', '', ?, ?)", [1, name, s, s])
    r = client.get(f"/api/v1/geo/tracked-brands/{bid}/trend", params={"days": 7})
    assert r.status_code == 200, r.text
    trend = r.json()["data"]["trend"]
    assert trend == [
        {"date": d1.strftime("%Y-%m-%d"), "mentions": 1},
        {"date": d0.strftime("%Y-%m-%d"), "mentions": 2},
    ]
