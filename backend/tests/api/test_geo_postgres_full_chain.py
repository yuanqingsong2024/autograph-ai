"""PostgreSQL 全链路 HTTP 集成测试。

仅在设置 GEO_PG_TEST_URL（如
postgresql://geo_test:geo_test_password@127.0.0.1:55432/autograph_geo_test）
时运行；未设置则 skip，避免阻塞无 PG 的默认 CI。
覆盖：品牌→知识→快照→问题集→冻结→采样 Run→worker 消费→结果→指标。
"""

import os

import pytest
import sqlalchemy as sa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.services.geo_knowledge_service import GEOKnowledgeService, get_geo_knowledge_service
from backend.services.geo_metrics_service import GEOMetricsService
from backend.services.geo_question_service import GEOQuestionService, get_geo_question_service
from backend.services.geo_sampling_service import GEOSamplingService, get_geo_sampling_service
from backend.services.sampling.bootstrap import register_sampling_adapters
from backend.workers.geo_sampling_worker import _process_run

PG_URL = os.getenv("GEO_PG_TEST_URL", "").strip()

pytestmark = pytest.mark.skipif(
    not PG_URL,
    reason="未设置 GEO_PG_TEST_URL，跳过 PostgreSQL 全链路测试",
)


@pytest.fixture
def api_client() -> TestClient:
    engine = create_engine(PG_URL, pool_pre_ping=True)
    # 表结构已由 alembic 迁移创建；仅清空数据（CASCADE 处理循环外键），
    # 避免 PG 上 drop_all 因循环外键依赖失败。
    with engine.begin() as conn:
        conn.execute(sa.text("TRUNCATE geo_sampling_results, geo_evidence_attachments, "
                             "geo_generation_jobs, geo_asset_versions, geo_content_assets, "
                             "geo_sampling_runs, geo_monitoring_schedules, geo_publication_executions, "
                             "geo_report_jobs, geo_audit_logs, geo_questions, geo_question_sets, "
                             "geo_knowledge_snapshots, geo_knowledge_revision_sources, "
                             "geo_knowledge_sources, geo_knowledge_revisions, geo_knowledge_entries, "
                             "geo_knowledge_bases, geo_campaigns, geo_brand_profiles, "
                             "geo_browser_credentials CASCADE"))
        conn.execute(sa.text("TRUNCATE users CASCADE"))
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add_all([
        User(id=1, username="owner", password_hash="hash"),
        User(id=2, username="other", password_hash="hash"),
    ])
    session.commit()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}
    app.dependency_overrides[get_geo_knowledge_service] = lambda: GEOKnowledgeService(session)
    app.dependency_overrides[get_geo_question_service] = lambda: GEOQuestionService(session)
    app.dependency_overrides[get_geo_sampling_service] = lambda: GEOSamplingService(session)
    app.state.test_session = session

    reset_idempotency()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def _create_brand(client: TestClient) -> tuple[int, int]:
    r = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "PG 活动", "canonical_name": "PG 品牌"},
        headers={"Idempotency-Key": "pg-brand"},
    )
    assert r.status_code == 201
    return r.json()["data"]["brand"]["id"], r.json()["data"]["campaign"]["id"]


def test_postgres_full_chain_to_metrics(api_client: TestClient) -> None:
    """Given PG 真实数据库，When 走完整闭环，Then worker 消费且指标可计算。"""
    client = api_client
    brand_id, campaign_id = _create_brand(client)

    # 知识库 → 条目 → 修订 → 批准 → 快照
    kb = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/knowledge-bases",
        json={"name": "PG 事实库"}, headers={"Idempotency-Key": "pg-kb"},
    )
    assert kb.status_code == 201
    kb_id = kb.json()["data"]["id"]
    entry = client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{kb_id}/entries",
        json={"entry_key": "brand.name", "entry_type": "brand_fact", "title": "品牌名称"},
        headers={"Idempotency-Key": "pg-entry"},
    )
    entry_id = entry.json()["data"]["id"]
    rev = client.post(
        f"/api/v1/geo-promotion/knowledge/entries/{entry_id}/revisions",
        json={"content": "PG 品牌是一家 AI 内容创作平台。"},
        headers={"Idempotency-Key": "pg-rev"},
    )
    rev_id = rev.json()["data"]["id"]
    assert client.post(
        f"/api/v1/geo-promotion/knowledge/revisions/{rev_id}/submit",
        json={}, headers={"Idempotency-Key": "pg-submit"},
    ).status_code == 200
    assert client.post(
        f"/api/v1/geo-promotion/knowledge/revisions/{rev_id}/review",
        json={"decision": "approve", "reason": "证据充分"},
        headers={"Idempotency-Key": "pg-review"},
    ).status_code == 200
    snap = client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{kb_id}/snapshots",
        json={"revision_ids": [rev_id]}, headers={"Idempotency-Key": "pg-snap"},
    )
    assert snap.status_code == 201
    snapshot_id = snap.json()["data"]["id"]

    # 问题集 → 问题 → 冻结
    qset = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "PG 问题集"}, headers={"Idempotency-Key": "pg-qset"},
    )
    qset_id = qset.json()["data"]["id"]
    q = client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
        json={"text": "PG 品牌是做什么的？", "intent": "brand_fact", "position": 1},
        headers={"Idempotency-Key": "pg-q1"},
    )
    question_id = q.json()["data"]["id"]
    freeze = client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={}, headers={"Idempotency-Key": "pg-freeze"},
    )
    assert freeze.status_code == 200
    assert freeze.json()["data"]["set_hash"]

    # 采样 Run（真实 PG 落库）
    run = client.post(
        "/api/v1/geo-promotion/sampling/runs",
        json={
            "campaign_id": campaign_id,
            "question_set_id": qset_id,
            "source_type": "model_api",
            "adapter_config_ref": "stub",
            "purpose": "baseline",
        },
        headers={"Idempotency-Key": "pg-run"},
    )
    assert run.status_code == 202
    run_id = run.json()["data"]["id"]

    # worker 消费
    register_sampling_adapters(model_provider_stub={"model": "stub", "answer": "PG 品牌是 AI 内容创作平台。"})
    db = api_client.app.state.test_session
    from backend.models.geo_trusted_models import GEOSamplingRun

    run_row = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run_id).first()
    assert run_row is not None
    _process_run(db, GEOSamplingService(db), run_row, "pg-worker")

    # 结果已落库
    results = client.get(f"/api/v1/geo-promotion/sampling/runs/{run_id}/results")
    assert results.status_code == 200
    assert results.json()["data"]["total"] >= 1

    # 指标：model_api + succeeded + 证据完整 → 分母为 1
    metrics_svc = GEOMetricsService(db)
    filters = {"source_type": "model_api"}
    metrics = metrics_svc.calculate_metrics(
        user_id=1, baseline_run_id=run_id, filters=filters
    )
    assert metrics.metrics["mention_rate"].denominator >= 1
    assert metrics.question_set_hash == freeze.json()["data"]["set_hash"]


