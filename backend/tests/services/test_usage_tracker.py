from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from backend.services.usage_tracker import UsageTracker


@pytest.fixture
def tracker():
    instance = UsageTracker()
    instance.db_manager = MagicMock()
    return instance


def session_context(tracker):
    session = MagicMock()
    tracker.db_manager.get_session.return_value.__enter__.return_value = session
    return session


@pytest.mark.asyncio
async def test_record_usage_sums_tokens_and_persists_error_metadata(tracker):
    session = session_context(tracker)
    record = SimpleNamespace(id=9, created_at=datetime(2026, 8, 28, 12, 0))
    def add(value):
        value.id = record.id
        value.created_at = record.created_at
    session.add.side_effect = add

    result = await tracker.record_usage(3, "openai", "gpt", "chat", 12, 8, 0.25,
                                        duration_ms=44, status="error", error_message="timeout")
    saved = session.add.call_args.args[0]
    assert saved.total_tokens == 20
    assert saved.status == "error"
    assert saved.error_message == "timeout"
    assert result == {"id": 9, "total_tokens": 20, "cost": 0.25,
                      "created_at": "2026-08-28T12:00:00"}
    session.commit.assert_called_once_with()


@pytest.mark.asyncio
async def test_get_user_stats_normalizes_empty_aggregates_and_date_values(tracker):
    session = session_context(tracker)
    total = SimpleNamespace(total_requests=None, total_tokens=None, total_cost=None, avg_duration=None)
    session.query.return_value.filter.return_value.first.return_value = total
    session.query.return_value.filter.return_value.group_by.return_value.all.side_effect = [
        [SimpleNamespace(provider="openai", requests=2, tokens=10, cost=0.3)],
        [SimpleNamespace(model="gpt", requests=2, tokens=10, cost=0.3)],
        [SimpleNamespace(date=datetime(2026, 8, 28).date(), requests=2, tokens=10, cost=0.3)],
    ]
    result = await tracker.get_user_stats(3, datetime(2026, 8, 1), datetime(2026, 8, 28))
    assert result["total"] == {"requests": 0, "tokens": 0, "cost": 0.0, "avg_duration_ms": 0}
    assert result["daily"][0]["date"] == "2026-08-28"


@pytest.mark.asyncio
async def test_check_quota_returns_enabled_false_when_missing(tracker):
    session = session_context(tracker)
    session.query.return_value.filter.return_value.first.return_value = None
    assert await tracker.check_quota(3) == {"quota_enabled": False, "within_limit": True}


@pytest.mark.asyncio
async def test_check_quota_marks_exact_limits_exceeded_and_warning(tracker):
    session = session_context(tracker)
    quota = SimpleNamespace(daily_limit=100, daily_cost_limit=10.0, monthly_limit=1000,
                            monthly_cost_limit=100.0, alert_threshold=0.8, is_active=1)
    usage = SimpleNamespace(tokens=100, cost=10.0)
    session.query.return_value.filter.return_value.first.side_effect = [quota, usage, usage]
    result = await tracker.check_quota(3)
    assert result["within_limit"] is False
    assert result["daily"]["tokens"]["exceeded"] is True
    assert result["daily"]["cost"]["warning"] is True
    assert result["monthly"]["tokens"]["exceeded"] is False


@pytest.mark.asyncio
async def test_check_quota_handles_zero_limits_without_division_error(tracker):
    session = session_context(tracker)
    quota = SimpleNamespace(daily_limit=0, daily_cost_limit=0, monthly_limit=0,
                            monthly_cost_limit=0, alert_threshold=0.8, is_active=1)
    usage = SimpleNamespace(tokens=None, cost=None)
    session.query.return_value.filter.return_value.first.side_effect = [quota, usage, usage]
    result = await tracker.check_quota(3)
    assert result["daily"]["tokens"]["percentage"] == 0
    assert result["monthly"]["cost"]["percentage"] == 0
    assert result["within_limit"] is False


@pytest.mark.asyncio
async def test_set_quota_creates_and_applies_partial_values(tracker):
    session = session_context(tracker)
    session.query.return_value.filter.return_value.first.return_value = None
    result = await tracker.set_quota(3, daily_limit=50, is_active=False)
    quota = session.add.call_args.args[0]
    assert quota.daily_limit == 50
    assert quota.is_active == 0
    assert result["user_id"] == 3
    assert result["is_active"] is False
    session.commit.assert_called_once_with()


@pytest.mark.asyncio
async def test_set_quota_updates_existing_values(tracker):
    session = session_context(tracker)
    quota = SimpleNamespace(user_id=3, daily_limit=100, monthly_limit=1000,
                            daily_cost_limit=1.0, monthly_cost_limit=10.0,
                            alert_threshold=0.8, is_active=1)
    session.query.return_value.filter.return_value.first.return_value = quota
    result = await tracker.set_quota(3, monthly_cost_limit=25.0, is_active=True)
    assert quota.monthly_cost_limit == 25.0
    assert result["monthly_cost_limit"] == 25.0
    assert result["is_active"] is True


def test_get_usage_tracker_lazily_reuses_singleton():
    import backend.services.usage_tracker as module
    with patch.object(module, "_usage_tracker", None):
        first = module.get_usage_tracker()
        second = module.get_usage_tracker()
    assert first is second
