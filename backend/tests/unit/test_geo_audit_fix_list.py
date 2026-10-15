"""
F9: GEO 站点审计修复清单测试

测试 build_fix_list、fix_target 映射、排序规则。
"""
import pytest
from backend.services.geo_audit_fix_list import (
    build_fix_list,
    compute_dimension_avgs,
    get_dimension,
    get_fix_target,
    _normalize_issue_message,
    _build_issue_key,
    get_ranking_rule_description,
    TYPE_TO_DIMENSION,
    DIMENSION_TO_FIX_ROUTE,
    PRIORITY_ORDER,
)


class TestNormalizeIssueMessage:
    """normalize 函数测试"""

    def test_removes_numbers(self):
        """去除数字"""
        assert _normalize_issue_message("内容密度不足 3 倍") == "内容密度不足 倍"
        assert _normalize_issue_message("第 1 步优化") == "第 步优化"

    def test_removes_brackets(self):
        """去除括号内容"""
        assert _normalize_issue_message("添加 FAQ（常见问题）") == "添加 FAQ"
        assert _normalize_issue_message("什么是 GEO(生成式引擎)") == "什么是 GEO"

    def test_normalizes_whitespace(self):
        """归一化空白"""
        assert _normalize_issue_message("内容  实体\n密度  不足") == "内容 实体 密度 不足"


class TestBuildIssueKey:
    """issue key 构建测试"""

    def test_same_type_different_numbers_same_key(self):
        """相同 type 不同数字应得到相同 key"""
        key1 = _build_issue_key("citation", "缺少数据引用 3 处")
        key2 = _build_issue_key("citation", "缺少数据引用 5 处")
        assert key1 == key2

    def test_different_type_different_key(self):
        """不同 type 得到不同 key"""
        key1 = _build_issue_key("citation", "缺少数据引用")
        key2 = _build_issue_key("entity", "缺少数据引用")
        assert key1 != key2


class TestGetDimension:
    """dimension 映射测试"""

    def test_schema_maps_to_structure(self):
        """schema 类型映射到 structure"""
        assert get_dimension("structured_data") == "structure"
        assert get_dimension("missing_schema") == "structure"
        assert get_dimension("schema_missing") == "structure"

    def test_citation_maps_to_answerability(self):
        """citation 类型映射到 answerability"""
        assert get_dimension("citation") == "answerability"
        assert get_dimension("missing_citations") == "answerability"

    def test_eeat_maps_to_eeat(self):
        """eeat 类型映射到 eeat"""
        assert get_dimension("eeat") == "eeat"
        assert get_dimension("low_eeat") == "eeat"
        assert get_dimension("missing_author") == "eeat"

    def test_unknown_returns_none(self):
        """未知类型返回 None"""
        assert get_dimension("unknown_type") is None

    def test_all_types_covered(self):
        """所有 type 都有 dimension 映射"""
        for issue_type in TYPE_TO_DIMENSION.keys():
            dim = get_dimension(issue_type)
            assert dim in ["structure", "answerability", "eeat", "readability"], f"{issue_type} 未映射"


class TestFixTarget:
    """fix_target 路由映射测试"""

    def test_schema_fixes_to_geo_schema(self):
        """schema 问题修复到 /geo/schema"""
        target = get_fix_target("structured_data", "https://example.com/page")
        assert target["route"] == "/geo/schema"
        assert target["query"]["url"] == "https://example.com/page"

    def test_eeat_fixes_to_geo_eeat(self):
        """eeat 问题修复到 /geo/eeat"""
        target = get_fix_target("eeat", "https://example.com/page")
        assert target["route"] == "/geo/eeat"

    def test_citation_fixes_to_geo_citability(self):
        """citation 问题修复到 /geo/citability"""
        target = get_fix_target("citation", "https://example.com/page")
        assert target["route"] == "/geo/citability"

    def test_unknown_fixes_to_geo_optimize(self):
        """未知问题修复到 /geo/optimize"""
        target = get_fix_target("unknown", "https://example.com/page")
        assert target["route"] == "/geo/optimize"


