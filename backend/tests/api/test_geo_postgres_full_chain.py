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