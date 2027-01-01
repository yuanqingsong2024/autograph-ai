"""可信 GEO 发布后监测服务。"""

from __future__ import annotations

import calendar
import hashlib
import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import and_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import (
    GEOAssetVersion,
    GEOContentAsset,
    GEOMonitoringSchedule,
    GEOMonthlyIssue,
    GEOPublicationExecution,
    GEOQuestionSet,
    GEOSamplingRun,
)
from backend.repositories.geo_monitoring_repository import GEOMonitoringRepository
from backend.schemas.geo_trusted import MonitoringRunCreate, MonitoringScheduleCreate


def next_month(now: datetime, day: int) -> datetime:
    """本地时间保留日锚点，1 月 31 日 → 2 月末 → 3 月 31 日。"""
    year, month = now.year + int(now.month == 12), now.month % 12 + 1
    return now.replace(year=year, month=month, day=min(day, calendar.monthrange(year, month)[1]))


class GEOMonitoringError(RuntimeError):
    """监测服务领域错误。"""

    def __init__(self, message: str, error_code: str) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class GEOMonitoringService:
    """创建监测计划并从兼容基线触发幂等复测。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = GEOMonitoringRepository(db)

    @staticmethod
    def _as_utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @staticmethod
    def _next_run(data: MonitoringScheduleCreate, now: datetime) -> datetime:
        try:
            local_now = now.astimezone(ZoneInfo(data.timezone))
        except ZoneInfoNotFoundError as exc:
            raise GEOMonitoringError("监测计划时区无效", "GEO_INVALID_FILTER") from exc
        rule = data.interval_rule.strip().lower()
        if rule == "monthly":
            return next_month(local_now, local_now.day).astimezone(timezone.utc)
        intervals = {
            "hourly": timedelta(hours=1),
            "daily": timedelta(days=1),
            "weekly": timedelta(weeks=1),
        }
        interval = intervals.get(rule)
        if interval is None and rule.startswith("every:"):
            try:
                interval = timedelta(seconds=int(rule.removeprefix("every:")))
            except ValueError as exc:
                raise GEOMonitoringError("监测间隔规则无效", "GEO_INVALID_FILTER") from exc
        if interval is None or interval.total_seconds() <= 0:
            raise GEOMonitoringError("监测间隔规则无效", "GEO_INVALID_FILTER")
        return (local_now + interval).astimezone(timezone.utc)

    def create_schedule(
        self,
        user_id: int,
        data: MonitoringScheduleCreate,
        now: datetime | None = None,
    ) -> GEOMonitoringSchedule:
        """绑定已发布资产、基线运行和冻结问题集。"""
        baseline = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == data.baseline_run_id,
            GEOSamplingRun.user_id == user_id,
        ).first()
        if (
            baseline is None
            or baseline.purpose != "baseline"
            or baseline.status not in {"succeeded", "partial_failed"}
        ):
            raise GEOMonitoringError("基线运行不存在或类型不正确", "GEO_COMPARISON_INCOMPATIBLE")
        version = self.db.query(GEOAssetVersion).filter(
            GEOAssetVersion.id == data.asset_version_id,
            GEOAssetVersion.user_id == user_id,
        ).first()
        if version is None:
            raise GEOMonitoringError("资产版本不存在", "GEO_NOT_FOUND")
        asset = self.db.query(GEOContentAsset).filter(
            GEOContentAsset.id == version.asset_id,
            GEOContentAsset.user_id == user_id,
        ).first()
        if asset is None or asset.campaign_id != baseline.campaign_id:
            raise GEOMonitoringError("资产不存在", "GEO_NOT_FOUND")
        if asset.status not in {"published", "monitoring"}:
            raise GEOMonitoringError("只有已发布资产可以创建监测计划", "GEO_ASSET_INVALID_STATE")
        publication = self.db.query(GEOPublicationExecution).filter(
            GEOPublicationExecution.user_id == user_id,
            GEOPublicationExecution.asset_version_id == version.id,
            GEOPublicationExecution.status == "published",
            GEOPublicationExecution.campaign_id == baseline.campaign_id,
        ).order_by(GEOPublicationExecution.id.desc()).first()
        if publication is None:
            raise GEOMonitoringError("资产版本没有可核验的发布执行", "GEO_ASSET_INVALID_STATE")
        question_set = self.db.query(GEOQuestionSet).filter(
            GEOQuestionSet.id == baseline.question_set_id,
            GEOQuestionSet.user_id == user_id,
        ).first()
        if (
            question_set is None
            or question_set.campaign_id != baseline.campaign_id
            or question_set.status != "frozen"
            or question_set.version != baseline.question_set_version
            or question_set.set_hash != baseline.set_hash
            or baseline.source_type not in data.source_types
        ):
            raise GEOMonitoringError("基线问题集或来源与监测计划不兼容", "GEO_COMPARISON_INCOMPATIBLE")
        existing = self.db.query(GEOMonitoringSchedule).filter(
            GEOMonitoringSchedule.user_id == user_id,
            GEOMonitoringSchedule.asset_version_id == data.asset_version_id,
            GEOMonitoringSchedule.baseline_run_id == data.baseline_run_id,
        ).first()
        monthly = data.interval_rule.strip().lower() == "monthly"
        if existing is not None:
            if monthly != bool(existing.monthly_scope):
                raise GEOMonitoringError("同一版本与基线已有不同计划，不能静默改为月报", "GEO_INVALID_FILTER")
            return existing
        current = self._as_utc(now or datetime.now(timezone.utc))
        due = self._next_run(data, current)
        scope = None
        if monthly:
            from backend.services.geo_monthly import locked_scope
            try:
                scope = locked_scope(self.db, baseline, version, publication, data, current)
            except ValueError as exc:
                raise GEOMonitoringError(str(exc), "GEO_INVALID_FILTER") from exc
        try:
            schedule = self.repository.create_schedule(
                user_id,
                campaign_id=baseline.campaign_id,
                asset_version_id=data.asset_version_id,
                baseline_run_id=baseline.id,
                question_set_id=baseline.question_set_id,
                source_types=list(data.source_types),
                interval_rule=data.interval_rule,
                timezone=data.timezone,
                next_run_at=due,
                monthly_scope=scope,
                status="active",
            )
        except IntegrityError:
            self.db.rollback()
            existing = self.db.query(GEOMonitoringSchedule).filter(
                GEOMonitoringSchedule.user_id == user_id,
                GEOMonitoringSchedule.asset_version_id == data.asset_version_id,
                GEOMonitoringSchedule.baseline_run_id == data.baseline_run_id,
            ).first()
            if existing is None:
                raise
            if monthly != bool(existing.monthly_scope):
                raise GEOMonitoringError("已有不同周期计划，请刷新", "GEO_INVALID_FILTER")
            schedule = existing
        asset.status = "monitoring"
        self.db.commit()
        schedule = self.repository.get_schedule(user_id, schedule.id) or schedule
        return schedule

    def trigger_retest(
        self,
        user_id: int,
        schedule_id: int,
        window: MonitoringRunCreate,
        *,
        claimed_until: datetime | None = None,
        next_due: datetime | None = None,
    ) -> GEOSamplingRun:
        """复制基线三元组创建不重叠、可幂等重放的 retest 运行。"""
        if claimed_until is not None:
            if next_due is None:
                raise GEOMonitoringError("缺少下次执行时间", "GEO_INVALID_FILTER")
            updated = self.db.query(GEOMonitoringSchedule).filter(
                GEOMonitoringSchedule.id == schedule_id, GEOMonitoringSchedule.user_id == user_id,
                GEOMonitoringSchedule.status == "active", GEOMonitoringSchedule.next_run_at == claimed_until,
            ).update({"next_run_at": next_due}, synchronize_session="fetch")
            if updated != 1:
                self.db.rollback()
                raise GEOMonitoringError("监测计划已被其他任务接管", "GEO_SAMPLING_INVALID_STATE")
        schedule = self.repository.get_schedule(user_id, schedule_id)
        if schedule is None:
            raise GEOMonitoringError("监测计划不存在", "GEO_NOT_FOUND")
        if schedule.status != "active":
            raise GEOMonitoringError("监测计划当前不可运行", "GEO_SAMPLING_INVALID_STATE")
        baseline = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.id == schedule.baseline_run_id,
            GEOSamplingRun.user_id == user_id,
        ).first()
        if baseline is None:
            raise GEOMonitoringError("监测基线不存在", "GEO_COMPARISON_INCOMPATIBLE")
        question_set = self.db.query(GEOQuestionSet).filter(
            GEOQuestionSet.id == schedule.question_set_id,
            GEOQuestionSet.user_id == user_id,
        ).first()
        if (
            question_set is None
            or question_set.version != baseline.question_set_version
            or question_set.set_hash != baseline.set_hash
            or baseline.question_set_id != schedule.question_set_id
            or baseline.source_type not in schedule.source_types
        ):
            raise GEOMonitoringError("复测问题集或来源与基线不兼容", "GEO_COMPARISON_INCOMPATIBLE")
        scope = schedule.monthly_scope if claimed_until is not None else None
        if scope:
            period = datetime.now(timezone.utc).astimezone(ZoneInfo(schedule.timezone)).strftime("%Y-%m")
            previous_issue = self.db.query(GEOMonthlyIssue).filter_by(
                schedule_id=schedule_id, period=period, user_id=user_id,
            ).first()
            if previous_issue:
                existing_run = self.db.get(GEOSamplingRun, previous_issue.run_id)
                self.db.commit()
                return existing_run
        # 默认窗口接续上一次复测，显式传入的时间仍走原有幂等和冲突校验。
        window_start = window.window_start or baseline.window_end
        if window.window_start is None and window.window_end is None and schedule.last_run_id:
            previous = self.db.query(GEOSamplingRun).filter(
                GEOSamplingRun.id == schedule.last_run_id,
                GEOSamplingRun.user_id == user_id,
                GEOSamplingRun.campaign_id == baseline.campaign_id,
            ).first()
            if previous is not None:
                window_start = max(self._as_utc(window_start), self._as_utc(previous.window_end))
        window_end = window.window_end or datetime.now(timezone.utc)
        window_start = self._as_utc(window_start)
        window_end = self._as_utc(window_end)
        baseline_start = self._as_utc(baseline.window_start)
        baseline_end = self._as_utc(baseline.window_end)
        if window_end <= window_start:
            raise GEOMonitoringError("复测统计窗口无效", "GEO_COMPARISON_INCOMPATIBLE")
        payload = {
            "schedule_id": schedule.id,
            "baseline_run_id": baseline.id,
            "window_start": window_start.isoformat(),
            "window_end": window_end.isoformat(),
            "source_type": baseline.source_type,
            "question_set_id": baseline.question_set_id,
            "question_set_version": baseline.question_set_version,
            "set_hash": baseline.set_hash,
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        request_hash = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        existing = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.request_hash == request_hash,
        ).first()
        if existing is not None:
            return existing
        overlap = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.campaign_id == baseline.campaign_id,
            GEOSamplingRun.question_set_id == baseline.question_set_id,
            GEOSamplingRun.source_type == baseline.source_type,
            GEOSamplingRun.id != baseline.id,
            and_(GEOSamplingRun.window_start < window_end, GEOSamplingRun.window_end > window_start),
        ).first()
        baseline_overlaps = baseline_start < window_end and baseline_end > window_start
        if baseline_overlaps or overlap is not None:
            raise GEOMonitoringError("复测统计窗口与已有运行重叠", "GEO_COMPARISON_INCOMPATIBLE")
        config_payload = {
            "schema_version": 1,
            "schedule_id": schedule.id,
            "source_types": list(schedule.source_types),
            "baseline_config_hash": baseline.config_hash,
            "baseline_run_id": baseline.id,
        }
        if scope:
            config_payload["monthly"] = {**scope, "period": period}
        config_encoded = json.dumps(config_payload, sort_keys=True, separators=(",", ":"))
        run = GEOSamplingRun(
            user_id=user_id,
            campaign_id=baseline.campaign_id,
            question_set_id=baseline.question_set_id,
            question_set_version=baseline.question_set_version,
            set_hash=baseline.set_hash,
            source_type=baseline.source_type,
            provider=baseline.provider,
            platform=baseline.platform,
            model=baseline.model,
            sample_label=f"retest:{schedule.id}:{window_start.isoformat()}",
            purpose="retest",
            status="queued",
            window_start=window_start,
            window_end=window_end,
            config_hash=hashlib.sha256(config_encoded.encode("utf-8")).hexdigest(),
            request_hash=request_hash,
            config_snapshot=config_payload,
        )
        self.db.add(run)
        try:
            self.db.flush()
            schedule.last_run_id = run.id
            if scope:
                self.db.add(GEOMonthlyIssue(
                    user_id=user_id, campaign_id=baseline.campaign_id, schedule_id=schedule_id,
                    period=period, run_id=run.id, status="sampling", created_at=datetime.now(timezone.utc),
                ))
            self.db.commit()
            self.db.refresh(run)
        except IntegrityError:
            self.db.rollback()
            existing = self.db.query(GEOSamplingRun).filter(
                GEOSamplingRun.user_id == user_id,
                GEOSamplingRun.request_hash == request_hash,
            ).first()
            if existing is None:
                raise
            return existing
        return run
