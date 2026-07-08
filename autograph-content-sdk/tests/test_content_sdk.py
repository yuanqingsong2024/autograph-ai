"""
测试用例
"""
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock

from autograph_content_sdk import (
    ContentOptimizer,
    ContentRewriter,
    ContentGenerator,
    ContentAnalyzer,
    ReadabilityAnalyzer,
    SentimentAnalyzer,
    SensitiveWordDetector,
    SEOAnalyzer,
    ContentStatsCalculator,
)
from autograph_content_sdk.adapters import OpenAIAdapter, QwenAdapter, WenxinAdapter
from autograph_content_sdk.exceptions import APIKeyError


class FakeAdapter:
    """假的适配器，用于测试"""

    async def generate_text(self, prompt, max_tokens=2000, temperature=0.7, **kwargs):
        return {
            "content": f"[AI优化] {prompt[:50]}...",
            "tokens_used": 100,
            "model": "test-model",
            "provider": "test",
            "cost": 0.01,
        }

    def get_model_info(self):
        return {"provider": "test", "model": "test-model", "max_tokens": 4096}

    async def test_connection(self):
        return True


class FakeHistorySink:
    """假的历史记录存储"""

    def __init__(self):
        self.records = []

    async def save(self, record):
        self.records.append(record)


class TestAnalyzers:
    """测试分析器（纯计算，零依赖）"""

    def test_content_analyzer(self):
        analyzer = ContentAnalyzer()
        result = analyzer.count_words("你好 world")
        assert result["chinese_chars"] == 2
        assert result["english_words"] == 1

    def test_readability_analyzer(self):
        analyzer = ReadabilityAnalyzer()
        result = analyzer.analyze("这是一句话。另一句话！")
        assert "score" in result
        assert "level" in result

    def test_sentiment_analyzer(self):
        analyzer = SentimentAnalyzer()
        result = analyzer.analyze("今天天气真好！")
        assert "sentiment" in result

    def test_sensitive_detector(self):
        detector = SensitiveWordDetector()
        result = detector.detect("这是一段安全的内容")
        assert not result["has_sensitive"]

        detector.add_words(["敏感词"])
        result = detector.detect("这里有个敏感词")
        assert result["has_sensitive"]


class TestSEOAnalyzer:
    """测试 SEO 分析器"""

    def test_seo_analyzer(self):
        analyzer = SEOAnalyzer()
        content = "这是一个关于 Python 编程的文章。Python 很好用。"
        result = analyzer.analyze(
            content,
            title="Python 编程入门",
            keywords=["Python", "编程"],
        )
        assert "score" in result
        assert "suggestions" in result
        assert result["grade"] in ["A", "B", "C", "D", "F"]


class TestOptimizer:
    """测试优化器"""

    @pytest.mark.asyncio
    async def test_analyze_content_no_ai(self):
        optimizer = ContentOptimizer(ai_adapter=FakeAdapter())
        result = await optimizer.analyze_content(
            "这是一段测试内容。它包含多个句子。"
        )
        assert "overall_score" in result
        assert "suggestions" in result

    @pytest.mark.asyncio
    async def test_optimize_content_with_callback(self):
        history_sink = FakeHistorySink()
        optimizer = ContentOptimizer(ai_adapter=FakeAdapter(), history=history_sink)
        result = await optimizer.optimize_content("测试内容")

        assert result["success"]
        assert len(history_sink.records) == 1
        assert history_sink.records[0]["improvement"] >= 0


class TestRewriter:
    """测试改写器"""

    @pytest.mark.asyncio
    async def test_rewrite(self):
        rewriter = ContentRewriter(ai_adapter=FakeAdapter())
        result = await rewriter.rewrite("你好", style="casual")
        assert result["success"]
        assert result["rewritten_content"].startswith("[AI优化]")

    @pytest.mark.asyncio
    async def test_expand(self):
        rewriter = ContentRewriter(ai_adapter=FakeAdapter())
        result = await rewriter.expand("简短", target_length=100)
        assert result["success"]

    @pytest.mark.asyncio
    async def test_summarize(self):
        rewriter = ContentRewriter(ai_adapter=FakeAdapter())
        result = await rewriter.summarize("很长的内容...", target_length=50)
        assert result["success"]

    @pytest.mark.asyncio
    async def test_translate(self):
        rewriter = ContentRewriter(ai_adapter=FakeAdapter())
        result = await rewriter.translate("Hello", target_language="zh")
        assert result["success"]


