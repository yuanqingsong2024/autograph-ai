"""可信 GEO 报告任务与短期下载服务。

报告任务持久化到 geo_report_jobs 表：重启后 queued 任务仍可从数据库恢复，
不再依赖进程内内存。下载经 owner 校验 + 短期 token 授权。
"""

from __future__ import annotations

import hashlib
import json
import secrets
import time
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import GEOReportJob, GEOSamplingRun
from backend.schemas.geo_trusted import ReportCreate
from backend.services.geo_metrics_service import GEOMetricsService, MetricsFilters
from backend.services.geo_report_renderer import render_geo_csv, source_label


class ReportScopeError(RuntimeError):
    """报告范围或下载授权失败。"""

    def __init__(self, message: str, error_code: str = "GEO_INVALID_REPORT_SCOPE") -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code


@dataclass(frozen=True, slots=True)
class ReportDownload:
    """已授权的报告下载内容。"""

    content: bytes
    media_type: str
    filename: str


def _filters_to_json(filters: MetricsFilters) -> dict[str, Any]:
    return {
        key: value.isoformat() if isinstance(value, datetime) else value
        for key, value in filters.items()
    }


def _filters_from_json(raw: Mapping[str, Any] | None) -> MetricsFilters:
    parsed: MetricsFilters = {}
    for name in ("source_type", "provider", "platform", "model"):
        if raw and raw.get(name) is not None:
            parsed[name] = str(raw[name])
    for name in ("window_start", "window_end"):
        if raw and raw.get(name):
            parsed[name] = datetime.fromisoformat(str(raw[name]).replace("Z", "+00:00"))
    return parsed


