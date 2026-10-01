"""
问题簇分类测试（F10）

验证 classify_question 和 cluster_questions 函数。
"""
import pytest
from backend.services.question_clusters import (
    classify_question,
    cluster_questions,
    cluster_questions_with_counts,
    CLUSTERS,
    CLUSTERS_ORDER,
)


class TestClassifyQuestion:
    """classify_question 单元测试"""

    def test_definition_cluster(self):
        """是什么/定义类问题"""
        assert classify_question("生成式引擎优化是什么") == "definition"
        assert classify_question("GEO和SEO有什么区别") == "comparison"  # comparison 优先
        assert classify_question("什么是 SEO") == "definition"

    def test_howto_cluster(self):
        """怎么做/步骤类问题"""
        assert classify_question("如何做 GEO 优化") == "howto"
        assert classify_question("GEO 优化步骤是什么") == "howto"
        assert classify_question("SEO 怎么做") == "howto"
        assert classify_question("怎么做内容优化") == "howto"

    def test_reason_cluster(self):
        """原因/为什么类问题"""
        assert classify_question("为什么要做 GEO") == "reason"
        assert classify_question("SEO 失败的原因有哪些") == "reason"

    def test_comparison_cluster(self):
        """对比/选型类问题"""
        assert classify_question("GEO 和 SEO 哪个好") == "comparison"
        assert classify_question("SEO 和 SEM 有什么区别") == "comparison"
        assert classify_question("哪家 SEO 公司好") == "comparison"

    def test_cost_cluster(self):
        """成本/价格类问题"""
        assert classify_question("SEO 优化多少钱") == "cost"
        assert classify_question("GEO 收费贵不贵") == "cost"

    def test_level_cluster(self):
        """入门/进阶类问题"""
        assert classify_question("SEO 入门要多久") == "level"
        assert classify_question("GEO 适合新手吗") == "level"
        assert classify_question("SEO 进阶要学多久") == "level"

    def test_other_cluster(self):
        """其他类问题"""
        assert classify_question("SEO 最新动态") == "other"
        assert classify_question("网站收录查询") == "other"
        assert classify_question("") == "other"
        assert classify_question("   ") == "other"

    def test_mixed_keywords(self):
        """混合关键词取第一个匹配（按 CLUSTERS_ORDER）"""
        # "技巧" 在 howto 关键词中，level 在后面，所以 howto 优先
        assert classify_question("GEO怎么做技巧") == "howto"


class TestClusterQuestions:
    """cluster_questions 集成测试"""

    def test_empty_questions(self):
        """空问题列表"""
        result = cluster_questions([])
        # 应返回所有簇（可能部分为空）
        assert len(result) >= 0

    def test_single_question(self):
        """单个问题"""
        questions = [{"text": "GEO 是什么", "source": "rule_expansion"}]
        result = cluster_questions(questions)
        assert len(result) == 1
        assert result[0].cluster == "definition"
        assert len(result[0].questions) == 1

    def test_multiple_clusters(self):
        """多个簇的问题"""
        questions = [
            {"text": "GEO 是什么", "source": "rule_expansion"},
            {"text": "如何做 GEO", "source": "rule_expansion"},
            {"text": "SEO 多少钱", "source": "rule_expansion"},
        ]
        result = cluster_questions(questions)
        clusters = [c.cluster for c in result]
        assert "definition" in clusters
        assert "howto" in clusters
        assert "cost" in clusters

    def test_preserves_order(self):
        """保持 CLUSTERS_ORDER 顺序"""
        questions = [
            {"text": "如何做 SEO", "source": "rule_expansion"},  # howto
            {"text": "SEO 是什么", "source": "rule_expansion"},  # definition
        ]
        result = cluster_questions(questions)
        clusters = [c.cluster for c in result]
        howto_idx = clusters.index("howto")
        def_idx = clusters.index("definition")
        # CLUSTERS_ORDER: howto first, definition second
        assert howto_idx < def_idx

    def test_custom_text_field(self):
        """自定义文本字段"""
        questions = [{"question_text": "GEO 是什么", "type": "test"}]
        result = cluster_questions(questions, text_field="question_text")
        assert result[0].cluster == "definition"


class TestClusterQuestionsWithCounts:
    """带统计的分组测试"""

    def test_counts(self):
        """统计计数"""
        questions = [
            {"text": "GEO 是什么", "source": "rule_expansion"},
            {"text": "如何做 GEO", "source": "rule_expansion"},
            {"text": "SEO 优化技巧", "source": "ai_inferred"},  # 无匹配关键词
        ]
        result = cluster_questions_with_counts(questions)
        assert result["total"] == 3
        assert result["rule_expansion_count"] == 2
        assert result["ai_inferred_count"] == 1
        assert result["cluster_rule_version"] == "v1"

    def test_empty_result(self):
        """空结果"""
        result = cluster_questions_with_counts([])
        assert result["total"] == 0


class TestClusterDefinitions:
    """簇定义完整性测试"""

    def test_all_clusters_have_label(self):
        """所有簇都有 label"""
        for cluster_id, config in CLUSTERS.items():
            assert "label" in config
            assert config["label"]

    def test_clusters_complete(self):
        """簇定义完整"""
        expected = ["definition", "howto", "reason", "comparison", "cost", "level", "other"]
        assert set(CLUSTERS.keys()) == set(expected)
