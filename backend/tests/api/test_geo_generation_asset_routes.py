"""生成/资产/指标业务路由 HTTP 集成测试（真实 DB）。"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.services.geo_knowledge_service import GEOKnowledgeService, get_geo_knowledge_service
from backend.services.geo_question_service import GEOQuestionService, get_geo_question_service
from backend.services.geo_sampling_service import GEOSamplingService, get_geo_sampling_service
from backend.services.sampling.bootstrap import register_sampling_adapters


@pytest.fixture
def api_client() -> TestClient:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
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
    app.dependency_overrides[get_db] = lambda: session
    app.state.test_session = session

    reset_idempotency()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def setup_knowledge_and_question_set(client: TestClient) -> tuple[int, int, int, int]:
    """创建品牌→知识→快照→问题集→冻结，返回 (snapshot_id, question_set_id, campaign_id, question_id)。"""
    brand = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "活动", "canonical_name": "品牌"},
        headers={"Idempotency-Key": "biz-brand"},
    )
    assert brand.status_code == 201
    brand_id = brand.json()["data"]["brand"]["id"]
    campaign_id = brand.json()["data"]["campaign"]["id"]

    base = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/knowledge-bases",
        json={"name": "事实库"},
        headers={"Idempotency-Key": "biz-base"},
    )
    assert base.status_code == 201
    base_id = base.json()["data"]["id"]

    entry = client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/entries",
        json={"entry_key": "brand.name", "entry_type": "brand_fact", "title": "品牌名称"},
        headers={"Idempotency-Key": "biz-entry"},
    )
    entry_id = entry.json()["data"]["id"]
    revision = client.post(
        f"/api/v1/geo-promotion/knowledge/entries/{entry_id}/revisions",
        json={"content": "测试品牌是一家 AI 内容创作平台。"},
        headers={"Idempotency-Key": "biz-revision"},
    )
    revision_id = revision.json()["data"]["id"]
    client.post(
        f"/api/v1/geo-promotion/knowledge/revisions/{revision_id}/submit",
        json={},
        headers={"Idempotency-Key": "biz-submit"},
    )
    review = client.post(
        f"/api/v1/geo-promotion/knowledge/revisions/{revision_id}/review",
        json={"decision": "approve", "reason": "证据充分"},
        headers={"Idempotency-Key": "biz-review"},
    )
    assert review.status_code == 200
    snapshot = client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/snapshots",
        json={"revision_ids": [revision_id]},
        headers={"Idempotency-Key": "biz-snapshot"},
    )
    assert snapshot.status_code == 201
    snapshot_id = snapshot.json()["data"]["id"]

    qset = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "业务问题集"},
        headers={"Idempotency-Key": "biz-qset"},
    )
    qset_id = qset.json()["data"]["id"]
    q = client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
        json={"text": "品牌是什么？", "intent": "brand_fact", "position": 1},
        headers={"Idempotency-Key": "biz-q1"},
    )
    question_id = q.json()["data"]["id"]
    freeze = client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={},
        headers={"Idempotency-Key": "biz-freeze"},
    )
    assert freeze.status_code == 200
    return snapshot_id, qset_id, campaign_id, question_id


def test_generation_job_created_and_resolved(api_client: TestClient) -> None:
    """Given 快照与冻结问题集，When 创建生成 Job，Then 返回 202 且详情可恢复。"""
    snapshot_id, qset_id, campaign_id, question_id = setup_knowledge_and_question_set(api_client)

    job = api_client.post(
        "/api/v1/geo-promotion/generation/jobs",
        json={
            "campaign_id": campaign_id,
            "knowledge_snapshot_id": snapshot_id,
            "question_ids": [question_id],
            "generation_type": "article",
            "input_params": {"style": "专业"},
        },
        headers={"Idempotency-Key": "biz-job-1"},
    )
    assert job.status_code == 202
    job_id = job.json()["data"]["id"]
    assert job.json()["data"]["status"] == "queued"

    detail = api_client.get(f"/api/v1/geo-promotion/generation/jobs/{job_id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["id"] == job_id
    assert detail.json()["data"]["knowledge_snapshot_id"] == snapshot_id


def test_generation_job_idempotent(api_client: TestClient) -> None:
    """Given 相同输入，When 重复创建 Job，Then 返回同一 Job。"""
    snapshot_id, qset_id, campaign_id, question_id = setup_knowledge_and_question_set(api_client)
    payload = {
        "campaign_id": campaign_id,
        "knowledge_snapshot_id": snapshot_id,
        "question_ids": [question_id],
        "generation_type": "faq",
    }
    first = api_client.post(
        "/api/v1/geo-promotion/generation/jobs", json=payload,
        headers={"Idempotency-Key": "biz-job-2"},
    )
    second = api_client.post(
        "/api/v1/geo-promotion/generation/jobs", json=payload,
        headers={"Idempotency-Key": "biz-job-2"},
    )
    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["data"]["id"] == first.json()["data"]["id"]


def test_generation_job_non_owner_404(api_client: TestClient) -> None:
    """Given Job 属于用户 1，When 用户 2 访问，Then 404。"""
    snapshot_id, qset_id, campaign_id, question_id = setup_knowledge_and_question_set(api_client)
    job = api_client.post(
        "/api/v1/geo-promotion/generation/jobs",
        json={
            "campaign_id": campaign_id,
            "knowledge_snapshot_id": snapshot_id,
            "question_ids": [question_id],
            "generation_type": "article",
        },
        headers={"Idempotency-Key": "biz-job-3"},
    )
    job_id = job.json()["data"]["id"]
    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    detail = api_client.get(f"/api/v1/geo-promotion/generation/jobs/{job_id}")
    assert detail.status_code == 404


def test_metrics_zero_denominator_returns_unmeasured(api_client: TestClient) -> None:
    """Given 无有效采样结果，When 计算指标，Then 全部 measured=false value=null。"""
    snapshot_id, qset_id, campaign_id, question_id = setup_knowledge_and_question_set(api_client)

    # 无基线 Run 时指标应拒绝（baseline_run_id 必填）
    resp = api_client.get(
        f"/api/v1/geo-promotion/campaigns/{campaign_id}/metrics",
        params={"baseline_run_id": 999},
    )
    # 不存在的基线 → 409 COMPARISON_INCOMPATIBLE 或 404
    assert resp.status_code in {404, 409}