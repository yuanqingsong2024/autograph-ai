"""可信 GEO 知识 API 的基础集成测试。"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.routers.geo_promotion import router
from backend.services.geo_knowledge_service import (
    GEOKnowledgeService,
    get_geo_knowledge_service,
)
from backend.services.geo_promotion_stub import store


@pytest.fixture
def api_client() -> TestClient:
    """创建带认证桩的 GEO API 测试客户端。"""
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
    service = GEOKnowledgeService(session)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1, "username": "owner", "role": "user"}
    app.dependency_overrides[get_geo_knowledge_service] = lambda: service
    store.records.clear()
    store.counters.clear()
    store.idempotency.clear()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def create_brand(client: TestClient) -> int:
    """创建测试品牌并返回品牌 ID。"""
    response = client.post(
        "/api/v1/geo-promotion/brands",
        json={
            "campaign_name": "测试活动",
            "canonical_name": "测试品牌",
            "website_url": "https://example.com",
        },
        headers={"Idempotency-Key": "brand-1"},
    )
    assert response.status_code == 201
    return response.json()["data"]["brand"]["id"]


def create_knowledge_base(client: TestClient, brand_id: int) -> int:
    """创建测试知识库并返回 ID。"""
    response = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/knowledge-bases",
        json={"name": "事实库"},
        headers={"Idempotency-Key": "base-1"},
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def create_entry(client: TestClient, base_id: int) -> int:
    """创建测试条目并返回 ID。"""
    response = client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/entries",
        json={"entry_key": "brand.name", "entry_type": "brand_fact", "title": "品牌名称"},
        headers={"Idempotency-Key": "entry-1"},
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def create_revision(client: TestClient, entry_id: int) -> int:
    """创建测试修订并返回 ID。"""
    response = client.post(
        f"/api/v1/geo-promotion/knowledge/entries/{entry_id}/revisions",
        json={"content": "测试品牌是一家示例企业。"},
        headers={"Idempotency-Key": "revision-1"},
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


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
    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}

    response = api_client.get(f"/api/v1/geo-promotion/brands/{brand_id}")

    assert response.status_code == 404
    assert response.json()["error_code"] == "GEO_NOT_FOUND"


def test_create_revision_returns_201(api_client: TestClient) -> None:
    """Given 知识条目属于当前用户，When 创建修订，Then 返回 201。"""
    brand_id = create_brand(api_client)
    base_id = create_knowledge_base(api_client, brand_id)
    entry_id = create_entry(api_client, base_id)

    response = api_client.post(
        f"/api/v1/geo-promotion/knowledge/entries/{entry_id}/revisions",
        json={"content": "可核验的品牌事实。"},
        headers={"Idempotency-Key": "revision-create"},
    )

    assert response.status_code == 201
    assert response.json()["data"]["review_status"] == "draft"


def test_snapshot_requires_approved_revisions(api_client: TestClient) -> None:
    """Given 修订尚未批准，When 创建快照，Then 返回不可纳入快照错误。"""
    brand_id = create_brand(api_client)
    base_id = create_knowledge_base(api_client, brand_id)
    entry_id = create_entry(api_client, base_id)
    revision_id = create_revision(api_client, entry_id)

    response = api_client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/snapshots",
        json={"revision_ids": [revision_id]},
        headers={"Idempotency-Key": "snapshot-draft"},
    )

    assert response.status_code == 409
    assert response.json()["error_code"] == "GEO_SNAPSHOT_INELIGIBLE_REVISION"


def test_approved_revision_creates_snapshot(api_client: TestClient) -> None:
    brand_id = create_brand(api_client)
    base_id = create_knowledge_base(api_client, brand_id)
    entry_id = create_entry(api_client, base_id)
    revision_id = create_revision(api_client, entry_id)

    submitted = api_client.post(
        f"/api/v1/geo-promotion/knowledge/revisions/{revision_id}/submit",
        json={},
        headers={"Idempotency-Key": "revision-submit"},
    )
    reviewed = api_client.post(
        f"/api/v1/geo-promotion/knowledge/revisions/{revision_id}/review",
        json={"decision": "approve", "reason": "证据充分"},
        headers={"Idempotency-Key": "revision-review"},
    )
    snapshot = api_client.post(
        f"/api/v1/geo-promotion/knowledge-bases/{base_id}/snapshots",
        json={"revision_ids": [revision_id]},
        headers={"Idempotency-Key": "snapshot-approved"},
    )

    assert submitted.status_code == 200
    assert reviewed.status_code == 200
    assert snapshot.status_code == 201
    assert snapshot.json()["data"]["member_count"] == 1
