"""GEO 问题集与采样持久化仓储。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import event
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from backend.models.geo_trusted_models import (
    GEOEvidenceAttachment,
    GEOSamplingResult,
    GEOSamplingRun,
)
from backend.repositories.geo_question_set_repository import (
    GEOQuestionSetRepository,
    GEOStateError,
    QuestionSetHashConflictError,
    QuestionSetImmutableError,
)


class InvalidRunTransitionError(GEOStateError):
    """采样运行状态迁移非法。"""


class ImmutableSamplingRecordError(GEOStateError):
    """不可变采样记录被修改或删除。"""


@event.listens_for(GEOSamplingResult, "before_update")
@event.listens_for(GEOSamplingResult, "before_delete")
@event.listens_for(GEOEvidenceAttachment, "before_update")
@event.listens_for(GEOEvidenceAttachment, "before_delete")
def _reject_immutable_sampling_change(mapper, connection, target) -> None:
    raise ImmutableSamplingRecordError("采样结果和证据创建后不可修改或删除")


class GEOSamplingRepository:
    """用户隔离的 Run、Result 与 Evidence 仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_run(self, run: GEOSamplingRun) -> GEOSamplingRun:
        self.db.add(run)
        try:
            self.db.commit()
            self.db.refresh(run)
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return run

    def get_run(self, user_id: int, run_id: int) -> GEOSamplingRun | None:
        return self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == run_id,
            GEOSamplingRun.user_id == user_id,
        ).first()

    def get_run_by_import_batch(self, user_id: int, import_batch_id: str) -> GEOSamplingRun | None:
        return self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.import_batch_id == import_batch_id,
        ).first()

    def list_runs(self, user_id: int, *, status: str | None = None, limit: int = 100, offset: int = 0) -> tuple[list[GEOSamplingRun], int]:
        query = self.db.query(GEOSamplingRun).filter(GEOSamplingRun.user_id == user_id)
        if status is not None:
            query = query.filter(GEOSamplingRun.status == status)
        total = query.count()
        items = query.order_by(GEOSamplingRun.created_at.desc()).offset(offset).limit(limit).all()
        return items, total

    def update_run_status(self, user_id: int, run_id: int, status: str, now: datetime) -> GEOSamplingRun | None:
        expected = {"succeeded", "partial_failed", "failed", "needs_user_action"}
        if status not in expected:
            raise InvalidRunTransitionError(f"运行不能迁移到 {status}")
        changed = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == run_id,
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.status == "running",
        ).update(
            {"status": status, "completed_at": now, "lease_owner": None, "lease_expires_at": None},
            synchronize_session=False,
        )
        return self._finish_conditional_update(user_id, run_id, changed)

    def claim_run(self, user_id: int, run_id: int, owner: str, expires_at: datetime, now: datetime) -> GEOSamplingRun | None:
        changed = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == run_id,
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.status == "queued",
        ).update(
            {
                "status": "running", "lease_owner": owner, "lease_expires_at": expires_at,
                "attempt_count": GEOSamplingRun.attempt_count + 1, "started_at": now,
            },
            synchronize_session=False,
        )
        return self._finish_conditional_update(user_id, run_id, changed, missing_is_none=True)

    def reclaim_run(self, user_id: int, run_id: int, owner: str, expires_at: datetime, now: datetime) -> GEOSamplingRun | None:
        changed = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == run_id,
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.status == "running",
            GEOSamplingRun.lease_expires_at <= now,
        ).update(
            {
                "lease_owner": owner, "lease_expires_at": expires_at,
                "attempt_count": GEOSamplingRun.attempt_count + 1,
            },
            synchronize_session=False,
        )
        return self._finish_conditional_update(user_id, run_id, changed, missing_is_none=True)

    def cancel_run(self, user_id: int, run_id: int, reason: str | None, now: datetime) -> GEOSamplingRun | None:
        changed = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == run_id,
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.status.in_(("queued", "running")),
        ).update(
            {
                "status": "cancelled", "error_summary": reason, "completed_at": now,
                "lease_owner": None, "lease_expires_at": None,
            },
            synchronize_session=False,
        )
        return self._finish_conditional_update(user_id, run_id, changed, missing_is_none=True)

    def create_result(self, result: GEOSamplingResult) -> GEOSamplingResult:
        existing = self.db.query(GEOSamplingResult).filter(
            GEOSamplingResult.user_id == result.user_id,
            GEOSamplingResult.run_id == result.run_id,
            GEOSamplingResult.question_id == result.question_id,
        ).first()
        if existing is not None:
            return existing
        run_changed = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == result.run_id,
            GEOSamplingRun.user_id == result.user_id,
            GEOSamplingRun.status == "running",
        ).update(
            {
                "total_count": GEOSamplingRun.total_count + 1,
                "succeeded_count": GEOSamplingRun.succeeded_count + (1 if result.status == "succeeded" else 0),
                "failed_count": GEOSamplingRun.failed_count + (0 if result.status == "succeeded" else 1),
            },
            synchronize_session=False,
        )
        if run_changed == 0:
            self.db.rollback()
            raise InvalidRunTransitionError("只有运行中的采样任务可以写入结果")
        self.db.add(result)
        try:
            self.db.commit()
            self.db.expire_all()
            self.db.refresh(result)
        except IntegrityError:
            self.db.rollback()
            duplicate = self.db.query(GEOSamplingResult).filter(
                GEOSamplingResult.user_id == result.user_id,
                GEOSamplingResult.run_id == result.run_id,
                GEOSamplingResult.question_id == result.question_id,
            ).first()
            if duplicate is None:
                raise
            return duplicate
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return result

    def get_result(self, user_id: int, result_id: int) -> GEOSamplingResult | None:
        return self.db.query(GEOSamplingResult).options(
            selectinload(GEOSamplingResult.evidence),
        ).filter(GEOSamplingResult.id == result_id, GEOSamplingResult.user_id == user_id).first()

    def list_results(self, user_id: int, run_id: int, *, status: str | None = None, limit: int = 100, offset: int = 0) -> tuple[list[GEOSamplingResult], int]:
        query = self.db.query(GEOSamplingResult).filter(
            GEOSamplingResult.user_id == user_id,
            GEOSamplingResult.run_id == run_id,
        )
        if status is not None:
            query = query.filter(GEOSamplingResult.status == status)
        total = query.count()
        items = query.order_by(GEOSamplingResult.id).offset(offset).limit(limit).all()
        return items, total

    def create_evidence(self, evidence: GEOEvidenceAttachment) -> GEOEvidenceAttachment:
        self.db.add(evidence)
        try:
            self.db.commit()
            self.db.expire_all()
            self.db.refresh(evidence)
        except SQLAlchemyError:
            self.db.rollback()
            raise
        return evidence

    def get_evidence(self, user_id: int, evidence_id: int) -> GEOEvidenceAttachment | None:
        return self.db.query(GEOEvidenceAttachment).filter(
            GEOEvidenceAttachment.id == evidence_id,
            GEOEvidenceAttachment.user_id == user_id,
        ).first()

    def _finish_conditional_update(self, user_id: int, run_id: int, changed: int, *, missing_is_none: bool = False) -> GEOSamplingRun | None:
        if changed == 0:
            self.db.rollback()
            if missing_is_none:
                return None
            found = self.get_run(user_id, run_id)
            if found is None:
                return None
            raise InvalidRunTransitionError(f"运行当前状态 {found.status} 不允许该迁移")
        self.db.commit()
        self.db.expire_all()
        return self.get_run(user_id, run_id)
