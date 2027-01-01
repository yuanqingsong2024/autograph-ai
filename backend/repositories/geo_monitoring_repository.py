"""可信 GEO 发布、监测和审计仓储。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import set_committed_value

from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOMonitoringSchedule,
    GEOPublicationExecution,
)
from backend.repositories.geo_audit_repository import GEOAuditRepository

JsonValue = str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
RepositoryValue = JsonValue | datetime


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _schedule_with_utc(schedule: GEOMonitoringSchedule | None) -> GEOMonitoringSchedule | None:
    if schedule is not None and schedule.next_run_at is not None:
        set_committed_value(schedule, "next_run_at", _as_utc(schedule.next_run_at))
    return schedule


class GEORepositoryError(RuntimeError):
    """GEO 仓储操作失败。"""


class IdempotencyConflictError(GEORepositoryError):
    """同一幂等键提交了不同请求。"""


class InvalidPublicationTransitionError(GEORepositoryError):
    """发布状态机不允许目标状态。"""


class InvalidAssetVersionStateError(GEORepositoryError):
    """资产版本未批准或不属于目标用户。"""


class InvalidMonitoringStateError(GEORepositoryError):
    """监测计划状态无效。"""


class GEOPublicationRepository:
    """发布执行数据访问与状态迁移。"""

    transitions: dict[str, set[str]] = {
        "queued": {"publishing"},
        "publishing": {"published", "failed", "awaiting_manual_confirmation", "recorded_only"},
        "awaiting_manual_confirmation": {"published", "recorded_only"},
        "failed": {"queued"},
        "published": set(),
        "recorded_only": set(),
    }

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_execution(self, user_id: int, **fields: RepositoryValue) -> GEOPublicationExecution:
        version = self.db.query(GEOAssetVersion).filter(
            GEOAssetVersion.id == fields["asset_version_id"],
            GEOAssetVersion.user_id == user_id,
            GEOAssetVersion.approval_status == "approved",
        ).first()
        if version is None:
            raise InvalidAssetVersionStateError("只有当前用户已批准的资产版本可以发布")
        idempotency_key = str(fields["idempotency_key"])
        request_hash = str(fields["request_hash"])
        existing = self.db.query(GEOPublicationExecution).filter(
            GEOPublicationExecution.user_id == user_id,
            GEOPublicationExecution.idempotency_key == idempotency_key,
        ).first()
        if existing is not None:
            if existing.request_hash != request_hash:
                raise IdempotencyConflictError("幂等键对应的请求内容不一致")
            return existing

        execution = GEOPublicationExecution(user_id=user_id, **fields)
        self.db.add(execution)
        try:
            self.db.commit()
            self.db.refresh(execution)
        except IntegrityError as exc:
            self.db.rollback()
            existing = self.db.query(GEOPublicationExecution).filter(
                GEOPublicationExecution.user_id == user_id,
                GEOPublicationExecution.idempotency_key == idempotency_key,
            ).first()
            if existing is not None and existing.request_hash == request_hash:
                return existing
            raise IdempotencyConflictError("发布幂等键已被占用") from exc
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return execution

    def get_execution(self, user_id: int, execution_id: int) -> GEOPublicationExecution | None:
        return self.db.query(GEOPublicationExecution).filter(
            GEOPublicationExecution.id == execution_id,
            GEOPublicationExecution.user_id == user_id,
        ).first()

    def list_executions(
        self,
        user_id: int,
        *,
        asset_version_id: int | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[GEOPublicationExecution]:
        query = self.db.query(GEOPublicationExecution).filter(
            GEOPublicationExecution.user_id == user_id,
        )
        if asset_version_id is not None:
            query = query.filter(GEOPublicationExecution.asset_version_id == asset_version_id)
        if status is not None:
            query = query.filter(GEOPublicationExecution.status == status)
        return query.order_by(GEOPublicationExecution.id.desc()).offset(offset).limit(limit).all()

    def update_execution_status(
        self,
        user_id: int,
        execution_id: int,
        status: str,
        **fields: RepositoryValue,
    ) -> GEOPublicationExecution | None:
        execution = self.get_execution(user_id, execution_id)
        if execution is None:
            return None
        # expire_on_commit=False 会话下同步 UPDATE 不会刷新 identity map，
        # 强制 refresh 拿到 DB 最新状态，避免按 stale 状态误判非法迁移。
        self.db.refresh(execution)
        if status != execution.status and status not in self.transitions.get(execution.status, set()):
            raise InvalidPublicationTransitionError(
                f"发布不能从 {execution.status} 转换为 {status}"
            )
        execution.status = status
        if status != "publishing":
            execution.lease_owner = None
            execution.lease_expires_at = None
        for key, value in fields.items():
            if hasattr(execution, key):
                setattr(execution, key, value)
        self.db.commit()
        self.db.refresh(execution)
        return execution

    def claim_execution(
        self,
        user_id: int,
        execution_id: int,
        lease_owner: str,
        lease_seconds: int = 300,
        now: datetime | None = None,
    ) -> GEOPublicationExecution | None:
        current = _as_utc(now or datetime.now(timezone.utc))
        expires = current + timedelta(seconds=lease_seconds)
        updated = self.db.query(GEOPublicationExecution).filter(
            GEOPublicationExecution.id == execution_id,
            GEOPublicationExecution.user_id == user_id,
            GEOPublicationExecution.status.in_(["queued", "publishing"]),
            or_(
                GEOPublicationExecution.lease_expires_at.is_(None),
                GEOPublicationExecution.lease_expires_at <= current,
            ),
        ).update(
            {
                "status": "publishing",
                "lease_owner": lease_owner,
                "lease_expires_at": expires,
                "attempt_count": GEOPublicationExecution.attempt_count + 1,
            },
            synchronize_session=False,
        )
        self.db.commit()
        if updated != 1:
            return None
        return self.get_execution(user_id, execution_id)


class GEOMonitoringRepository:
    """监测计划数据访问与到期租约领取。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_schedule(self, user_id: int, **fields: RepositoryValue) -> GEOMonitoringSchedule:
        next_run_at = fields.get("next_run_at")
        if isinstance(next_run_at, datetime):
            fields["next_run_at"] = _as_utc(next_run_at)
        schedule = GEOMonitoringSchedule(user_id=user_id, **fields)
        self.db.add(schedule)
        try:
            self.db.commit()
            self.db.refresh(schedule)
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return _schedule_with_utc(schedule) or schedule

    def get_schedule(self, user_id: int, schedule_id: int) -> GEOMonitoringSchedule | None:
        schedule = self.db.query(GEOMonitoringSchedule).filter(
            GEOMonitoringSchedule.id == schedule_id,
            GEOMonitoringSchedule.user_id == user_id,
        ).first()
        return _schedule_with_utc(schedule)

    def list_schedules(
        self,
        user_id: int,
        *,
        campaign_id: int | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[list[GEOMonitoringSchedule], int]:
        """分页列出监测计划，返回 (items, total)。

        C-S3 根因：本方法此前只返回 list，而 `GET /monitoring/schedules` 路由
        用 `schedules, total = service.repository.list_schedules(...)` 解包
        ⇒ `ValueError: too many values to unpack` ⇒ 未捕获 ⇒ 切「效果监测」
        页签即 500。此处与其它仓储方法（list_runs / list_results / list_trackers）
        统一返回 (items, total)，且 total 与过滤条件同源，避免两处口径漂移。
        """
        query = self.db.query(GEOMonitoringSchedule).filter(
            GEOMonitoringSchedule.user_id == user_id,
        )
        if campaign_id is not None:
            query = query.filter(GEOMonitoringSchedule.campaign_id == campaign_id)
        if status is not None:
            query = query.filter(GEOMonitoringSchedule.status == status)
        total = query.count()
        schedules = query.order_by(GEOMonitoringSchedule.id.desc()).offset(offset).limit(limit).all()
        items = [normalized for schedule in schedules if (normalized := _schedule_with_utc(schedule)) is not None]
        return items, total

    def update_schedule(self, user_id: int, schedule_id: int, **fields: RepositoryValue) -> GEOMonitoringSchedule | None:
        schedule = self.get_schedule(user_id, schedule_id)
        if schedule is None:
            return None
        status = fields.get("status")
        if status is not None and status not in {"active", "paused", "completed"}:
            raise InvalidMonitoringStateError("监测计划状态无效")
        if schedule.status == "completed" and status not in {None, "completed"}:
            raise InvalidMonitoringStateError("已完成的监测计划不能重新激活")
        next_run_at = fields.get("next_run_at")
        if isinstance(next_run_at, datetime):
            fields["next_run_at"] = _as_utc(next_run_at)
        for key, value in fields.items():
            if hasattr(schedule, key):
                setattr(schedule, key, value)
        self.db.commit()
        self.db.refresh(schedule)
        return _schedule_with_utc(schedule)

    def claim_due_schedule(
        self,
        lease_owner: str,
        now: datetime | None = None,
        lease_seconds: int = 300,
    ) -> GEOMonitoringSchedule | None:
        if not lease_owner:
            raise GEORepositoryError("领取监测计划需要租约所有者")
        current = _as_utc(now or datetime.now(timezone.utc))
        candidate = self.db.query(GEOMonitoringSchedule).filter(
            GEOMonitoringSchedule.status == "active",
            GEOMonitoringSchedule.next_run_at <= current,
        ).order_by(GEOMonitoringSchedule.next_run_at, GEOMonitoringSchedule.id).first()
        if candidate is None:
            return None
        updated = self.db.query(GEOMonitoringSchedule).filter(
            GEOMonitoringSchedule.id == candidate.id,
            GEOMonitoringSchedule.status == "active",
            GEOMonitoringSchedule.next_run_at <= current,
        ).update(
            {"next_run_at": current + timedelta(seconds=lease_seconds), "updated_at": current},
            synchronize_session=False,
        )
        self.db.commit()
        if updated != 1:
            return None
        self.db.refresh(candidate)
        return _schedule_with_utc(candidate)
