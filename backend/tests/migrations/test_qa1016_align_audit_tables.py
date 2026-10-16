"""QA-1016 R1 BUG-015 回归（R1-01）：老库 audit_pages 缺 updated_at 时迁移补列。"""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIG = Path(__file__).resolve().parents[2] / "alembic" / "versions" / "2026_10_16_align_audit_tables_v1.py"


def test_adds_missing_audit_columns(tmp_path):
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'a.db'}")
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE website_audit_reports (id INTEGER PRIMARY KEY, user_id INTEGER, url VARCHAR(500), domain VARCHAR(255), status VARCHAR(32))")
        conn.exec_driver_sql("CREATE TABLE audit_pages (id INTEGER PRIMARY KEY, report_id INTEGER, url VARCHAR(500), status VARCHAR(32))")
        conn.exec_driver_sql("INSERT INTO audit_pages (report_id, url, status) VALUES (1, 'https://e.com', 'pending')")
        spec = importlib.util.spec_from_file_location("align_audit_qa1016", MIG)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.op = Operations(MigrationContext.configure(conn))
        mod.upgrade()
        mod.upgrade()  # 幂等
        cols = {c["name"] for c in sa.inspect(conn).get_columns("audit_pages")}
        assert {"updated_at", "issues", "seo_score"} <= cols
        assert conn.exec_driver_sql("SELECT count(*) FROM audit_pages").scalar() == 1
        rcols = {c["name"] for c in sa.inspect(conn).get_columns("website_audit_reports")}
        assert {"report_data", "error_message"} <= rcols
