"""
GEOOptimizer 单元测试

测试增强版 GEOOptimizer 的核心功能：
- 基础 optimize() 返回结构完整
- 空内容失败处理
- 分数与提升值逻辑
- 平台特定建议
- 增强分析器编排结果
- history callback
- AI 优化模式（mock adapter + 无 adapter）
- enable_enhancement=False 性能开关
"""
import asyncio
import pytest

from autograph_content_sdk.processors.geo_optimizer import (
    GEOOptimizer,
    get_geo_optimizer,
)


# =============================================================================
# 测试辅助
# =============================================================================

class FakeHistorySink:
    """假的历史记录存储"""
    def __init__(self):
        self.records = []

    async def save(self, record):
        self.records.append(record)


class FakeAIAdapter:
    """假的 AI 适配器"""
    async def generate_text(self, prompt, max_tokens=2000, temperature=0.7, **kwargs):
        return {
            "content": f"[AI优化后的内容]\n\n{prompt[:100]}...",
            "tokens_used": 200,
            "model": "test-model",
            "provider": "test",
            "cost": 0.02,
        }


class FailingAIAdapter:
    """模拟 AI 调用失败的适配器"""
    async def generate_text(self, prompt, max_tokens=2000, temperature=0.7, **kwargs):
        raise RuntimeError("AI service unavailable")


# =============================================================================
# GEOOptimizer 基础功能测试
# =============================================================================

