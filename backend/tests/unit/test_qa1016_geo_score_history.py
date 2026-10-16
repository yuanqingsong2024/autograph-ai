"""QA-1016 BUG-006 回归（GEO-02）：/geo-score/history 无参数能列出、带 content_hash 不 500。"""
import asyncio

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import GeoCitabilityRun
from backend.services.citability_history_service import CitabilityHistoryService
from backend.routers import geo_score


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    GeoCitabilityRun.__table__.create(engine)
    s = sessionmaker(bind=engine)()
    svc = CitabilityHistoryService(s, 7)
    for i, text in enumerate(["正文一，足够长的内容。", "正文二，另一段内容。"]):
        svc.record_run(input_type="text", url=None, label=f"L{i}", score=40 + i, grade="D",
                       breakdown={"answerBlock": {"score": 10}}, suggestions=[{"title": "t"}],
                       word_count=10, content=text)
    yield s
    s.close()


def _call(db, **kw):
    params = dict(content_hash=None, url=None, label=None, limit=20)
    params.update(kw)
    return asyncio.run(geo_score.list_history(current_user={"id": 7}, db=db, **params))


def test_history_without_filters_lists_user_runs(db):
    data = _call(db)["data"]
    assert data["total"] == 2
    assert len(data["items"]) == 2 and data["items"] == data["runs"]


def test_history_by_content_hash_returns_match(db):
    h = CitabilityHistoryService(db, 7).compute_content_hash("正文一，足够长的内容。")
    data = _call(db, content_hash=h)["data"]
    assert data["total"] == 1
    assert data["items"][0]["label"] == "L0"


def test_history_is_scoped_to_user(db):
    data = asyncio.run(geo_score.list_history(content_hash=None, url=None, label=None, limit=20,
                                              current_user={"id": 999}, db=db))["data"]
    assert data["total"] == 0
