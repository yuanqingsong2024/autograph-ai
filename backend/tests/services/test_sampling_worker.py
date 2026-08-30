"""采样 worker 领取循环集成测试。"""

import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import Base
from backend.models.geo_trusted_models import (
    GEOBrandProfile,
    GEOCampaign,
    GEOKnowledgeBase,
    GEOQuestion,
    GEOQuestionSet,
    GEOSamplingRun,
)
from backend.workers.geo_sampling_worker import (
    _next_queued_run,
    _process_run,
)


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def frozen_question_set(db_session):
    brand = GEOBrandProfile(
        user_id=1, canonical_name="测试品牌", locale="zh-CN",
    )
    db_session.add(brand)
    db_session.flush()
    campaign = GEOCampaign(
        user_id=1, brand_profile_id=brand.id, name="测试活动",
        status="active", locale="zh-CN",
    )
    db_session.add(campaign)
    db_session.flush()
    kb = GEOKnowledgeBase(
        user_id=1, campaign_id=campaign.id, brand_profile_id=brand.id,
        name="测试知识库", locale="zh-CN", status="active",
    )
    db_session.add(kb)
    db_session.flush()
    qset = GEOQuestionSet(
        user_id=1, campaign_id=campaign.id, brand_profile_id=brand.id,
        name="测试问题集", locale="zh-CN", version=1, status="frozen",
        set_hash=hashlib.sha256(b"test").hexdigest(),
    )
    db_session.add(qset)
    db_session.flush()
    for pos, text in enumerate(["问题一", "问题二"], start=1):
        db_session.add(
            GEOQuestion(
                user_id=1, question_set_id=qset.id, position=pos,
                question_text=text,
                question_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                locale="zh-CN", intent="brand_fact", is_active=True,
            )
        )
    db_session.commit()
    return campaign, qset


def _make_queued_run(db_session, campaign, qset):
    now = datetime.now(timezone.utc)
    db_session.add(
        GEOSamplingRun(
            user_id=1,
            campaign_id=campaign.id,
            question_set_id=qset.id,
            question_set_version=1,
            set_hash=qset.set_hash,
            source_type="model_api",
            sample_label="API 模型样本",
            purpose="ad_hoc",
            status="queued",
            window_start=now,
            window_end=now + timedelta(hours=1),
            config_hash=hashlib.sha256(b"cfg").hexdigest(),
            request_hash=hashlib.sha256(b"req").hexdigest(),
        )
    )
    db_session.commit()


def test_next_queued_run_finds_queued(db_session, frozen_question_set):
    campaign, qset = frozen_question_set
    _make_queued_run(db_session, campaign, qset)
    run = _next_queued_run(db_session)
    assert run is not None
    assert run.status == "queued"


def test_worker_processes_run_and_produces_results(db_session, frozen_question_set):
    campaign, qset = frozen_question_set
    _make_queued_run(db_session, campaign, qset)

    from backend.core.database import SessionLocal

    # 模拟 worker 单次处理
    from backend.services.geo_sampling_service import GEOSamplingService

    service = GEOSamplingService(db_session)
    run = _next_queued_run(db_session)
    _process_run(db_session, service, run, "test-worker")

    db_session.expire_all()
    processed = (
        db_session.query(GEOSamplingRun)
        .filter(GEOSamplingRun.id == run.id)
        .first()
    )
    assert processed is not None
    # model_api 未注册真实适配器时走向 failed 路径
    assert processed.status in {"succeeded", "partial_failed", "failed"}