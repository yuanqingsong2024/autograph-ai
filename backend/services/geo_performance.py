"""Windowed job telemetry. No document, reviewer text, or billing data."""

from collections import defaultdict
from decimal import Decimal
from statistics import mean

from backend.services.geo_delivery_usage import _amount


def aggregate(rows):
    done = [r for r in rows if r.status == "succeeded"]
    costs = [r.cost or {} for r in done]
    amounts = [
        Decimal(a)
        for c in costs
        if c.get("currency") == "USD" and (a := _amount(c.get("amount"))) is not None
    ]

    def average(key):
        values = [getattr(r, key) for r in done if getattr(r, key) is not None]
        return round(mean(values), 1) if values else None

    def total(key):
        values = [c[key] for c in costs if type(c.get(key)) is int]
        return sum(values) if values else None

    return {
        "total": len(rows),
        "success": len(done),
        "failed": sum(r.status == "failed" for r in rows),
        "checked": sum(r.passed is not None for r in done),
        "passed": sum(bool(r.passed) for r in done),
        "score": average("score"),
        "density": average("density"),
        "linked": sum(r.linked or 0 for r in done),
        "available": sum(r.available or 0 for r in done),
        "requested": sum(bool(r.requested) for r in done),
        "paired": sum(bool(r.requested) and len(r.scores or []) == 2 for r in done),
        "requests": total("requests"),
        "tokens": total("tokens"),
        "unknown_tokens": sum(c.get("tokens") is None for c in costs),
        "usd": str(sum(amounts)) if amounts else None,
        "unknown_cost": len(done) - len(amounts),
    }


def summarize(rows):
    batches = defaultdict(list)
    models = defaultdict(list)
    for row in rows:
        batches[row.batch].append(row)
        models[row.model or "未记录"].append(row)
    return {
        "summary": aggregate(rows),
        "batches": [dict(batch=k, **aggregate(v)) for k, v in batches.items()],
        "models": [dict(model=k, **aggregate(v)) for k, v in models.items()],
    }


def elapsed(start, end):
    if start is None or end is None or end < start:
        return None
    return round((end - start).total_seconds() * 1000)


def signals(row):
    """Keep operational labels separate from free-form editorial text."""
    alerts = []
    if row.status == "failed":
        alerts.append("生成失败")
    if row.status == "needs_user_action":
        alerts.append("需人工处理")
    if row.passed is False:
        alerts.append("质检未通过")
    if row.status == "succeeded" and row.requested and len(row.scores or []) < 2:
        alerts.append("仅一稿合格")
    if row.density is not None and row.density < 25:
        alerts.append("具体性不足")
    if row.available and row.linked is not None and row.linked < row.available:
        alerts.append("部分依据未关联")
    chapters = [c["chapter"] for c in (row.sections or []) if c.get("fixes")]
    if chapters:
        alerts.append("章节待复核")
    cost = row.cost or {}
    return {
        "job": row.job,
        "batch": row.batch,
        "type": row.kind,
        "version": row.version,
        "approval": row.approval,
        "status": row.status,
        "model": row.model,
        "score": row.score,
        "requests": cost.get("requests"),
        "tokens": cost.get("tokens"),
        "usd": _amount(cost.get("amount")) if cost.get("currency") == "USD" else None,
        "queue_ms": elapsed(row.created, row.started) if row.attempt == 1 else None,
        "elapsed_ms": elapsed(row.started, row.finished),
        "model_wait_ms": row.model_wait_ms,
        "inference_ms": row.inference_ms,
        "attempt": row.attempt,
        "chapters": chapters,
        "alerts": alerts,
    }
