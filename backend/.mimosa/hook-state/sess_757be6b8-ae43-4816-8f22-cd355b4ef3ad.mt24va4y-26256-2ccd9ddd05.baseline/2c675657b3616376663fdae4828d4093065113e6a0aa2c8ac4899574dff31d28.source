"""可信 GEO 内容资产和资产版本仓储。"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import event
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import get_history

from backend.models.geo_trusted_models import GEOAssetVersion, GEOContentAsset


class AssetRepositoryError(RuntimeError):
    """资产仓储错误。"""


class InvalidAssetTransitionError(AssetRepositoryError):
    """资产状态迁移不合法。"""


class VersionImmutableError(AssetRepositoryError):
    """已批准资产版本不可修改或删除。"""


@event.listens_for(GEOAssetVersion, "before_update")
def _reject_approved_version_update(mapper: object, connection: object, target: GEOAssetVersion) -> None:
    """阻止已批准版本的任何字段更新。"""
    history = get_history(target, "approval_status")
    if target.approval_status != "approved":
        return
    changed = {
        key for key in target.__table__.columns.keys()
        if get_history(target, key).has_changes()
    }
    if history.has_changes() and history.deleted and history.deleted[0] != "approved":
        if changed - {"approval_status", "approved_by", "approved_at", "review_reason"}:
            raise VersionImmutableError("批准时不可修改资产内容")
        return
    if changed:
        raise VersionImmutableError("已批准资产版本不可修改")


@event.listens_for(GEOAssetVersion, "before_delete")
def _reject_approved_version_delete(mapper: object, connection: object, target: GEOAssetVersion) -> None:
    """阻止删除已批准版本。"""
    if target.approval_status == "approved":
        raise VersionImmutableError("已批准资产版本不可删除")


class GEOAssetRepository:
    """内容资产及版本的持久化和状态迁移。"""

    asset_transitions: dict[str, set[str]] = {
        "draft": {"pending_review"},
        "pending_review": {"approved", "draft"},
        "approved": {"published"},
        "published": {"monitoring"},
        "monitoring": set(),
    }
    version_transitions: dict[str, set[str]] = {
        "draft": {"pending_review"},
        "pending_review": {"approved", "rejected"},
        "approved": set(),
        "rejected": set(),
    }

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_asset(self, user_id: int, *, commit: bool = True, **fields: object) -> GEOContentAsset:
        """创建内容资产。"""
        asset = GEOContentAsset(user_id=user_id, **fields)
        self.db.add(asset)
        self.db.flush()
        if commit:
            self.db.commit()
            self.db.refresh(asset)
        return asset

    def get_asset(self, user_id: int, asset_id: int) -> GEOContentAsset | None:
        """按用户查询内容资产。"""
        return self.db.query(GEOContentAsset).filter(
            GEOContentAsset.id == asset_id,
            GEOContentAsset.user_id == user_id,
        ).first()

    def list_assets(
        self,
        user_id: int,
        *,
        campaign_id: int | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[GEOContentAsset]:
        """列出内容资产。"""
        query = self.db.query(GEOContentAsset).filter(GEOContentAsset.user_id == user_id)
        if campaign_id is not None:
            query = query.filter(GEOContentAsset.campaign_id == campaign_id)
        if status is not None:
            query = query.filter(GEOContentAsset.status == status)
        return query.order_by(GEOContentAsset.id.desc()).offset(offset).limit(limit).all()

    def update_asset_status(
        self,
        user_id: int,
        asset_id: int,
        status: str,
        *,
        commit: bool = True,
    ) -> GEOContentAsset | None:
        """按状态机更新资产状态。"""
        asset = self.get_asset(user_id, asset_id)
        if asset is None:
            return None
        if status != asset.status and status not in self.asset_transitions.get(asset.status, set()):
            raise InvalidAssetTransitionError(f"资产不能从 {asset.status} 转换为 {status}")
        asset.status = status
        if commit:
            self.db.commit()
            self.db.refresh(asset)
        return asset

    def create_version(self, user_id: int, asset_id: int, *, commit: bool = True, **fields: object) -> GEOAssetVersion:
        """为资产创建不可变内容版本。"""
        asset = self.get_asset(user_id, asset_id)
        if asset is None:
            raise AssetRepositoryError("资产不存在")
        latest = self.db.query(GEOAssetVersion.version).filter(
            GEOAssetVersion.user_id == user_id,
            GEOAssetVersion.asset_id == asset_id,
        ).order_by(GEOAssetVersion.version.desc()).first()
        version = GEOAssetVersion(
            user_id=user_id,
            asset_id=asset_id,
            version=(latest[0] + 1 if latest else 1),
            **fields,
        )
        self.db.add(version)
        self.db.flush()
        if commit:
            self.db.commit()
            self.db.refresh(version)
        return version

    def get_version(self, user_id: int, version_id: int) -> GEOAssetVersion | None:
        """按用户查询资产版本。"""
        return self.db.query(GEOAssetVersion).filter(
            GEOAssetVersion.id == version_id,
            GEOAssetVersion.user_id == user_id,
        ).first()

    def list_versions(self, user_id: int, asset_id: int, *, offset: int = 0, limit: int = 100) -> list[GEOAssetVersion]:
        """列出资产版本。"""
        return self.db.query(GEOAssetVersion).filter(
            GEOAssetVersion.user_id == user_id,
            GEOAssetVersion.asset_id == asset_id,
        ).order_by(GEOAssetVersion.version.desc()).offset(offset).limit(limit).all()

    def update_version_status(
        self,
        user_id: int,
        version_id: int,
        status: str,
        *,
        approved_by: int | None = None,
        approved_at: datetime | None = None,
        review_reason: str | None = None,
        commit: bool = True,
    ) -> GEOAssetVersion | None:
        """按状态机更新版本审批状态。"""
        version = self.get_version(user_id, version_id)
        if version is None:
            return None
        if status != version.approval_status and status not in self.version_transitions.get(version.approval_status, set()):
            raise InvalidAssetTransitionError(f"版本不能从 {version.approval_status} 转换为 {status}")
        version.approval_status = status
        if status == "approved":
            version.approved_by = approved_by
            version.approved_at = approved_at or datetime.now(timezone.utc)
        if review_reason is not None:
            version.review_reason = review_reason
        if commit:
            self.db.commit()
            self.db.refresh(version)
        return version

    def commit(self) -> None:
        """提交当前资产和版本事务。"""
        self.db.commit()
