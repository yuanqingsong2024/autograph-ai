import pytest

from backend import main


@pytest.mark.parametrize("environment", ["development", "testing"])
def test_skips_migration_validation_outside_production(environment, monkeypatch):
    monkeypatch.setattr(main, "_migration_validation_environment", lambda: environment)
    checker = pytest.MonkeyPatch()
    checker.setattr(main, "_read_alembic_state", lambda: (_ for _ in ()).throw(AssertionError("must skip")))
    try:
        assert main.validate_production_migrations() is None
    finally:
        checker.undo()


def test_accepts_single_current_head_in_production(monkeypatch):
    monkeypatch.setattr(main, "_migration_validation_environment", lambda: "production")
    monkeypatch.setattr(main, "_read_alembic_state", lambda: ({"revision"}, {"revision"}))
    assert main.validate_production_migrations() is None


@pytest.mark.parametrize(
    ("state", "message"),
    [
        ((set(), {"head"}), "current revision is missing"),
        (({"old"}, {"head"}), "not at Alembic head"),
        (({"head"}, {"head", "other"}), "multiple Alembic heads"),
    ],
)
def test_rejects_invalid_production_migration_state(monkeypatch, state, message):
    monkeypatch.setattr(main, "_migration_validation_environment", lambda: "production")
    monkeypatch.setattr(main, "_read_alembic_state", lambda: state)
    with pytest.raises(main.MigrationStartupError, match=message):
        main.validate_production_migrations()


def test_wraps_migration_state_read_failure(monkeypatch):
    monkeypatch.setattr(main, "_migration_validation_environment", lambda: "production")
    monkeypatch.setattr(main, "_read_alembic_state", lambda: (_ for _ in ()).throw(RuntimeError("db unavailable")))
    with pytest.raises(main.MigrationStartupError, match="unable to read Alembic migration state"):
        main.validate_production_migrations()
