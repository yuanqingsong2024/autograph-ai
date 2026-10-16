"""QA-1016 BUG-005 回归（MIG-03）：add_organizations_v2 在 SQLite 上可升级/降级。"""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

MIG = Path(__file__).resolve().parents[2] / "alembic" / "versions" / "add_organizations.py"


def _load(ops):
    spec = importlib.util.spec_from_file_location("add_organizations_qa1016", MIG)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.op = ops
    return mod


def test_add_organizations_roundtrip_on_sqlite(tmp_path):
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'm.db'}")
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(255))")
        mod = _load(Operations(MigrationContext.configure(conn)))
        mod.upgrade()
        insp = sa.inspect(conn)
        assert {"organizations", "organization_members"} <= set(insp.get_table_names())
        assert "organization_id" in {c["name"] for c in insp.get_columns("users")}
        assert any(fk["referred_table"] == "organizations" for fk in insp.get_foreign_keys("users"))
        mod.downgrade()
        insp = sa.inspect(conn)
        assert "organizations" not in insp.get_table_names()
        assert "organization_id" not in {c["name"] for c in insp.get_columns("users")}
