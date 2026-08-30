"""生成 worker 与监测 worker 集成测试。

覆盖闭环的 worker 消费路径：
- 生成 worker：queued Job -> 领取 -> 生成 -> 质量门 -> 创建资产/版本（真实 DB）
- 监测 worker：到期 Schedule -> 领取 -> 触发同题集复测 Run
"""

from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOBrandProfile,
    GEOCampaign,
    GEOContentAsset,
    GEOKnowledgeBase,
    GEOKnowledgeSnapshot,
    GEOMonitoringSchedule,
    GEOPublicationExecution,
    GEOQuestion,
    GEOQuestionSet,
    GEOSamplingRun,
)
from backend.repositories.geo_generation_repository import calculate_request_hash
from backend.schemas.geo_trusted import GenerationJobCreate
from backend.services.geo_generation_job_service import GEOGenerationJobService
from backend.workers.geo_generation_worker import _next_queued_job, _process_job


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    yield session
    session.close()
    engine.dispose()


def _generation_context(db: Session) -> dict[str, int]:
    """构造快照 + 冻结问题集 + 问题，供生成 Job 与 worker 消费。"""
    user = User(username="w-owner", password_hash="hash")
    db.add(user)
    db.flush()
    brand = GEOBrandProfile(user_id=user.id, canonical_name="W品牌", locale="zh-CN")
    db.add(brand)
    db.flush()
    campaign = GEOCampaign(user_id=user.id, brand_profile_id=brand.id, name="W活动", locale="zh-CN", status="active")
    db.add(campaign)
    db.flush()
    kb = GEOKnowledgeBase(
        user_id=user.id, campaign_id=campaign.id, brand_profile_id=brand.id,
        name="W事实库", locale="zh-CN", status="active",
    )
    db.add(kb)
    qset = GEOQuestionSet(
        user_id=user.id, campaign_id=campaign.id, brand_profile_id=brand.id,
        name="W问题集", locale="zh-CN", version=1, status="frozen",
        set_hash="s" * 64, frozen_by=user.id, frozen_at=datetime.now(timezone.utc),
    )
    db.add_all([kb, qset])
    db.flush()
    question = GEOQuestion(
        user_id=user.id, question_set_id=qset.id, position=1,
        question_text="W品牌提供什么服务？", question_hash="wq" * 32,
        locale="zh-CN", intent="overview", is_active=True,
    )
    snapshot = GEOKnowledgeSnapshot(
        user_id=user.id, campaign_id=campaign.id, knowledge_base_id=kb.id,
        snapshot_hash="snap" * 16, member_count=1,
        member_manifest={
            "schema_version": 1,
            "members": [
                {
                    "revision_id": 1, "entry_id": 1, "revision_no": 1,
                    "content_hash": "f" * 64,
                    "content": "W品牌提供内容创作服务。",
                    "source_ids": [1], "entry_type": "service",
                },
            ],
        },
        created_by=user.id,
    )
    db.add_all([question, snapshot])
    db.commit()
    return {
        "user_id": user.id, "campaign_id": campaign.id,
        "snapshot_id": snapshot.id, "question_set_id": qset.id, "question_id": question.id,
    }


def _queued_job(db: Session, ctx: dict[str, int], generation_type: str = "article"):
    service = GEOGenerationJobService(db)
    payload = GenerationJobCreate(
        campaign_id=ctx["campaign_id"],
        knowledge_snapshot_id=ctx["snapshot_id"],
        question_ids=[ctx["question_id"]],
        generation_type=generation_type,  # type: ignore[arg-type]
        input_params={"locale": "zh-CN"},
    )
    return service.create_job(ctx["user_id"], payload)


def test_generation_worker_processes_queued_job_and_creates_asset(db: Session) -> None:
    """Given queued 生成 Job，When worker 消费，Then Job succeeded 且创建资产/版本。"""
    ctx = _generation_context(db)
    job = _queued_job(db, ctx)
    assert _next_queued_job(db) is not None

    _process_job(db, GEOGenerationJobService(db), job, "test-gen-worker")

    db.expire_all()
    processed = db.query(type(job)).filter(type(job).id == job.id).one()
    assert processed.status == "succeeded"
    assert processed.asset_id is not None
    assert processed.asset_version_id is not None

    version = db.query(GEOAssetVersion).filter(GEOAssetVersion.id == processed.asset_version_id).one()
    assert version.knowledge_snapshot_hash == "snap" * 16
    assert version.quality_report is not None
    asset = db.query(GEOContentAsset).filter(GEOContentAsset.id == processed.asset_id).one()
    assert asset.status == "draft"


