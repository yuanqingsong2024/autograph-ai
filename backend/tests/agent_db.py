"""Agent 测试用的隔离 SQLite 库（QA-1016 BUG-001）。

旧测试默认连开发机绝对路径 /Volumes/.../autograph_ai.db，只在该机器上能跑。
这里按仓库里的 Agent 迁移在临时目录建库，并通过 SQLITE_DATABASE_FILE 指给服务。
"""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"
AGENT_MIGRATIONS = [
    "2026_10_14_add_agent_chat_tables.py",
    "2026_10_14_add_agent_confirmations.py",
    "2026_10_15_extend_agent_confirmations.py",
    "2026_10_15_extend_agent_audit.py",
]


def create_agent_db(db_file: Path, extra_sql=(), model_tables=("brand_profiles", "generated_contents", "citation_tracks")):
    engine = sa.create_engine(f"sqlite:///{db_file}")
    with engine.begin() as conn:
        ops = Operations(MigrationContext.configure(conn))
        for name in AGENT_MIGRATIONS:
            spec = importlib.util.spec_from_file_location(f"qa1016_{name[:-3]}", VERSIONS / name)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.op = ops
            mod.upgrade()
        if model_tables:
            from backend.models.db_models import Base
            for t in model_tables:
                if t in Base.metadata.tables:
                    Base.metadata.tables[t].create(conn, checkfirst=True)
        for stmt in extra_sql:
            conn.exec_driver_sql(stmt)
    engine.dispose()
    return db_file


def is_postgres_mode() -> bool:
    import os
    return os.environ.get("DATABASE_TYPE", "").lower() == "postgresql"


def seed_pg_users(max_id: int = 1000):
    """QA R4: PG 模式下 Agent 服务走应用引擎（含 users 外键），预置 id 1..max_id 的测试用户。"""
    from backend.core.compat_db import get_app_engine
    with get_app_engine().begin() as conn:
        conn.execute(sa.text(
            "INSERT INTO users (id, username, email, password_hash, created_at, updated_at) "
            "SELECT g, 'agent_test_' || g, 'agent_test_' || g || '@example.com', 'x', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP "
            "FROM generate_series(1, :n) AS g ON CONFLICT DO NOTHING"
        ), {"n": max_id})
        conn.execute(sa.text("SELECT setval('users_id_seq', GREATEST((SELECT MAX(id) FROM users), 1))"))


def connect_test_db():
    """测试里直接写库：PG 模式走应用引擎，SQLite 模式走 SQLITE_DATABASE_FILE。"""
    from backend.core import compat_db
    return compat_db.connect(compat_db.resolve_db_path())
