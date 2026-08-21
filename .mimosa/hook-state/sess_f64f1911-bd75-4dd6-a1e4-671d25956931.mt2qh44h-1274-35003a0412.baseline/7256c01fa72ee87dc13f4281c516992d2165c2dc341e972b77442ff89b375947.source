"""model_api 适配器单元测试"""
import pytest
from backend.services.sampling.adapters.model_api import ModelAPIAdapter
from backend.services.sampling.adapters.base import SamplingRequest, SamplingQuestion
from datetime import datetime, timezone


@pytest.fixture
def stub_provider():
    return {"model": "gpt-4", "answer": "这是关于品牌知识的测试回答。"}


@pytest.fixture
def adapter(stub_provider):
    return ModelAPIAdapter(provider_stub=stub_provider)


@pytest.mark.asyncio
async def test_validate_config_returns_available_models(adapter, stub_provider):
    result = await adapter.validate_config("test-config-ref", user_id=1)
    assert result.valid is True
    assert "gpt-4" in result.available_models


@pytest.mark.asyncio
async def test_capabilities_returns_correct_source_type(adapter):
    caps = adapter.capabilities()
    assert caps.source_type == "model_api"
    assert "raw_response" in caps.evidence_types


@pytest.mark.asyncio
async def test_health_returns_configured_enabled(adapter):
    result = await adapter.health("test-config-ref", user_id=1)
    assert result.configured is True
    assert result.enabled is True
    assert result.health == "healthy"


@pytest.mark.asyncio
async def test_sample_returns_succeeded_envelope(adapter):
    request = SamplingRequest(
        run_id=1,
        user_id=1,
        question=SamplingQuestion(id=1, question_text="测试问题", locale="zh-CN", intent="brand_fact"),
        config_hash="abc123",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc),
    )
    results = []
    async for envelope in adapter.sample(request):
        results.append(envelope)
    assert len(results) == 1
    assert results[0].status == "succeeded"
    assert results[0].answer_text is not None


@pytest.mark.asyncio
async def test_label_is_api_model_sample():
    adapter = ModelAPIAdapter(provider_stub={})
    assert adapter.source_type == "model_api"


@pytest.mark.asyncio
async def test_error_mapping():
    from backend.services.sampling.adapters.model_api import ERROR_MAP
    assert ERROR_MAP["rate_limited"] == "RATE_LIMITED"
    assert ERROR_MAP["timeout"] == "TIMEOUT"
    assert ERROR_MAP["provider_error"] == "PROVIDER_ERROR"
    assert ERROR_MAP["content_rejected"] == "CONTENT_REJECTED"