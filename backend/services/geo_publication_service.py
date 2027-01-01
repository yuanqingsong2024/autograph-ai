"""可信 GEO 发布服务。"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Mapping

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOContentAsset,
    GEOEvidenceAttachment,
    GEOPublicationExecution,
)
from backend.repositories.geo_monitoring_repository import (
    GEOPublicationRepository,
    IdempotencyConflictError,
)
from backend.schemas.geo_trusted import ManualPublicationConfirm, PublicationCreate
from backend.services.geo_publisher_adapter import (
    PublicationReceipt,
    PublisherAdapter,
    PublisherAdapterError,
    parse_publication_receipt,
)


class GEOPublicationError(RuntimeError):
    """发布服务领域错误。"""

    def __init__(self, message: str, error_code: str) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class GEOPublicationService:
    """负责批准版本的发布状态机和资产状态推进。"""

    def __init__(
        self,
        db: Session,
        adapters: Mapping[str, PublisherAdapter] | None = None,
        configured_channels: set[str] | None = None,
        manual_channels: set[str] | None = None,
    ) -> None:
        self.db = db
        self.repository = GEOPublicationRepository(db)
        self.adapters = adapters or {}
        self.configured_channels = configured_channels
        self.manual_channels = manual_channels or {"manual", "manual_import", "offline"}

    @staticmethod
    def _request_hash(data: PublicationCreate) -> str:
        payload = data.model_dump(mode="json")
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def _get_asset_version(self, user_id: int, asset_version_id: int) -> GEOAssetVersion:
        version = self.db.query(GEOAssetVersion).filter(
            GEOAssetVersion.id == asset_version_id,
            GEOAssetVersion.user_id == user_id,
        ).first()
        if version is None:
            raise GEOPublicationError("资产版本不存在", "GEO_NOT_FOUND")
        if version.approval_status != "approved":
            raise GEOPublicationError("只有已批准资产版本可以发布", "GEO_ASSET_INVALID_STATE")
        return version

    def _channel_is_configured(self, channel: str, config_ref: str | None) -> bool:
        if channel in self.manual_channels or channel == "recorded_only":
            return True
        if self.configured_channels is not None:
            return channel in self.configured_channels
        return channel in self.adapters

    def create_execution(
        self,
        user_id: int,
        data: PublicationCreate,
        idempotency_key: str | None = None,
        request_hash: str | None = None,
    ) -> GEOPublicationExecution:
        """校验批准版本、落库并执行发布；外部调用不持有数据库事务。"""
        normalized_hash = request_hash or self._request_hash(data)
        key = idempotency_key or normalized_hash
        version = self._get_asset_version(user_id, data.asset_version_id)
        asset = self.db.query(GEOContentAsset).filter(
            GEOContentAsset.id == version.asset_id,
            GEOContentAsset.user_id == user_id,
        ).first()
        if asset is None:
            raise GEOPublicationError("资产不存在", "GEO_NOT_FOUND")

        try:
            execution = self.repository.create_execution(
                user_id,
                campaign_id=asset.campaign_id,
                asset_version_id=version.id,
                channel=data.channel,
                status="queued",
                idempotency_key=key,
                request_hash=normalized_hash,
                receipt_metadata={"schema_version": 1, "config_ref": data.config_ref},
            )
        except IdempotencyConflictError as exc:
            raise GEOPublicationError(str(exc), "GEO_IDEMPOTENCY_CONFLICT") from exc

        if execution.status != "queued":
            return execution
        claimed = self.repository.claim_execution(user_id, execution.id, f"publication:{user_id}")
        if claimed is None:
            return self.repository.get_execution(user_id, execution.id) or execution
        if data.channel == "recorded_only":
            return self.repository.update_execution_status(
                user_id,
                execution.id,
                "recorded_only",
                error_code="GEO_RECORDED_ONLY",
                error_summary="仅记录本地发布事实，未调用外部渠道",
            ) or execution
        if data.channel in self.manual_channels:
            return self.repository.update_execution_status(
                user_id,
                execution.id,
                "awaiting_manual_confirmation",
            ) or execution
        if not self._channel_is_configured(data.channel, data.config_ref):
            return self.repository.update_execution_status(
                user_id,
                execution.id,
                "failed",
                error_code="GEO_CREDENTIAL_NOT_CONFIGURED",
                error_summary="发布渠道未配置",
            ) or execution

        adapter = self.adapters.get(data.channel)
        if adapter is None:
            return self.repository.update_execution_status(
                user_id,
                execution.id,
                "failed",
                error_code="GEO_ADAPTER_UNAVAILABLE",
                error_summary="发布适配器不可用",
            ) or claimed
        self.db.refresh(version)
        self.db.expunge(version)
        self.db.commit()
        try:
            raw_receipt = adapter.publish(version, data.config_ref)
            receipt = parse_publication_receipt(raw_receipt)
        except TimeoutError as exc:
            return self.repository.update_execution_status(
                user_id,
                execution.id,
                "awaiting_manual_confirmation",
                error_code="GEO_PUBLICATION_RESULT_UNKNOWN",
                error_summary=str(exc),
            ) or claimed
        except (PublisherAdapterError, ConnectionError, ValueError) as exc:
            return self.repository.update_execution_status(
                user_id,
                execution.id,
                "failed",
                error_code="GEO_ADAPTER_UNAVAILABLE",
                error_summary=str(exc),
            ) or claimed
        if not any((receipt.platform_post_id, receipt.publish_url, receipt.provider_receipt_hash)):
            return self.repository.update_execution_status(
                user_id,
                execution.id,
                "awaiting_manual_confirmation",
                error_code="GEO_PUBLICATION_RECEIPT_REQUIRED",
                error_summary="外部发布结果缺少可核验回执，需要人工确认",
            ) or claimed
        published = self.repository.update_execution_status(
            user_id,
            execution.id,
            "published",
            platform_post_id=receipt.platform_post_id,
            publish_url=receipt.publish_url,
            provider_receipt_hash=receipt.provider_receipt_hash,
            receipt_metadata={"schema_version": 1, **dict(receipt.metadata or {})},
            published_at=datetime.now(timezone.utc),
            lease_owner=None,
            lease_expires_at=None,
        ) or claimed
        asset.status = "published"
        self.db.commit()
        return published

    def confirm_manual(
        self,
        user_id: int,
        execution_id: int,
        data: ManualPublicationConfirm,
    ) -> GEOPublicationExecution:
        """使用 URL 或用户隔离证据确认人工发布。"""
        execution = self.repository.get_execution(user_id, execution_id)
        if execution is None:
            raise GEOPublicationError("发布执行不存在", "GEO_NOT_FOUND")
        if data.modified_on and data.modified_on > datetime.now(timezone.utc).date():
            raise GEOPublicationError("修改日期不能晚于今天（UTC）", "GEO_INVALID_FILTER")
        if execution.status == "published" and execution.channel in self.manual_channels and data.url:
            if execution.publish_url and execution.publish_url != data.url:
                raise GEOPublicationError("已有发布地址不能覆盖，请新建发布记录", "GEO_PUBLICATION_INVALID_STATE")
            if not execution.publish_url:
                metadata = dict(execution.receipt_metadata or {})
                if data.modified_on:
                    metadata["modified_on"] = data.modified_on.isoformat()
                self.db.query(GEOPublicationExecution).filter_by(
                    user_id=user_id, id=execution_id, status="published", publish_url=None,
                ).update({"publish_url": data.url, "receipt_metadata": metadata}, synchronize_session=False)
                self.db.commit()
                self.db.refresh(execution)
                if execution.publish_url != data.url:
                    raise GEOPublicationError("发布地址已变更，请刷新", "GEO_PUBLICATION_INVALID_STATE")
            return execution
        if execution.status != "awaiting_manual_confirmation":
            raise GEOPublicationError("当前发布状态不允许人工确认", "GEO_PUBLICATION_INVALID_STATE")
        if data.url is None and data.evidence_id is None:
            raise GEOPublicationError("人工确认需要 URL 或证据", "GEO_EVIDENCE_REQUIRED")
        if data.url is not None and not data.url.startswith(("http://", "https://")):
            raise GEOPublicationError("发布 URL 必须使用 HTTP(S)", "GEO_EVIDENCE_REQUIRED")
        if data.evidence_id is not None:
            evidence = self.db.query(GEOEvidenceAttachment).filter(
                GEOEvidenceAttachment.id == data.evidence_id,
                GEOEvidenceAttachment.user_id == user_id,
            ).first()
            if evidence is None:
                raise GEOPublicationError("发布证据不存在", "GEO_EVIDENCE_REQUIRED")
        confirmed = self.repository.update_execution_status(
            user_id,
            execution_id,
            "published",
            publish_url=data.url,
            receipt_metadata={
                "schema_version": 1,
                "manual_confirmation": True,
                "modified_on": data.modified_on.isoformat() if data.modified_on else None,
                "evidence_id": data.evidence_id,
            },
            published_at=datetime.now(timezone.utc),
        )
        if confirmed is None:
            raise GEOPublicationError("发布执行不存在", "GEO_NOT_FOUND")
        version = self._get_asset_version(user_id, execution.asset_version_id)
        asset = self.db.query(GEOContentAsset).filter(
            GEOContentAsset.id == version.asset_id,
            GEOContentAsset.user_id == user_id,
        ).first()
        if asset is not None:
            asset.status = "published"
            self.db.commit()
        return confirmed

    def mark_monitoring(self, user_id: int, asset_version_id: int) -> GEOContentAsset:
        """将已发布资产推进到监测状态。"""
        version = self._get_asset_version(user_id, asset_version_id)
        asset = self.db.query(GEOContentAsset).filter(
            GEOContentAsset.id == version.asset_id,
            GEOContentAsset.user_id == user_id,
        ).first()
        if asset is None:
            raise GEOPublicationError("资产不存在", "GEO_NOT_FOUND")
        if asset.status != "published":
            raise GEOPublicationError("只有已发布资产可以进入监测", "GEO_ASSET_INVALID_STATE")
        asset.status = "monitoring"
        self.db.commit()
        self.db.refresh(asset)
        return asset

    @staticmethod
    def is_success(execution: GEOPublicationExecution) -> bool:
        return execution.status == "published"

    def publication_success_rate(self, user_id: int, asset_version_id: int | None = None) -> float | None:
        executions = self.repository.list_executions(
            user_id,
            asset_version_id=asset_version_id,
            limit=10_000,
        )
        terminal = [execution for execution in executions if execution.status in {"published", "recorded_only"}]
        if not terminal:
            return None
        return sum(self.is_success(execution) for execution in terminal) / len(terminal)
