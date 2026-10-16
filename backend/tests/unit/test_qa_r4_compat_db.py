"""QA R4 BUG-024：compat_db 兼容层（SQLite / PostgreSQL 通用）。"""
from backend.core import compat_db
from backend.tests.agent_db import is_postgres_mode


def test_qmark_conversion_skips_literals():
    sql, n = compat_db._convert_qmarks("SELECT '?' AS q, x FROM t WHERE a = ? AND b = ?")
    assert n == 2 and "'?'" in sql and ":_p0" in sql and ":_p1" in sql


def test_sqlite_file_roundtrip(tmp_path):
    conn = compat_db.connect(str(tmp_path / "c.db"))
    cur = conn.cursor()
    cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, ts TEXT)")
    cur.execute("INSERT INTO t (name, ts) VALUES (?, CURRENT_TIMESTAMP)", ("a",))
    assert cur.lastrowid == 1
    conn.commit()
    row = conn.execute("SELECT id, name FROM t WHERE name = ?", ["a"]).fetchone()
    assert row[0] == 1 and row["name"] == "a" and dict(zip(row.keys(), row)) == {"id": 1, "name": "a"}
    conn.close()


def test_services_use_app_engine_on_postgres():
    from backend.services.agent.session_service import SessionService
    from backend.repositories.trending_repository import TrendingRepository
    if not is_postgres_mode():
        assert SessionService().db_path  # SQLite：文件路径
        return
    assert SessionService().db_path is None and TrendingRepository().db_path is None
    conn = compat_db.connect(None)
    assert conn.dialect == "postgresql"
    assert conn.execute("SELECT COUNT(*) AS n FROM chat_sessions").fetchone()["n"] >= 0
    conn.close()


def test_trending_upsert_portable():
    import asyncio
    from backend.repositories.trending_repository import TrendingRepository
    repo = TrendingRepository() if is_postgres_mode() else None
    if repo is None:
        import pytest
        pytest.skip("SQLite 场景由其它测试覆盖")
    topic = {"title": "QA R4 topic", "platform": "qa_r4", "url": "https://e.com/x", "source_id": "qa-r4-1"}
    assert asyncio.run(repo.upsert_topics([topic])) == 1
    assert asyncio.run(repo.upsert_topics([dict(topic, title="QA R4 topic v2")])) == 1
    conn = compat_db.connect(None)
    rows = conn.execute("SELECT title FROM trending_topics WHERE source = ? AND source_id = ?", ["qa_r4", "qa-r4-1"]).fetchall()
    conn.close()
    assert [r["title"] for r in rows] == ["QA R4 topic v2"]


def test_temp_result_repository_roundtrip_on_app_db():
    """SQLite（会话临时库）与 PG 测试库上都能增查删、判断过期。"""
    from backend.repositories.temp_result_repository import TempResultRepository
    from backend.tests.agent_db import seed_pg_users
    if is_postgres_mode():
        seed_pg_users(5)
    repo = TempResultRepository()
    sid = repo.generate_session_id()
    created = repo.create({"title": "R4", "content": "c", "source": "qa", "metadata": {"k": 1}}, user_id=1, session_id=sid)
    assert created and created["title"] == "R4"
    assert repo.session_exists(sid, user_id=1)
    assert repo.is_session_expired(sid) is False
    assert repo.get_session_count(sid, user_id=1) == 1
    assert repo.delete_by_session(sid, user_id=1) == 1
