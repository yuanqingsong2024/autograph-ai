"""同题月报：版本快照、月刊状态机和可恢复的站内交付。"""
from datetime import datetime, timezone
from hashlib import sha256
from zoneinfo import ZoneInfo

from backend.models.geo_trusted_models import (
    GEOMonthlyIssue, GEOMonitoringSchedule, GEOQuestion, GEOReportJob,
    GEOSamplingRun, GEOSamplingResult,
)
from backend.schemas.geo_trusted import ReportCreate
from backend.services.geo_metrics_service import GEOMetricsService
from backend.services.geo_report_service import GEOReportService, ReportScopeError


def sampling_version(db, run):
    rows = db.query(GEOSamplingResult).filter_by(user_id=run.user_id, run_id=run.id).all()
    valid = [row for row in rows if GEOMetricsService._is_valid(row)]
    ids = {q for (q,) in db.query(GEOQuestion.id).filter_by(
        user_id=run.user_id, question_set_id=run.question_set_id, is_active=True)}
    versions = {((row.raw_metadata or {}).get("model"), row.parser_version) for row in valid}
    if not ids or ids != {row.question_id for row in valid} or len(versions) != 1:
        raise ValueError("月报要求全部冻结问题均有有效证据且采样版本唯一")
    model, parser = versions.pop()
    if not model or model in ("unknown", "error"):
        raise ValueError("缺少实际模型标识，不能建立可比月报")
    return {"model": model, "parser": parser, "questions": sorted(ids)}


def locked_scope(db, baseline, version, publication, data, now):
    if baseline.status != "succeeded" or baseline.source_type != "model_api" or (
        baseline.config_snapshot or {}
    ).get("ai_visibility"):
        raise ValueError("月报仅支持成功的标准模型接口基线")
    if not publication.publish_url:
        raise ValueError("请先在内容资产中回填已发布版本的网址")
    modified = data.modified_on
    saved_date = (publication.receipt_metadata or {}).get("modified_on")
    if modified and modified > now.astimezone(ZoneInfo(data.timezone)).date():
        raise ValueError("修改日期不能晚于今天")
    if saved_date and modified and modified.isoformat() != saved_date:
        raise ValueError("修改日期与发布记录不一致")
    campaign = baseline.campaign
    return {
        **sampling_version(db, baseline),
        "baseline_run_id": baseline.id, "config_hash": baseline.config_hash,
        "question_set_id": baseline.question_set_id, "set_hash": baseline.set_hash,
        "set_version": baseline.question_set_version, "source": baseline.source_type,
        "asset_version_id": version.id, "asset_hash": version.content_hash,
        "publication_id": publication.id, "url": publication.publish_url,
        "modified_on": saved_date or (modified or version.created_at.date()).isoformat(),
        "day": now.astimezone(ZoneInfo(data.timezone)).day,
        "client": (campaign.settings or {}).get("client_name") or campaign.name,
        "brand": campaign.brand_profile.canonical_name,
        "aliases": campaign.brand_profile.aliases,
        "provider": baseline.provider, "platform": baseline.platform,
    }


def validate_scope(db, run):
    scope = (run.config_snapshot or {}).get("monthly")
    if not scope:
        return
    baseline = db.query(GEOSamplingRun).filter_by(
        id=scope["baseline_run_id"], user_id=run.user_id, campaign_id=run.campaign_id,
    ).first()
    if not baseline or baseline.config_hash != scope["config_hash"]:
        raise ValueError("基线配置发生变化")
    observed = sampling_version(db, run)
    if sampling_version(db, baseline) != observed:
        raise ValueError("基线与复测版本不一致")
    if (any(scope[k] != v for k, v in observed.items()) or run.set_hash != scope["set_hash"]
            or run.question_set_id != scope["question_set_id"] or run.question_set_version != scope["set_version"]
            or run.source_type != scope["source"] or run.provider != scope["provider"]
            or run.platform != scope["platform"] or run.config_snapshot["baseline_config_hash"] != scope["config_hash"]):
        raise ValueError("复测与锁定题集、模型或解析版本不一致，请恢复原配置再重试")


