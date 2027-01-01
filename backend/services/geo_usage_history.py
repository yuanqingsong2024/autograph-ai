"""Only persist bounded local inference counters across job retries."""

from backend.services.geo_delivery_usage import _count


def combine(previous, current):
    rows = [previous, current] if previous else [current]
    result = {
        key: sum(_count(r.get(key)) for r in rows)
        for key in ("requests", "provider_retries", "responses", "read_timeouts")
    }
    result["known_tokens"] = sum(
        _count(r.get("known_tokens", r.get("tokens"))) for r in rows
    )
    totals = [_count(r.get("tokens"), None) for r in rows]
    result["tokens"] = None if None in totals else sum(totals)
    return result
