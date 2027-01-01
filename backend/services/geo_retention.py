"""按项目汇总实际交付、使用、到账与可核算模型费用。"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from backend.models.delivery_models import BillingEvent
from backend.models.geo_trusted_models import (
    GEOProjectEvent, GEOQuestion, GEOSamplingResult, GEOSamplingRun,
)
from backend.services.geo_delivery_usage import summarize_usage
from backend.services.geo_metrics_service import GEOMetricsService


def record_event(db, job, kind, *, at=None, receipt=None, amount=None):
    """每份报告每类事件只记第一次；不提交外层报告事务。"""
    fields = dict(user_id=job.user_id, campaign_id=job.campaign_id, report_id=job.id, kind=kind)
    query = db.query(GEOProjectEvent).filter_by(**fields)
    existing = query.first()
    if not existing:
        try:
            with db.begin_nested():
                db.add(GEOProjectEvent(**fields, created_at=at or datetime.now(timezone.utc),
                                       receipt=receipt, amount_cny_minor=amount))
                db.flush()
            return
        except IntegrityError:
            existing = query.first()
            if not existing and not receipt:
                raise
    if not existing or existing.receipt != receipt:
        raise ValueError("该账单或报告已归属其他回款")


def _month(date):
    return date.year * 12 + date.month


def outcomes(db, campaign, now=None):
    now = now or datetime.now(timezone.utc)
    start = now - timedelta(days=28)
    owner = dict(user_id=campaign.user_id, campaign_id=campaign.id)
    events = db.query(GEOProjectEvent).filter_by(**owner).filter(GEOProjectEvent.created_at <= now)
    first = events.filter_by(kind="delivered").order_by(GEOProjectEvent.created_at).first()
    elapsed = None
    if first:
        utc = GEOMetricsService._as_utc
        elapsed = max(0, int((utc(first.created_at) - utc(campaign.created_at)).total_seconds()))
    counts = dict(events.with_entities(GEOProjectEvent.kind, func.count(GEOProjectEvent.id))
                  .filter(GEOProjectEvent.created_at >= start).group_by(GEOProjectEvent.kind).all())
    # 锚定首笔归属的月份；按当前发票累计退款回冲原月，不移动复购窗口。
    payments = events.filter_by(kind="payment").outerjoin(
        BillingEvent, BillingEvent.receipt == GEOProjectEvent.receipt,
    ).with_entities(GEOProjectEvent, BillingEvent).order_by(GEOProjectEvent.created_at).all()
    next_month = None
    paid_reports = 0
    if payments:
        target = _month(GEOMetricsService._as_utc(payments[0][0].created_at)) + 1
        paid = []
        for link, bill in payments:
            net = None
            if (bill and bill.live_mode and bill.outcome == "paid" and bill.currency == "cny"
                    and bill.amount and bill.amount == link.amount_cny_minor
                    and 0 <= (bill.refunded or 0) <= bill.amount):
                net = bill.amount - (bill.refunded or 0)
                paid_reports += int(net > 0)
            if _month(GEOMetricsService._as_utc(link.created_at)) == target:
                paid.append(net)
        if None not in paid and (paid or _month(now) > target):
            next_month = sum(paid)

    runs = db.query(GEOSamplingRun).filter_by(**owner).filter(
        GEOSamplingRun.created_at.between(start, now),
        GEOSamplingRun.status.notin_(("queued", "running")),
    ).all()
    sizes = dict(db.query(GEOQuestion.question_set_id, func.count(GEOQuestion.id)).filter(
        GEOQuestion.user_id == campaign.user_id, GEOQuestion.is_active.is_(True),
        GEOQuestion.question_set_id.in_({r.question_set_id for r in runs}),
    ).group_by(GEOQuestion.question_set_id).all())
    result = GEOSamplingResult
    rows = defaultdict(list)
    for row in db.query(result.run_id, result.status, result.parser_version, result.raw_metadata,
                        (func.length(result.answer_text) > 0).label("answer_text"),
                        result.evidence.any().label("evidence")).join(
        GEOQuestion, GEOQuestion.id == result.question_id,
    ).filter(result.user_id == campaign.user_id, result.run_id.in_([r.id for r in runs]),
             GEOQuestion.is_active.is_(True)):
        rows[row.run_id].append(row)
    total = valid = missing = 0
    known = []
    for run in runs:
        size = sizes.get(run.question_set_id, 0)
        samples = rows[run.id]
        total += size
        valid += sum(GEOMetricsService._is_valid(row) for row in samples)
        if run.source_type == "model_api":
            summary = summarize_usage(run, ((row.raw_metadata,) for row in samples))
            missing += summary["unpriced_results"] + max(0, size - len(samples))
            if summary["known_cost_usd"] is not None:
                known.append(Decimal(summary["known_cost_usd"]))
    cost = str(sum(known)) if known else None
    return {
        **owner, "brand_id": campaign.brand_profile_id, "days": 28, "runs": len(runs),
        "first_delivery_seconds": elapsed, "valid": valid, "expected": total,
        "coverage": valid / total if total else None,
        "reports": counts.get("delivered", 0), "downloads": counts.get("download", 0),
        "adoptions": counts.get("adopt", 0), "paid_reports": paid_reports,
        "next_month_cny_minor": next_month, "unpriced_results": missing,
        "known_cost_usd": cost, "cost_usd": None if missing else cost,
    }
