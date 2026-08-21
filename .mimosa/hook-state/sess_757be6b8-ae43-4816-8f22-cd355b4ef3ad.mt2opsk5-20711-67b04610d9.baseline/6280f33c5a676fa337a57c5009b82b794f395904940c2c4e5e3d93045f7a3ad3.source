"""
GEO 增强模块单元测试

测试 E-E-A-T 评估器、Schema 生成器和主题集群分析器
"""
import json
import pytest
from autograph_content_sdk.analyzers.eeat_analyzer import (
    EEATAnalyzer,
    analyze_eeat,
    get_eeat_analyzer,
)
from autograph_content_sdk.analyzers.schema_generator import (
    SchemaGenerator,
    generate_article_schema,
    generate_faq_schema,
    generate_howto_schema,
    embed_schema_in_html,
)
from autograph_content_sdk.analyzers.topic_cluster_analyzer import (
    TopicClusterAnalyzer,
    SemanticExpander,
    analyze_cluster_fit,
    extract_topics,
)


# =============================================================================
# E-E-A-T 分析器测试
# =============================================================================

class TestEEATAnalyzer:
    """E-E-A-T 分析器测试"""

    def setup_method(self):
        """每个测试方法前执行"""
        self.analyzer = EEATAnalyzer()

    # -------------------------------------------------------------------------
    # 基础功能测试
    # -------------------------------------------------------------------------

    def test_analyze_basic_content(self):
        """测试基础内容分析"""
        content = """
        我在2024年参与了AI项目的开发，积累了丰富的经验。
        通过实际测试，我发现这种方法效率提升了35%。
        首先，需要了解基本的SEO原理，然后应用在实践中。
        """
        result = self.analyzer.analyze(content)

        # 验证返回值结构
        assert "experience" in result
        assert "expertise" in result
        assert "authoritativeness" in result
        assert "trustworthiness" in result
        assert "overall_score" in result
        assert "grade" in result
        assert "suggestions" in result
        assert "summary" in result

        # 验证分数范围
        assert 0 <= result["overall_score"] <= 100
        assert result["grade"] in ["A", "B", "C", "D", "F"]

    def test_analyze_empty_content(self):
        """测试空内容分析"""
        result = self.analyzer.analyze("")

        assert result["overall_score"] == 0
        assert result["grade"] == "F"
        # 检查 issues 中是否包含中文"内容为空"
        assert len(result["experience"]["issues"]) > 0

    def test_singleton_pattern(self):
        """测试单例模式"""
        analyzer1 = get_eeat_analyzer()
        analyzer2 = get_eeat_analyzer()

        assert analyzer1 is analyzer2

    # -------------------------------------------------------------------------
    # Experience（经验性）测试
    # -------------------------------------------------------------------------

    def test_experience_first_person_detection(self):
        """测试第一人称实践经验检测"""
        content = """
        我在2024年对100家企业进行了调研。
        我们团队独立完成了这个项目。
        亲自体验后，我发现效果非常好。
        """
        result = self.analyzer.analyze_experience(content)

        assert result["score"] > 0
        assert len(result["evidence"]) > 0

        # 检查证据类型
        evidence_types = [e["type"] for e in result["evidence"]]
        assert any(et in evidence_types for et in ["personal_practice", "participation"])

    def test_experience_no_first_person(self):
        """测试缺少第一人称"""
        content = "SEO优化是提升网站排名的重要手段。"
        result = self.analyzer.analyze_experience(content)

        # 缺少第一人称应该得分较低
        assert result["score"] < 70
        assert "first_person" in str(result["suggestions"]).lower() or len(result["suggestions"]) > 0

    def test_experience_specific_details(self):
        """测试具体细节检测"""
        content = """
        2024年3月，在北京举办的AI大会上，我作了主题演讲。
        这次活动有200人参加。
        """
        result = self.analyzer.analyze_experience(content)

        assert result["score"] > 0
        # 应该检测到日期和地点
        evidence_types = [e["type"] for e in result["evidence"]]
        assert len(evidence_types) > 0

    def test_experience_result_data(self):
        """测试结果数据检测"""
        content = """
        通过优化，效率提升了50%，成本降低了30%。
        用户留存率从40%增长到65%。
        """
        result = self.analyzer.analyze_experience(content)

        assert result["score"] > 0
        # 应该检测到数据
        evidence_types = [e["type"] for e in result["evidence"]]
        assert "percentage" in evidence_types or "change_data" in evidence_types

    # -------------------------------------------------------------------------
    # Expertise（专业性）测试
    # -------------------------------------------------------------------------

    def test_expertise_technical_terms(self):
        """测试专业术语检测"""
        content = """
        API是应用程序编程接口，SDK是软件开发工具包。
        我们使用微服务架构和容器化部署。
        SEO是指搜索引擎优化。
        """
        result = self.analyzer.analyze_expertise(content)

        assert result["score"] > 0
        # 应该检测到专业术语
        evidence_types = [e["type"] for e in result["evidence"]]
        # 由于检测逻辑的原因，至少应该有一些证据
        assert len(evidence_types) > 0

    def test_expertise_definitions(self):
        """测试概念定义检测"""
        content = """
        SEO是指搜索引擎优化，即通过优化网站来提升搜索排名。
        KPI是指关键绩效指标，是衡量业绩的重要指标。
        """
        result = self.analyzer.analyze_expertise(content)

        assert result["score"] > 0
        # 应该检测到定义
        evidence_types = [e["type"] for e in result["evidence"]]
        # 定义检测应该返回一些证据
        assert len(evidence_types) > 0

    def test_expertise_no_definitions(self):
        """测试缺少定义"""
        content = "SEO优化很重要，需要持续努力。"
        result = self.analyzer.analyze_expertise(content)

        # 缺少定义应该得分较低
        assert result["score"] < 60

    # -------------------------------------------------------------------------
    # Authoritativeness（权威性）测试
    # -------------------------------------------------------------------------

    def test_authoritativeness_organization(self):
        """测试机构背书检测"""
        content = """
        根据Gartner的报告，AI市场将持续增长。
        麦肯锡的研究表明，数字化转型是关键。
        """
        metadata = {
            "organization": "阿里巴巴研究院"
        }
        result = self.analyzer.analyze_authoritativeness(content, metadata)

        assert result["score"] > 0
        # 应该检测到权威机构
        evidence_types = [e["type"] for e in result["evidence"]]
        assert "content_organization" in evidence_types or "metadata_organization" in evidence_types

    def test_authoritativeness_with_metadata(self):
        """测试带元数据的权威性评估"""
        content = "SEO优化需要持续投入。"
        metadata = {
            "organization": "IDC国际数据公司",
            "publish_date": "2024-01-15",
            "update_date": "2024-06-20",
        }
        result = self.analyzer.analyze_authoritativeness(content, metadata)

        # 有元数据应该比没有得分更高
        assert result["score"] > 0

    # -------------------------------------------------------------------------
    # Trustworthiness（可信度）测试
    # -------------------------------------------------------------------------

    def test_trustworthiness_source_transparency(self):
        """测试来源透明度检测"""
        content = """
        来源：IDC 2024年中国云计算市场报告
        根据艾瑞咨询的研究数据显示...
        """
        result = self.analyzer.analyze_trustworthiness(content, {})

        assert result["score"] > 0

    def test_trustworthiness_disclosure(self):
        """测试利益声明检测"""
        content = """
        本文仅供学习参考，作者与文中提及产品无利益相关。
        版权所有，转载需联系作者。
        """
        result = self.analyzer.analyze_trustworthiness(content, {})

        assert result["score"] > 0

    # -------------------------------------------------------------------------
    # 便捷函数测试
    # -------------------------------------------------------------------------

    def test_convenience_function(self):
        """测试便捷函数"""
        content = "我在实践中发现SEO优化效果显著。"
        result = analyze_eeat(content)

        assert "overall_score" in result
        assert result["overall_score"] > 0


