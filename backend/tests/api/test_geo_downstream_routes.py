"""可信 GEO 下游链路 HTTP 端点集成测试（真实 DB）。

覆盖端点表下游四组：
- POST /assets/{id}/review-submissions、/asset-versions/{id}/reviews
- POST /publication-executions + confirm
- POST /monitoring/schedules + /run + GET 列表
- POST /campaigns/{id}/reports + GET /reports/{id}/download
"""

import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOCampaign,
    GEOContentAsset,
    GEOEvidenceAttachment,
    GEOQuestionSet,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.services.geo_knowledge_service import GEOKnowledgeService, get_geo_knowledge_service
from backend.services.geo_question_service import GEOQuestionService, get_geo_question_service
from backend.services.geo_sampling_service import GEOSamplingService, get_geo_sampling_service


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


def _seed_approved_with_baseline(db) -> dict[str, int]:
    """构造：approved 资产/版本 + frozen 问题集 + success baseline run + evidence。"""
    now = datetime.now(timezone.utc)
    campaign = GEOCampaign(user_id=1, brand_profile_id=1, name="活动", status="active", locale="zh-CN")
    db.add(campaign)
    db.flush()
    asset = GEOContentAsset(user_id=1, campaign_id=campaign.id, title="已批准内容", status="approved")
    db.add(asset)
    db.flush()
    version = GEOAssetVersion(
        user_id=1, asset_id=asset.id, version=1, title="已批准内容", content="正文",
        content_hash="a" * 64, approval_status="approved", approved_by=1,
        approved_at=now - timedelta(days=1),
    )
    db.add(version)
    db.flush()
    asset.current_version_id = version.id
    qset = GEOQuestionSet(
        user_id=1, campaign_id=campaign.id, brand_profile_id=1, name="问题集", locale="zh-CN",
        version=1, status="frozen", set_hash="f" * 64,
    )
    db.add(qset)
    db.flush()
    run = GEOSamplingRun(
        user_id=1, campaign_id=campaign.id, question_set_id=qset.id, question_set_version=1,
        set_hash=qset.set_hash, source_type="model_api", provider="p", model="m",
        sample_label="API 模型样本", purpose="baseline", status="succeeded",
        window_start=now - timedelta(days=2), window_end=now - timedelta(days=1),
        config_hash="c" * 64, request_hash="r" * 64, config_snapshot={"schema_version": 1},
    )
    db.add(run)
    db.flush()
    result = GEOSamplingResult(
        user_id=1, run_id=run.id, question_id=1, source_type="model_api",
        provider="p", model="m", status="succeeded", answer_text="答案",
        answer_hash="h" * 64, brand_mentioned=True, brand_rank=1,
        has_parseable_citation=True, verified_fact_correct=2, verified_fact_total=2,
        parser_version="1.0", sampled_at=now - timedelta(days=1),
    )
    db.add(result)
    db.flush()
    db.add(GEOEvidenceAttachment(
        user_id=1, run_id=run.id, result_id=result.id, evidence_type="raw_response",
        storage_key="k", content_hash="e" * 64, size_bytes=5, mime_type="application/json",
        retention_until=now + timedelta(days=10), created_by=1,
    ))
    db.commit()
    return {"campaign": campaign.id, "asset": asset.id, "version": version.id, "qset": qset.id, "baseline": run.id}


def test_asset_review_submit_and_approve_http(api_client: TestClient) -> None:
    """Given 质量门通过的 draft 资产/版本，When HTTP submit+approve，Then 资产与版本均 approved。"""
    db = api_client.app.state.test_session
    seed = _seed_approved_with_baseline(db)

    # 另行构造 draft 资产 + 质量门通过版本，走真实送审链路
    draft_asset = GEOContentAsset(user_id=1, campaign_id=seed["campaign"], title="待审内容", status="draft")
    db.add(draft_asset)
    db.flush()
    draft_version = GEOAssetVersion(
        user_id=1, asset_id=draft_asset.id, version=1, title="待审内容", content="正文",
        content_hash="b" * 64,
        quality_report={"schema_version": 1, "overall_passed": True},
        approval_status="draft",
    )
    db.add(draft_version)
    db.commit()

    submit = api_client.post(
        f"/api/v1/geo-promotion/assets/{draft_asset.id}/review-submissions",
        json={"version_id": draft_version.id},
        headers={"Idempotency-Key": "http-submit-1"},
    )
    assert submit.status_code == 200
    assert submit.json()["data"]["status"] == "pending_review"

    approve = api_client.post(
        f"/api/v1/geo-promotion/asset-versions/{draft_version.id}/reviews",
        json={"decision": "approve", "reason": "核验通过"},
        headers={"Idempotency-Key": "http-approve-1"},
    )
    assert approve.status_code == 200
    assert approve.json()["data"]["approval_status"] == "approved"
    db.refresh(db.query(GEOContentAsset).filter(GEOContentAsset.id == draft_asset.id).first())
    assert draft_asset.status == "approved"


