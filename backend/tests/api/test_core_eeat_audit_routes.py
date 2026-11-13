"""CORE-EEAT 审计 API 集成测试（真实 DB + 真实 vendored scorer）。

覆盖（验收 C/D）：
- POST /assets/{id}/versions/{vid}/core-eeat-audit 正常审计 ⇒ 200 + 落库 + **扣配额**
- 审计执行失败（scorer 非零退出）⇒ 200 + NOT_SCORED + **退配额**
- runtime 不可用（vendor 缺文件）⇒ 200 + NOT_SCORED + **未扣配额**
- 二票否决 BLOCK ⇒ 落库联动 overall_passed=false；随后送审被拒 GEO_CORE_EEAT_BLOCKED
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.models.db_models import Base, User
from backend.models.geo_trusted_models import GEOAssetVersion, GEOContentAsset
from backend.routers.geo_promotion import router
from backend.routers.geo_promotion_support import reset_idempotency
from backend.services.core_eeat_audit_service import VETO_ITEM_IDS, all_item_ids
from backend.services.org_context import resolve_quota_subject
from backend.services.quota_engine import QuotaFeature, get_quota_engine

REPO_ROOT = Path(__file__).resolve().parents[3]
VENDOR_ROOT = REPO_ROOT / "backend" / "vendor" / "aaron-marketing-skills-v20.2.0"
# 仅供「显式入参」使用（请求体 observed_at / item evidence）：服务端收到显式值即原样透传。
# 禁止在「缺省路径」（请求体不传 observed_at → 服务端取 date.today()）的断言中引用本常量 ——
# 跨日必红（BUG-CROSSDAY-01）；缺省路径只能断言 == date.today().isoformat()（见 test_audit_without_observed_at_defaults_to_today）。
OBSERVED_AT = "2026-11-12"
USER = {"id": 1, "username": "owner", "role": "user"}


def _make_items(
    fail_ids: tuple[str, ...] = (),
    unknown_ids: tuple[str, ...] = (),
    bad_state: bool = False,
) -> list[dict]:
    items = []
    for item_id in all_item_ids():
        if item_id in unknown_ids:
            items.append({"id": item_id, "state": "unknown", "reason": "缺少证据"})
            continue
        state = "fail" if item_id in fail_ids else "pass"
        items.append({
            "id": item_id,
            "state": state,
            "reason": "依据正文观察",
            "evidence": {
                "type": "measured",
                "source": "正文第 1 段",
                "observed_at": OBSERVED_AT,
                "confidence": "high",
            },
        })
    if bad_state:
        items[0]["state"] = "bogus"
    return items


@pytest.fixture
def api_client() -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    session.add(User(id=1, username="owner", password_hash="hash"))
    session.commit()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: USER
    app.dependency_overrides[get_db] = lambda: session
    app.state.test_session = session
    reset_idempotency()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def _seed_draft(db: Session) -> tuple[int, int]:
    asset = GEOContentAsset(user_id=1, campaign_id=10, title="待审内容", status="draft")
    db.add(asset)
    db.flush()
    version = GEOAssetVersion(
        user_id=1,
        asset_id=asset.id,
        version=1,
        title="待审内容",
        content="正文",
        content_hash="b" * 64,
        quality_report={"schema_version": 1, "overall_passed": True},
        approval_status="draft",
    )
    db.add(version)
    db.commit()
    return asset.id, version.id


def _quota_used(feature: str = QuotaFeature.CORE_EEAT_AUDIT) -> int:
    subject = resolve_quota_subject(USER["id"], USER)
    usage = asyncio.run(
        get_quota_engine().get_usage(subject=subject.key, plan=subject.plan, feature=feature)
    )
    return usage["used"]


def test_audit_success_persists_and_consumes_quota(api_client: TestClient) -> None:
    """Given 80 项全 pass，When 审计，Then 200+SHIP、落库、配额 +1，送审可放行。"""
    db = api_client.app.state.test_session
    asset_id, version_id = _seed_draft(db)
    before = _quota_used()

    resp = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/versions/{version_id}/core-eeat-audit",
        json={
            "content_type": "product-review",
            "observed_at": OBSERVED_AT,
            "items": _make_items(),
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]["core_eeat"]
    assert data["verdict"] == "SHIP"
    assert data["score_state"] == "SCORED"
    assert data["upstream_version"] == "20.2.0"
    assert data["license"] == "Apache-2.0"
    assert data["veto_items_failed"] == []

    # 落库校验（独立字段 + 不覆盖原有报告结构）
    db.expire_all()
    version = db.query(GEOAssetVersion).filter(GEOAssetVersion.id == version_id).first()
    report = version.quality_report
    assert report["core_eeat"]["verdict"] == "SHIP"
    assert report["overall_passed"] is True
    assert report["schema_version"] == 1  # 原报告键保持

    # 配额 +1
    assert _quota_used() == before + 1

    # SHIP 送审放行（人审仍需）
    submit = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/review-submissions",
        json={"version_id": version_id},
    )
    assert submit.status_code == 200


def test_audit_without_observed_at_defaults_to_today(api_client: TestClient) -> None:
    """Given 请求体不传 observed_at，When 审计，Then 响应 observed_at == 当天（契约缺省=当前日期）。

    动态断言（== date.today().isoformat()），与墙钟日期无关：任何一天运行，
    服务端缺省取当天（core_eeat_audit_service L433），断言侧同进程同本地时区取当天，恒等。
    """
    db = api_client.app.state.test_session
    asset_id, version_id = _seed_draft(db)

    resp = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/versions/{version_id}/core-eeat-audit",
        json={"content_type": "product-review", "items": _make_items()},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]["core_eeat"]
    assert data["observed_at"] == date.today().isoformat()


def test_audit_block_links_overall_passed_and_blocks_submission(api_client: TestClient) -> None:
    """Given 两票否决，When 审计后送审，Then 落库 false + 送审 409 GEO_CORE_EEAT_BLOCKED。"""
    db = api_client.app.state.test_session
    asset_id, version_id = _seed_draft(db)

    resp = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/versions/{version_id}/core-eeat-audit",
        json={
            "content_type": "product-review",
            "items": _make_items(fail_ids=("C01", "R10")),
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]["core_eeat"]
    assert data["verdict"] == "BLOCK"
    assert data["veto_items_failed"] == ["CORE-EEAT-C01", "CORE-EEAT-R10"]
    assert "final_score" not in data

    db.expire_all()
    report = db.query(GEOAssetVersion).filter(GEOAssetVersion.id == version_id).first().quality_report
    assert report["overall_passed"] is False
    assert report["error_code"] == "GEO_CORE_EEAT_BLOCKED"

    submit = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/review-submissions",
        json={"version_id": version_id},
    )
    assert submit.status_code == 409
    assert submit.json()["error_code"] == "GEO_CORE_EEAT_BLOCKED"


def test_audit_runtime_unavailable_does_not_charge(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Given scorer 运行时不可用，When 审计，Then 200+NOT_SCORED 且配额不变（未提供服务不扣费）。"""
    db = api_client.app.state.test_session
    asset_id, version_id = _seed_draft(db)
    broken_root = tmp_path / "broken-vendor"
    broken_root.mkdir()
    monkeypatch.setenv("CORE_EEAT_VENDOR_ROOT", str(broken_root))
    before = _quota_used()

    resp = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/versions/{version_id}/core-eeat-audit",
        json={"content_type": "product-review", "items": _make_items()},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]["core_eeat"]
    assert data["score_state"] == "NOT_SCORED"
    assert data["status"] == "BLOCKED"
    assert data["verdict"] == "UNDECIDED"
    assert "raw_score" not in data and "final_score" not in data
    assert "runtime_error" in data
    assert _quota_used() == before


