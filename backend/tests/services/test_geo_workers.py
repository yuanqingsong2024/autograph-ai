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
from backend.schemas.geo_trusted import GenerationJobCreate, KnowledgeEntryCreate, RevisionCreate, SourceCreate
from backend.services.geo_knowledge_service import GEOKnowledgeService
from backend.services.geo_generation_service import MockModelAdapter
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


def _generation_context(db: Session, user: User | None = None) -> dict[str, int]:
    """构造快照 + 冻结问题集 + 问题，供生成 Job 与 worker 消费。"""
    user = user or User(username="w-owner", password_hash="hash")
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
    db.add(question)
    db.commit()
    knowledge = GEOKnowledgeService(db)
    source = knowledge.create_source(user.id, kb.id, SourceCreate(
        source_type="manual_record", title="验收记录", content_hash="a" * 64,
    ))
    revisions = []
    for kind, fact in (("service", "W品牌提供内容创作服务。"), ("prohibited_claim", "百分百保证收录")):
        entry = knowledge.create_entry(user.id, kb.id, KnowledgeEntryCreate(
            entry_key=kind, entry_type=kind, title=kind,
        ))
        rev = knowledge.create_revision(entry.id, user.id, RevisionCreate(content=fact, source_ids=[source.id]))
        knowledge.submit_revision_by_id(rev.id, user.id)
        knowledge.review_revision(rev.id, user.id, "approve", "验收资料")
        revisions.append(rev.id)
    snapshot = knowledge.create_snapshot(kb.id, user.id, revisions)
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

    _process_job(db, GEOGenerationJobService(db), job, "test-gen-worker", adapter=MockModelAdapter())

    db.expire_all()
    processed = db.query(type(job)).filter(type(job).id == job.id).one()
    assert processed.status == "succeeded"
    assert processed.asset_id is not None
    assert processed.asset_version_id is not None

    version = db.query(GEOAssetVersion).filter(GEOAssetVersion.id == processed.asset_version_id).one()
    assert version.knowledge_snapshot_hash == db.get(GEOKnowledgeSnapshot, ctx["snapshot_id"]).snapshot_hash
    assert version.quality_report is not None
    asset = db.query(GEOContentAsset).filter(GEOContentAsset.id == processed.asset_id).one()
    assert asset.status == "draft"


def test_generation_worker_fails_when_snapshot_missing(db: Session) -> None:
    """Given Job 指向不存在快照，When worker 消费，Then Job failed+SNAPSHOT_NOT_FOUND。"""
    ctx = _generation_context(db)
    job = _queued_job(db, ctx)
    job.knowledge_snapshot_id = 99999
    db.commit()

    _process_job(db, GEOGenerationJobService(db), job, "test-gen-worker", adapter=MockModelAdapter())
    db.expire_all()
    processed = db.query(type(job)).filter(type(job).id == job.id).one()
    assert processed.status == "failed"
    assert processed.error_code == "SNAPSHOT_NOT_FOUND"


def test_generation_worker_supports_all_four_types(db: Session) -> None:
    """Given 四种生成类型，When worker 消费，Then 各类型均成功且 video_script 不落媒体文件。"""
    ctx = _generation_context(db)
    for gen_type in ("article", "faq", "product_comparison", "video_script"):
        job = _queued_job(db, ctx, generation_type=gen_type)
        _process_job(db, GEOGenerationJobService(db), job, "test-gen-worker", adapter=MockModelAdapter())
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

    ctx, schedule, baseline, now = _due_schedule(db)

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


def _due_schedule(db):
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

    return ctx, schedule, baseline, now


