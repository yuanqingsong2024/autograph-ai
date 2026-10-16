"""QA R5 BUG-029：grade 可写 'poor'；写库失败抛错而非静默返回 None。"""
import pytest

from backend.core.database import SessionLocal
from backend.services.citability_history_service import CitabilityHistoryService, CitabilityHistoryError


def _ensure_user(db):
    from sqlalchemy import text
    if db.bind.dialect.name == "postgresql":
        db.execute(text("INSERT INTO users (id, username, email, password_hash, created_at, updated_at) "
                        "VALUES (1, 'r5_u1', 'r5_u1@example.com', 'x', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
                        "ON CONFLICT DO NOTHING"))
        db.commit()


def _kw(**over):
    kw = dict(input_type="text", url=None, label="R5-grade", score=12.0, grade="poor",
              breakdown={}, suggestions=[], word_count=10, content="hello")
    kw.update(over)
    return kw


def test_word_grade_persists():
    db = SessionLocal()
    try:
        _ensure_user(db)
        run_id = CitabilityHistoryService(db, 1).record_run(**_kw())
        assert isinstance(run_id, int)
    finally:
        db.close()


def test_write_failure_raises():
    db = SessionLocal()
    try:
        with pytest.raises(CitabilityHistoryError):
            CitabilityHistoryService(db, 1).record_run(**_kw(input_type=None))  # NOT NULL 违反
    finally:
        db.close()