class TestBuildFixList:
    """修复清单构建测试"""

    def test_empty_pages_returns_empty_list(self):
        """空页面返回空列表"""
        result = build_fix_list([])
        assert result == []

    def test_pages_with_no_suggestions_returns_empty_list(self):
        """页面无建议返回空列表（防通用填充）"""
        pages = [
            {"url": "https://example.com/1", "suggestions": []},
            {"url": "https://example.com/2", "suggestions": []},
        ]
        result = build_fix_list(pages)
        assert result == []

    def test_same_suggestion_aggregated(self):
        """相同建议聚合"""
        pages = [
            {
                "url": "https://example.com/1",
                "suggestions": [
                    {"type": "citation", "message": "缺少数据引用", "priority": "high"}
                ]
            },
            {
                "url": "https://example.com/2",
                "suggestions": [
                    {"type": "citation", "message": "缺少数据引用", "priority": "high"}
                ]
            },
            {
                "url": "https://example.com/3",
                "suggestions": [
                    {"type": "citation", "message": "缺少数据引用", "priority": "high"}
                ]
            },
        ]
        result = build_fix_list(pages)
        assert len(result) == 1
        assert result[0]["affected_pages"] == 3
        # 证据页取前5个（所有受影响的页面）
        assert result[0]["evidence_pages"] == [
            "https://example.com/1",
            "https://example.com/2",
            "https://example.com/3",
        ]

    def test_affected_pages_count(self):
        """affected_pages 计数正确"""
        pages = [
            {
                "url": "https://example.com/1",
                "suggestions": [
                    {"type": "citation", "message": "缺少数据引用", "priority": "high"}
                ]
            },
            {"url": "https://example.com/2", "suggestions": []},
            {
                "url": "https://example.com/3",
                "suggestions": [
                    {"type": "citation", "message": "缺少数据引用", "priority": "high"}
                ]
            },
        ]
        result = build_fix_list(pages)
        assert result[0]["pages_analyzed"] == 3
        assert result[0]["affected_pages"] == 2

    def test_evidence_pages_max_5(self):
        """证据页面最多 5 个"""
        pages = [
            {
                "url": f"https://example.com/{i}",
                "suggestions": [
                    {"type": "citation", "message": "缺少数据引用", "priority": "high"}
                ]
            }
            for i in range(10)
        ]
        result = build_fix_list(pages)
        assert len(result[0]["evidence_pages"]) == 5


class TestFixListSorting:
    """修复清单排序测试"""

    def test_high_priority_first(self):
        """high 优先级在前"""
        pages = [
            {
                "url": "https://example.com/1",
                "suggestions": [
                    {"type": "citation", "message": "低优先级问题", "priority": "low"}
                ]
            },
            {
                "url": "https://example.com/2",
                "suggestions": [
                    {"type": "citation", "message": "高优先级问题", "priority": "high"}
                ]
            },
        ]
        result = build_fix_list(pages)
        assert result[0]["priority"] == "high"
        assert result[1]["priority"] == "low"

    def test_same_priority_by_affected_count(self):
        """同优先级按影响页面数降序"""
        pages = [
            {
                "url": "https://example.com/1",
                "suggestions": [
                    {"type": "citation", "message": "问题 A", "priority": "medium"}
                ]
            },
            {
                "url": "https://example.com/2",
                "suggestions": [
                    {"type": "citation", "message": "问题 B", "priority": "medium"}
                ]
            },
            {
                "url": "https://example.com/3",
                "suggestions": [
                    {"type": "citation", "message": "问题 B", "priority": "medium"}
                ]
            },
        ]
        result = build_fix_list(pages)
        assert result[0]["message"] == "问题 B"
        assert result[1]["message"] == "问题 A"

    def test_deterministic_ordering(self):
        """排序是确定性的（平局按 issue_key）"""
        pages = [
            {
                "url": "https://example.com/1",
                "suggestions": [
                    {"type": "citation", "message": "问题 A", "priority": "low"}
                ]
            },
            {
                "url": "https://example.com/2",
                "suggestions": [
                    {"type": "citation", "message": "问题 B", "priority": "low"}
                ]
            },
        ]
        # 运行两次确保一致
        result1 = build_fix_list(pages)
        result2 = build_fix_list(pages)
        assert [r["issue_key"] for r in result1] == [r["issue_key"] for r in result2]


