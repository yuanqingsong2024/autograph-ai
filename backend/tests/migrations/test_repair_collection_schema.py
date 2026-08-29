from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


MIGRATION = Path(__file__).parents[2] / "alembic" / "versions" / "2026_08_28_repair_collection_schema.py"


def _module():
    spec = spec_from_file_location("repair_collection_schema", MIGRATION)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(connection, direction="upgrade"):
    context = MigrationContext.configure(connection)
    with Operations.context(context):
        module = _module()
        getattr(module, direction)()


def test_upgrade_creates_missing_tables_indexes_and_no_rows():
    engine = sa.create_engine("sqlite://")
    with engine.begin() as connection:
        sa.Table("users", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True)).create(connection)
        _run(connection)
        inspector = sa.inspect(connection)
        for table in ("user_configs", "data_collection_api_configs", "temp_collection_results"):
            assert table in inspector.get_table_names()
            assert inspector.get_indexes(table)
            assert connection.execute(sa.text(f"SELECT COUNT(*) FROM {table}")).scalar_one() == 0


def test_upgrade_is_idempotent_and_preserves_existing_rows():
    engine = sa.create_engine("sqlite://")
    with engine.begin() as connection:
        sa.Table("users", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True)).create(connection)
        _run(connection)
        connection.execute(sa.text("INSERT INTO user_configs (config_key, config_value) VALUES ('custom', 'kept')"))
        _run(connection)
        assert connection.execute(sa.text("SELECT config_value FROM user_configs WHERE config_key='custom'")).scalar_one() == "kept"
        assert len(sa.inspect(connection).get_indexes("temp_collection_results")) == 4


def test_upgrade_repairs_only_missing_table_without_touching_existing_schema():
    engine = sa.create_engine("sqlite://")
    with engine.begin() as connection:
        sa.Table("users", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True)).create(connection)
        connection.execute(sa.text("CREATE TABLE user_configs (id INTEGER PRIMARY KEY, config_key VARCHAR(100) NOT NULL)"))
        connection.execute(sa.text("INSERT INTO user_configs (config_key) VALUES ('existing')"))
        _run(connection)
        assert connection.execute(sa.text("SELECT COUNT(*) FROM user_configs")).scalar_one() == 1
        assert {"data_collection_api_configs", "temp_collection_results"}.issubset(sa.inspect(connection).get_table_names())
