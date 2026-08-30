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
async def test_real_manager_path_returns_answer_and_evidence():
    class FakeManager:
        async def generate_text(self, prompt, max_tokens=1024, temperature=0.2):
            assert "品牌是什么" in prompt
            return {
                "text": "品牌是一家软件公司。",
                "model": "fake-production-model",
                "finish_reason": "stop",
                "usage": {"prompt_tokens": 12, "completion_tokens": 8},
            }

    adapter = ModelAPIAdapter(ai_manager=FakeManager())
    request = SamplingRequest(
        run_id=7,
        user_id=1,
        question=SamplingQuestion(id=3, question_text="品牌是什么？", locale="zh-CN", intent="brand_fact"),
        config_hash="config-hash",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc),
        provider="fake-provider",
        model="fake-production-model",
    )
    envelopes = [envelope async for envelope in adapter.sample(request)]
    assert len(envelopes) == 1
    envelope = envelopes[0]
    assert envelope.status == "succeeded"
    assert envelope.answer_text == "品牌是一家软件公司。"
    assert envelope.answer_hash is not None
    assert len(envelope.evidence) == 1
    assert envelope.evidence[0].evidence_type == "raw_response"
    assert envelope.evidence[0].content_hash != envelope.answer_hash
    assert envelope.raw_metadata["model"] == "fake-production-model"


@pytest.mark.asyncio
async def test_real_manager_empty_answer_is_unparseable():
    class EmptyManager:
        async def generate_text(self, **kwargs):
            return {"text": "", "model": "fake-production-model"}

    adapter = ModelAPIAdapter(ai_manager=EmptyManager())
    request = SamplingRequest(
        run_id=8,
        user_id=1,
        question=SamplingQuestion(id=4, question_text="测试", locale="zh-CN", intent="brand_fact"),
        config_hash="config-hash",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc),
    )
    envelopes = [envelope async for envelope in adapter.sample(request)]
    assert envelopes[0].status == "unparseable"
    assert envelopes[0].error_code == "EMPTY_RESPONSE"


@pytest.mark.asyncio
async def test_error_mapping():
    from backend.services.sampling.adapters.model_api import ERROR_MAP, _map_error

    class RateLimitError(Exception):
        pass

    class TimeoutError(Exception):
        pass

    assert ERROR_MAP["RateLimitError"] == "RATE_LIMITED"
    assert ERROR_MAP["TimeoutError"] == "TIMEOUT"
    assert ERROR_MAP["ContentFilterError"] == "CONTENT_REJECTED"
    code, _ = _map_error(RateLimitError("限流"))
    assert code == "RATE_LIMITED"
    code, _ = _map_error(TimeoutError("超时"))
    assert code == "TIMEOUT"
