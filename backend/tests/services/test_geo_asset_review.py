"""可信 GEO 资产版本审核服务单元测试。

覆盖：质量门通过/未通过的送审、批准、驳回（创建新 draft）、发布资格校验。
"""

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.models.db_models import Base
from backend.models.geo_trusted_models import GEOAssetVersion, GEOContentAsset
from backend.services.geo_asset_review_service import (
    GEOAssetReviewService,
    AssetReviewError,
)


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    yield session
    session.close()
    engine.dispose()


def _make_asset_and_version(
    db: Session,
    *,
    quality_passed: bool,
    asset_status: str = "draft",
    version_status: str = "draft",
) -> tuple[GEOContentAsset, GEOAssetVersion]:
    asset = GEOContentAsset(user_id=1, campaign_id=10, title="审核内容", status=asset_status)
    db.add(asset)
    db.flush()
    quality = {"schema_version": 1, "overall_passed": quality_passed} if quality_passed else {
        "schema_version": 1, "overall_passed": False, "error_code": "GEO_UNSUPPORTED_FACT",
    }
    version = GEOAssetVersion(
        user_id=1,
        asset_id=asset.id,
        version=1,
        title="审核内容",
        content="正文",
        content_hash="a" * 64,
        quality_report=quality,
        approval_status=version_status,
    )
    db.add(version)
    db.commit()
    db.refresh(asset)
    db.refresh(version)
    return asset, version


def test_submit_review_requires_passed_quality_gate(db: Session) -> None:
    """Given 质量门未通过，When 送审，Then 拒绝并返回 UNSUPPORTED_FACT。"""
    asset, version = _make_asset_and_version(db, quality_passed=False)
    with pytest.raises(AssetReviewError) as exc:
        GEOAssetReviewService(db).submit_for_review(asset.id, version.id, 1)
    assert exc.value.error_code == "GEO_UNSUPPORTED_FACT"


def test_submit_review_moves_asset_and_version_to_pending(db: Session) -> None:
    """Given 质量门通过，When 送审，Then 资产与版本均进入 pending_review。"""
    asset, version = _make_asset_and_version(db, quality_passed=True)
    result = GEOAssetReviewService(db).submit_for_review(asset.id, version.id, 1)
    assert result.status == "pending_review"
    db.refresh(asset)
    db.refresh(version)
    assert asset.status == "pending_review"
    assert version.approval_status == "pending_review"


def test_approve_review_freezes_version_and_promotes_asset(db: Session) -> None:
    """Given pending_review，When 批准，Then 版本 approved、资产 approved、记录审核人/时间/理由。"""
    asset, version = _make_asset_and_version(
        db, quality_passed=True, asset_status="pending_review", version_status="pending_review"
    )
    approved = GEOAssetReviewService(db).review_version(version.id, 1, "approve", "已核验")
    assert approved.approval_status == "approved"
    assert approved.approved_by == 1
    assert approved.approved_at is not None
    assert approved.review_reason == "已核验"
    db.refresh(asset)
    assert asset.status == "approved"


def test_reject_review_creates_new_draft_version(db: Session) -> None:
    """Given pending_review，When 驳回，Then 原版本 rejected 并创建新 draft 版本保留理由。"""
    asset, version = _make_asset_and_version(
        db, quality_passed=True, asset_status="pending_review", version_status="pending_review"
    )
    draft = GEOAssetReviewService(db).review_version(version.id, 1, "reject", "事实存疑")
    db.refresh(version)
    assert version.approval_status == "rejected"
    assert draft.approval_status == "draft"
    assert draft.id != version.id
    assert "review_reason" in (draft.quality_report or {})
    db.refresh(asset)
    assert asset.status == "draft"
    assert asset.current_version_id == draft.id


def test_can_publish_only_for_approved_version(db: Session) -> None:
    """Given 版本未批准，When 校验发布资格，Then False；批准后为 True。"""
    service = GEOAssetReviewService(db)
    asset, version = _make_asset_and_version(
        db, quality_passed=True, asset_status="pending_review", version_status="pending_review"
    )
    assert service.can_publish(1, version.id) is False
    approved = service.review_version(version.id, 1, "approve", "核验通过")
    assert service.can_publish(1, approved.id) is True


def test_review_approve_rejects_from_other_user(db: Session) -> None:
    """Given 版本属于用户 1，When 用户 2 审核，Then 视为版本不存在。"""
    _, version = _make_asset_and_version(
        db, quality_passed=True, asset_status="pending_review", version_status="pending_review"
    )
    service = GEOAssetReviewService(db)
    with pytest.raises(AssetReviewError) as exc:
        service.review_version(version.id, 2, "approve", "x")
    assert "待审核版本" in str(exc.value) or "版本不存在" in str(exc.value)