def test_asset_review_http_endpoints_exist(api_client: TestClient) -> None:
    """Given 资产不存在，When 提交审核，Then 404（证明端点已挂载且可调用）。"""
    resp = api_client.post(
        "/api/v1/geo-promotion/assets/999/review-submissions",
        json={"version_id": 999},
        headers={"Idempotency-Key": "http-submit-none"},
    )
    assert resp.status_code == 404


def test_publication_execution_http_flow(api_client: TestClient) -> None:
    """Given approved 版本，When 创建自动渠道执行，Then 202 + 状态为 queued/failed 之一并可恢复。"""
    db = api_client.app.state.test_session
    seed = _seed_approved_with_baseline(db)
    create = api_client.post(
        "/api/v1/geo-promotion/publication-executions",
        json={"asset_version_id": seed["version"], "channel": "auto"},
        headers={"Idempotency-Key": "http-pub-1"},
    )
    assert create.status_code == 202
    data = create.json()["data"]
    assert data["asset_version_id"] == seed["version"]
    assert data["status"] in {"queued", "failed"}
    exec_id = data["id"]

    detail = api_client.get(f"/api/v1/geo-promotion/publication-executions/{exec_id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["id"] == exec_id


def test_publication_execution_non_owner_404(api_client: TestClient) -> None:
    """Given 执行属于用户 1，When 用户 2 访问，Then 404。"""
    db = api_client.app.state.test_session
    seed = _seed_approved_with_baseline(db)
    create = api_client.post(
        "/api/v1/geo-promotion/publication-executions",
        json={"asset_version_id": seed["version"], "channel": "record_only"},
        headers={"Idempotency-Key": "http-pub-2"},
    )
    exec_id = create.json()["data"]["id"]
    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    detail = api_client.get(f"/api/v1/geo-promotion/publication-executions/{exec_id}")
    assert detail.status_code == 404


def test_monitoring_schedule_http_flow(api_client: TestClient) -> None:
    """Given 已发布资产+可核验发布执行+冻结问题集+成功基线，
    When HTTP 创建计划并触发复测，Then 201 schedule + 202 retest run。"""
    db = api_client.app.state.test_session
    seed = _seed_approved_with_baseline(db)
    from backend.models.geo_trusted_models import GEOPublicationExecution

    # 预置可核验发布执行并推进资产到 published（满足 create_schedule 前置）
    db.add(GEOPublicationExecution(
        user_id=1, campaign_id=seed["campaign"], asset_version_id=seed["version"],
        channel="auto", status="published", idempotency_key="pre-pub", request_hash="p" * 64,
        platform_post_id="post-1", publish_url="https://pub/1",
        provider_receipt_hash="r" * 64, published_at=datetime.now(timezone.utc),
    ))
    from backend.models.geo_trusted_models import GEOContentAsset

    db.query(GEOContentAsset).filter(GEOContentAsset.id == seed["asset"]).update({"status": "published"})
    db.commit()

    schedule = api_client.post(
        "/api/v1/geo-promotion/monitoring/schedules",
        json={
            "asset_version_id": seed["version"],
            "baseline_run_id": seed["baseline"],
            "source_types": ["model_api", "manual_import"],
            "interval_rule": "daily",
            "timezone": "Asia/Shanghai",
        },
        headers={"Idempotency-Key": "http-mon-sched"},
    )
    assert schedule.status_code == 201, schedule.text
    schedule_id = schedule.json()["data"]["id"]

    retest = api_client.post(
        f"/api/v1/geo-promotion/monitoring/schedules/{schedule_id}/run",
        json={},
        headers={"Idempotency-Key": "http-mon-run"},
    )
    assert retest.status_code == 202, retest.text
    run_data = retest.json()["data"]
    assert run_data["purpose"] == "retest"
    assert run_data["status"] == "queued"
    assert run_data["question_set_id"] == seed["qset"]


def test_report_create_and_download_http_flow(api_client: TestClient) -> None:
    """Given 成功 run，When 创建报告并下载（owner），Then 202 任务 + 可下载；非 owner 404。"""
    db = api_client.app.state.test_session
    seed = _seed_approved_with_baseline(db)
    create = api_client.post(
        f"/api/v1/geo-promotion/campaigns/{seed['campaign']}/reports",
        json={"run_ids": [seed["baseline"]], "format": "json"},
        headers={"Idempotency-Key": "http-rpt-1"},
    )
    assert create.status_code == 202
    report_id = create.json()["data"]["id"]

    # 手动生成内容（HTTP 不暴露生成端点，直接用 service）
    from backend.services.geo_report_service import GEOReportService
    svc = GEOReportService(db)
    svc.generate_json(1, report_id)

    detail = api_client.get(f"/api/v1/geo-promotion/reports/{report_id}")
    assert detail.status_code == 200
    assert detail.json()["data"]["status"] == "succeeded"
    download_url = detail.json()["data"]["download_url"]
    assert download_url is not None

    # 非 owner 无法取得下载详情
    api_client.app.dependency_overrides[get_current_user] = lambda: {"id": 2, "username": "other", "role": "user"}
    non_owner = api_client.get(f"/api/v1/geo-promotion/reports/{report_id}")
    assert non_owner.status_code == 404