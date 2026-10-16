"""QA R5 BUG-026：generated_contents 表随迁移创建；/ai-generation/list 与 /content/{id} 不再 500。"""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from fastapi.testclient import TestClient

MIG = Path(__file__).resolve().parents[2] / "alembic" / "versions" / "2026_10_17_generated_contents_table.py"


def _insert(title):
    from backend.core.database_config import db_manager
    db_manager.execute_update(
        "INSERT INTO generated_contents (user_id, title, content, content_type, word_count, status, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, 'completed', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
        [1, title, "正文", "article", 2],
    )
    return db_manager.execute_query("SELECT id FROM generated_contents WHERE title = ?", [title])[0]["id"]


def test_list_and_detail_endpoints(app):
    cid = _insert("R5 BUG-026")
    with TestClient(app) as c:
        r = c.get("/api/v1/ai-generation/list")
        assert r.status_code == 200, r.text
        r2 = c.get(f"/api/v1/ai-generation/content/{cid}")
        assert r2.status_code == 200, r2.text
        assert "R5 BUG-026" in r2.text


def test_migration_adds_missing_columns_to_existing_dev_table(tmp_path):
    """已有旧版 generated_contents 的开发库：只补列、保留数据。"""
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    eng = sa.create_engine(f"sqlite:///{tmp_path / 'dev.db'}")
    with eng.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE generated_contents (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, content TEXT)")
        conn.exec_driver_sql("INSERT INTO generated_contents (title, content) VALUES ('old', 'x')")
        spec = importlib.util.spec_from_file_location("gc_mig", MIG)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.op = Operations(MigrationContext.configure(conn))
        mod.upgrade()
        cols = {c["name"] for c in sa.inspect(conn).get_columns("generated_contents")}
        assert {"user_id", "status", "is_deleted", "word_count", "tags", "updated_at"} <= cols
        assert conn.exec_driver_sql("SELECT title FROM generated_contents").scalar() == "old"
