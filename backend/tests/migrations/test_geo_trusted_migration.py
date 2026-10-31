"""
GEO Trusted 迁移测试

注意：这些测试验证 GEO 表的创建。由于 add_organizations 迁移
使用了 SQLite 不支持的 ALTER TABLE ADD CONSTRAINT，这些测试
只验证到 add_event_tracking_tables（不包含需要 PostgreSQL 的迁移）。

完整的迁移测试（包括 add_organizations）需要在 PostgreSQL 上运行，
参见 .github/workflows/ci.yml 中的 postgres-migrations job。
"""
import os
import pytest
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


# GEO 表（在 bd5a042d4d5c 迁移中创建）
GEO_TABLES = (
    "geo_brand_profiles",
    "geo_campaigns",
    "geo_knowledge_bases",
    "geo_knowledge_entries",
    "geo_knowledge_revisions",
    "geo_evidence_attachments",
    "geo_knowledge_sources",
    "geo_knowledge_revision_sources",
    "geo_knowledge_snapshots",
    "geo_question_sets",
    "geo_questions",
    "geo_sampling_runs",
    "geo_sampling_results",
    "geo_generation_jobs",
    "geo_content_assets",
    "geo_asset_versions",
    "geo_publication_executions",
    "geo_monitoring_schedules",
    "geo_audit_logs",
    "geo_browser_credentials",
)

# 不包含 add_organizations 的 head（最后支持的迁移）
# bd5a042d4d5c 是创建 GEO 表的迁移，add_organizations 需要 PostgreSQL
LAST_SQLITE_COMPATIBLE_MIGRATION = "bd5a042d4d5c"


@pytest.fixture
def sqlite_db(tmp_path):
    """创建临时 SQLite 数据库"""
    db_path = tmp_path / "geo_test.db"
    database_url = f"sqlite:///{db_path}"
    
    # 设置环境变量
    original_db_type = os.environ.get("DATABASE_TYPE")
    original_db_url = os.environ.get("DATABASE_URL")
    
    os.environ["DATABASE_TYPE"] = "sqlite"
    os.environ["DATABASE_URL"] = database_url
    original_sqlite_file = os.environ.get("SQLITE_DATABASE_FILE")
    os.environ["SQLITE_DATABASE_FILE"] = str(db_path)  # alembic env.py 在 sqlite 模式下读这个
    
    yield database_url, db_path
    
    # 恢复环境变量（g202 修复泄漏：原值为 None 时必须删除，否则 DATABASE_URL 残留
    # 会污染后续测试——schema 测试新建 fresh.db 时命中 resolve_db_url 分支①
    # 「sqlite 类型 + 显式 sqlite URL ⇒ URL 优先」，把迁移导去 geo_test.db 而非 fresh.db）
    if original_db_type is not None:
        os.environ["DATABASE_TYPE"] = original_db_type
    else:
        os.environ.pop("DATABASE_TYPE", None)
    if original_db_url is not None:
        os.environ["DATABASE_URL"] = original_db_url
    else:
        os.environ.pop("DATABASE_URL", None)
    if original_sqlite_file is not None:
        os.environ["SQLITE_DATABASE_FILE"] = original_sqlite_file
    else:
        os.environ.pop("SQLITE_DATABASE_FILE", None)


def test_geo_trusted_migration_creates_all_tables(sqlite_db):
    """测试 GEO 表在 SQLite 上正确创建"""
    database_url, _ = sqlite_db
    
    alembic_config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    
    # 只升级到 SQLite 兼容的迁移
    command.upgrade(alembic_config, LAST_SQLITE_COMPATIBLE_MIGRATION)

    engine = create_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
        # 检查所有预期的 GEO 表都存在
        missing_tables = [t for t in GEO_TABLES if t not in tables]
        assert not missing_tables, f"Missing tables: {missing_tables}"
    finally:
        engine.dispose()


def test_geo_trusted_migration_is_reversible(sqlite_db):
    """测试 GEO 迁移可以回滚"""
    database_url, _ = sqlite_db
    
    alembic_config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    
    # 升级
    command.upgrade(alembic_config, LAST_SQLITE_COMPATIBLE_MIGRATION)
    
    # 回滚到初始状态
    command.downgrade(alembic_config, "initial_schema")

    engine = create_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
        # 回滚后不应该有 GEO 表
        remaining_tables = [t for t in GEO_TABLES if t in tables]
        assert not remaining_tables, f"Tables should not exist after rollback: {remaining_tables}"
    finally:
        engine.dispose()


def test_geo_trusted_migration_can_be_reapplied(sqlite_db):
    """测试 GEO 迁移可以重复应用"""
    database_url, _ = sqlite_db
    
    alembic_config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    
    # 第一次升级
    command.upgrade(alembic_config, LAST_SQLITE_COMPATIBLE_MIGRATION)
    
    # 标记为初始状态
    command.stamp(alembic_config, "initial_schema")
    
    # 第二次升级
    command.upgrade(alembic_config, LAST_SQLITE_COMPATIBLE_MIGRATION)

    engine = create_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
        # 检查所有预期的 GEO 表都存在
        missing_tables = [t for t in GEO_TABLES if t not in tables]
        assert not missing_tables, f"Missing tables after reapply: {missing_tables}"
    finally:
        engine.dispose()


def test_geo_and_organizations_requires_postgres():
    """
    完整的迁移测试（包括 add_organizations）
    
    此测试需要 PostgreSQL，在 GitHub Actions CI 中通过 
    postgres-migrations job 运行。
    """
    pytest.skip("需要在 PostgreSQL 上运行，参见 CI postgres-migrations job")