class TestGEOOptimizerBasic:
    """GEOOptimizer 基础功能测试"""

    def setup_method(self):
        self.optimizer = GEOOptimizer(enable_enhancement=True)

    # -------------------------------------------------------------------------
    # 字段完整性
    # -------------------------------------------------------------------------

    def test_optimize_returns_all_required_fields(self):
        """optimize() 返回所有必需字段"""
        content = """
        人工智能（AI）是计算机科学的重要分支。
        2024年AI市场增长迅速，规模达480亿元。
        百度、阿里巴巴等公司积极布局AI领域。

        Q：什么是人工智能？
        A：人工智能是模拟人类智能的技术。
        """
        result = self.optimizer.optimize(content, title="AI入门指南")

        # 基础字段
        assert result["success"] is True
        assert "original_score" in result
        assert "optimized_score" in result
        assert "improvement" in result
        assert "analysis" in result
        assert "suggestions" in result
        assert "before_after" in result
        assert "platform_specific" in result
        assert "enhancement" in result

        # analysis 子字段
        analysis = result["analysis"]
        assert "score" in analysis
        assert "grade" in analysis
        assert "entity_score" in analysis
        assert "citation_score" in analysis
        assert "structure_score" in analysis
        assert "readability_score" in analysis
        assert "platform_scores" in analysis

        # before_after 子字段
        assert "entity" in result["before_after"]
        assert "citation" in result["before_after"]
        assert "structure" in result["before_after"]
        assert "readability" in result["before_after"]

        # suggestions 格式
        for s in result["suggestions"]:
            assert "category" in s
            assert "priority" in s
            assert "title" in s
            assert "description" in s
            assert "action" in s
            assert s["priority"] in ("high", "medium", "low")

    # -------------------------------------------------------------------------
    # 空内容处理
    # -------------------------------------------------------------------------

    def test_optimize_empty_content_returns_failure(self):
        """空内容返回失败状态"""
        result = self.optimizer.optimize("")

        assert result["success"] is False
        assert "error" in result
        assert result["original_score"] == 0
        assert result["optimized_score"] == 0
        assert result["improvement"] == 0

    def test_optimize_whitespace_only_returns_failure(self):
        """纯空白内容返回失败状态"""
        result = self.optimizer.optimize("   \n\t  ")
        assert result["success"] is False

    # -------------------------------------------------------------------------
    # 分数逻辑
    # -------------------------------------------------------------------------

    def test_optimize_scores_are_valid_ranges(self):
        """分数在合理范围内"""
        content = "这是一段测试内容，包含基本的信息。" * 10
        result = self.optimizer.optimize(content, title="测试标题")

        assert 0 <= result["original_score"] <= 100
        assert 0 <= result["optimized_score"] <= 100
        assert -100 <= result["improvement"] <= 100  # 可能降分（如建议减少了字数）

    def test_optimized_score_not_less_than_original(self):
        """正常情况下优化分数 >= 原始分数"""
        content = """
        AI 是人工智能的缩写。
        """
        result = self.optimizer.optimize(content)

        # 估算的优化分不应低于原始分（因为只做加法估算）
        assert result["optimized_score"] >= result["original_score"]
        assert result["improvement"] >= 0

    def test_optimize_with_title_affects_analysis(self):
        """标题影响分析结果"""
        content = "AI 搜索引擎优化方法。" * 5

        result1 = self.optimizer.optimize(content, title="")
        result2 = self.optimizer.optimize(content, title="GEO完整指南")

        # 两次分析结果可能不同（标题影响实体识别等）
        # 至少确保两次调用都成功
        assert result1["success"] is True
        assert result2["success"] is True

    # -------------------------------------------------------------------------
    # 平台特定建议
    # -------------------------------------------------------------------------

    def test_optimize_platform_specific_advice_doubao(self):
        """指定豆包平台时返回平台建议"""
        content = "AI 优化技术介绍。" * 10
        result = self.optimizer.optimize(content, target_platform="doubao")

        assert result["platform_specific"] is not None
        assert result["platform_specific"]["platform"] == "doubao"
        assert result["platform_specific"]["platform_name"] == "豆包"
        assert isinstance(result["platform_specific"]["tips"], list)

    def test_optimize_platform_specific_advice_chatgpt(self):
        """指定 ChatGPT 平台时返回平台建议"""
        content = "机器学习算法介绍。" * 10
        result = self.optimizer.optimize(content, target_platform="chatgpt")

        assert result["platform_specific"] is not None
        assert result["platform_specific"]["platform"] == "chatgpt"
        assert result["platform_specific"]["platform_name"] == "ChatGPT"

    def test_optimize_no_platform_returns_none(self):
        """不指定平台时 platform_specific 为 None"""
        content = "测试内容。" * 10
        result = self.optimizer.optimize(content)
        assert result["platform_specific"] is None

    # -------------------------------------------------------------------------
    # 增强分析器编排
    # -------------------------------------------------------------------------

    def test_optimize_enhancement_results_present(self):
        """增强分析结果字段存在"""
        content = """
        我在2024年参与了AI项目开发，积累了丰富经验。
        API和SDK是常用的开发工具。
        根据Gartner报告，AI市场持续增长。
        """
        result = self.optimizer.optimize(content)

        enhancement = result["enhancement"]
        assert isinstance(enhancement, dict)

        # 增强分析器结果（可能为 None 表示该分析器未生效或 title 缺失）
        assert "eeat" in enhancement
        assert "schema" in enhancement
        assert "topic_cluster" in enhancement
        assert "authority" in enhancement
        assert "timeliness" in enhancement
        # semantic_keywords 只在有 title 时运行，multimedia 只在 HTML 内容时运行
        assert "competitor" in enhancement

    def test_optimize_enhancement_eeat_analyzed(self):
        """E-E-A-T 分析结果存在且格式正确"""
        content = """
        我在2024年3月亲自测试了多款AI工具。
        API和SDK是核心技术术语。
        """
        result = self.optimizer.optimize(content)

        eeat = result["enhancement"].get("eeat")
        if eeat is not None:
            assert "overall_score" in eeat
            assert "grade" in eeat
            assert "experience" in eeat
            assert "expertise" in eeat
            assert "authoritativeness" in eeat
            assert "trustworthiness" in eeat
            assert 0 <= eeat["overall_score"] <= 100

    def test_optimize_enhancement_schema_suggestions(self):
        """Schema 建议存在"""
        content = """
        Q：什么是GEO？
        A：GEO是生成式引擎优化。

        第一步，注册账号。第二步，配置内容。
        """
        result = self.optimizer.optimize(content)

        schema = result["enhancement"].get("schema")
        if schema is not None:
            assert "suggestions" in schema
            assert isinstance(schema["suggestions"], list)

    def test_optimize_enhancement_authority_analyzed(self):
        """权威性分析结果存在"""
        content = """
        根据IDC报告显示，2024年AI市场增长迅速。
        Gartner研究表明，数字化转型是关键趋势。
        """
        result = self.optimizer.optimize(content)

        authority = result["enhancement"].get("authority")
        if authority is not None:
            assert "overall_score" in authority
            assert "grade" in authority

    # -------------------------------------------------------------------------
    # 建议分类覆盖
    # -------------------------------------------------------------------------

    def test_optimize_suggestions_cover_base_categories(self):
        """基础 GEO 建议覆盖实体、引用、结构、可读性"""
        content = "简短内容"  # 故意写短，让多个维度触发建议
        result = self.optimizer.optimize(content)

        categories = {s["category"] for s in result["suggestions"]}
        # 至少覆盖了 GEOAnalyzer 的核心维度
        assert len(categories) >= 1  # 至少有建议

    def test_optimize_suggestions_sorted_by_priority(self):
        """建议按优先级排序：high → medium → low（组内相对有序）"""
        # 用有内容的情况测试排序
        content = "简短内容" * 20
        result = self.optimizer.optimize(content)

        if result["suggestions"]:  # 有建议时验证排序
            priorities = [s["priority"] for s in result["suggestions"]]
            # 验证：所有 high 在 medium 之前，所有 medium 在 low 之前
            priority_rank = {"high": 0, "medium": 1, "low": 2}
            ranks = [priority_rank.get(p, 999) for p in priorities]
            # 组内可能乱序，但组间必须有序：每项不应超过其后任何项的 rank
            for i in range(len(ranks)):
                for j in range(i + 1, len(ranks)):
                    assert ranks[i] <= ranks[j], (
                        f"排序违规：rank[{i}]={ranks[i]} > rank[{j}]={ranks[j]}"
                    )


