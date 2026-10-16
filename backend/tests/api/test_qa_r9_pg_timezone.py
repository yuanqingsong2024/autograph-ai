"""QA R9 BUG-047：PG 服务器/数据库时区非 UTC 时，应用连接仍以 UTC 写 CURRENT_TIMESTAMP。

PG 模式：把测试库默认时区改为 Asia/Shanghai（ALTER DATABASE），重建连接池后验证：
- 不带应用 connect_args 的裸连接确实是 Asia/Shanghai（证明场景成立）；
- 应用引擎会话为 UTC；CURRENT_TIMESTAMP 写入值≈UTC now；
- /ai-generation/stats 的 today 计数、/statistics/content 的趋势日期按 UTC 正确。
SQLite 模式：验证 CURRENT_TIMESTAMP 本身就是 UTC。
"""
import os
from datetime import datetime, timedelta, timezone

import pytest
import sqlalchemy as sa

from backend.core.database_config import db_manager
from backend.middleware.auth_middleware import get_current_user

from ._seed import ensure_user

PG_URL = os.environ.get("AG_TEST_DATABASE_URL", "").strip()


def _parse(v):
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


@pytest.fixture
def shanghai_db():
    if not PG_URL:
        yield None
        return
    admin = sa.create_engine(PG_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        dbname = c.exec_driver_sql("SELECT current_database()").scalar()
        c.exec_driver_sql(f'ALTER DATABASE "{dbname}" SET timezone TO \'Asia/Shanghai\'')
    admin.dispose()
    db_manager.engine.dispose()  # 让应用连接按新的库默认值重新建立
    try:
        yield dbname
    finally:
        admin = sa.create_engine(PG_URL, isolation_level="AUTOCOMMIT")
        with admin.connect() as c:
            c.exec_driver_sql(f'ALTER DATABASE "{dbname}" RESET timezone')
        admin.dispose()
        db_manager.engine.dispose()


@pytest.fixture
def tz_user(app):
    from uuid import uuid4
    uid = ensure_user(700000 + uuid4().int % 90000)

    async def _u():
        return {"id": uid, "role": "user", "tenant_id": 1, "username": f"tz{uid}"}
    saved = app.dependency_overrides.get(get_current_user)
    app.dependency_overrides[get_current_user] = _u
    yield uid
    app.dependency_overrides[get_current_user] = saved


def test_current_timestamp_is_utc_and_today_stats(client, shanghai_db, tz_user):
    if shanghai_db:
        raw = sa.create_engine(PG_URL)  # 不带应用 connect_args
        with raw.connect() as c:
            assert c.exec_driver_sql("SHOW timezone").scalar() == "Asia/Shanghai"
        raw.dispose()
        with db_manager.engine.connect() as c:
            assert c.exec_driver_sql("SHOW timezone").scalar() == "UTC"

    uid = tz_user
    cid = db_manager.execute_insert(
        "INSERT INTO generated_contents (user_id, title, content, word_count, status, created_at, updated_at) "
        "VALUES (?, 'tz', 'c', 5, 'completed', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", [uid])
    written = _parse(db_manager.execute_query("SELECT created_at FROM generated_contents WHERE id = ?", [cid])[0]["created_at"])
    assert abs(written - _utcnow()) < timedelta(minutes=5), (written, _utcnow())

    stats = client.get("/api/v1/ai-generation/stats").json()["data"]
    assert stats["today"] == 1 and stats["total"] == 1

    trend = client.get("/api/v1/statistics/content").json()["data"]["trend"]
    assert trend == [{"date": written.strftime("%Y-%m-%d"), "count": 1, "words": 5}]


def test_async_engine_connect_args_force_utc():
    from backend.core.db_timezone import pg_utc_connect_args
    assert pg_utc_connect_args("postgresql://u@h/d") == {"options": "-c timezone=UTC"}
    assert pg_utc_connect_args("postgresql+asyncpg://u@h/d") == {"server_settings": {"timezone": "UTC"}}
    assert pg_utc_connect_args("sqlite:///x.db") == {}
    assert pg_utc_connect_args("postgresql://u@h/d", {"options": "-c statement_timeout=5000"})["options"] == \
        "-c statement_timeout=5000 -c timezone=UTC"
