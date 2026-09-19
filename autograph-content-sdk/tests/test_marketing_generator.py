"""
营销生成器单元测试

用可配置 FakeAdapter 验证：JSON 解析路径（成功）与确定性回退路径（空/坏 JSON），
只断言结构化契约（items/rationale/fallback），不断言具体文案。
"""
import json

import pytest

from autograph_content_sdk.marketing_templates import HEADLINE_FORMULAS, HOOK_MOVES
from autograph_content_sdk.processors.marketing_generator import MarketingGenerator


class FakeAdapter:
    """可配置返回内容的 AIAdapter 桩。"""

    def __init__(self, content: str = ""):
        self._content = content
        self.last_prompt = ""

    async def generate_text(self, prompt, max_tokens=2000, temperature=0.7, **kwargs):
        self.last_prompt = prompt
        return {
            "content": self._content,
            "model": "fake-model",
            "provider": "fake_provider",
            "cost": 0.0,
            "tokens_used": 1,
        }


class FakeChatAdapter(FakeAdapter):
    """支持 chat 的适配器桩（ChatCapable 契约）。"""

    def __init__(self, content: str = ""):
        super().__init__(content)
        self.last_messages = []

    async def chat(self, messages, max_tokens=2000, temperature=0.7, **kwargs):
        self.last_messages = messages
        return {
            "content": self._content,
            "model": "fake-chat-model",
            "provider": "fake_provider",
            "cost": 0.0,
            "tokens_used": 2,
        }


def _headlines_json() -> str:
    return json.dumps(
        {
            "items": [
                {
                    "formula_id": "outcome_no_pain",
                    "formula": "{result} 而不必 {pain}",
                    "headline": "深度分析用户行为，而不必淹没在数字里",
                    "rationale": "清晰 > 聪明，结果先行",
                },
                {
                    "formula_id": "what_if",
                    "formula": "如果你能 {desired_outcome} 会怎样？",
                    "headline": "如果你能把内容被引用率提升 3 倍会怎样？",
                    "rationale": "提问制造想象空间",
                },
            ]
        },
        ensure_ascii=False,
    )


def _hooks_json() -> str:
    return json.dumps(
        {
            "items": [
                {
                    "move_id": "curiosity",
                    "move": "好奇心缺口",
                    "headline": "没人告诉你真正导致流量下滑的原因",
                    "opening_line": "你优化的每个词都没错，但流量还在跌。",
                    "golden_sentence": "流量的敌人不是算法，是没人告诉你的那 3 个原因。",
                    "rationale": "好奇心缺口需文内兑现",
                }
            ]
        },
        ensure_ascii=False,
    )


def _article_json() -> str:
    return json.dumps(
        {
            "title": "别再被流量焦虑绑架",
            "content": "<h2>第一拍</h2><p>你又在看后台数据。</p>",
            "rationale": [
                {"anchor": "第一拍", "why": "顾客原话命名痛点", "principle": "Human Action Model"}
            ],
        },
        ensure_ascii=False,
    )


