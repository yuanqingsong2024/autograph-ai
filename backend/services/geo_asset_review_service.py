"""可信 GEO 资产版本审核服务。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session
from backend.models.geo_trusted_models import GEOReviewTask, GEOAssetVersion

from backend.repositories.geo_asset_repository import (
    GEOAssetRepository,
    InvalidAssetTransitionError,
)
from backend.repositories.geo_generation_repository import calculate_content_hash


class AssetReviewError(RuntimeError):
    """资产审核业务错误。"""

    def __init__(self, message: str, error_code: str = "GEO_ASSET_INVALID_STATE") -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class GEOAssetReviewService:
    """执行质量门复核、送审、批准、驳回和发布资格校验。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = GEOAssetRepository(db)

    def submit_for_review(self, asset_id: int, version_id: int, user_id: int, *, commit=True):
        """质量门通过后将草稿资产和版本送入审核。"""
        asset = self.repository.get_asset(user_id, asset_id)
        version = self.repository.get_version(user_id, version_id)
        if asset is None or version is None or version.asset_id != asset_id:
            # 不存在与跨用户（get_* 已绑定 user_id）统一 404，避免资源枚举
            raise AssetReviewError("资产或版本不存在", error_code="GEO_NOT_FOUND")
        if asset.current_version_id not in (None, version.id):
            raise AssetReviewError("版本已变更，请刷新后送审")
        report = version.quality_report or {}
        # CORE-EEAT 门禁（方案 §7.2）：BLOCK（≥2 否决 C01/R10/T04）显式优先否决送审，
        # 无论原四门如何；FIX/UNDECIDED/NOT_SCORED 不在此拦截（保持现状兼容）。
        core = report.get("core_eeat") or {}
        if core.get("verdict") == "BLOCK":
            raise AssetReviewError(
                "CORE-EEAT 存在 2 个及以上否决项，禁止提交审核",
                error_code="GEO_CORE_EEAT_BLOCKED",
            )
        if report.get("overall_passed") is not True:
            error_code = report.get("error_code", "GEO_QUALITY_GATE_FAILED")
            raise AssetReviewError("质量门未通过，不能提交审核", error_code)
        if version.approval_status != "draft" or asset.status != "draft":
            raise AssetReviewError("只有草稿资产版本可以提交审核")
        self.repository.update_version_status(user_id, version_id, "pending_review", commit=False)
        result = self.repository.update_asset_status(user_id, asset_id, "pending_review", commit=False)
        self.db.commit() if commit else self.db.flush()
        return result

    def review_version(self, version_id: int, user_id: int, decision: str, reason: str, *, reviewer_id: int | None = None, commit=True):
        """批准或驳回待审核版本。"""
        version = self.repository.get_version(user_id, version_id)
        if version is None or version.approval_status != "pending_review":
            raise AssetReviewError("只有待审核版本可以审核")
        current = self.repository.get_asset(user_id, version.asset_id)
        if not current or current.current_version_id not in (None, version.id) or current.status != "pending_review":
            raise AssetReviewError("版本已变更，请刷新后审核")
        locked = self.db.query(GEOAssetVersion).filter_by(id=version_id, user_id=user_id).populate_existing().with_for_update().first()
        if not locked or locked.approval_status != "pending_review":
            raise AssetReviewError("版本已变更，请刷新后审核")
        task = self.db.query(GEOReviewTask).filter_by(version_id=version_id).populate_existing().first()
        if (task.reviewer_id if task else None) != reviewer_id:
            raise AssetReviewError("请由当前指派的审核人处理，或先撤回指派")
        if task:
            task.decided_by = reviewer_id or user_id
        if decision == "approve":
            approved = self.repository.update_version_status(
                user_id,
                version_id,
                "approved",
                approved_by=reviewer_id or user_id,
                approved_at=datetime.now(timezone.utc),
                review_reason=reason,
                commit=False,
            )
            if approved is None:
                raise AssetReviewError("资产版本不存在")
            asset = self.repository.get_asset(user_id, version.asset_id)
            if asset is None:
                raise AssetReviewError("资产不存在")
            self.repository.update_asset_status(user_id, asset.id, "approved", commit=False)
            self.db.commit() if commit else self.db.flush()
            return approved
        if decision == "reject":
            rejected = self.repository.update_version_status(
                user_id,
                version_id,
                "rejected",
                review_reason=reason, commit=False,
            )
            if rejected is None:
                raise AssetReviewError("资产版本不存在")
            fields = dict(rejected.quality_report or {})
            structured_fields = dict(fields.get("structured_fields", {}))
            structured_fields["revision_of"] = rejected.id
            draft = self.repository.create_version(
                user_id,
                rejected.asset_id,
                knowledge_snapshot_id=rejected.knowledge_snapshot_id,
                generation_job_id=rejected.generation_job_id,
                title=rejected.title,
                content=rejected.content,
                content_hash=calculate_content_hash(rejected.content, rejected.title, structured_fields),
                knowledge_snapshot_hash=rejected.knowledge_snapshot_hash,
                question_ids=rejected.question_ids,
                quality_report={**{key: fields[key] for key in ("core_eeat", "generation_metadata") if key in fields},
                                "structured_fields": structured_fields, "rejected_from": rejected.id, "review_reason": reason},
                approval_status="draft",
                review_reason=reason,
                commit=False,
            )
            asset = self.repository.get_asset(user_id, rejected.asset_id)
            if asset is not None:
                asset.current_version_id = draft.id
                asset.status = "draft"
                self.db.commit() if commit else self.db.flush()
            return draft
        raise AssetReviewError("审核决定必须是 approve 或 reject")

    def can_publish(self, user_id: int, version_id: int) -> bool:
        """仅允许已批准版本进入发布流程。"""
        version = self.repository.get_version(user_id, version_id)
        return version is not None and version.approval_status == "approved"

    def publish_asset(self, asset_id: int, version_id: int, user_id: int):
        """校验版本已批准后将资产迁移到 published。"""
        asset = self.repository.get_asset(user_id, asset_id)
        version = self.repository.get_version(user_id, version_id)
        if asset is None or version is None or version.asset_id != asset_id:
            raise AssetReviewError("资产或版本不存在")
        if version.approval_status != "approved":
            raise AssetReviewError("只有已批准版本可以发布")
        if asset.status != "approved":
            raise AssetReviewError("只有已批准资产可以发布")
        asset.current_version_id = version.id
        return self.repository.update_asset_status(user_id, asset_id, "published")
