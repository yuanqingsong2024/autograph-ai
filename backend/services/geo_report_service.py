"""可信 GEO 报告任务与短期下载服务。

报告任务持久化到 geo_report_jobs 表：重启后 queued 任务仍可从数据库恢复，
不再依赖进程内内存。下载经 owner 校验 + 短期 token 授权。
"""

from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import GEOAIObservation, GEOAISource, GEOQuestion, GEOReportJob, GEOSamplingRun
from backend.schemas.geo_trusted import ReportCreate
from backend.services.geo_rights import active_branding
from backend.services.geo_metrics_service import GEOComparisonIncompatible, GEOMetricsService, MetricsFilters
from backend.services.geo_report_renderer import METRIC_NOTE, METRIC_VERSION, render_customer_report, render_geo_csv, source_label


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
        ).order_by(GEOSamplingRun.id).with_for_update().all()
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
        *, commit: bool = True,
    ) -> GEOReportJob:
        """验证运行范围并持久化幂等报告任务。"""
        runs = self._runs(user_id, data)
        if runs[0].campaign_id != campaign_id:
            raise ReportScopeError("报告 Campaign 与运行不一致")
        now = datetime.now(timezone.utc)
        names = list(dict.fromkeys(n.strip() for n in data.competitors if n.strip()))
        if any(len(n) > 80 for n in names) or (names and data.format != "html"):
            raise ReportScopeError("竞品名称仅支持客户报告，每项不超过 80 字")
        filters = self._filters(data.filters)
        if data.format == "html":
            comparison = self._comparison(runs, filters)
            if not comparison or not comparison.get("delta"):
                raise ReportScopeError("客户报告需要一组可比较的成功基线和复测")
            filters.setdefault("source_type", comparison["source_type"])
        # 统计口径变更后，旧报告仍可回看，但不可复用其缓存作为新结果。
        request_payload = {
            "schema_version": 2,
            "metric_version": METRIC_VERSION,
            "campaign_id": campaign_id,
            "run_ids": list(data.run_ids),
            "filters": data.filters or {},
            "format": data.format,
            "competitors": names,
        }
        branding = None
        if data.format == "html":
            campaign = runs[0].campaign
            profile = active_branding(self.db, campaign)
            if profile:
                branding = {**profile, "client": (campaign.settings or {}).get("client_name") or campaign.name,
                            "brand": campaign.brand_profile.canonical_name}
                request_payload["branding"] = branding
        encoded = json.dumps(request_payload, ensure_ascii=False, sort_keys=True, default=str)
        request_hash = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        existing = self.db.query(GEOReportJob).filter(
            GEOReportJob.user_id == user_id,
            GEOReportJob.request_hash == request_hash,
        ).with_for_update().first()
        if existing is not None:
            expired = existing.expires_at and self.metrics._as_utc(existing.expires_at) <= now
            if existing.status in ("failed", "expired", "revoked") or (existing.status == "succeeded" and expired):
                existing.status = "queued"
                existing.download_token = existing.content = existing.content_size = None
                existing.error_code = existing.error_summary = None
                existing.updated_at = now
                existing.expires_at = now + self.ttl
                if commit:
                    self.db.commit()
                else:
                    self.db.flush()
            return existing
        job = GEOReportJob(
            user_id=user_id,
            campaign_id=campaign_id,
            request_hash=request_hash,
            report_branding=branding,
            run_ids=list(data.run_ids),
            filters={**_filters_to_json(filters), **({"competitors": names} if names else {})},
            format=data.format,
            status="queued",
            expires_at=now + self.ttl,
            created_at=now,
            updated_at=now,
        )
        self.db.add(job)
        if not commit:
            self.db.flush()
            return job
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

    @staticmethod
    def effective_status(job) -> str:
        if job.status == "succeeded" and (
            not job.expires_at or GEOMetricsService._as_utc(job.expires_at) <= datetime.now(timezone.utc)
        ):
            return "expired"
        return job.status

    def get_report(self, user_id: int, report_id: int) -> GEOReportJob:
        """按 owner 获取报告任务。"""
        job = self.db.query(GEOReportJob).filter(
            GEOReportJob.id == report_id,
            GEOReportJob.user_id == user_id,
        ).first()
        if job is None:
            raise ReportScopeError("报告不存在", "GEO_NOT_FOUND")
        return job

    def _samples(self, run: GEOSamplingRun, filters: MetricsFilters) -> list[dict[str, Any]]:
        rows = self.metrics._results(run.user_id, run, filters)
        questions = dict(self.db.query(GEOQuestion.id, GEOQuestion.question_text).filter(
            GEOQuestion.user_id == run.user_id, GEOQuestion.question_set_id == run.question_set_id,
        ).all())
        sources: dict[int, list[dict[str, str]]] = {}
        for result_id, source in self.db.query(GEOAIObservation.result_id, GEOAISource).join(
            GEOAISource, GEOAISource.observation_id == GEOAIObservation.id,
        ).filter(
            GEOAIObservation.user_id == run.user_id, GEOAIObservation.run_id == run.id,
            GEOAISource.user_id == run.user_id, GEOAISource.run_id == run.id,
        ).order_by(GEOAISource.id):
            sources.setdefault(result_id, []).append({
                "url": source.url, "ownership": source.ownership, "detected_by": source.detected_by,
            })
        return [{
            "result_id": r.id, "question_id": r.question_id, "question": questions.get(r.question_id),
            "sampled_at": self.metrics._as_utc(r.sampled_at).isoformat(), "status": r.status,
            "answer": r.answer_text, "answer_hash": r.answer_hash, "parser_version": r.parser_version,
            "actual_model": (r.raw_metadata or {}).get("model") or r.model,
            "brand_mentioned": r.brand_mentioned, "has_parseable_citation": r.has_parseable_citation,
            "sources": sources.get(r.id, []), "error_code": r.error_code,
            "evidence_hashes": sorted(e.content_hash for e in r.evidence if e.user_id == run.user_id and e.run_id == run.id),
        } for r in rows]

    def _comparison(self, runs: list[GEOSamplingRun], filters: MetricsFilters) -> dict[str, Any] | None:
        if len(runs) != 2 or {r.purpose for r in runs} != {"baseline", "retest"}:
            return None
        base, retest = sorted(runs, key=lambda r: r.purpose)
        if any(r.status != "succeeded" for r in runs):
            return {"reason": "仅比较成功的基线和复测"}
        try:
            report = self.metrics.calculate_metrics(base.user_id, base.id, retest.id, filters)
        except GEOComparisonIncompatible as exc:
            return {"reason": str(exc)}
        return {
            "baseline_run_id": base.id, "retest_run_id": retest.id, "source_type": report.source_type,
            "delta": {
                name: {"value": None if value is None else round(value * (1 if name == "average_rank" else 100), 6),
                       "unit": "位" if name == "average_rank" else "百分点"}
                for name, value in (report.delta or {}).items()
            },
        }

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
        payload = {
            "schema_version": 2,
            "comparison": self._comparison(runs, filters),
            "campaign_id": job.campaign_id,
            "metric_version": METRIC_VERSION,
            "metric_note": METRIC_NOTE,
            "run_ids": list(job.run_ids),
            "filters": job.filters,
            "runs": [
                {
                    "run_id": run.id,
                    "purpose": run.purpose,
                    "source_type": group.source_type or run.source_type,
                    "source_label": source_label(group.source_type or run.source_type),
                    "source_type_filter": group.source_type,
                    "provider": run.provider,
                    "platform": run.platform,
                    "model": run.model,
                    "window_start": self.metrics._as_utc(run.window_start).isoformat(),
                    "window_end": self.metrics._as_utc(run.window_end).isoformat(),
                    "question_set_hash": run.set_hash,
                    "question_set_version": run.question_set_version,
                    "samples": self._samples(run, {**filters, "source_type": group.source_type or run.source_type}),
                    "metrics": {name: value.model_dump(mode="json") for name, value in group.metrics.items()},
                    "exclusions": {
                        name: metric.excluded
                        for name, metric in group.metrics.items()
                    },
                }
                for run, group in grouped_runs
            ],
        }
        if job.format == "html":
            from backend.services.geo_monthly import validate_scope

            campaign = runs[0].campaign
            brand = campaign.brand_profile if campaign else None
            payload["client"] = ((campaign.settings or {}).get("client_name") or campaign.name) if campaign else None
            for run in runs:
                if (run.config_snapshot or {}).get("monthly"):
                    validate_scope(self.db, run)
                    payload["monthly"] = run.config_snapshot["monthly"]
            name = brand.canonical_name if brand and brand.user_id == job.user_id else "客户"
            branding = job.report_branding
            if branding:
                current = active_branding(self.db, campaign)
                if not current or current["org_id"] != branding["org_id"]:
                    raise ReportScopeError("白标权益或组织已变更，请重新生成报告")
                payload["client"], name = branding["client"], branding["brand"]
            return render_customer_report(
                payload, payload.get("monthly", {}).get("brand", name), branding=branding,
            ), "text/html; charset=utf-8"
        if job.format == "json":
            return json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"), "application/json"
        return render_geo_csv(payload), "text/csv; charset=utf-8"

    def generate_report(self, user_id: int, report_id: int, expected_format: str) -> bytes:
        """生成报告内容并回写数据库，返回内容字节。"""
        job = self.get_report(user_id, report_id)
        if job.format != expected_format:
            raise ReportScopeError("报告格式与生成方法不匹配")
        runs = self._runs(user_id, ReportCreate(run_ids=list(job.run_ids), filters=None, format=expected_format))
        job.status = "running"
        self.db.flush()
        content, media_type = self._report_payload(job, runs)
        job.content = content
        job.media_type = media_type
        job.content_size = len(content)
        job.download_token = secrets.token_urlsafe(32)
        job.expires_at = datetime.now(timezone.utc) + self.ttl
        job.status = "succeeded"
        job.updated_at = datetime.now(timezone.utc)
        if job.format == "html":
            from backend.services.geo_retention import record_event
            record_event(self.db, job, "delivered", at=job.updated_at)
        if any((run.config_snapshot or {}).get("monthly") for run in runs):
            from backend.models.geo_trusted_models import GEOMonthlyIssue

            self.db.query(GEOMonthlyIssue).filter_by(
                user_id=user_id, campaign_id=job.campaign_id, report_id=report_id, status="rendering",
            ).update({"status": "delivered", "delivered_at": job.updated_at}, synchronize_session=False)
        self.db.commit()
        self.db.refresh(job)
        return content

    def generate_csv(self, user_id: int, report_id: int) -> bytes:
        """生成指定用户报告任务的安全 CSV。"""
        return self.generate_report(user_id, report_id, "csv")

    def generate_json(self, user_id: int, report_id: int) -> bytes:
        """生成指定用户报告任务的结构化 JSON。"""
        return self.generate_report(user_id, report_id, "json")

    def revoke(self, user_id: int, report_id: int) -> None:
        changed = self.db.query(GEOReportJob).filter_by(id=report_id, user_id=user_id).update({
            "status": "revoked", "download_token": None, "content": None, "content_size": None,
            "expires_at": datetime.now(timezone.utc),
        }, synchronize_session=False)
        if not changed:
            self.db.rollback()
            raise ReportScopeError("报告不存在", "GEO_NOT_FOUND")
        self.db.commit()
        self.db.expire_all()

    def download(self, user_id: int, report_id: int, token: str) -> ReportDownload:
        """授权后返回短 TTL 报告内容，拒绝非 owner、无效或过期 token。"""
        job = self.get_report(user_id, report_id)
        now = datetime.now(timezone.utc)
        # SQLite 读回的 expires_at 无 tzinfo，归一化为 UTC aware 再比较
        expires_at = job.expires_at
        if expires_at is not None and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if (
            job.status != "succeeded" or not token or job.download_token != token
            or expires_at is None
            or expires_at <= now
            or job.content is None
            or job.media_type is None
        ):
            raise ReportScopeError("报告不存在或下载授权已失效", "GEO_NOT_FOUND")
        extension = job.format
        return ReportDownload(job.content, job.media_type, f"geo-report-{report_id}.{extension}")


def cleanup_expired_reports(db: Session) -> int:
    """条件更新，避免并发重新导出后误删新内容。"""
    now = datetime.now(timezone.utc)
    count = db.query(GEOReportJob).filter(
        GEOReportJob.expires_at <= now, GEOReportJob.status == "succeeded",
    ).update({
        "content": None, "content_size": None, "download_token": None,
        "status": "expired", "updated_at": now,
    }, synchronize_session=False)
    db.commit()
    db.expire_all()
    return count