def test_postgres_non_owner_404(api_client: TestClient) -> None:
    """Given PG 品牌属于用户 1，When 用户 2 访问，Then 404（跨用户隔离在 PG 生效）。"""
    client = api_client
    brand_id, _ = _create_brand(client)
    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    r = client.get(f"/api/v1/geo-promotion/brands/{brand_id}")
    assert r.status_code == 404
    assert r.json()["error_code"] == "GEO_NOT_FOUND"

def test_concurrent_budget_last_slot(api_client: TestClient):
    """四个独立连接同时尝试占用最后一个预算名额，只放行一个。"""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from types import SimpleNamespace
    from backend.models.geo_trusted_models import GEOCampaign
    from backend.services.geo_budget import reserve, settle, breakdown, period

    _, cid = _create_brand(api_client)
    db = api_client.app.state.test_session
    db.get(GEOCampaign, cid).sampling_budget = {"cap": 10000000, "unit": 10000000}
    db.commit()
    factory = sessionmaker(bind=db.get_bind())
    start = Barrier(4)

    def acquire(index):
        with factory() as worker:
            start.wait(timeout=10)
            return reserve(worker, SimpleNamespace(id=index, campaign_id=cid, user_id=1), index)

    with ThreadPoolExecutor(max_workers=4) as executor:
        keys = list(executor.map(acquire, (1, 2, 3, 4)))
    assert keys.count(None) == 3
    settle(db, next(key for key in keys if key), {"cost_usd": "0.008"}, "local-test", False)
    saved = breakdown(db, db.get(GEOCampaign, cid), period())
    assert saved["budget"]["committed_usd"] == "0.008"
    assert saved["total"]["blocked_calls"] == 3
    assert saved["total"]["failed"] == 1


def test_concurrent_batch_idempotency_and_quota(api_client):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from fastapi import HTTPException
    from backend.core.month_window import utc_month_key
    from backend.models.db_models import QuotaUsage
    from backend.models.geo_trusted_models import GEOCampaign, GEODraftBatch, GEOGenerationJob
    from backend.models.organization_models import Organization, OrganizationMember
    from backend.services.geo_batches import BatchInput, create
    from backend.tests.services.test_geo_workers import _generation_context

    db = api_client.app.state.test_session
    ctx = _generation_context(db, db.get(User, 1))
    org = Organization(name="PG test delivery", plan="agency")
    db.add(org)
    db.flush()
    db.add(OrganizationMember(user_id=1, organization_id=org.id, role="owner"))
    quota = QuotaUsage(subject_type="org", subject_id=org.id, feature="ai_generation",
                       month=utc_month_key(), usage_count=4996)
    db.add(quota)
    db.commit()
    factory = sessionmaker(bind=db.get_bind())
    start = Barrier(4)

    def submit(key):
        with factory() as worker:
            campaign = worker.get(GEOCampaign, ctx["campaign_id"])
            body = BatchInput(request_id=key, question_ids=[ctx["question_id"]],
                              knowledge_snapshot_id=ctx["snapshot_id"], types=["article", "faq"])
            start.wait(timeout=10)
            try:
                return create(worker, campaign, body).id
            except HTTPException as exc:
                assert exc.status_code == 429
                return None

    try:
        with ThreadPoolExecutor(max_workers=4) as executor:
            first = list(executor.map(submit, ["same-request"] * 4))
            assert len(set(first)) == 1 and first[0] is not None
            second = list(executor.map(submit, [f"different-{i}" for i in range(4)]))
            assert second.count(None) == 3
        db.refresh(quota)
        assert quota.usage_count == 5000
        assert db.query(GEOGenerationJob).filter_by(campaign_id=ctx["campaign_id"]).count() == 4
    finally:
        db.rollback()
        db.query(GEODraftBatch).filter_by(org_id=org.id).delete()
        db.delete(quota)
        db.delete(org)
        db.commit()
