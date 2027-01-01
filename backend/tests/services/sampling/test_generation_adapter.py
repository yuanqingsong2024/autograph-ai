"""真实模型生成适配器测试。"""

import pytest

from backend.models.geo_trusted_models import GEOKnowledgeSnapshot
from backend.services.sampling.adapters.generation import (
    ModelManagerGenerationAdapter,
    make_generation_adapter,
)


@pytest.fixture
def snapshot():
    return GEOKnowledgeSnapshot(
        id=1,
        user_id=1,
        campaign_id=1,
        knowledge_base_id=1,
        snapshot_hash="a" * 64,
        member_count=2,
        member_manifest={
            "members": [
                {
                    "entry_id": 1,
                    "revision_id": 1,
                    "entry_type": "brand_fact",
                    "content": "Autograph.ai 成立于 2025 年，位于上海。",
                },
                {
                    "entry_id": 2,
                    "revision_id": 2,
                    "entry_type": "prohibited_claim",
                    "content": "不得声称获得 AI 官方推荐",
                },
            ]
        },
        created_by=1,
    )


class LocalManager:
    async def generate_text(self, **kwargs):
        return {"content": "article 测试草稿"}


def test_generate_returns_typed_content_with_snapshot_hash(snapshot):
    adapter = make_generation_adapter(LocalManager())
    result = adapter.generate("article", snapshot, [1, 2], {"style": "专业"})
    assert "title" in result
    assert "content" in result
    assert result["knowledge_snapshot_hash"] == snapshot.snapshot_hash
    assert result["question_ids"] == [1, 2]
    assert result["content"] == "article 测试草稿"


def test_generate_faq_has_structured_fields(snapshot):
    adapter = make_generation_adapter(LocalManager())
    result = adapter.generate("faq", snapshot, [1], {})
    assert result["structured_fields"]["generation_type"] == "faq"


def test_generate_video_script_has_storyboard_fields(snapshot):
    adapter = make_generation_adapter(LocalManager())
    result = adapter.generate("video_script", snapshot, [1], {})
    assert "storyboard" in result["structured_fields"]
    assert "material_suggestions" in result["structured_fields"]


def test_generate_uses_injected_manager(snapshot):
    class FakeManager:
        async def generate_text(self, prompt, max_tokens=2048, temperature=0.4, **kwargs):
            return {"text": f"AI 生成的回答（长度 {len(prompt)}）", "model": "fake-model"}

    adapter = ModelManagerGenerationAdapter(ai_manager=FakeManager())
    result = adapter.generate("article", snapshot, [1], {})
    assert "AI 生成的回答" in result["content"]


def test_generate_metadata_never_contains_prompt(snapshot):
    adapter = make_generation_adapter(LocalManager())
    result = adapter.generate("article", snapshot, [1], {"style": "专业"})
    metadata = result["metadata"]
    assert "prompt" not in json_dump(metadata)
    assert metadata["model_version"] == ModelManagerGenerationAdapter.model_version


def json_dump(data):
    import json
    return json.dumps(data, ensure_ascii=False, default=str)


@pytest.mark.parametrize("response", [
    {}, {"content": "   "}, {"text": "片段", "finish_reason": "length"},
    {"text": '{"title":"只有标题"}'}, {"text": "残留正文", "error": "失败"},
])
def test_invalid_responses_never_create_placeholder_drafts(snapshot, response):
    class Manager:
        async def generate_text(self, **kwargs):
            return response

    with pytest.raises(ValueError):
        make_generation_adapter(Manager()).generate("article", snapshot, [1], {})


def test_plain_text_is_review_only(snapshot):
    from backend.services.geo_quality_gate_service import GEOQualityGateService

    generated = make_generation_adapter(LocalManager()).generate("faq", snapshot, [1], {})
    report = GEOQualityGateService().evaluate(snapshot, generated, "faq")
    assert not report["overall_passed"]
    assert not report["gates"]["fact_consistency"]["passed"]
