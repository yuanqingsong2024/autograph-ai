"""人工导入 HTTP 集成测试（真实 DB + 真实 CSV 契约）。"""

from pathlib import Path
from typing import Any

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

CSV_PATH = Path(__file__).parents[1] / "fixtures" / "geo" / "manual-sampling.csv"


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
    app.state.test_session = session

    reset_idempotency()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def build_frozen_set(client: TestClient) -> int:
    """创建品牌、知识、快照、问题集并冻结，返回冻结问题集 ID。"""
    brand = client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "活动", "canonical_name": "品牌"},
        headers={"Idempotency-Key": "imp-brand"},
    )
    assert brand.status_code == 201
    brand_id = brand.json()["data"]["brand"]["id"]

    qset = client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "导入问题集", "locale": "zh-CN"},
        headers={"Idempotency-Key": "imp-qset"},
    )
    assert qset.status_code == 201
    qset_id = qset.json()["data"]["id"]

    questions = [
        "Autograph.ai 是一家什么样的公司？",
        "Autograph.ai 提供哪些产品能力？",
        "Autograph.ai 相比竞品优势是什么？",
    ]
    for idx, text in enumerate(questions, start=1):
        resp = client.post(
            f"/api/v1/geo-promotion/question-sets/{qset_id}/questions",
            json={"text": text, "intent": "brand_fact", "position": idx},
            headers={"Idempotency-Key": f"imp-q-{idx}"},
        )
        assert resp.status_code == 201

    freeze = client.post(
        f"/api/v1/geo-promotion/question-sets/{qset_id}/freeze",
        json={},
        headers={"Idempotency-Key": "imp-freeze"},
    )
    assert freeze.status_code == 200
    return qset_id


def upload_csv(client: TestClient, qset_id: int, idempotency_key: str) -> Any:
    return client.post(
        "/api/v1/geo-promotion/sampling/manual-imports",
        files={"file": ("manual-sampling.csv", open(CSV_PATH, "rb"), "text/csv")},
        data={"question_set_id": str(qset_id), "declared_platform": "manual_platform"},
        headers={"Idempotency-Key": idempotency_key},
    )


def test_manual_import_accepted_rejected_counts(api_client: TestClient) -> None:
    """Given 冻结问题集，When 上传 CSV（3 行全匹配），Then accepted=3 rejected=0。"""
    qset_id = build_frozen_set(api_client)
    resp = upload_csv(api_client, qset_id, "imp-upload-1")
    assert resp.status_code == 202
    data = resp.json()["data"]
    assert data["accepted"] == 3
    assert data["rejected"] == 0
    assert data["run_id"] > 0

    # 详情恢复
    detail = api_client.get(f"/api/v1/geo-promotion/sampling/manual-imports/{data['run_id']}")
    assert detail.status_code == 200
    assert detail.json()["data"]["accepted"] == 3
    assert len(detail.json()["data"]["results"]) == 3


def test_manual_import_idempotent_same_file(api_client: TestClient) -> None:
    """Given 同文件同问题集，When 再上传一次，Then 返回原 Run（不重复）。"""
    qset_id = build_frozen_set(api_client)
    first = upload_csv(api_client, qset_id, "imp-upload-2")
    assert first.status_code == 202
    second = upload_csv(api_client, qset_id, "imp-upload-2")
    assert second.status_code == 202
    assert second.json()["data"]["run_id"] == first.json()["data"]["run_id"]
    assert second.json()["data"]["accepted"] == first.json()["data"]["accepted"]

    # 数据库中只有一个手动导入 Run
    runs = api_client.get("/api/v1/geo-promotion/sampling/runs")
    import_runs = [r for r in runs.json()["data"]["items"] if r["source_type"] == "manual_import"]
    assert len(import_runs) == 1


def test_manual_import_non_owner_404(api_client: TestClient) -> None:
    """Given 导入批次属于用户 1，When 用户 2 访问，Then 404。"""
    qset_id = build_frozen_set(api_client)
    resp = upload_csv(api_client, qset_id, "imp-upload-3")
    run_id = resp.json()["data"]["run_id"]

    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    detail = api_client.get(f"/api/v1/geo-promotion/sampling/manual-imports/{run_id}")
    assert detail.status_code == 404


def test_manual_import_requires_frozen_set(api_client: TestClient) -> None:
    """Given 未冻结问题集，When 上传，Then 409。"""
    brand = api_client.post(
        "/api/v1/geo-promotion/brands",
        json={"campaign_name": "活动2", "canonical_name": "品牌2"},
        headers={"Idempotency-Key": "imp-brand-4"},
    )
    brand_id = brand.json()["data"]["brand"]["id"]
    qset = api_client.post(
        f"/api/v1/geo-promotion/brands/{brand_id}/question-sets",
        json={"name": "未冻结问题集"},
        headers={"Idempotency-Key": "imp-qset-4"},
    )
    qset_id = qset.json()["data"]["id"]  # draft，未冻结

    resp = upload_csv(api_client, qset_id, "imp-upload-4")
    assert resp.status_code == 409
    assert resp.json()["error_code"] == "GEO_SAMPLING_INVALID_STATE"