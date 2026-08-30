from pathlib import Path

from alembic import command
from alembic.config import Config
from pytest import MonkeyPatch
from sqlalchemy import create_engine, inspect


EXPECTED_TABLES = (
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
    "geo_report_jobs",
)


def test_geo_trusted_migration_creates_all_tables(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    database_url = f"sqlite:///{tmp_path / 'geo_trusted.db'}"
    monkeypatch.setenv("DATABASE_TYPE", "sqlite")
    monkeypatch.setenv("DATABASE_URL", database_url)

    alembic_config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    command.upgrade(alembic_config, "head")

    engine = create_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert set(EXPECTED_TABLES).issubset(tables)
    finally:
        engine.dispose()


def test_geo_trusted_migration_is_reversible(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    database_url = f"sqlite:///{tmp_path / 'geo_trusted.db'}"
    monkeypatch.setenv("DATABASE_TYPE", "sqlite")
    monkeypatch.setenv("DATABASE_URL", database_url)

    alembic_config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    command.upgrade(alembic_config, "head")

    command.downgrade(alembic_config, "add_event_tracking_tables")

    engine = create_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert not set(EXPECTED_TABLES).intersection(tables)
    finally:
        engine.dispose()


def test_geo_trusted_migration_can_be_reapplied(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    database_url = f"sqlite:///{tmp_path / 'geo_trusted.db'}"
    monkeypatch.setenv("DATABASE_TYPE", "sqlite")
    monkeypatch.setenv("DATABASE_URL", database_url)

    alembic_config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    command.upgrade(alembic_config, "head")
    command.stamp(alembic_config, "add_event_tracking_tables")

    command.upgrade(alembic_config, "head")

    engine = create_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert set(EXPECTED_TABLES).issubset(tables)
    finally:
        engine.dispose()
