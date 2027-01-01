"""GEO 问题集与采样持久化仓储。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, event, or_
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


class RunNotDeletableError(GEOStateError):
    """采样运行当前状态不允许删除（仍在排队/执行中）。"""


class RunReferencedError(GEOStateError):
    """采样运行被其他业务对象引用（监测计划/追踪器），删除会破坏引用完整性。"""


# 允许删除的终态集合：与前端「删除」按钮的可见条件保持一致
# （frontend/src/views/GEO/components/DiagnosisWorkspace.vue deleteRun）。
DELETABLE_RUN_STATUSES = frozenset(
    {"cancelled", "failed", "succeeded", "partial_failed", "needs_user_action"}
)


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

    def list_runs(
        self, user_id: int, *, status: str | None = None, campaign_id: int | None = None,
        source_type: str | None = None, purpose: str | None = None, limit: int = 100, offset: int = 0,
    ) -> tuple[list[GEOSamplingRun], int]:
        query = self.db.query(GEOSamplingRun).filter(GEOSamplingRun.user_id == user_id)
        for field, value in (("status", status), ("campaign_id", campaign_id),
                             ("source_type", source_type), ("purpose", purpose)):
            if value is not None:
                query = query.filter(getattr(GEOSamplingRun, field) == value)
        total = query.count()
        items = query.order_by(GEOSamplingRun.created_at.desc(), GEOSamplingRun.id.desc()).offset(offset).limit(limit).all()
        return items, total

    def update_run_status(
        self,
        user_id: int,
        run_id: int,
        status: str,
        now: datetime,
        *,
        error_code: str | None = None,
        error_summary: str | None = None,
        clear_errors: bool = False,
    ) -> GEOSamplingRun | None:
        """终结运行。失败类终态必须同时写入可读原因（C-S4）。

        修复前该迁移只写 status/completed_at：运行列表显示「失败 0/1」却没有任何
        原因可读。原因与状态必须在同一次 UPDATE 里落库，避免出现「状态已终态、
        原因没写上」的半截记录。

        clear_errors=True 时显式写 NULL：成功终结必须清掉上一次失败的 error_*，
        否则「成功」的运行仍显示旧的失败原因（None 不等于「写成空」）。
        """
        expected = {"succeeded", "partial_failed", "failed", "needs_user_action"}
        if status not in expected:
            raise InvalidRunTransitionError(f"运行不能迁移到 {status}")
        values: dict[str, object] = {
            "status": status,
            "completed_at": now,
            "lease_owner": None,
            "lease_expires_at": None,
        }
        if clear_errors:
            values["error_code"] = None
            values["error_summary"] = None
        if error_code is not None:
            values["error_code"] = error_code
        if error_summary is not None:
            values["error_summary"] = error_summary
        changed = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == run_id,
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.status == "running",
        ).update(values, synchronize_session=False)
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

    def delete_run(self, user_id: int, run_id: int) -> None:
        """物理删除一条**终态**采样运行及其从属结果与证据（N13）。

        - 只有终态（`DELETABLE_RUN_STATUSES`）可删；排队中/执行中抛
          `RunNotDeletableError`，避免删掉 worker 正在写入的运行。
        - 被监测计划（baseline/last_run）或 AI 可见度追踪器引用时抛
          `RunReferencedError`：删除会破坏引用完整性，属于业务上确实不允许的状态。
        - 结果/证据的「不可变」守卫是防篡改用的，运行级清理必须绕过它，
          因此这里用 Core DELETE 而非 ORM flush（同一事务内按从属顺序删除）。
        """
        run = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == run_id, GEOSamplingRun.user_id == user_id,
        ).with_for_update().populate_existing().first()
        if run is None:
            return
        if run.status not in DELETABLE_RUN_STATUSES:
            raise RunNotDeletableError(
                f"运行当前状态 {run.status} 不允许删除（仅终态运行可删除）"
            )
        self._assert_run_not_referenced(user_id, run_id, run.campaign_id)
        self.db.execute(
            delete(GEOEvidenceAttachment).where(
                GEOEvidenceAttachment.user_id == user_id,
                GEOEvidenceAttachment.run_id == run_id,
            )
        )
        self.db.execute(
            delete(GEOSamplingResult).where(
                GEOSamplingResult.user_id == user_id,
                GEOSamplingResult.run_id == run_id,
            )
        )
        self.db.execute(
            delete(GEOSamplingRun).where(
                GEOSamplingRun.user_id == user_id,
                GEOSamplingRun.id == run_id,
            )
        )
        try:
            self.db.commit()
        except SQLAlchemyError:
            self.db.rollback()
            raise

    def _assert_run_not_referenced(self, user_id: int, run_id: int, campaign_id: int) -> None:
        """删除前置校验：被其他业务对象引用的运行不得删除（给出可读原因）。"""
        from backend.models.geo_trusted_models import (
            GEOAIObservation,
            GEOAITracker,
            GEOMonitoringSchedule,
            GEOMonthlyIssue,
            GEOReportJob,
        )

        if self.db.query(GEOMonthlyIssue.id).filter_by(user_id=user_id, campaign_id=campaign_id, run_id=run_id).first():
            raise RunReferencedError("该运行已关联月报，不能删除")
        # 下载授权过期不表示报告从未交付。仅查 ID 列，避免读取报告正文。
        reports = self.db.query(GEOReportJob.run_ids).filter(
            GEOReportJob.user_id == user_id, GEOReportJob.campaign_id == campaign_id,
            GEOReportJob.status != "failed",
        )
        if any(run_id in ids for (ids,) in reports):
            raise RunReferencedError("该运行已被报告引用，不能删除；下载链接过期后仍保留历史证据")
        if self.db.query(GEOSamplingRun.id).filter(
            GEOSamplingRun.user_id == user_id, GEOSamplingRun.campaign_id == campaign_id,
            GEOSamplingRun.config_snapshot["baseline_run_id"].as_integer() == run_id,
        ).first():
            raise RunReferencedError("该运行是已有复测的基线，不能删除")

        schedule = self.db.query(GEOMonitoringSchedule.id).filter(
            GEOMonitoringSchedule.user_id == user_id,
            or_(
                GEOMonitoringSchedule.baseline_run_id == run_id,
                GEOMonitoringSchedule.last_run_id == run_id,
            ),
        ).first()
        if schedule is not None:
            raise RunReferencedError("该运行是监测计划的基线/最近运行，请先调整监测计划再删除")

        tracker = self.db.query(GEOAITracker.id).filter(
            GEOAITracker.user_id == user_id,
            GEOAITracker.last_run_id == run_id,
        ).first()
        if tracker is not None:
            raise RunReferencedError("该运行属于 AI 可见度追踪器，请在追踪器页管理历史运行")

        observation = self.db.query(GEOAIObservation.id).filter(
            GEOAIObservation.user_id == user_id,
            GEOAIObservation.run_id == run_id,
        ).first()
        if observation is not None:
            raise RunReferencedError("该运行已产生 AI 可见度观测记录，不能删除")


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
