"""QA-1016 BUG-001 回归（AG-04/AG-05）：Agent/热点仓库必须使用配置的 SQLite 路径。"""
from pathlib import Path

from backend.services.agent.session_service import SessionService
from backend.services.agent.confirmation_service import ConfirmationService
from backend.repositories.trending_repository import TrendingRepository

BACKEND = Path(__file__).resolve().parents[2]


def test_services_follow_sqlite_database_file(monkeypatch, tmp_path):
    from backend.tests.agent_db import is_postgres_mode
    if is_postgres_mode():
        import pytest
        pytest.skip("PG 模式下服务走应用引擎，db_path 为 None")
    db = str(tmp_path / "cfg.db")
    monkeypatch.setenv("SQLITE_DATABASE_FILE", db)
    assert SessionService().db_path == db
    assert ConfirmationService().db_path == db
    assert TrendingRepository().db_path == db


def test_explicit_db_path_still_wins(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DATABASE_FILE", str(tmp_path / "cfg.db"))
    assert SessionService(db_path="x.db").db_path == "x.db"


def test_no_hardcoded_dev_machine_path_in_runtime_code():
    offenders = []
    for p in BACKEND.rglob("*.py"):
        rel = p.relative_to(BACKEND).as_posix()
        if rel.startswith(("tests/", "venv", "scripts/")) or rel.startswith("verify_"):
            continue
        if "/Volumes/software" in p.read_text(encoding="utf-8", errors="ignore"):
            offenders.append(rel)
    assert offenders == []
