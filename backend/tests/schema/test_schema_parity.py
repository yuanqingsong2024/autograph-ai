"""QA R5 BUG-030：全新 alembic 库必须包含 (1) 原始 SQL 引用的表/列；(2) ORM 模型的全部表/列。

SQLite 模式：在临时文件上跑 alembic upgrade head；PG 模式（AG_TEST_DATABASE_URL）：检查已迁移的测试库。
"""
import os

import pytest
import sqlalchemy as sa

from backend.tests.schema.sql_refs import extract_refs, missing_against

BACKEND = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="module")
def fresh_inspector(tmp_path_factory):
    if os.environ.get("DATABASE_TYPE", "").lower() == "postgresql":
        eng = sa.create_engine(os.environ["DATABASE_URL"])
        yield sa.inspect(eng)
        eng.dispose()
        return
    from alembic import command
    from alembic.config import Config
    db = tmp_path_factory.mktemp("fresh") / "fresh.db"
    old = os.environ.get("SQLITE_DATABASE_FILE")
    os.environ["SQLITE_DATABASE_FILE"] = str(db)
    try:
        cfg = Config(os.path.join(BACKEND, "alembic.ini"))
        cfg.set_main_option("script_location", os.path.join(BACKEND, "alembic"))
        command.upgrade(cfg, "head")
    finally:
        if old is None:
            os.environ.pop("SQLITE_DATABASE_FILE", None)
        else:
            os.environ["SQLITE_DATABASE_FILE"] = old
    eng = sa.create_engine(f"sqlite:///{db}")
    yield sa.inspect(eng)
    eng.dispose()


def test_extractor_is_not_vacuous():
    refs = extract_refs()
    assert len(refs) >= 30
    assert {"generated_contents", "notifications", "content_versions", "users"} <= set(refs)
    assert {"priority", "extra_data"} <= refs["notifications"]["cols"]


def test_raw_sql_refs_exist_in_fresh_db(fresh_inspector):
    missing_tables, missing_cols = missing_against(fresh_inspector)
    assert not missing_tables, f"原始 SQL 引用但迁移未创建的表: {missing_tables}"
    assert not missing_cols, f"原始 SQL 引用但迁移未创建的列: {missing_cols}"


def test_models_match_migrations(fresh_inspector):
    from backend.models.db_models import Base
    import backend.models as models_pkg
    import importlib
    import pkgutil
    for m in pkgutil.iter_modules(models_pkg.__path__):
        try:
            importlib.import_module(f"backend.models.{m.name}")
        except Exception:
            pass
    tables = set(fresh_inspector.get_table_names())
    missing_tables = sorted(t for t in Base.metadata.tables if t not in tables)
    missing_cols = []
    for name, table in Base.metadata.tables.items():
        if name not in tables:
            continue
        have = {c["name"] for c in fresh_inspector.get_columns(name)}
        missing_cols += [f"{name}.{c.name}" for c in table.columns if c.name not in have]
    assert not missing_tables, f"模型有、迁移未建的表: {missing_tables}"
    assert not missing_cols, f"模型有、迁移未建的列: {missing_cols}"