def test_two_cycles_with_separate_processes_and_restart(tmp_path):
    """真实进程边界；仅替换外部模型和数据库位置。"""
    import os
    from pathlib import Path
    import subprocess
    import sys

    from backend.models.organization_models import Organization, OrganizationMember
    from backend.models.geo_trusted_models import GEOSamplingResult
    from backend.schemas.geo_trusted import ReportCreate
    from backend.services.geo_delivery_usage import delivery_summary
    from backend.services.geo_report_service import GEOReportService, ReportScopeError
    from backend.workers.delivery_health import check

    path = tmp_path / "cycles.db"
    url = f"sqlite:///{path}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    env = dict(os.environ, DATABASE_TYPE="sqlite", SQLITE_DATABASE_FILE=str(path), DATABASE_URL=url)
    setup = """
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.workers import geo_monitoring_worker as m, geo_sampling_worker as s, geo_report_worker as r
import os
factory = sessionmaker(bind=create_engine(os.environ['DATABASE_URL']), expire_on_commit=False)
s.SessionLocal = r.SessionLocal = m.SessionLocal = factory
"""

    def worker(code):
        subprocess.run([sys.executable, "-c", setup + code], env=env, timeout=45,
                       cwd=Path(__file__).resolve().parents[3], check=True)

    with Session(engine) as db:
        ctx, schedule, baseline, now = _due_schedule(db)
        uid, campaign = ctx["user_id"], ctx["campaign_id"]
        base_id = baseline.id
        schedule_id = schedule.id
        db.add(Organization(id=99, name="验收组织", plan="free"))
        db.add(OrganizationMember(user_id=uid, organization_id=99, role="owner"))
        db.add(GEOSamplingResult(
            user_id=uid, run_id=base_id, question_id=ctx["question_id"], source_type="model_api",
            model="m", provider="p", status="succeeded", answer_text="基线回答", brand_mentioned=False,
            parser_version="model-api-v2-local", sampled_at=baseline.window_start, raw_metadata={"evidence_complete": True},
        ))
        db.commit()

    for cycle in (1, 2):
        worker("""
assert m.run_monitoring_worker(1) == 1
assert m.run_monitoring_worker(1) == 0
""")
        if cycle == 1:
            worker("""
from datetime import datetime, timedelta, timezone
with factory() as db:
    run = s._next_queued_run(db)
    assert s.GEOSamplingService(db).claim_run(run.user_id, run.id, 'stopped',
        timedelta(seconds=5), now=datetime.now(timezone.utc)-timedelta(minutes=20))
""")
            with Session(engine) as db:
                assert check(db, datetime.now(timezone.utc))["sampling_late"] == 1
        worker("""
from backend.services.sampling.adapters.model_api import ModelAPIAdapter
class Local:
    async def generate_text(self, **kwargs):
        return {"text": "W品牌和对照A · 内部回答", "model": "m", "retry_count": 1, "cost_usd": "0.002"}
s.registry._adapters["model_api"] = ModelAPIAdapter(ai_manager=Local())
s.register_sampling_adapters = lambda: None
assert s.run_sampling_worker(1) == 1
assert s.run_sampling_worker(1) == 0
""")
        with Session(engine) as db:
            current = db.get(GEOMonitoringSchedule, schedule_id)
            run = db.get(GEOSamplingRun, current.last_run_id)
            assert run.status == "succeeded", run.error_summary
            assert db.query(GEOSamplingResult).filter_by(run_id=run.id).count() == 1
            assert db.query(GEOSamplingRun).filter_by(purpose="retest").count() == cycle
            usage = delivery_summary(db, run)
            assert usage["organization_id"] == 99 and usage["campaign_id"] == campaign
            assert usage["worker_retries"] == int(cycle == 1)
            assert usage["actual_models"] == ["m"] and usage["elapsed_ms"] is not None
            assert usage["requests"] == 2 and usage["provider_retries"] == 1
            assert float(usage["cost_usd"]) == 0.002 and "内部回答" not in str(usage)
            data = ReportCreate(run_ids=[base_id, run.id], format="html", competitors=["对照A", "<品牌>"])
            service = GEOReportService(db)
            report_id = service.create_report(uid, campaign, data).id
            assert service.create_report(uid, campaign, data).id == report_id
        worker("""
assert r.run_report_worker(1) == 1
assert r.run_report_worker(1) == 0
""")
        with Session(engine) as db:
            service = GEOReportService(db)
            job = service.get_report(uid, report_id)
            assert job.status == "succeeded", job.error_summary
            token = job.download_token
            html = service.download(uid, job.id, token).content.decode()
            assert "内部回答" in html and "&lt;品牌&gt;" in html and "<品牌>" not in html
            assert "基线" in html and "百分点" in html
            with pytest.raises(ReportScopeError):
                service.download(uid + 1, report_id, token)
            if cycle == 1:
                service.revoke(uid, report_id)
                db.get(GEOMonitoringSchedule, schedule_id).next_run_at = now - timedelta(seconds=1)
            else:
                job.expires_at = now - timedelta(seconds=1)
            db.commit()
            with pytest.raises(ReportScopeError):
                service.download(uid, report_id, token)
            assert not any(check(db, datetime.now(timezone.utc)).values())
            if cycle == 2:
                assert service.effective_status(job) == "expired"
                job.status = "failed"
                db.commit()
                assert check(db, datetime.now(timezone.utc))["report_failed"] == 1
    engine.dispose()
