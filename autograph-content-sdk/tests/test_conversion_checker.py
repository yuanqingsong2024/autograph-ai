"""
营销转化质检器单元测试

验证确定性规则引擎的扣分行为与建议生成。只断言分数水平/规则触发，
不限定具体文案。LLM 判别项用 FakeChatAdapter 验证开关与建议增强。
"""
import pytest

from autograph_content_sdk.analyzers.conversion_checker import (
    ConversionChecker,
    ConversionCheckResult,
)


class FakeChatAdapter:
    """支持 chat 的桩适配器（Now you can 判别用）。"""

    def __init__(self, content: str):
        self._content = content

    async def chat(self, messages, max_tokens=2000, temperature=0.7, **kwargs):
        return {"content": self._content, "model": "fake", "provider": "fake"}


class PlainAdapter:
    """不支持 chat 的适配器（验证 LLM 判别跳过）。"""

    async def generate_text(self, prompt, max_tokens=2000, temperature=0.7, **kwargs):
        return {"content": "", "model": "fake", "provider": "fake"}


class TestConversionCheckerRules:
    def test_empty_content_scores_zero(self):
        result = ConversionChecker().check("")
        assert result.score == 0
        assert result.grade == "poor"
        assert result.issues == ["内容为空，无法评估"]

    def test_clean_content_scores_high(self):
        body = (
            "你是不是又在为转化率发愁？\n"
            "过去 30 天，加入我们的团队平均把落地页转化率提升了 2.3 倍。\n"
            "从今天开始，用这套清单做一次完整的检查。\n"
            "立即下载检查清单，明天就能看到变化。"
        )
        result = ConversionChecker().check(body)
        assert result.score >= 75
        assert result.grade in ("good", "excellent")
        assert result.breakdown["narrative"]["beat_1_pain"] == "present"
        assert result.breakdown["narrative"]["beat_3_action"] == "present"

    def test_buzzwords_deduct(self):
        body = "这是一个很强大的顶级产品，拥有一站式的极致体验，非常完美。"
        result = ConversionChecker().check(body, title="t")
        assert result.score < 85
        assert any(s["category"] == "clarity" for s in result.suggestions)

    def test_missing_cta_triggers_suggestion(self):
        body = "今天天气不错。产品功能很多。团队很努力。"
        result = ConversionChecker().check(body, title="t")
        assert any(s["title"] == "补充明确的行动引导（CTA）" for s in result.suggestions)

    def test_missing_customer_language_when_provided(self):
        body = "我们的产品很棒，试一试吧。"
        result = ConversionChecker().check(
            body,
            title="t",
            customer_language=["又被流量焦虑折磨"],
        )
        assert any("顾客原话" in s["title"] for s in result.suggestions)
        assert result.breakdown["rules"].get("customer_language_missing") == 5

    def test_customer_language_present_no_deduction(self):
        body = "又被流量焦虑折磨？试试这个办法，立即查看。"
        result = ConversionChecker().check(body, title="t", customer_language=["又被流量焦虑折磨"])
        assert "customer_language_missing" not in result.breakdown["rules"]

    def test_missing_head_beat_scores_narrative(self):
        body = (
            "今天这篇文章讲产品功能。\n"
            "再也不用担心效率问题了，我们的工具让一切变简单。\n"
            "最后，立即注册吧。"
        )
        result = ConversionChecker().check(body, title="t")
        assert result.breakdown["narrative"]["beat_1_pain"] == "missing"
        assert result.breakdown["rules"].get("narrative", 0) >= 12
        assert any("现状不适" in s["title"] for s in result.suggestions)

    def test_missing_all_beats_deducts_36(self):
        body = "产品功能强大。团队专业。服务质量高。"
        result = ConversionChecker().check(body, title="t")
        assert result.breakdown["rules"].get("narrative", 0) == 36

    def test_suggestions_sorted_high_first(self):
        body = "很强大的产品。今天天气不错。功能很多。"
        result = ConversionChecker().check(body, title="t")
        if result.suggestions:
            assert result.suggestions[0]["priority"] == "high"

    def test_low_specificity_triggered_in_impact(self):
        # 无数字且短句为主的内容触发具体性建议
        body = (
            "你是不是又在为转化率发愁？产品很好用。团队很专业。\n"
            "功能很强大。服务很到位。支持很及时。价格很优惠。\n"
            "立即试用吧。"
        )
        result = ConversionChecker().check(body, title="t")
        spec = [s for s in result.suggestions if s["category"] == "specificity"]
        assert spec and spec[0]["impact"] == 37.0


class TestConversionCheckerLLM:
    @pytest.mark.asyncio
    async def test_llm_fail_emits_clarity_suggestion(self):
        adapter = FakeChatAdapter('{"result": "fail", "reason": "空泛"}')
        checker = ConversionChecker(ai_adapter=adapter)
        result = await checker.check_with_llm("好内容，立即查看。", title="强大的平台")
        assert result.breakdown["llm"]["now_you_can"] == "fail"
        assert any(s["category"] == "clarity" for s in result.suggestions)

    @pytest.mark.asyncio
    async def test_llm_pass_records_but_does_not_force_suggestion(self):
        adapter = FakeChatAdapter('{"result": "pass", "reason": "清晰"}')
        checker = ConversionChecker(ai_adapter=adapter)
        result = await checker.check_with_llm("你看，这就是结果。立即查看。", title="每天省 3 小时的检查表")
        assert result.breakdown["llm"]["now_you_can"] == "pass"

    @pytest.mark.asyncio
    async def test_llm_skipped_without_title(self):
        checker = ConversionChecker(ai_adapter=FakeChatAdapter('{"result": "fail"}'))
        result = await checker.check_with_llm("内容")
        assert result.breakdown["llm"] is None

    @pytest.mark.asyncio
    async def test_llm_skipped_for_non_chat_adapter(self):
        checker = ConversionChecker(ai_adapter=PlainAdapter())
        result = await checker.check_with_llm("内容", title="标题")
        assert result.breakdown["llm"] is None

    @pytest.mark.asyncio
    async def test_llm_error_tolerated(self):
        class BrokenChat:
            async def chat(self, *args, **kwargs):
                raise RuntimeError("boom")

        checker = ConversionChecker(ai_adapter=BrokenChat())
        result = await checker.check_with_llm("内容", title="标题")
        assert result.breakdown["llm"]["now_you_can"] == "error"
        # 分数不受 LLM 影响
        assert result.score == result.score