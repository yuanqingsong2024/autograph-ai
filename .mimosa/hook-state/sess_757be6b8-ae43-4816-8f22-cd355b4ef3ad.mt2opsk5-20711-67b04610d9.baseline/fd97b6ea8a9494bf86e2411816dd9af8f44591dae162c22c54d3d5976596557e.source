from collections.abc import Iterator
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.models.db_models import Base
from backend.models.geo_trusted_models import GEOAssetVersion, GEOContentAsset
from backend.schemas.geo_trusted import ManualPublicationConfirm, PublicationCreate
from backend.services.geo_publication_service import (
    GEOPublicationService,
    PublicationReceipt,
    PublisherAdapter,
)


class ReceiptPublisher:
    def publish(self, asset_version: GEOAssetVersion, config_ref: str | None) -> PublicationReceipt:
        return PublicationReceipt(
            platform_post_id="post-123",
            publish_url="https://publisher.example/posts/123",
            provider_receipt_hash="c" * 64,
        )


class UnexpectedPublisher:
    def publish(self, asset_version: GEOAssetVersion, config_ref: str | None) -> PublicationReceipt:
        raise AssertionError("仅记录或人工渠道不应调用外部适配器")


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    session = factory()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def approved_version(db: Session) -> GEOAssetVersion:
    asset = GEOContentAsset(user_id=1, campaign_id=10, title="已批准内容", status="approved")
    db.add(asset)
    db.flush()
    version = GEOAssetVersion(
        user_id=1,
        asset_id=asset.id,
        version=1,
        title="已批准内容",
        content="正文",
        content_hash="a" * 64,
        approval_status="approved",
        approved_by=1,
        approved_at=datetime.now(timezone.utc),
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def test_unconfigured_channel_does_not_reach_published(db: Session, approved_version: GEOAssetVersion) -> None:
    # 前置条件（Given）：自动发布器存在，但渠道未配置。
    service = GEOPublicationService(
        db,
        adapters={"auto": ReceiptPublisher()},
        configured_channels=set(),
    )

    # 操作（When）：创建自动渠道发布执行。
    execution = service.create_execution(
        1,
        PublicationCreate(asset_version_id=approved_version.id, channel="auto", config_ref="publisher-config"),
        idempotency_key="unconfigured",
    )

    # 结果（Then）：未配置渠道明确失败且不误报发布成功。
    assert execution.status == "failed"
    assert execution.error_code == "GEO_CREDENTIAL_NOT_CONFIGURED"
    assert execution.status != "published"


def test_recorded_only_never_counts_as_success(db: Session, approved_version: GEOAssetVersion) -> None:
    # 前置条件（Given）：发布请求明确选择仅本地记录。
    service = GEOPublicationService(db, adapters={"recorded_only": UnexpectedPublisher()})

    # 操作（When）：创建仅记录执行。
    execution = service.create_execution(
        1,
        PublicationCreate(asset_version_id=approved_version.id, channel="recorded_only"),
        idempotency_key="record-only",
    )

    # 结果（Then）：终态为 recorded_only 而非 published。
    assert execution.status == "recorded_only"
    assert execution.published_at is None
    assert service.is_success(execution) is False
    assert service.publication_success_rate(1, approved_version.id) == 0.0


def test_auto_channel_with_receipt_reaches_published(db: Session, approved_version: GEOAssetVersion) -> None:
    # 前置条件（Given）：自动渠道已配置且发布器返回可核验回执。
    service = GEOPublicationService(
        db,
        adapters={"auto": ReceiptPublisher()},
        configured_channels={"auto"},
    )

    # 操作（When）：执行自动发布。
    execution = service.create_execution(
        1,
        PublicationCreate(asset_version_id=approved_version.id, channel="auto", config_ref="publisher-config"),
        idempotency_key="auto-receipt",
    )

    # 结果（Then）：只有有回执的执行进入 published，并推进资产状态。
    assert execution.status == "published"
    assert execution.platform_post_id == "post-123"
    assert execution.publish_url == "https://publisher.example/posts/123"
    assert execution.provider_receipt_hash == "c" * 64
    assert service.is_success(execution) is True
    assert service.publication_success_rate(1, approved_version.id) == 1.0
    asset = db.query(GEOContentAsset).filter(GEOContentAsset.id == approved_version.asset_id).one()
    assert asset.status == "published"


def test_manual_channel_requires_confirmation(db: Session, approved_version: GEOAssetVersion) -> None:
    # 前置条件（Given）：人工渠道不调用外部发布器。
    service = GEOPublicationService(db, adapters={"manual": UnexpectedPublisher()})
    execution = service.create_execution(
        1,
        PublicationCreate(asset_version_id=approved_version.id, channel="manual"),
        idempotency_key="manual-confirm",
    )
    assert execution.status == "awaiting_manual_confirmation"

    # 操作（When）：用户提供可核验发布 URL 进行确认。
    confirmed = service.confirm_manual(
        1,
        execution.id,
        ManualPublicationConfirm(url="https://publisher.example/manual/123"),
    )

    # 结果（Then）：人工执行仅在确认后进入 published。
    assert confirmed.status == "published"
    assert confirmed.publish_url == "https://publisher.example/manual/123"
    assert confirmed.published_at is not None