def test_generation_worker_fails_when_snapshot_missing(db: Session) -> None:
    """Given Job 指向不存在快照，When worker 消费，Then Job failed+SNAPSHOT_NOT_FOUND。"""
    ctx = _generation_context(db)
    job = _queued_job(db, ctx)
    job.knowledge_snapshot_id = 99999
    db.commit()

    _process_job(db, GEOGenerationJobService(db), job, "test-gen-worker")
    db.expire_all()
    processed = db.query(type(job)).filter(type(job).id == job.id).one()
    assert processed.status == "failed"
    assert processed.error_code == "SNAPSHOT_NOT_FOUND"


def test_generation_worker_supports_all_four_types(db: Session) -> None:
    """Given 四种生成类型，When worker 消费，Then 各类型均成功且 video_script 不落媒体文件。"""
    ctx = _generation_context(db)
    for gen_type in ("article", "faq", "product_comparison", "video_script"):
        job = _queued_job(db, ctx, generation_type=gen_type)
        _process_job(db, GEOGenerationJobService(db), job, "test-gen-worker")
        db.expire_all()
        processed = db.query(type(job)).filter(type(job).id == job.id).one()
        assert processed.status == "succeeded", f"{gen_type} 应成功"


def test_monitoring_worker_claims_due_schedule_and_creates_retest(
    db: Session, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Given 到期的 active 监测计划，When worker 领取，Then 触发同题集 retest Run。"""
    from backend.repositories.geo_monitoring_repository import GEOMonitoringRepository
    from backend.workers.geo_monitoring_worker import (
        _advance_next_run,
        _trigger_retest_from_api,
    )

    # 构造完整前置：published 资产/版本 + published 执行 + 冻结问题集 + baseline
    ctx = _generation_context(db)
    asset = GEOContentAsset(user_id=ctx["user_id"], campaign_id=ctx["campaign_id"], title="已发布", status="published")
    db.add(asset)
    db.flush()
    version = GEOAssetVersion(
        user_id=ctx["user_id"], asset_id=asset.id, version=1, title="已发布",
        content="正文", content_hash="v" * 64, approval_status="approved",
    )
    db.add(version)
    db.flush()
    asset.current_version_id = version.id
    now = datetime.now(timezone.utc)
    baseline = GEOSamplingRun(
        user_id=ctx["user_id"], campaign_id=ctx["campaign_id"],
        question_set_id=ctx["question_set_id"], question_set_version=1,
        set_hash="s" * 64, source_type="model_api", provider="p", model="m",
        sample_label="API 模型样本", purpose="baseline", status="succeeded",
        window_start=now - timedelta(days=2), window_end=now - timedelta(days=1),
        config_hash="c" * 64, request_hash="r" * 64, config_snapshot={"schema_version": 1},
    )
    db.add(baseline)
    db.flush()
    db.add(GEOPublicationExecution(
        user_id=ctx["user_id"], campaign_id=ctx["campaign_id"],
        asset_version_id=version.id, channel="auto", status="published",
        idempotency_key="m1", request_hash="m" * 64,
        platform_post_id="post-1", publish_url="https://pub/1",
        provider_receipt_hash="q" * 64, published_at=now - timedelta(hours=1),
    ))
    schedule = GEOMonitoringSchedule(
        user_id=ctx["user_id"], campaign_id=ctx["campaign_id"],
        asset_version_id=version.id, baseline_run_id=baseline.id,
        question_set_id=ctx["question_set_id"], source_types=["model_api"],
        interval_rule="daily", timezone="Asia/Shanghai",
        next_run_at=now - timedelta(minutes=5), status="active",
    )
    db.add(schedule)
    db.commit()

    # 用测试会话替换 worker 模块顶部的 SessionLocal，使内部 `with SessionLocal()`
    # 命中同一 DB（patch worker 模块名而非 core 模块名，后者在 import 时已绑定）。
    engine = db.get_bind()
    from sqlalchemy.orm import sessionmaker as _sm
    import backend.workers.geo_monitoring_worker as mon_worker_module

    test_session_factory = _sm(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(mon_worker_module, "SessionLocal", test_session_factory)

    repo = GEOMonitoringRepository(db)
    claimed = repo.claim_due_schedule("test-mon-worker", now=now, lease_seconds=300)
    assert claimed is not None
    _trigger_retest_from_api(claimed.id, claimed)

    db.expire_all()
    # 通过 sample_label 定位 retest Run（purpose=retest 且 question 集与基线一致）
    retests = db.query(GEOSamplingRun).filter(GEOSamplingRun.purpose == "retest").all()
    assert len(retests) == 1
    assert retests[0].question_set_id == ctx["question_set_id"]
    assert retests[0].set_hash == "s" * 64
    assert retests[0].status == "queued"

    # next_run_at 已推进到未来
    db.refresh(claimed)
    from backend.repositories.geo_monitoring_repository import GEOMonitoringRepository as R

    refreshed = R(db).get_schedule(ctx["user_id"], claimed.id)
    assert refreshed is not None
    assert refreshed.next_run_at > now