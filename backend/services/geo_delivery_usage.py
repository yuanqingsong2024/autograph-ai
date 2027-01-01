"""交付计量白名单：不读取问题或回答，不将估价标为供应商账单。"""
from datetime import timezone
from decimal import Decimal, InvalidOperation
import re

from backend.models.geo_trusted_models import GEOSamplingResult


def _count(value, default=0):
    return value if type(value) is int and 0 <= value < 10**10 else default


def _amount(value):
    try:
        amount = Decimal(str(value))
        if amount.is_finite() and 0 <= amount < 10**9:
            return str(amount.quantize(Decimal("0.000000001")))
    except (InvalidOperation, ValueError):
        pass
    return None


def provider_usage(result):
    result = result if isinstance(result, dict) else {}
    usage = result.get("usage")
    usage = usage if isinstance(usage, dict) else {}
    retries = _count(result.get("retry_count", usage.get("retry_count")))
    actual = _amount(result.get("cost_usd", usage.get("cost_usd")))
    estimate = _amount(result.get("cost"))
    return {
        "requests": max(1 + retries, _count(result.get("request_count"))),
        "provider_retries": retries,
        "tokens": _count(result.get("tokens_used", usage.get("total_tokens")), None),
        "cost_usd": actual,
        "estimated_cost": estimate if actual is None and estimate and Decimal(estimate) > 0 else None,
    }


def delivery_summary(db, run):
    rows = db.query(GEOSamplingResult.raw_metadata).filter_by(user_id=run.user_id, run_id=run.id)
    return summarize_usage(run, rows)


def summarize_usage(run, rows):
    models = set()
    requests = retries = missing = 0
    costs, estimates = [], []
    for (meta,) in rows:
        data = meta if isinstance(meta, dict) else {}
        model = data.get("model")
        if isinstance(model, str) and model not in {"unknown", "error"} and re.fullmatch(r"[a-zA-Z0-9_:./@+-]{1,128}", model):
            models.add(model)
        usage = data.get("delivery")
        if not isinstance(usage, dict):
            missing += 1
            continue
        requests += _count(usage.get("requests"))
        retries += _count(usage.get("provider_retries"))
        if _count(usage.get("requests")):
            cost = _amount(usage.get("cost_usd"))
            if cost is not None:
                costs.append(Decimal(cost))
            else:
                missing += 1
                estimate = _amount(usage.get("estimated_cost"))
                if estimate is not None:
                    estimates.append(Decimal(estimate))
    elapsed = None
    if run.completed_at and run.created_at:
        def utc(dt):
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        elapsed = max(0, int((utc(run.completed_at) - utc(run.created_at)).total_seconds() * 1000))
    return {
        "organization_id": (run.config_snapshot or {}).get("delivery_org_id"),
        "campaign_id": run.campaign_id, "run_id": run.id, "status": run.status,
        "actual_models": sorted(models), "requests": requests, "provider_retries": retries,
        "worker_retries": max(0, (run.attempt_count or 0) - 1), "elapsed_ms": elapsed,
        "cost_usd": str(sum(costs)) if costs and not missing else None,
        "known_cost_usd": str(sum(costs)) if costs else None,
        "estimated_cost": str(sum(estimates)) if estimates else None,
        "unpriced_results": missing,
    }
