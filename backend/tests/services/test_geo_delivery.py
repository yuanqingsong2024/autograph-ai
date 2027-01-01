"""离线验证两条采样路径，不连接真实模型。"""
from datetime import datetime, timezone

import pytest

from backend.services.geo_metrics_service import GEOMetricsService
from backend.services.geo_search_adapter import GEOAISearchAdapter
from backend.services.sampling.adapters.base import SamplingEnvelope, SamplingQuestion, SamplingRequest
from backend.services.sampling.adapters.model_api import ModelAPIAdapter


@pytest.mark.asyncio
@pytest.mark.parametrize("answer,expected", [
    ('{"answer":"推荐示例甲","brand_mentioned":false}', True),
    ('{"answer":"推荐小甲","sources":[]}', True),
    ('{"answer":"其他产品","brand_mentioned":true,"brand_rank":1,"sources":["示例甲"]}', False),
    ('请参考 https://example.org/示例甲', False),
])
async def test_neutral_prompt_and_local_match(answer, expected):
    messages = []

    class Offline:
        async def chat(self, **kwargs):
            messages.extend(kwargs["messages"])
            return {"content": answer}

    adapter = GEOAISearchAdapter()
    adapter._ai_adapter = Offline()
    question = "小厂排产工具有哪些？"
    result = await adapter.search(question, "示例甲", {
        "aliases": ["小甲"], "competitors": ["示例乙"], "industry": "制造业",
    })
    assert messages[-1]["content"] == question
    for token in ("示例甲", "小甲", "示例乙", "制造业"):
        assert token not in str(messages)
    assert result.brand_mentioned is expected
    assert result.brand_rank is None


@pytest.mark.asyncio
async def test_normal_model_detects_answer_without_asking_for_brand():
    class Offline:
        async def generate_text(self, **kwargs):
            assert "示例甲" not in kwargs["prompt"]
            return {"text": "可以考虑示例甲。"}

    now = datetime.now(timezone.utc)
    req = SamplingRequest(
        run_id=1, user_id=1, question=SamplingQuestion(
            id=1, question_text="小厂排产工具有哪些？", locale="zh-CN", intent="comparison",
        ), config_hash="fixture", window_start=now, window_end=now, brand_name="示例甲",
    )
    row = await anext(ModelAPIAdapter(ai_manager=Offline()).sample(req))
    assert row.status == "succeeded" and row.brand_mentioned is True
    assert row.has_parseable_citation is None and row.brand_rank is None


def sample(mention=None, citation=None, rank=None):
    return SamplingEnvelope(status="succeeded", answer_text="有正文", brand_mentioned=mention,
                            has_parseable_citation=citation, brand_rank=rank,
                            raw_metadata={"evidence_complete": True})


def test_unknown_is_not_negative():
    for metric in GEOMetricsService._calculate([sample()]).values():
        assert not metric.measured and metric.value is None and metric.denominator == 0
    actual = GEOMetricsService._calculate([sample(True), sample()])
    assert actual["mention_rate"].value == 1
    assert actual["mention_rate"].excluded == 1
    assert not actual["first_recommend_rate"].measured


def test_denominators_are_independent():
    out = GEOMetricsService._calculate([sample(True, None, 1), sample(True, False), sample(None, True), sample(False)])
    assert out["mention_rate"].denominator == 3
    assert out["first_recommend_rate"].value == .5
    assert out["average_rank"].value == 1
    assert out["citation_rate"].value == .5
    assert out["citation_rate"].excluded == 2
    assert GEOMetricsService._calculate([sample(False)])["mention_rate"].value == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("failure, code, message", [
    (RuntimeError("尚未配置可用的 AI 模型"), "GEO_CREDENTIAL_NOT_CONFIGURED", "未配置"),
    (TimeoutError(), "TIMEOUT", "超时"),
    (RuntimeError("private-provider-error"), "PROVIDER_ERROR", "失败"),
    (None, "EMPTY_RESPONSE", "空回答"),
])
async def test_failure_summary_is_actionable(failure, code, message):
    class Offline:
        async def generate_text(self, **kwargs):
            if failure:
                raise failure
            return {"text": "  "}
        chat = generate_text

    now = datetime.now(timezone.utc)
    req = SamplingRequest(run_id=1, user_id=1, config_hash="test", window_start=now, window_end=now,
                          question=SamplingQuestion(id=1, question_text="问题", locale="zh-CN", intent="comparison"))
    row = await anext(ModelAPIAdapter(ai_manager=Offline()).sample(req))
    assert row.error_code == code and message in row.error_summary
    assert "private-provider-error" not in row.error_summary
    search = GEOAISearchAdapter()
    search._ai_adapter = Offline()
    result = await search.search("问题", "甲")
    assert not result.answer.strip()
    if failure:
        assert result.raw_response == {"error": row.error_summary, "error_code": code}
