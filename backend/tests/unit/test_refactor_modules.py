"""本轮重构新增模块的行为回归测试。"""

from backend.services.collector_cost import CollectorCostTracker
from backend.services.collector_types import CollectorStrategy, CollectionResult
from backend.services.config_validators import (
    DifyValidator,
    JinaValidator,
    JuheValidator,
    ValidatorRegistry,
)


def test_collector_cost_tracker_accumulates_and_resets_stats():
    tracker = CollectorCostTracker()
    tracker.add_cost(0.1256)
    tracker.add_call("jina", 2)

    snapshot = tracker.snapshot()
    assert snapshot["total_cost"] == 0.1256
    assert snapshot["call_stats"]["jina"] == 2
    assert "timestamp" in snapshot

    tracker.reset()
    assert tracker.total_cost == 0
    assert tracker.call_stats["jina"] == 0


def test_collection_result_preserves_optional_search_metadata():
    result = CollectionResult(
        success=True,
        items=[{"title": "demo"}],
        cost=0.0,
        strategy_used=CollectorStrategy.API_ONLY.value,
        search_keywords=["demo"],
        is_keyword_search=True,
    )

    assert result.strategy_used == "api_only"
    assert result.search_keywords == ["demo"]
    assert result.is_keyword_search is True
    assert result.collected_count == 1  # now a property


def test_config_validator_registry_keeps_service_alias_behavior():
    assert ValidatorRegistry.get("jina") is ValidatorRegistry.get("jina_reader")
    assert JuheValidator().validate({"api_key": "a" * 32}).valid is True
    assert JinaValidator().validate({"api_key": "wrong"}).valid is False
    assert DifyValidator().validate({"api_key": object()}).valid is True