class TestComputeDimensionAvgs:
    """维度平均分计算测试"""

    def test_empty_pages(self):
        """空页面"""
        assert compute_dimension_avgs([]) == {}

    def test_computes_correct_averages(self):
        """计算正确平均分"""
        pages = [
            {
                "status": "completed",
                "structure_score": 60,
                "citation_score": 70,
                "entity_score": 80,
                "readability_score": 50,
            },
            {
                "status": "completed",
                "structure_score": 80,
                "citation_score": 60,
                "entity_score": 70,
                "readability_score": 70,
            },
        ]
        avgs = compute_dimension_avgs(pages)
        assert avgs["structure"] == 70.0
        assert avgs["answerability"] == 65.0  # citation_score 平均
        assert avgs["eeat"] == 75.0  # entity_score 平均
        assert avgs["readability"] == 60.0

    def test_skips_failed_pages(self):
        """跳过失败页面"""
        pages = [
            {"status": "failed"},
            {
                "status": "completed",
                "structure_score": 80,
            },
        ]
        avgs = compute_dimension_avgs(pages)
        assert avgs["structure"] == 80.0


class TestRankingRuleDescription:
    """排序规则说明测试"""

    def test_returns_rule_string(self):
        """返回规则说明"""
        rule = get_ranking_rule_description()
        assert "priority" in rule
        assert "affected_pages" in rule
        assert "dimension_avg" in rule


class TestNoGenericFillerSuggestions:
    """F16: 验证不存在无证据的通用填充建议"""

    def test_empty_issues_returns_empty(self):
        """空 issues 返回空列表（无通用填充）"""
        # 后端路由已设置 prioritized_suggestions: []，fix_list 只从真实 issues 构建
        result = build_fix_list([])
        assert result == []
        assert len(result) == 0

    def test_no_generic_filler_in_output(self):
        """输出中不包含通用填充文案"""
        # 通用填充文案：内容实体密度不足 / 缺少数据引用 / 结构化程度可提升
        result = build_fix_list([])
        # 验证空输入不会产出任何内容
        assert result == []
        # 如果有 issues 但无匹配，任何输出都应来自真实分析
        pages_with_issues = [
            {"url": "https://example.com/1", "suggestions": []},
        ]
        result = build_fix_list(pages_with_issues)
        assert result == []  # 无建议时返回空，而非通用文案

    def test_real_issues_only_no_filler(self):
        """真实 issues 只产生真实建议，无通用填充"""
        pages = [
            {
                "url": "https://example.com/1",
                "suggestions": [
                    {"type": "citation", "message": "缺少数据引用 3 处", "priority": "high"}
                ]
            }
        ]
        result = build_fix_list(pages)
        # 应该有 1 条真实建议
        assert len(result) == 1
        # 验证不是通用填充文案（通用填充是：内容实体密度不足/缺少数据引用和来源标注/结构化程度可提升）
        message = result[0]["message"]
        assert "内容实体密度不足" not in message
        assert "缺少数据引用和来源标注" not in message
        assert "结构化程度可提升" not in message
        # 验证有证据页面
        assert len(result[0]["evidence_pages"]) > 0
        # 验证 affected_pages 计数正确
        assert result[0]["affected_pages"] == 1