def _advance(db, issue):
    run = db.query(GEOSamplingRun).filter_by(
        user_id=issue.user_id, campaign_id=issue.campaign_id, id=issue.run_id).one()
    if run.status in ("queued", "running"):
        return
    if run.status != "succeeded":
        issue.status, issue.reason = "sample_failed", "采样未全部成功，请检查采样任务后重试"
        return
    if issue.report_id is None:
        try:
            validate_scope(db, run)
            job = GEOReportService(db).create_report(
                issue.user_id, issue.campaign_id,
                ReportCreate(run_ids=[run.config_snapshot["baseline_run_id"], run.id],
                             filters={"source_type": run.source_type}, format="html"),
                commit=False,
            )
        except (ValueError, ReportScopeError):
            issue.status, issue.reason = "sample_failed", "证据或采样版本不可比，请检查基线和实际模型"
            return
        issue.report_id = job.id
        issue.status = "rendering"
    else:
        job = db.query(GEOReportJob).filter_by(
            user_id=issue.user_id, campaign_id=issue.campaign_id, id=issue.report_id).one()
    if job.status in ("succeeded", "expired"):
        issue.status = "delivered"
        issue.delivered_at = issue.delivered_at or job.updated_at
    elif job.status == "failed":
        issue.status, issue.reason = "report_failed", "报告生成失败，可重试原任务"
    elif job.status == "revoked":
        issue.status = "revoked"


def reconcile_monthly(db):
    """逐期处理；报告入队与期号绑定在同一事务，重启后可重入。"""
    active = ("sampling", "rendering")
    ids = db.query(GEOMonthlyIssue.id).filter(GEOMonthlyIssue.status.in_(active)).all()
    failures = []
    for (key,) in ids:
        issue = db.query(GEOMonthlyIssue).filter(
            GEOMonthlyIssue.id == key, GEOMonthlyIssue.status.in_(active),
        ).with_for_update().first()
        try:
            if issue:
                _advance(db, issue)
            db.commit()
        except Exception as exc:
            db.rollback()
            failures.append(exc)
    if failures:
        raise RuntimeError(f"{len(failures)} 期月报未处理，下次调度重试") from failures[0]


def retry_monthly(db, uid, campaign_id, issue_id):
    issue = db.query(GEOMonthlyIssue).filter_by(
        id=issue_id, user_id=uid, campaign_id=campaign_id).with_for_update().first()
    if not issue:
        raise ValueError("月报不存在")
    if issue.status == "report_failed":
        job = db.query(GEOReportJob).filter_by(
            id=issue.report_id, user_id=uid, campaign_id=campaign_id).with_for_update().one()
        if job.status != "failed":
            raise ValueError("报告状态已改变，请刷新")
        job.status, job.error_summary, job.error_code = "queued", None, None
        job.updated_at = datetime.now(timezone.utc)
        issue.status = "rendering"
    elif issue.status == "sample_failed":
        old = db.query(GEOSamplingRun).filter_by(
            id=issue.run_id, user_id=uid, campaign_id=campaign_id).one()
        attrs = ("user_id", "campaign_id", "question_set_id", "question_set_version", "set_hash",
                 "source_type", "provider", "platform", "model", "sample_label", "purpose",
                 "window_start", "window_end", "config_hash", "config_snapshot")
        retry = GEOSamplingRun(
            **{field: getattr(old, field) for field in attrs}, status="queued",
            request_hash=sha256(f"issue:{issue.id}:{issue.attempts}".encode()).hexdigest(),
        )
        db.add(retry)
        db.flush()
        db.query(GEOMonitoringSchedule).filter_by(
            id=issue.schedule_id, user_id=uid, last_run_id=old.id,
        ).update({"last_run_id": retry.id}, synchronize_session=False)
        issue.run_id, issue.status = retry.id, "sampling"
    else:
        return issue
    issue.attempts += 1
    issue.reason = None
    db.commit()
    return issue