class TestMarketingGenerator:
    @pytest.mark.asyncio
    async def test_headlines_parses_json_items(self):
        gen = MarketingGenerator(FakeChatAdapter(_headlines_json()))
        result = await gen.generate_headlines(topic="内容增长", audience="博主")
        assert result["success"] is True
        assert result["fallback"] is False
        assert len(result["items"]) == 2
        item = result["items"][0]
        assert item["formula_id"] == "outcome_no_pain"
        assert item["headline"]
        assert item["rationale"]
        assert result["model"] == "fake-chat-model"

    @pytest.mark.asyncio
    async def test_headlines_uses_formula_ids_filter(self):
        gen = MarketingGenerator(FakeChatAdapter(_headlines_json()))
        result = await gen.generate_headlines(topic="t", formula_ids=["what_if"])
        # 提示词中只列出 what_if 公式，驱动模型只生成该公式
        assert "what_if" in gen.ai_adapter.last_messages[1]["content"]
        assert "outcome_no_pain" not in gen.ai_adapter.last_messages[1]["content"]

    @pytest.mark.asyncio
    async def test_headlines_fallback_on_bad_json(self):
        gen = MarketingGenerator(FakeChatAdapter("抱歉，我现在无法生成"))
        result = await gen.generate_headlines(topic="内容增长", formula_ids=["never_again"])
        assert result["success"] is True
        assert result["fallback"] is True
        assert len(result["items"]) == 1
        assert result["items"][0]["headline"]
        assert "回退占位" in result["items"][0]["rationale"]

    @pytest.mark.asyncio
    async def test_headlines_generates_all_formulas_by_default(self):
        gen = MarketingGenerator(FakeChatAdapter("稍等，正在思考"))
        result = await gen.generate_headlines(topic="t")
        assert len(result["items"]) == len(HEADLINE_FORMULAS)

    @pytest.mark.asyncio
    async def test_hooks_parses_three_component_items(self):
        gen = MarketingGenerator(FakeChatAdapter(_hooks_json()))
        result = await gen.generate_hooks(topic="流量下滑", n=2)
        assert result["fallback"] is False
        item = result["items"][0]
        assert item["move_id"] == "curiosity"
        assert item["headline"] and item["opening_line"] and item["golden_sentence"]
        assert item["rationale"]
        # 三组件不得互相重复（组件必须各司其职）
        assert item["headline"] != item["golden_sentence"]

    @pytest.mark.asyncio
    async def test_hooks_fallback_limited_by_n(self):
        gen = MarketingGenerator(FakeChatAdapter(""))
        result = await gen.generate_hooks(topic="t", n=3)
        assert result["fallback"] is True
        assert len(result["items"]) == 3

    @pytest.mark.asyncio
    async def test_hooks_fallback_covers_all_moves_by_default(self):
        gen = MarketingGenerator(FakeChatAdapter(""))
        result = await gen.generate_hooks(topic="t")
        assert len(result["items"]) == len(HOOK_MOVES)

    @pytest.mark.asyncio
    async def test_article_parses_narrative_output(self):
        gen = MarketingGenerator(FakeChatAdapter(_article_json()))
        result = await gen.generate_marketing_article(topic="增长")
        assert result["fallback"] is False
        assert result["title"]
        assert "<h2>" in result["content"]
        assert result["rationale"] == [
            {"anchor": "第一拍", "why": "顾客原话命名痛点", "principle": "Human Action Model"}
        ]

    @pytest.mark.asyncio
    async def test_article_fallback_contains_placeholder(self):
        gen = MarketingGenerator(FakeChatAdapter("出错了"))
        result = await gen.generate_marketing_article(topic="增长")
        assert result["fallback"] is True
        assert "回退占位" in result["content"]
        assert result["rationale"][0]["anchor"] == "结构"

    @pytest.mark.asyncio
    async def test_unsupported_psychology_tags_are_filtered(self):
        gen = MarketingGenerator(FakeChatAdapter(_article_json()))
        await gen.generate_marketing_article(
            topic="t", psychology_tags=["social_proof", "not_exist"]
        )
        prompt = gen.ai_adapter.last_messages[1]["content"]
        assert "社会认同" in prompt
        assert "not_exist" not in prompt

    @pytest.mark.asyncio
    async def test_chat_used_when_capable(self):
        adapter = FakeChatAdapter(_headlines_json())
        gen = MarketingGenerator(adapter)
        await gen.generate_headlines(topic="t")
        assert adapter.last_messages[0]["role"] == "system"

    @pytest.mark.asyncio
    async def test_text_fallback_for_non_chat_adapter(self):
        adapter = FakeAdapter(_headlines_json())
        gen = MarketingGenerator(adapter)
        await gen.generate_headlines(topic="t")
        assert adapter.last_prompt
        assert "生成规则" in adapter.last_prompt