class TestAdapterFactory:
    """测试适配器工厂"""

    def test_openai_adapter_creation(self):
        from autograph_content_sdk.adapters.factory import AdapterFactory

        try:
            adapter = AdapterFactory.create(
                provider_key="openai",
                api_key="test-key",
                model_id="gpt-4",
            )
            assert adapter is not None
        except APIKeyError:
            # 服务器返回 401 是预期的
            pass

    def test_qwen_adapter_creation(self):
        from autograph_content_sdk.adapters.factory import AdapterFactory

        adapter = AdapterFactory.create(
            provider_key="qwen",
            api_key="test-key",
            model_id="qwen-turbo",
        )
        assert adapter is not None

    def test_wenxin_adapter_creation(self):
        from autograph_content_sdk.adapters.factory import AdapterFactory

        adapter = AdapterFactory.create(
            provider_key="wenxin",
            api_key="test-key",
            secret_key="test-secret",
            model_id="ERNIE-Bot-turbo",
        )
        assert adapter is not None

    def test_wenxin_no_secret(self):
        from autograph_content_sdk.adapters.factory import AdapterFactory

        with pytest.raises(ValueError, match="需要同时提供 api_key 和 secret_key"):
            AdapterFactory.create(
                provider_key="wenxin",
                api_key="test-key",
                model_id="ERNIE-Bot-turbo",
            )


class TestContentGenerator:
    """测试内容生成服务"""

    def test_get_styles_and_content_types_shape(self):
        styles = ContentGenerator.get_styles()
        assert len(styles) == 6
        assert all(set(s.keys()) == {"value", "label", "description"} for s in styles)
        assert styles[0]["value"] == "professional"

        types = ContentGenerator.get_content_types()
        assert len(types) == 7
        assert all(set(t.keys()) == {"value", "label", "description"} for t in types)
        assert types[0]["value"] == "article"

    def test_build_prompt_contains_all_dimensions(self):
        gen = ContentGenerator(FakeAdapter())
        prompt = gen.build_prompt(
            content_type="article",
            style="casual",
            platform="xiaohongshu",
            title="测试标题",
            additional_requirements="要求A",
            source_content="参考素材" * 500,
        )
        assert "【内容类型】" in prompt
        assert "【写作风格】" in prompt
        assert "【目标平台】" in prompt
        assert "测试标题" in prompt
        assert "要求A" in prompt
        assert "参考素材" in prompt

    def test_build_prompt_truncates_long_source_content(self):
        gen = ContentGenerator(FakeAdapter())
        long_source = "x" * 5000
        prompt = gen.build_prompt(
            content_type="article", style="professional",
            platform="wechat", title="t", source_content=long_source,
        )
        # 截断到 3000 字
        assert prompt.count("x") <= 3000

    def test_build_prompt_uses_fallback_for_unknown_values(self):
        gen = ContentGenerator(FakeAdapter())
        prompt = gen.build_prompt(
            content_type="unknown_type", style="unknown_style",
            platform="unknown_platform", title="t",
        )
        assert "通用平台" in prompt  # 平台兜底
        assert "专业正式" in prompt or "文章" in prompt  # 风格/类型兜底

    @pytest.mark.asyncio
    async def test_generate_success_returns_all_fields(self):
        gen = ContentGenerator(FakeAdapter())
        result = await gen.generate(
            content_type="article", style="professional",
            platform="wechat", title="测试",
        )
        assert result["success"] is True
        for key in ("content", "tokens_used", "input_tokens", "output_tokens",
                    "cost", "provider", "model"):
            assert key in result
        assert result["model"] == "test-model"
        assert result["provider"] == "test"

    @pytest.mark.asyncio
    async def test_generate_forwards_adapter_kwargs(self):
        """model= / user_id= 等通过 **adapter_kwargs 透传给适配器"""
        received = {}

        class CapturingAdapter:
            async def generate_text(self, prompt, max_tokens=2000, temperature=0.7, **kwargs):
                received.update(kwargs)
                return {"content": "ok", "model": "m", "provider": "p"}

        gen = ContentGenerator(CapturingAdapter())
        result = await gen.generate(
            content_type="article", style="professional", platform="wechat",
            title="t", model="qwen-turbo", user_id=42,
        )
        assert result["success"] is True
        assert received["model"] == "qwen-turbo"
        assert received["user_id"] == 42

    @pytest.mark.asyncio
    async def test_generate_handles_adapter_failure(self):
        class FailingAdapter:
            async def generate_text(self, prompt, max_tokens=2000, temperature=0.7, **kwargs):
                raise RuntimeError("boom")

        gen = ContentGenerator(FailingAdapter())
        result = await gen.generate(
            content_type="article", style="professional", platform="wechat", title="t",
        )
        assert result["success"] is False
        assert "boom" in result["error"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