class GEOReportService:
    """校验报告范围、持久化任务、生成安全导出并执行 owner 隔离。"""

    ttl: timedelta = timedelta(minutes=10)

    def __init__(self, db: Session, metrics_service: GEOMetricsService | None = None) -> None:
        self.db = db
        self.metrics = metrics_service or GEOMetricsService(db)

    def _runs(self, user_id: int, data: ReportCreate) -> list[GEOSamplingRun]:
        if len(data.run_ids) != len(set(data.run_ids)):
            raise ReportScopeError("报告运行 ID 不得重复")
        runs = self.db.query(GEOSamplingRun).filter(
            GEOSamplingRun.user_id == user_id,
            GEOSamplingRun.id.in_(data.run_ids),
        ).order_by(GEOSamplingRun.id).all()
        if len(runs) != len(set(data.run_ids)):
            raise ReportScopeError("报告只能包含当前用户可见的采样运行")
        campaign_ids = {run.campaign_id for run in runs}
        if len(campaign_ids) != 1:
            raise ReportScopeError("报告运行必须属于同一个 Campaign")
        return runs

    @staticmethod
    def _filters(raw: Mapping[str, str | datetime] | None) -> MetricsFilters:
        if raw is None:
            return MetricsFilters()
        supported = {"source_type", "provider", "platform", "model", "window_start", "window_end"}
        if set(raw) - supported:
            raise ReportScopeError("报告过滤条件包含不支持的字段")
        parsed = MetricsFilters()
        for name in ("source_type", "provider", "platform", "model"):
            value = raw.get(name)
            if value is not None:
                if not isinstance(value, str):
                    raise ReportScopeError(f"报告过滤条件 {name} 必须是字符串")
                parsed[name] = value
        for name in ("window_start", "window_end"):
            value = raw.get(name)
            if value is None:
                continue
            if isinstance(value, datetime):
                parsed[name] = value
                continue
            if not isinstance(value, str):
                raise ReportScopeError(f"报告过滤条件 {name} 必须是时间")
            try:
                parsed[name] = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ReportScopeError(f"报告过滤条件 {name} 不是有效时间") from exc
        return parsed

    def create_report(
        self,
        user_id: int,
        campaign_id: int,
        data: ReportCreate,
    ) -> GEOReportJob:
        """验证运行范围并持久化幂等报告任务。"""
        runs = self._runs(user_id, data)
        if runs[0].campaign_id != campaign_id:
            raise ReportScopeError("报告 Campaign 与运行不一致")
        now = datetime.now(timezone.utc)
        request_payload = {
            "campaign_id": campaign_id,
            "run_ids": list(data.run_ids),
            "filters": data.filters or {},
            "format": data.format,
        }
        encoded = json.dumps(request_payload, ensure_ascii=False, sort_keys=True, default=str)
        request_hash = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        existing = self.db.query(GEOReportJob).filter(
            GEOReportJob.user_id == user_id,
            GEOReportJob.request_hash == request_hash,
        ).first()
        if existing is not None:
            return existing
        filters = self._filters(data.filters)
        job = GEOReportJob(
            user_id=user_id,
            campaign_id=campaign_id,
            request_hash=request_hash,
            run_ids=list(data.run_ids),
            filters=_filters_to_json(filters),
            format=data.format,
            status="queued",
            expires_at=now + self.ttl,
            created_at=now,
            updated_at=now,
        )
        self.db.add(job)
        try:
            self.db.commit()
            self.db.refresh(job)
        except Exception as exc:  # noqa: BLE001 — 唯一约束兜底重查
            self.db.rollback()
            existing = self.db.query(GEOReportJob).filter(
                GEOReportJob.user_id == user_id,
                GEOReportJob.request_hash == request_hash,
            ).first()
            if existing is not None:
                return existing
            raise ReportScopeError(f"报告任务创建失败: {exc}") from exc
        return job

    def get_report(self, user_id: int, report_id: int) -> GEOReportJob:
        """按 owner 获取报告任务。"""
        job = self.db.query(GEOReportJob).filter(
            GEOReportJob.id == report_id,
            GEOReportJob.user_id == user_id,
        ).first()
        if job is None:
            raise ReportScopeError("报告不存在", "GEO_NOT_FOUND")
        return job

    def _report_payload(self, job: GEOReportJob, runs: list[GEOSamplingRun]) -> tuple[bytes, str]:
        filters = _filters_from_json(job.filters)
        grouped_runs = [
            (run, group)
            for run in runs
            for group in (
                [self.metrics.calculate_metrics(job.user_id, run.id, filters=filters)]
                if filters.get("source_type") is not None
                else self.metrics.calculate_metric_groups(job.user_id, run.id, filters=filters)
            )
        ]
        if job.format == "json":
            payload = {
                "schema_version": 1,
                "campaign_id": job.campaign_id,
                "run_ids": list(job.run_ids),
                "filters": job.filters,
                "runs": [
                    {
                        "run_id": run.id,
                        "source_type": group.source_type or run.source_type,
                        "source_label": source_label(group.source_type or run.source_type),
                        "source_type_filter": group.source_type,
                        "provider": run.provider,
                        "platform": run.platform,
                        "model": run.model,
                        "window_start": run.window_start.isoformat(),
                        "window_end": run.window_end.isoformat(),
                        "question_set_hash": run.set_hash,
                        "metrics": {name: value.model_dump(mode="json") for name, value in group.metrics.items()},
                        "exclusions": {
                            name: metric.excluded
                            for name, metric in group.metrics.items()
                        },
                    }
                    for run, group in grouped_runs
                ],
            }
            return json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"), "application/json"
        return render_geo_csv(grouped_runs), "text/csv; charset=utf-8"

    def generate_report(self, user_id: int, report_id: int, expected_format: str) -> bytes:
        """生成报告内容并回写数据库，返回内容字节。"""
        job = self.get_report(user_id, report_id)
        if job.format != expected_format:
            raise ReportScopeError("报告格式与生成方法不匹配")
        runs = self._runs(user_id, ReportCreate(run_ids=list(job.run_ids), filters=None, format=expected_format))
        job.status = "running"
        self.db.commit()
        content, media_type = self._report_payload(job, runs)
        job.content = content
        job.media_type = media_type
        job.content_size = len(content)
        job.download_token = secrets.token_urlsafe(32)
        job.expires_at = datetime.now(timezone.utc) + self.ttl
        job.status = "succeeded"
        job.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(job)
        return content

    def generate_csv(self, user_id: int, report_id: int) -> bytes:
        """生成指定用户报告任务的安全 CSV。"""
        return self.generate_report(user_id, report_id, "csv")

    def generate_json(self, user_id: int, report_id: int) -> bytes:
        """生成指定用户报告任务的结构化 JSON。"""
        return self.generate_report(user_id, report_id, "json")

    def download(self, user_id: int, report_id: int, token: str) -> ReportDownload:
        """授权后返回短 TTL 报告内容，拒绝非 owner、无效或过期 token。"""
        job = self.get_report(user_id, report_id)
        now = datetime.now(timezone.utc)
        # SQLite 读回的 expires_at 无 tzinfo，归一化为 UTC aware 再比较
        expires_at = job.expires_at
        if expires_at is not None and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if (
            job.download_token != token
            or expires_at is None
            or expires_at <= now
            or job.content is None
            or job.media_type is None
        ):
            raise ReportScopeError("报告不存在或下载授权已失效", "GEO_NOT_FOUND")
        extension = "json" if job.format == "json" else "csv"
        return ReportDownload(job.content, job.media_type, f"geo-report-{report_id}.{extension}")


def cleanup_expired_reports(db: Session) -> int:
    """清理已过期且无内容占用的报告行（保留审计语义，仅清空内容）。"""
    now = datetime.now(timezone.utc)
    jobs = db.query(GEOReportJob).filter(GEOReportJob.expires_at <= now).all()
    for job in jobs:
        job.content = None
        job.download_token = None
        job.status = "expired"
        job.updated_at = now
    db.commit()
    return len(jobs)