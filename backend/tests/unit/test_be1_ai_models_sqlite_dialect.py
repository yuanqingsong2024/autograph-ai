"""BE-1 A-S3 方言回归：`/ai/models` 的 SQL 必须在 SQLite 与 PostgreSQL 都能执行。

缺陷原状：BE-1 用 PG 专有语法 `WHERE provider_id = ANY(:pids)`，
SQLite 无 ANY 函数（实测 `no such function: ANY`）⇒ 本地/dev SQLite 环境下
`GET /api/v1/configs/ai/models` 直接 500（正是走查 A-S3「AI 模型 0/0」的同类故障）。

既有 BE-1 用例 mock 掉了 db_manager.execute_query，SQL 从未真实执行 ⇒ 测不出方言问题。
本用例用**真实 SQLite** 建表并真实执行 SQL，锁住方言无关性。

鉴别力：把 SQL 改回 `= ANY(:pids)` ⇒ 本用例打红（sqlite3.OperationalError）。
"""
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.middleware.auth_middleware import get_current_user
from backend.routers.config_modules import ai as ai_config_router


@pytest.fixture
def sqlite_client(monkeypatch):
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE ai_providers (
            id INTEGER PRIMARY KEY,
            provider_key TEXT,
            display_name TEXT,
            base_url TEXT,
            is_enabled INTEGER DEFAULT 1,
            api_key TEXT,
            sort_order INTEGER DEFAULT 0
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE ai_provider_models (
            id INTEGER PRIMARY KEY,
            provider_id INTEGER,
            model_id TEXT,
            display_name TEXT,
            is_enabled INTEGER DEFAULT 1,
            is_default INTEGER DEFAULT 0,
            default_temperature REAL,
            sort_order INTEGER DEFAULT 0,
            created_at TEXT,
            updated_at TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO ai_providers (id, provider_key, display_name, base_url, is_enabled, api_key, sort_order)"
        " VALUES (1, 'openai', 'OpenAI', 'https://api.openai.com', 1, 'sk-test', 0)"
    )
    conn.execute(
        "INSERT INTO ai_providers (id, provider_key, display_name, base_url, is_enabled, api_key, sort_order)"
        " VALUES (2, 'deepseek', 'DeepSeek', 'https://api.deepseek.com', 1, '', 1)"
    )
    conn.execute(
        "INSERT INTO ai_provider_models (id, provider_id, model_id, display_name, is_enabled, is_default)"
        " VALUES (10, 1, 'gpt-4o', 'GPT-4o', 1, 1)"
    )
    conn.execute(
        "INSERT INTO ai_provider_models (id, provider_id, model_id, display_name, is_enabled, is_default)"
        " VALUES (20, 99, 'orphan-model', '孤儿模型', 1, 0)"
    )
    conn.commit()

    import backend.routers.config_modules.ai as ai_mod

    class _SQLiteDB:
        def execute_query(self, query, params=None):
            cur = conn.execute(query, params or [])
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]

    monkeypatch.setattr(ai_mod, "db_manager", _SQLiteDB())

    app = FastAPI()
    app.include_router(ai_config_router.router, prefix="/api/v1/configs")

    async def _user():
        return {"id": 1, "role": "user", "username": "tester"}

    app.dependency_overrides[get_current_user] = _user
    client = TestClient(app)
    yield client
    conn.close()


def test_ai_models_sql_runs_on_sqlite(sqlite_client):
    """端点不得因方言差异 500。"""
    resp = sqlite_client.get("/api/v1/configs/ai/models")
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    names = [m["model_name"] for m in data["models"]]
    assert "gpt-4o" in names
    # provider_id=99 的孤儿模型不属于任何供应商，必须被过滤掉
    assert "orphan-model" not in names


def test_ai_models_sqlite_rejects_pg_any_syntax(sqlite_client):
    """鉴别力自检：PG 专有 `= ANY(:pids)` 在 SQLite 下必然报错。

    这条用例把「缺陷原状」直接跑一遍，证明上一条用例真的有鉴别力
    （若 ANY 语法在 SQLite 也能工作，则上一条用例对缺陷无鉴别力）。
    """
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (provider_id INTEGER)")
    with pytest.raises(sqlite3.OperationalError, match="ANY"):
        conn.execute("SELECT provider_id FROM t WHERE provider_id = ANY(:pids)", {"pids": [1]})
    conn.close()
