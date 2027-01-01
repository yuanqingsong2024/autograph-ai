"""UTC 月预算；外调前持久预留，未知费用不释放。仅记录计量字段。"""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import re

from sqlalchemy import func

from backend.models.geo_trusted_models import GEOCampaign, GEOCostAttempt, GEOSamplingResult, GEOSamplingRun
from backend.services.geo_delivery_usage import _amount, _count
from backend.services.geo_metrics_service import GEOMetricsService
from backend.services.geo_model_errors import ERROR_MESSAGES

SCALE = 10**9
LIMIT_REASON = ERROR_MESSAGES["BUDGET_EXHAUSTED"]


def period():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def usd(value):
    if value is None:
        return None
    return format(Decimal(value) / SCALE, "f")


def _charges(db, user, project, month):
    return db.query(GEOCostAttempt).filter_by(user_id=user, campaign_id=project, period=month)


def _balance(query, policy):
    unit = policy["unit"] if policy else 0
    cap = policy["cap"] if policy else None
    cost = GEOCostAttempt.actual
    hold = GEOCostAttempt.held
    used, excess = query.with_entities(
        func.sum(func.coalesce(cost, func.nullif(hold, 0), unit)),
        func.max(cost - func.nullif(hold, 0)),
    ).one()
    used = int(used or 0)
    blocked = cap is not None and (used + unit > cap or (excess or 0) > 0)
    return {
        "month_usd": usd(cap), "unit_usd": usd(unit) if policy else None,
        "committed_usd": usd(used), "blocked": blocked,
        "warning": blocked or (cap is not None and 5 * used >= 4 * cap),
        "overrun": (excess or 0) > 0,
    }


def reserve(db, run, question_id):
    """序列化同品牌预留；SQLite 用无变化写获取写锁，PG 只锁当前项目行。"""
    month = period()
    owner = db.query(GEOCampaign).filter_by(id=run.campaign_id, user_id=run.user_id)
    if db.get_bind().dialect.name == "sqlite":
        owner.update({GEOCampaign.updated_at: GEOCampaign.updated_at}, synchronize_session=False)
    policy, = owner.with_entities(GEOCampaign.sampling_budget).with_for_update().one()
    charges = _charges(db, run.user_id, run.campaign_id, month)
    fields = dict(user_id=run.user_id, campaign_id=run.campaign_id, period=month,
                  run_id=run.id, question_id=question_id)
    blocked = policy and _balance(charges, policy)["blocked"]
    row = GEOCostAttempt(**fields, held=policy["unit"] if policy and not blocked else 0,
                         state="blocked" if blocked else "pending",
                         actual=0 if blocked else None, requests=0 if blocked else 1)
    db.add(row)
    db.flush()
    key = row.id
    db.commit()
    return None if blocked else key


def settle(db, key, usage, engine, succeeded):
    usage = usage if isinstance(usage, dict) else {}
    cost = _amount(usage.get("cost_usd"))
    safe = isinstance(engine, str) and re.fullmatch(r"[a-zA-Z0-9_:./@+-]{1,128}", engine)
    updated = db.query(GEOCostAttempt).filter_by(id=key, state="pending").update({
        "actual": int(Decimal(cost) * SCALE) if cost is not None else None,
        "requests": max(1, _count(usage.get("requests"))),
        "retries": _count(usage.get("provider_retries")),
        "engine": engine if safe else None, "state": "answered" if succeeded else "failed",
    }, synchronize_session=False)
    if updated != 1:
        raise ValueError("采样预留已结算或不存在")
    db.commit()


def breakdown(db, campaign, month):
    query = _charges(db, campaign.user_id, campaign.id, month)
    budget = _balance(query, campaign.sampling_budget)
    result = GEOSamplingResult
    rows = query.outerjoin(result, (result.run_id == GEOCostAttempt.run_id) &
                           (result.question_id == GEOCostAttempt.question_id) &
                           (result.user_id == GEOCostAttempt.user_id)).outerjoin(
        GEOSamplingRun, GEOSamplingRun.id == GEOCostAttempt.run_id,
    ).with_entities(
        GEOCostAttempt, result.status, result.parser_version, result.raw_metadata,
        (func.length(result.answer_text) > 0).label("answer_text"), result.evidence.any().label("evidence"),
        GEOSamplingRun.purpose, GEOSamplingRun.attempt_count,
    )
    groups = defaultdict(list)
    for row in rows:
        groups[row[0].engine or "未识别"].append(row)
    def totals(items):
        attempts = [r[0] for r in items if r[0].state != "blocked"]
        known = [a.actual for a in attempts if a.actual is not None]
        missing = len(attempts) - len(known)
        valid = len({(r[0].run_id, r[0].question_id) for r in items
                     if r[0].state == "answered" and GEOMetricsService._is_valid(r)})
        runs = {r[0].run_id: r for r in items}
        cost = sum(known) if known and not missing else None
        return {
            "runs": len(runs), "retests": sum(r.purpose == "retest" for r in runs.values()),
            "requests": sum(a.requests or 0 for a in attempts),
            "retries": sum(a.retries or 0 for a in attempts),
            "worker_retries": sum(max(0, (r.attempt_count or 1) - 1) for r in runs.values()),
            "failed": sum(a.state == "failed" for a in attempts), "blocked_calls": len(items) - len(attempts),
            "valid": valid, "unpriced": missing, "cost_usd": usd(cost),
            "known_usd": usd(sum(known)) if known else None,
            "per_valid_usd": usd(round(Decimal(cost) / valid)) if valid and cost is not None else None,
        }
    return {
        "campaign_id": campaign.id, "brand_id": campaign.brand_profile_id, "period": month,
        "budget": budget, "total": totals([r for group in groups.values() for r in group]),
        "engines": [{"name": name, **totals(items)} for name, items in sorted(groups.items())],
    }