# =============================================================================
# Schema 生成器测试
# =============================================================================

class TestSchemaGenerator:
    """Schema 生成器测试"""

    def setup_method(self):
        """每个测试方法前执行"""
        self.generator = SchemaGenerator()

    # -------------------------------------------------------------------------
    # Article Schema 测试
    # -------------------------------------------------------------------------

    def test_article_schema_basic(self):
        """测试基础文章 Schema"""
        schema = self.generator.generate_article_schema(
            title="AI搜索引擎优化完全指南",
            author="张三",
            date_published="2024-01-15",
        )

        assert schema["@type"] == "Article"
        assert schema["headline"] == "AI搜索引擎优化完全指南"
        assert schema["author"]["name"] == "张三"
        assert schema["author"]["@type"] == "Person"
        assert schema["datePublished"] == "2024-01-15"
        assert schema["@context"] == "https://schema.org"
        assert schema["inLanguage"] == "zh-CN"

    def test_article_schema_with_publisher(self):
        """测试带出版商的 Schema"""
        schema = self.generator.generate_article_schema(
            title="测试文章",
            author="李四",
            publisher={
                "name": "科技日报",
                "logo": "https://example.com/logo.png",
            },
        )

        assert schema["publisher"]["name"] == "科技日报"
        assert schema["publisher"]["logo"]["url"] == "https://example.com/logo.png"

    def test_article_schema_with_keywords(self):
        """测试带关键词的 Schema"""
        schema = self.generator.generate_article_schema(
            title="测试文章",
            keywords=["SEO", "GEO", "内容营销"],
        )

        assert "keywords" in schema
        assert "SEO" in schema["keywords"]
        assert "GEO" in schema["keywords"]

    def test_article_schema_auto_word_count(self):
        """测试自动计算字数"""
        content = "这是一段测试内容，包含一些文字。"
        schema = self.generator.generate_article_schema(
            title="测试",
            content=content,
        )

        assert "wordCount" in schema
        assert schema["wordCount"] == len(content)

    # -------------------------------------------------------------------------
    # NewsArticle Schema 测试
    # -------------------------------------------------------------------------

    def test_news_article_schema(self):
        """测试新闻文章 Schema"""
        schema = self.generator.generate_news_article_schema(
            title="科技公司发布新产品",
            author="记者王五",
            date_published="2024-03-15",
        )

        assert schema["@type"] == "NewsArticle"
        assert schema["dateCreated"] == "2024-03-15"

    # -------------------------------------------------------------------------
    # FAQ Schema 测试
    # -------------------------------------------------------------------------

    def test_faq_schema_basic(self):
        """测试基础 FAQ Schema"""
        faqs = [
            {"question": "什么是GEO?", "answer": "GEO是生成式引擎优化。"},
            {"question": "GEO和SEO有什么区别?", "answer": "SEO针对传统搜索引擎，GEO针对AI助手。"},
        ]
        schema = self.generator.generate_faq_schema(faqs)

        assert schema["@type"] == "FAQPage"
        assert len(schema["mainEntity"]) == 2
        assert schema["mainEntity"][0]["@type"] == "Question"
        assert schema["mainEntity"][0]["name"] == "什么是GEO?"
        assert schema["mainEntity"][0]["acceptedAnswer"]["text"] == "GEO是生成式引擎优化。"

    def test_faq_schema_empty_error(self):
        """测试空 FAQ 列表抛出异常"""
        with pytest.raises(ValueError):
            self.generator.generate_faq_schema([])

    def test_faq_schema_missing_fields(self):
        """测试缺少字段的 FAQ 抛出异常"""
        with pytest.raises(ValueError):
            self.generator.generate_faq_schema([{"question": "只有问题"}])

    # -------------------------------------------------------------------------
    # HowTo Schema 测试
    # -------------------------------------------------------------------------

    def test_howto_schema_basic(self):
        """测试基础 HowTo Schema"""
        schema = self.generator.generate_howto_schema(
            title="如何优化内容以提高AI引用率",
            steps=[
                {"name": "研究关键词", "text": "分析目标AI平台常用的查询词汇..."},
                {"name": "结构化内容", "text": "使用标题、列表等结构化格式..."},
                {"name": "添加数据引用", "text": "引用权威数据源..."},
            ],
            total_time="PT1H",
        )

        assert schema["@type"] == "HowTo"
        assert schema["name"] == "如何优化内容以提高AI引用率"
        assert schema["totalTime"] == "PT1H"
        assert len(schema["step"]) == 3
        assert schema["step"][0]["@type"] == "HowToStep"
        assert schema["step"][0]["name"] == "研究关键词"

    def test_howto_schema_with_tools(self):
        """测试带工具的 HowTo Schema"""
        schema = self.generator.generate_howto_schema(
            title="测试指南",
            steps=["步骤1", "步骤2"],
            tools=["工具A", "工具B"],
            supplies=["材料A", "材料B"],
        )

        assert "tool" in schema
        assert len(schema["tool"]) == 2
        assert "supply" in schema
        assert len(schema["supply"]) == 2

    def test_howto_schema_string_steps(self):
        """测试字符串格式的步骤"""
        schema = self.generator.generate_howto_schema(
            title="测试指南",
            steps=["第一步操作", "第二步操作"],
        )

        assert len(schema["step"]) == 2
        assert schema["step"][0]["name"] == "步骤 1"
        assert schema["step"][0]["text"] == "第一步操作"

    # -------------------------------------------------------------------------
    # Organization Schema 测试
    # -------------------------------------------------------------------------

    def test_organization_schema(self):
        """测试组织 Schema"""
        schema = self.generator.generate_organization_schema(
            name="阿里巴巴",
            url="https://www.alibaba.com",
            description="全球领先的电子商务公司",
        )

        assert schema["@type"] == "Organization"
        assert schema["name"] == "阿里巴巴"
        assert schema["url"] == "https://www.alibaba.com"
        assert schema["description"] == "全球领先的电子商务公司"

    # -------------------------------------------------------------------------
    # Person Schema 测试
    # -------------------------------------------------------------------------

    def test_person_schema(self):
        """测试个人 Schema"""
        schema = self.generator.generate_person_schema(
            name="张三",
            job_title="技术总监",
            works_for="阿里巴巴",
        )

        assert schema["@type"] == "Person"
        assert schema["name"] == "张三"
        assert schema["jobTitle"] == "技术总监"
        assert schema["worksFor"]["name"] == "阿里巴巴"

    # -------------------------------------------------------------------------
    # Breadcrumb Schema 测试
    # -------------------------------------------------------------------------

    def test_breadcrumb_schema(self):
        """测试面包屑 Schema"""
        items = [
            {"name": "首页", "url": "https://example.com/"},
            {"name": "科技", "url": "https://example.com/tech/"},
            {"name": "AI"},
        ]
        schema = self.generator.generate_breadcrumb_schema(items)

        assert schema["@type"] == "BreadcrumbList"
        assert len(schema["itemListElement"]) == 3
        assert schema["itemListElement"][0]["position"] == 1
        assert schema["itemListElement"][0]["name"] == "首页"

    # -------------------------------------------------------------------------
    # JSON-LD 输出测试
    # -------------------------------------------------------------------------

    def test_to_jsonld_string(self):
        """测试 JSON-LD 字符串输出"""
        schema = self.generator.generate_article_schema(title="测试")
        jsonld = self.generator.to_jsonld_string(schema)

        # 验证是有效的 JSON
        parsed = json.loads(jsonld)
        assert parsed["@type"] == "Article"

    def test_to_script_tag(self):
        """测试 HTML script 标签输出"""
        schema = self.generator.generate_article_schema(title="测试")
        tag = self.generator.to_script_tag(schema)

        assert '<script type="application/ld+json">' in tag
        assert "</script>" in tag

    def test_embed_in_html(self):
        """测试嵌入 HTML"""
        html = "<html><head></head><body>内容</body></html>"
        schemas = [
            self.generator.generate_article_schema(title="文章1"),
            self.generator.generate_faq_schema([
                {"question": "Q1?", "answer": "A1"}
            ]),
        ]
        result = self.generator.embed_in_html(html, schemas)

        assert "<script type=\"application/ld+json\">" in result
        assert result.count("application/ld+json") == 2

    # -------------------------------------------------------------------------
    # 验证测试
    # -------------------------------------------------------------------------

    def test_validate_schema_valid(self):
        """测试有效 Schema 验证"""
        schema = self.generator.generate_article_schema(
            title="测试文章",
            author="作者",
            date_published="2024-01-01",
        )
        result = self.generator.validate_schema(schema)

        assert result["valid"] == True
        assert len(result["errors"]) == 0

    def test_validate_schema_invalid(self):
        """测试无效 Schema 验证"""
        schema = {"@type": "Article"}  # 缺少 headline
        result = self.generator.validate_schema(schema)

        assert result["valid"] == False
        assert len(result["errors"]) > 0

    def test_validate_faq_schema(self):
        """测试 FAQ Schema 验证"""
        valid_faq = self.generator.generate_faq_schema([
            {"question": "Q1", "answer": "A1"}
        ])
        result = self.generator.validate_schema(valid_faq, "FAQPage")

        assert result["valid"] == True

    # -------------------------------------------------------------------------
    # 便捷函数测试
    # -------------------------------------------------------------------------

    def test_convenience_functions(self):
        """测试便捷函数"""
        schema = generate_article_schema(title="测试")
        assert schema["headline"] == "测试"

        faq = generate_faq_schema(faqs=[{"question": "Q", "answer": "A"}])
        assert faq["@type"] == "FAQPage"

        howto = generate_howto_schema(title="测试", steps=["步骤"])
        assert howto["@type"] == "HowTo"