def test_audit_scorer_failure_refunds_quota(api_client: TestClient) -> None:
    """Given 观察含非法 state（scorer 非零退出），When 审计，Then NOT_SCORED + 配额退回。"""
    db = api_client.app.state.test_session
    asset_id, version_id = _seed_draft(db)
    before = _quota_used()

    resp = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/versions/{version_id}/core-eeat-audit",
        json={
            "content_type": "product-review",
            "items": _make_items(bad_state=True),
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]["core_eeat"]
    assert data["score_state"] == "NOT_SCORED"
    assert "raw_score" not in data and "final_score" not in data
    assert "runtime_error" in data

    # 失败退配额：用量恢复
    assert _quota_used() == before


def test_audit_undecided_is_not_failure(api_client: TestClient) -> None:
    """Given 缺证据 unknown 项，When 审计，Then NOT_SCORED/UNDECIDED、不算失败、送审可放行。"""
    db = api_client.app.state.test_session
    asset_id, version_id = _seed_draft(db)

    resp = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/versions/{version_id}/core-eeat-audit",
        json={
            "content_type": "product-review",
            "items": _make_items(unknown_ids=("T04",)),
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]["core_eeat"]
    assert data["score_state"] == "NOT_SCORED"
    assert data["verdict"] == "UNDECIDED"
    assert "raw_score" not in data and "final_score" not in data

    db.expire_all()
    report = db.query(GEOAssetVersion).filter(GEOAssetVersion.id == version_id).first().quality_report
    assert report["overall_passed"] is True  # 不算失败

    submit = api_client.post(
        f"/api/v1/geo-promotion/assets/{asset_id}/review-submissions",
        json={"version_id": version_id},
    )
    assert submit.status_code == 200  # 默认放行（不得当 SHIP 由前端展示口径保证）


def test_audit_skips_quota_when_asset_not_found(api_client: TestClient) -> None:
    """Given 资产不存在，When 审计，Then 404 且不扣配额。"""
    before = _quota_used()
    resp = api_client.post(
        "/api/v1/geo-promotion/assets/999/versions/999/core-eeat-audit",
        json={"items": _make_items()},
    )
    assert resp.status_code == 404
    assert _quota_used() == before