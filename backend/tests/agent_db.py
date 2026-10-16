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


def create_agent_db(db_file: Path, extra_sql=(), model_tables=("brand_profiles", "generated_content", "citation_tracks")):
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
