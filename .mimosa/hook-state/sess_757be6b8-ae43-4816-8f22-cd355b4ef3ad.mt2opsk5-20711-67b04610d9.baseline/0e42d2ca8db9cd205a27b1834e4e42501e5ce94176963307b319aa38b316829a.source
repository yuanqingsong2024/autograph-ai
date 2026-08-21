"""可信 GEO 报告任务与短期下载服务。"""

from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Final, TypedDict

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import GEOSamplingRun
from backend.schemas.geo_trusted import ReportCreate
from backend.services.geo_metrics_service import GEOMetricsService, MetricsFilters
from backend.services.geo_report_renderer import render_geo_csv, source_label


class ReportScopeError(RuntimeError):
    """报告范围或下载授权失败。"""

    def __init__(self, message: str, error_code: str = "GEO_INVALID_REPORT_SCOPE") -> None:
        super().__init__(message)
        self.error_code = error_code


class ReportJob(TypedDict):
    """短期报告任务的结构化记录。"""

    id: int
    user_id: int
    campaign_id: int
    request_hash: str
    run_ids: list[int]
    filters: MetricsFilters
    format: str
    status: str
    created_at: datetime
    expires_at: datetime
    content: bytes | None
    download_token: str | None
    media_type: str | None


@dataclass(frozen=True, slots=True)
class ReportDownload:
    """已授权的报告下载内容。"""

    content: bytes
    media_type: str
    filename: str


class GEOReportService:
    """校验报告范围、生成安全导出并执行 owner 隔离。"""

    _jobs: Final[dict[int, ReportJob]] = {}
    _request_index: Final[dict[tuple[int, str], int]] = {}
    _next_id: int = 1
    ttl: Final[timedelta] = timedelta(minutes=10)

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
    ) -> ReportJob:
        """验证运行范围并创建短期报告任务。"""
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
        existing_id = self._request_index.get((user_id, request_hash))
        if existing_id is not None:
            return self._jobs[existing_id]
        job_id = self._next_id
        type(self)._next_id += 1
        filters = self._filters(data.filters)
        job: ReportJob = {
            "id": job_id,
            "user_id": user_id,
            "campaign_id": campaign_id,
            "request_hash": request_hash,
            "run_ids": list(data.run_ids),
            "filters": filters,
            "format": data.format,
            "status": "queued",
            "created_at": now,
            "expires_at": now,
            "content": None,
            "download_token": None,
            "media_type": None,
        }
        self._jobs[job_id] = job
        self._request_index[(user_id, request_hash)] = job_id
        return job

    def _generate(self, job: ReportJob, runs: list[GEOSamplingRun]) -> tuple[bytes, str]:
        filters = job["filters"]
        grouped_runs = [
            (run, group)
            for run in runs
            for group in (
                [self.metrics.calculate_metrics(job["user_id"], run.id, filters=filters)]
                if filters.get("source_type") is not None
                else self.metrics.calculate_metric_groups(job["user_id"], run.id, filters=filters)
            )
        ]
        if job["format"] == "json":
            payload = {
                "schema_version": 1,
                "campaign_id": job["campaign_id"],
                "run_ids": job["run_ids"],
                "filters": {
                    key: value.isoformat() if isinstance(value, datetime) else value
                    for key, value in filters.items()
                },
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

    def get_report(self, user_id: int, report_id: int) -> ReportJob:
        """按 owner 获取未过期报告任务。"""
        job = self._jobs.get(report_id)
        if job is None or job["user_id"] != user_id:
            raise ReportScopeError("报告不存在", "GEO_NOT_FOUND")
        return job

    def _generate_report(self, user_id: int, report_id: int, expected_format: str) -> bytes:
        job = self.get_report(user_id, report_id)
        if job["format"] != expected_format:
            raise ReportScopeError("报告格式与生成方法不匹配")
        runs = self._runs(
            user_id,
            ReportCreate(run_ids=job["run_ids"], filters=dict(job["filters"]), format=expected_format),
        )
        job["status"] = "running"
        content, media_type = self._generate(job, runs)
        job["content"] = content
        job["media_type"] = media_type
        job["download_token"] = secrets.token_urlsafe(32)
        job["expires_at"] = datetime.now(timezone.utc) + self.ttl
        job["status"] = "succeeded"
        return content

    def generate_csv(self, user_id: int, report_id: int) -> bytes:
        """生成指定用户报告任务的安全 CSV。"""
        return self._generate_report(user_id, report_id, "csv")

    def generate_json(self, user_id: int, report_id: int) -> bytes:
        """生成指定用户报告任务的结构化 JSON。"""
        return self._generate_report(user_id, report_id, "json")

    def download(self, user_id: int, report_id: int, token: str) -> ReportDownload:
        """授权后返回短 TTL 报告内容，拒绝非 owner 或过期 token。"""
        job = self._jobs.get(report_id)
        now = datetime.now(timezone.utc)
        if (
            job is None
            or job["user_id"] != user_id
            or job["download_token"] != token
            or job["expires_at"] <= now
            or job["content"] is None
            or job["media_type"] is None
        ):
            raise ReportScopeError("报告不存在或下载授权已失效", "GEO_NOT_FOUND")
        extension = "json" if job["format"] == "json" else "csv"
        return ReportDownload(job["content"], job["media_type"], f"geo-report-{report_id}.{extension}")
