import os
from pathlib import Path
from unittest.mock import patch

import pytest

from backend import run_migrations


def test_run_migrations_calls_alembic_and_restores_working_directory():
    original = os.getcwd()
    with patch.object(run_migrations.command, "upgrade") as upgrade:
        run_migrations.run_migrations()
    assert os.getcwd() == original
    config, revision = upgrade.call_args.args
    assert revision == "head"
    assert upgrade.call_args.kwargs == {"sql": False}
    assert Path(config.config_file_name).name == "alembic.ini"


def test_run_migrations_dry_run_generates_sql_without_applying_changes():
    with patch.object(run_migrations.command, "upgrade") as upgrade:
        run_migrations.run_migrations(dry_run=True)
    assert upgrade.call_args.args[1] == "head"
    assert upgrade.call_args.kwargs == {"sql": True}


def test_run_migrations_accepts_database_url_from_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:////tmp/test-migrations.db")
    with patch.object(run_migrations.command, "upgrade") as upgrade:
        run_migrations.run_migrations()
    config = upgrade.call_args.args[0]
    assert config.get_main_option("sqlalchemy.url") == "sqlite:////tmp/test-migrations.db"


def test_run_migrations_builds_postgresql_url_from_environment(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_TYPE", "POSTGRESQL")
    monkeypatch.setenv("PG_HOST", "db.example")
    monkeypatch.setenv("PG_PORT", "5433")
    monkeypatch.setenv("PG_USER", "app")
    monkeypatch.setenv("PG_PASSWORD", "secret")
    monkeypatch.setenv("PG_DATABASE", "appdb")
    with patch.object(run_migrations.command, "upgrade") as upgrade:
        run_migrations.run_migrations()
    config = upgrade.call_args.args[0]
    assert config.get_main_option("sqlalchemy.url") == "postgresql://app:secret@db.example:5433/appdb"


def test_run_migrations_restores_working_directory_when_alembic_fails():
    original = os.getcwd()
    with patch.object(run_migrations.command, "upgrade", side_effect=RuntimeError("migration failed")):
        with pytest.raises(RuntimeError, match="migration failed"):
            run_migrations.run_migrations()
    assert os.getcwd() == original