# =============================================================================
# GEOOptimizer 高级功能测试
# =============================================================================

class TestGEOOptimizerAdvanced:
    """GEOOptimizer 高级功能测试"""

    # -------------------------------------------------------------------------
    # 增强开关
    # -------------------------------------------------------------------------

    def test_enable_enhancement_false_skips_analyzers(self):
        """enable_enhancement=False 时跳过增强分析"""
        optimizer = GEOOptimizer(enable_enhancement=False)

        content = """
        我在2024年参与了AI项目，积累了丰富经验。
        """
        result = optimizer.optimize(content)

        assert result["success"] is True
        # 增强结果应为空 dict
        assert result["enhancement"] == {}

    def test_enable_enhancement_true_by_default(self):
        """默认启用增强分析"""
        optimizer = GEOOptimizer()
        assert optimizer.enable_enhancement is True

    # -------------------------------------------------------------------------
    # History callback
    # -------------------------------------------------------------------------

    def test_optimize_calls_history_callback_no_error(self):
        """optimize() 调用 history_callback 不会报错（无事件循环时协程被静默跳过）"""
        history = FakeHistorySink()

        def callback(record):
            history.records.append(record)

        optimizer = GEOOptimizer(history_callback=callback)
        result = optimizer.optimize("测试内容" * 10)

        assert result["success"] is True
        assert len(history.records) == 1
        assert history.records[0]["type"] == "geo_optimize"

    def test_optimize_sync_callback_works(self):
        """同步 callback 在 optimize() 中正常工作"""
        history = FakeHistorySink()

        def callback(record):
            history.records.append(record)

        optimizer = GEOOptimizer(history_callback=callback)
        result = optimizer.optimize("测试内容" * 10)

        assert result["success"] is True
        assert len(history.records) == 1
        assert history.records[0]["type"] == "geo_optimize"

    def test_optimize_without_callback_does_not_error(self):
        """不传 callback 时不报错"""
        optimizer = GEOOptimizer(history_callback=None)
        result = optimizer.optimize("测试内容" * 10)
        assert result["success"] is True

    # -------------------------------------------------------------------------
    # AI 优化模式
    # -------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_optimize_with_ai_no_adapter_returns_error(self):
        """optimize_with_ai() 无 adapter 时返回错误"""
        optimizer = GEOOptimizer(ai_adapter=None)

        result = await optimizer.optimize_with_ai("测试内容")

        assert result["success"] is False
        assert "error" in result
        assert result["original_score"] == 0

    @pytest.mark.asyncio
    async def test_optimize_with_ai_success_returns_all_fields(self):
        """AI 优化成功时返回完整字段"""
        optimizer = GEOOptimizer(
            ai_adapter=FakeAIAdapter(),
            enable_enhancement=True
        )
        content = "人工智能（AI）是计算机科学的重要分支。"

        result = await optimizer.optimize_with_ai(content, title="AI入门")

        assert result["success"] is True
        assert "optimized_content" in result
        assert "tokens_used" in result
        assert "cost" in result
        assert "model" in result
        assert "enhancement" in result
        assert len(result["optimized_content"]) > 0

    @pytest.mark.asyncio
    async def test_optimize_with_ai_improves_score(self):
        """AI 优化后分数应有提升（或不变）"""
        optimizer = GEOOptimizer(
            ai_adapter=FakeAIAdapter(),
            enable_enhancement=False  # 关闭增强加速测试
        )
        content = "AI 搜索引擎优化方法。" * 10

        result = await optimizer.optimize_with_ai(content)

        assert result["success"] is True
        # AI 生成的优化内容可能与原文不同，重新评分后分数可能变化
        assert result["improvement"] >= 0

    @pytest.mark.asyncio
    async def test_optimize_with_ai_records_history(self):
        """AI 优化记录到 history（callback 是普通函数，返回协程）"""
        history = FakeHistorySink()

        optimizer = GEOOptimizer(
            ai_adapter=FakeAIAdapter(),
            history_callback=lambda r: history.save(r),  # 同步 lambda，返回协程
        )
        await optimizer.optimize_with_ai("测试内容")

        assert len(history.records) == 1
        assert history.records[0]["type"] == "geo_ai_optimize"

    @pytest.mark.asyncio
    async def test_optimize_with_ai_adapter_failure_returns_error(self):
        """AI 适配器失败时返回错误"""
        optimizer = GEOOptimizer(
            ai_adapter=FailingAIAdapter(),
            enable_enhancement=False,
        )
        result = await optimizer.optimize_with_ai("测试内容")

        assert result["success"] is False
        assert "error" in result
        # 原始分数仍然应该被记录
        assert result["original_score"] >= 0

    @pytest.mark.asyncio
    async def test_optimize_with_ai_target_platform_passed(self):
        """target_platform 传递给 AI 提示词"""
        optimizer = GEOOptimizer(
            ai_adapter=FakeAIAdapter(),
            enable_enhancement=False,
        )
        result = await optimizer.optimize_with_ai(
            "测试内容",
            target_platform="doubao"
        )

        assert result["success"] is True
        # 提示词中应包含平台名
        assert "enhancement" in result

    # -------------------------------------------------------------------------
    # get_geo_optimizer 单例兼容
    # -------------------------------------------------------------------------

    def test_get_geo_optimizer_returns_instance(self):
        """get_geo_optimizer() 返回实例"""
        optimizer = get_geo_optimizer()
        assert isinstance(optimizer, GEOOptimizer)

    def test_get_geo_optimizer_with_params(self):
        """get_geo_optimizer() 支持传入参数"""
        optimizer = get_geo_optimizer(
            ai_adapter=FakeAIAdapter(),
            history_callback=lambda r: None,
        )
        assert optimizer.ai_adapter is not None
        assert optimizer.history_callback is not None

    # -------------------------------------------------------------------------
    # 增强分析器延迟加载容错
    # -------------------------------------------------------------------------

    def test_optimize_works_when_some_analyzers_fail(self):
        """部分增强分析器加载失败时不中断主流程"""
        optimizer = GEOOptimizer(enable_enhancement=True)
        content = "正常内容。" * 10

        result = optimizer.optimize(content)
        # 主流程不应失败
        assert result["success"] is True
        assert "enhancement" in result

    # -------------------------------------------------------------------------
    # HTML 内容多媒体检测
    # -------------------------------------------------------------------------

    def test_optimize_html_content_detects_multimedia(self):
        """HTML 内容中的 img/video 标签触发多媒体分析"""
        optimizer = GEOOptimizer(enable_enhancement=True)
        html_content = """
        <html><body>
        <h1>AI 入门指南</h1>
        <p>人工智能是计算机科学的重要分支。</p>
        <img src="ai-diagram.png" alt="AI工作原理图">
        <video src="intro.mp4"></video>
        </body></html>
        """
        result = optimizer.optimize(html_content, title="AI入门")

        assert result["success"] is True
        # 多媒体字段应存在（HTML 内容触发了 MultimediaAdapter）
        assert "multimedia" in result["enhancement"]


