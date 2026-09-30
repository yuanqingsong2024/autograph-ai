"""
品牌档案迁移测试

由于 add_organizations 迁移使用了 SQLite 不支持的 ALTER TABLE ADD CONSTRAINT，
SQLite 无法升级到 head（add_brand_profiles_v1）。因此：
- 迁移链正确性：用 Alembic ScriptDirectory 验证 revision 链到唯一 head。
- 表结构正确性：用 SQLAlchemy models 在临时 SQLite 上 create_all 验证两表结构。
- 完整 PG 链由 CI postgres-migrations job 覆盖（同 add_organizations 待遇）。
"""
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect


@pytest.fixture
def alembic_config():
    return Config(str(Path(__file__).parents[2] / "alembic.ini"))


def test_brand_profile_migration_chains_to_single_head(alembic_config):
    """迁移文件正确链到唯一 head。"""
    script = ScriptDirectory.from_config(alembic_config)
    heads = script.get_heads()
    # 只断言 heads 长度为 1，不写死具体名称（F1 新增 eeat_checklists 迁移）
    assert len(heads) == 1, f"Expected single head, got: {heads}"
    revs = {r.revision: r.down_revision for r in script.walk_revisions()}
    # 验证链完整性（包含 F1 新增的 add_geo_eeat_checklists_v1）
    assert "add_geo_eeat_checklists_v1" in revs, "F1 migration missing from chain"
    assert "add_share_audit_tables_v1" in revs, "Base migration missing from chain"


def test_brand_profile_tables_created_by_create_all(tmp_path):
    """dev/test 路径（SQLAlchemy create_all）正确创建两表。"""
    from backend.models.db_models import Base, BrandProfile, BrandProfileVersion

    assert BrandProfile.__tablename__ == "brand_profiles"
    assert BrandProfileVersion.__tablename__ == "brand_profile_versions"

    engine = create_engine(f"sqlite:///{tmp_path / 'bp_test.db'}")
    try:
        Base.metadata.create_all(bind=engine)
        tables = set(inspect(engine).get_table_names())
        assert "brand_profiles" in tables
        assert "brand_profile_versions" in tables

        columns = {c["name"] for c in inspect(engine).get_columns("brand_profile_versions")}
        expected = {
            "profile_id", "version_no", "change_note", "one_liner", "what_it_does",
            "category", "business_model", "target_audience", "personas", "pain_points",
            "competitors", "differentiators", "objections", "customer_language",
            "brand_voice", "proof_points", "goals", "created_at",
        }
        assert expected <= columns
    finally:
        engine.dispose()


def test_brand_profile_full_chain_requires_postgres():
    """完整迁移链（含 add_organizations 与品牌档案）需 PostgreSQL。"""
    pytest.skip("需要在 PostgreSQL 上运行，参见 CI postgres-migrations job")