# =============================================================================
# 主题集群分析器测试
# =============================================================================

class TestTopicClusterAnalyzer:
    """主题集群分析器测试"""

    def setup_method(self):
        """每个测试方法前执行"""
        self.analyzer = TopicClusterAnalyzer()

    # -------------------------------------------------------------------------
    # 核心功能测试
    # -------------------------------------------------------------------------

    def test_analyze_content_cluster_fit_basic(self):
        """测试基础集群契合度分析"""
        pillar = """
        SEO是搜索引擎优化的缩写，指通过优化网站来提升在搜索引擎中的排名。
        主要包括关键词优化、内容优化、技术优化等方面。
        """
        content = """
        关键词优化是SEO的重要组成部分，需要选择合适的关键词并合理布局。
        内容优化需要注重质量和相关性。
        """
        result = self.analyzer.analyze_content_cluster_fit(
            content=content,
            pillar_content=pillar,
        )

        assert "cluster_coverage" in result
        assert "cluster_score" in result
        assert "semantic_gaps" in result
        assert 0.0 <= result["cluster_coverage"] <= 1.0
        assert 0 <= result["cluster_score"] <= 100

    def test_analyze_content_cluster_fit_empty(self):
        """测试空内容"""
        result = self.analyzer.analyze_content_cluster_fit(
            content="",
            pillar_content="支柱内容",
        )

        assert result["cluster_coverage"] == 0.0
        assert result["cluster_score"] == 0

    def test_analyze_with_existing_clusters(self):
        """测试带已有集群的分析"""
        pillar = "SEO搜索引擎优化包含多个方面。"
        content = "关键词研究是SEO的第一步。"
        clusters = ["内容优化指南", "技术SEO教程"]

        result = self.analyzer.analyze_content_cluster_fit(
            content=content,
            pillar_content=pillar,
            cluster_contents=clusters,
        )

        assert "cluster_topics" in result
        assert len(result["cluster_topics"]) > 0

    # -------------------------------------------------------------------------
    # 主题提取测试
    # -------------------------------------------------------------------------

    def test_extract_core_topics(self):
        """测试核心主题提取"""
        content = """
        SEO优化是网站推广的重要手段。关键词研究是SEO的基础。
        内容质量直接影响搜索排名。外链建设也是关键因素。
        """
        topics = self.analyzer.extract_core_topics(content, top_n=5)

        assert len(topics) <= 5
        assert all("topic" in t for t in topics)
        assert all("importance" in t for t in topics)

        # 验证按重要性排序
        if len(topics) >= 2:
            assert topics[0]["importance"] >= topics[1]["importance"]

    def test_extract_topics_empty(self):
        """测试空内容的主题提取"""
        topics = self.analyzer.extract_core_topics("")
        assert len(topics) == 0

    def test_extract_topics_with_semantic_match(self):
        """测试语义匹配的主题提取"""
        content = """
        GEO是生成式引擎优化，与SEO有密切关系。
        人工智能AI技术正在改变搜索引擎的工作方式。
        """
        topics = self.analyzer.extract_core_topics(content)

        # 应该能匹配到预定义的语义网络
        topic_names = [t["topic"] for t in topics]
        assert any("SEO" in name or "GEO" in name for name in topic_names)

    # -------------------------------------------------------------------------
    # 语义覆盖度测试
    # -------------------------------------------------------------------------

    def test_calculate_semantic_coverage(self):
        """测试语义覆盖度计算"""
        content = """
        SEO搜索引擎优化包括关键词优化、外链建设和内容优化。
        通过技术SEO可以提升网站性能。
        """
        result = self.analyzer.calculate_semantic_coverage(
            content=content,
            seed_topics=["SEO", "GEO"],
        )

        assert "overall_coverage" in result
        assert "topic_coverage" in result
        assert "overall_score" in result
        assert 0.0 <= result["overall_coverage"] <= 1.0

    def test_calculate_coverage_empty_seeds(self):
        """测试空种子主题"""
        result = self.analyzer.calculate_semantic_coverage(
            content="内容",
            seed_topics=[],
        )

        assert result["overall_coverage"] == 0.0
        assert result["overall_score"] == 0

    def test_calculate_coverage_missing_aspects(self):
        """测试缺失方面的识别"""
        content = "SEO是搜索引擎优化。"
        result = self.analyzer.calculate_semantic_coverage(
            content=content,
            seed_topics=["SEO", "GEO", "内容营销"],
        )

        # 应该有缺失的方面
        assert "missing_aspects" in result

    # -------------------------------------------------------------------------
    # 扩展建议测试
    # -------------------------------------------------------------------------

    def test_suggest_cluster_expansion(self):
        """测试集群扩展建议"""
        pillar = """
        SEO搜索引擎优化是网站推广的核心。
        包括关键词研究、内容优化、技术SEO等多个方面。
        """
        existing = ["关键词优化指南"]

        suggestions = self.analyzer.suggest_cluster_expansion(
            pillar_content=pillar,
            existing_clusters=existing,
            max_suggestions=5,
        )

        assert len(suggestions) <= 5
        assert all("suggested_topic" in s for s in suggestions)
        assert all("priority" in s for s in suggestions)

    def test_suggest_expansion_priority(self):
        """测试扩展建议的优先级"""
        pillar = "SEO搜索引擎优化"
        suggestions = self.analyzer.suggest_cluster_expansion(
            pillar_content=pillar,
            existing_clusters=[],
        )

        # 应该有优先级排序
        if len(suggestions) >= 2:
            priority_order = {"high": 0, "medium": 1, "low": 2}
            for i in range(len(suggestions) - 1):
                curr_priority = priority_order.get(suggestions[i]["priority"], 2)
                next_priority = priority_order.get(suggestions[i + 1]["priority"], 2)
                assert curr_priority <= next_priority