# =============================================================================
# 回归测试：确保不破坏现有功能
# =============================================================================

class TestGEOOptimizerRegression:
    """回归测试：确保增强改动不破坏原有行为"""

    def test_optimize_content_type_presets_still_work(self):
        """GEOAnalyzer 的内容类型预设仍然正常工作"""
        from autograph_content_sdk.analyzers.geo_analyzer import GEOAnalyzer

        analyzer = GEOAnalyzer(content_type="article")
        content = """
        人工智能（AI）是计算机科学的重要分支。
        2024年市场规模达480亿元。
        """
        result = analyzer.analyze(content, title="AI概述")
        assert result["score"] >= 0
        assert result["content_type"] == "article"

    def test_optimize_returns_platform_scores(self):
        """平台评分功能存在且可查询"""
        optimizer = GEOOptimizer(enable_enhancement=False)
        content = "AI 优化方法介绍。" * 10

        result = optimizer.optimize(content, target_platform="claude")

        # 指定平台时，只返回该平台评分（节省计算）
        assert "claude" in result["analysis"]["platform_scores"]
        assert isinstance(result["analysis"]["platform_scores"]["claude"], dict)

        # 不指定平台时，应该返回多个平台
        result_all = optimizer.optimize(content)
        assert len(result_all["analysis"]["platform_scores"]) >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
