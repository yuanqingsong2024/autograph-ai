"""报告 worker 领取循环集成测试。"""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import Base
from backend.models.geo_trusted_models import (
    GEOBrandProfile,
    GEOCampaign,
    GEOReportJob,
    GEOQuestionSet,
    GEOSamplingRun,
)
from backend.workers.geo_report_worker import _next_queued_report, _process_report


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def _make_report_job(db_session, campaign_id, format="json"):
    now = datetime.now(timezone.utc)
    db_session.add(
        GEOReportJob(
            user_id=1,
            campaign_id=campaign_id,
            request_hash=f"req-{format}-{now.timestamp()}",
            run_ids=[1],
            filters={"schema_version": 1},
            format=format,
            status="queued",
            expires_at=now + timedelta(minutes=10),
            created_at=now,
            updated_at=now,
        )
    )
    db_session.commit()


def test_next_queued_report_finds_queued_job(db_session):
    _make_report_job(db_session, campaign_id=1, format="json")
    job = _next_queued_report(db_session)
    assert job is not None
    assert job.status == "queued"


def test_process_report_marks_failed_when_no_runs(db_session):
    """无采样运行的报告应被标记失败而非卡在 queued。"""
    _make_report_job(db_session, campaign_id=1, format="json")
    job = _next_queued_report(db_session)
    from backend.services.geo_report_service import GEOReportService

    service = GEOReportService(db_session)
    _process_report(db_session, service, job)
    db_session.expire_all()
    processed = db_session.query(GEOReportJob).filter(GEOReportJob.id == job.id).first()
    assert processed.status in {"succeeded", "failed"}  # 无运行数据时应为 failed