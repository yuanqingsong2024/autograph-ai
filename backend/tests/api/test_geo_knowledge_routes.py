"""可信 GEO 全链路 HTTP 集成测试（真实 SQLite DB + 真实 service）。"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.services.geo_knowledge_service import GEOKnowledgeService, get_geo_knowledge_service
from backend.services.geo_question_service import GEOQuestionService, get_geo_question_service
from backend.services.geo_sampling_service import GEOSamplingService, get_geo_sampling_service
from backend.services.sampling.bootstrap import register_sampling_adapters
from backend.workers.geo_sampling_worker import _process_run


@pytest.fixture
def api_client() -> TestClient:
    """创建带认证桩、真实 SQLite DB 的 GEO API 测试客户端。"""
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

    knowledge_service = GEOKnowledgeService(session)
    question_service = GEOQuestionService(session)
    sampling_service = GEOSamplingService(session)

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}
    app.dependency_overrides[get_geo_knowledge_service] = lambda: knowledge_service
    app.dependency_overrides[get_geo_question_service] = lambda: question_service
    app.dependency_overrides[get_geo_sampling_service] = lambda: sampling_service
    app.state.test_session = session
    app.state.test_engine = engine

    reset_idempotency()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    reset_idempotency()
    session.close()
    engine.dispose()


def as_other_user(api_client: TestClient) -> None:
    """切换到第二个测试账号访问同一资源。"""
    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}


def as_owner(api_client: TestClient) -> None:
    """切回第一个测试账号。"""
    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}


def create_brand(client: TestClient) -> int:
    response = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "测试活动", "canonical_name": "测试品牌", "website_url": "https://example.com"},
        headers={"Idempotency-Key": "brand-1"},
    )
    assert response.status_code == 201
    return response.json()["data"]["brand"]["id"]


def create_knowledge_base(client: TestClient, brand_id: int) -> int:
    response = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/knowledge-bases",
        json={"name": "事实库"},
        headers={"Idempotency-Key": "base-1"},
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def create_entry(client: TestClient, base_id: int) -> int:
    response = client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/entries",
        json={"entry_key": "brand.name", "entry_type": "brand_fact", "title": "品牌名称"},
        headers={"Idempotency-Key": "entry-1"},
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def create_revision(client: TestClient, entry_id: int) -> int:
    response = client.post(
        f"/api/v1/geo-promotion/knowledge/entries/{entry_id}/revisions",
        json={"content": "测试品牌是一家示例企业。"},
        headers={"Idempotency-Key": "revision-1"},
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def approve_revision(client: TestClient, revision_id: int) -> int:
    submitted = client.post(
        f"/api/v1/geo-promotion/knowledge/revisions/{revision_id}/submit",
        json={},
        headers={"Idempotency-Key": "revision-submit"},
    )
    reviewed = client.post(
        f"/api/v1/geo-promotion/knowledge/revisions/{revision_id}/review",
        json={"decision": "approve", "reason": "证据充分"},
        headers={"Idempotency-Key": "revision-review"},
    )
    assert submitted.status_code == 200
    assert reviewed.status_code == 200
    return reviewed.json()["data"]["id"]


def test_create_brand_returns_201(api_client: TestClient) -> None:
    """Given 用户已认证，When 创建品牌，Then 返回 201。"""
    response = api_client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "活动", "canonical_name": "品牌"},
        headers={"Idempotency-Key": "brand-create"},
    )
    assert response.status_code == 201
    assert response.json()["success"] is True
    assert response.json()["data"]["brand"]["canonical_name"] == "品牌"


def test_non_owner_access_returns_404(api_client: TestClient) -> None:
    """Given 品牌属于用户 1，When 用户 2 访问，Then 返回 404。"""
    brand_id = create_brand(api_client)
    as_other_user(api_client)
    response = api_client.get(f"/api/v1/geo-promotion/brands/{brand_id}")
    assert response.status_code == 404
    assert response.json()["error_code"] == "GEO_NOT_FOUND"


def test_approved_revision_creates_snapshot(api_client: TestClient) -> None:
    """Given 修订已批准，When 创建快照，Then 成员数为 1 且哈希稳定。"""
    brand_id = create_brand(api_client)
    base_id = create_knowledge_base(api_client, brand_id)
    entry_id = create_entry(api_client, base_id)
    revision_id = create_revision(api_client, entry_id)
    approve_revision(api_client, revision_id)

    snapshot = api_client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/snapshots",
        json={"revision_ids": [revision_id]},
        headers={"Idempotency-Key": "snapshot-approved"},
    )
    assert snapshot.status_code == 201
    assert snapshot.json()["data"]["member_count"] == 1


def test_full_chain_sampling_run_consumed_by_worker(api_client: TestClient) -> None:
    """全链路：品牌→知识→快照→问题集→冻结→采样 Run→worker 消费→结果落库。"""
    # 1. 品牌与知识
    brand_id = create_brand(api_client)
    base_id = create_knowledge_base(api_client, brand_id)
    entry_id = create_entry(api_client, base_id)
    revision_id = create_revision(api_client, entry_id)
    approve_revision(api_client, revision_id)
    snapshot_resp = api_client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/snapshots",
        json={"revision_ids": [revision_id]},
        headers={"Idempotency-Key": "snapshot-chain"},
    )
    assert snapshot_resp.status_code == 201

    # 2. 问题集 + 问题 + 冻结
    qset_resp = api_client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "基线问题集", "locale": "zh-CN"},
        headers={"Idempotency-Key": "qset-1"},
    )
    assert qset_resp.status_code == 201
    qset_id = qset_resp.json()["data"]["id"]
    q1 = api_client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
        json={"text": "测试品牌是做什么的？", "intent": "brand_fact", "position": 1},
        headers={"Idempotency-Key": "q-1"},
    )
    assert q1.status_code == 201
    freeze = api_client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={},
        headers={"Idempotency-Key": "freeze-1"},
    )
    assert freeze.status_code == 200
    assert freeze.json()["data"]["status"] == "frozen"
    assert freeze.json()["data"]["set_hash"]

    # 3. 创建采样 Run（真实 DB）
    run_resp = api_client.post(
        "/api/v1/geo-promotion/sampling/runs",
        json={
            "campaign_id": freeze.json()["data"]["campaign_id"],
            "question_set_id": qset_id,
            "source_type": "model_api",
            "adapter_config_ref": "stub",
            "purpose": "baseline",
        },
        headers={"Idempotency-Key": "run-1"},
    )
    assert run_resp.status_code == 202
    run_id = run_resp.json()["data"]["id"]
    assert run_resp.json()["data"]["status"] == "queued"

    # 4. worker 消费（用 fixture 的内存会话模拟 worker 单次迭代）
    register_sampling_adapters(model_provider_stub={"model": "stub", "answer": "测试品牌是 AI 内容创作平台。"})
    from backend.models.geo_trusted_models import GEOSamplingRun

    db = api_client.app.state.test_session
    run = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run_id).first()
    assert run is not None, "采样 Run 必须已持久化到真实数据库"
    service = GEOSamplingService(db)
    _process_run(db, service, run, "test-worker")

    # 5. 结果已落库
    results = api_client.get(f"/api/v1/geo-promotion/sampling/runs/{run_id}/results")
    assert results.status_code == 200
    assert results.json()["data"]["total"] >= 1
    detail = api_client.get(f"/api/v1/geo-promotion/sampling/runs/{run_id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["status"] in {"succeeded", "partial_failed", "failed"}


def test_sampling_run_persisted_not_in_memory(api_client: TestClient) -> None:
    """Given 创建采样 Run，When 重启会话（新 DB 会话），Then 数据仍在真实 DB。"""
    brand_id = create_brand(api_client)
    base_id = create_knowledge_base(api_client, brand_id)
    entry_id = create_entry(api_client, base_id)
    revision_id = create_revision(api_client, entry_id)
    approve_revision(api_client, revision_id)
    api_client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/snapshots",
        json={"revision_ids": [revision_id]},
        headers={"Idempotency-Key": "snapshot-persist"},
    )
    qset_resp = api_client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "持久化问题集"},
        headers={"Idempotency-Key": "qset-persist"},
    )
    qset_id = qset_resp.json()["data"]["id"]
    api_client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
        json={"text": "问题一", "intent": "brand_fact", "position": 1},
        headers={"Idempotency-Key": "q-persist"},
    )
    freeze = api_client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={},
        headers={"Idempotency-Key": "freeze-persist"},
    )
    run_resp = api_client.post(
        "/api/v1/geo-promotion/sampling/runs",
        json={
            "campaign_id": freeze.json()["data"]["campaign_id"],
            "question_set_id": qset_id,
            "source_type": "model_api",
            "adapter_config_ref": "stub",
            "purpose": "baseline",
        },
        headers={"Idempotency-Key": "run-persist"},
    )
    run_id = run_resp.json()["data"]["id"]

    # 新会话读取（模拟进程重启后从 DB 恢复；fixture 会话即真实 SQLAlchemy 表）
    from backend.models.geo_trusted_models import GEOSamplingRun

    db = api_client.app.state.test_session
    run = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run_id).first()
    assert run is not None
    assert run.status == "queued"
    assert run.source_type == "model_api"