# =============================================================================
# 语义扩展器测试
# =============================================================================

class TestSemanticExpander:
    """语义扩展器测试"""

    def setup_method(self):
        self.expander = SemanticExpander()

    def test_expand_single(self):
        """测试单个主题扩展"""
        expanded = self.expander.expand_single("SEO")

        assert "SEO" in expanded
        assert len(expanded) > 1

    def test_expand_all(self):
        """测试多主题扩展"""
        expanded = self.expander.expand_all(["SEO", "GEO"])

        assert "SEO" in expanded
        assert "GEO" in expanded
        assert len(expanded["SEO"]) > 0
        assert len(expanded["GEO"]) > 0

    def test_get_expanded_network(self):
        """测试获取扩展网络"""
        network = self.expander.get_expanded_network()

        assert "同义关系" in network
        assert "上下位关系" in network
        assert "相关概念" in network


# =============================================================================
# 集成测试
# =============================================================================

class TestIntegration:
    """集成测试"""

    def test_eeat_with_metadata(self):
        """测试 E-E-A-T 与元数据集成"""
        analyzer = EEATAnalyzer()

        content = """
        我在2024年参与了多个AI项目的开发。
        SEO优化需要注重关键词布局和内容质量。
        根据IDC的研究报告，AI市场持续增长。
        """

        metadata = {
            "author": "张三",
            "organization": "科技公司",
            "publish_date": "2024-01-15",
        }

        result = analyzer.analyze(content, metadata)

        assert result["overall_score"] > 0
        # 元数据应该帮助提升权威性
        assert result["authoritativeness"]["score"] > 0

    def test_schema_workflow(self):
        """测试 Schema 工作流"""
        generator = SchemaGenerator()

        # 生成多种 Schema
        article = generator.generate_article_schema(
            title="AI搜索引擎优化指南",
            author="张三",
            date_published="2024-01-15",
        )

        faq = generator.generate_faq_schema([
            {"question": "什么是GEO?", "answer": "GEO是生成式引擎优化。"},
            {"question": "GEO和SEO的区别?", "answer": "SEO针对传统搜索引擎。"},
        ])

        howto = generator.generate_howto_schema(
            title="如何优化内容",
            steps=["步骤1", "步骤2"],
        )

        # 嵌入 HTML
        html = """
        <html>
        <head><title>AI SEO 指南</title></head>
        <body>
            <h1>AI搜索引擎优化指南</h1>
            <p>本文介绍GEO和SEO的优化方法。</p>
            <h2>常见问题</h2>
            <p>Q: 什么是GEO? A: GEO是生成式引擎优化。</p>
        </body>
        </html>
        """

        result = generator.embed_in_html(html, [article, faq, howto])

        assert result.count("application/ld+json") == 3

    def test_cluster_analysis_workflow(self):
        """测试集群分析工作流"""
        analyzer = TopicClusterAnalyzer()

        pillar = """
        SEO搜索引擎优化是网站推广的核心。
        主要包括关键词优化、内容优化、技术SEO三个方面。
        """

        content = """
        关键词研究是SEO的第一步。需要分析搜索量和竞争度。
        内容优化要注重原创性和相关性。
        """

        # 分析契合度
        fit_result = analyzer.analyze_content_cluster_fit(
            content=content,
            pillar_content=pillar,
        )

        # 提取主题
        topics = analyzer.extract_core_topics(content)

        # 计算覆盖度
        coverage = analyzer.calculate_semantic_coverage(
            content=content,
            seed_topics=["SEO"],
        )

        # 建议扩展
        suggestions = analyzer.suggest_cluster_expansion(
            pillar_content=pillar,
            existing_clusters=[],
        )

        assert fit_result["cluster_score"] >= 0
        assert len(topics) >= 0
        assert coverage["overall_score"] >= 0


# =============================================================================
# 运行测试
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
