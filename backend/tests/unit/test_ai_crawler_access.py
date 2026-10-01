"""
AI 爬虫可达性测试（F12）

验证 AI_CRAWLER_AGENTS、check_ai_crawler_access 函数。
"""
import pytest
from backend.services.ai_crawler_access import (
    AI_CRAWLER_AGENTS,
    UA_LIST_VERSION,
    check_agent_access,
    check_llms_txt,
    generate_llms_txt_draft,
    check_ai_crawler_access,
    AICrawlerAgent,
)


class TestAICrawlerAgents:
    """AI 爬虫列表测试"""

    def test_gptbot_exists(self):
        """GPTBot 在列表中"""
        tokens = [a.token for a in AI_CRAWLER_AGENTS]
        assert "GPTBot" in tokens

    def test_claudebot_exists(self):
        """ClaudeBot 在列表中"""
        tokens = [a.token for a in AI_CRAWLER_AGENTS]
        assert "ClaudeBot" in tokens

    def test_perplexitybot_exists(self):
        """PerplexityBot 在列表中"""
        tokens = [a.token for a in AI_CRAWLER_AGENTS]
        assert "PerplexityBot" in tokens

    def test_all_have_vendor(self):
        """所有代理都有 vendor"""
        for agent in AI_CRAWLER_AGENTS:
            assert agent.vendor
            assert len(agent.vendor) > 0

    def test_all_have_documentation(self):
        """所有代理都有文档链接"""
        for agent in AI_CRAWLER_AGENTS:
            assert agent.documentation
            assert agent.documentation.startswith("http")

    def test_ua_list_version(self):
        """UA 列表有版本号"""
        assert UA_LIST_VERSION == "2026-10"


class TestCheckAgentAccess:
    """代理访问检查测试"""

    def test_all_allowed_without_robots(self):
        """无 robots.txt 时默认允许"""
        result = check_agent_access(None, "https://example.com", "GPTBot")
        assert result.allowed_root is True
        assert result.matched_rule is None

    def test_disallow_root(self):
        """Disallow: / 禁止根路径"""
        robots_content = """
User-agent: GPTBot
Disallow: /

User-agent: *
Allow: /
"""
        result = check_agent_access(robots_content, "https://example.com", "GPTBot")
        assert result.allowed_root is False
        assert result.matched_rule is not None

    def test_allow_all(self):
        """允许所有"""
        robots_content = """
User-agent: *
Allow: /
"""
        result = check_agent_access(robots_content, "https://example.com", "ClaudeBot")
        assert result.allowed_root is True

    def test_partial_disallow(self):
        """部分禁止"""
        robots_content = """
User-agent: GPTBot
Disallow: /api/

User-agent: *
Allow: /
"""
        result = check_agent_access(robots_content, "https://example.com", "GPTBot")
        # 根路径允许（/api/ 不是 /）
        assert result.allowed_root is True


class TestLlmsTxtDraft:
    """llms.txt 草稿测试"""

    def test_generate_draft_structure(self):
        """草稿格式正确"""
        result = generate_llms_txt_draft(
            origin="https://example.com",
            site_name="Example Site",
            summary="这是一个测试站点",
            max_links=10
        )

        assert "draft" in result
        assert "source" in result
        assert "links_used" in result

        # 检查草稿内容
        assert "# Example Site" in result["draft"]
        assert "这是一个测试站点" in result["draft"]
        assert "## Pages" in result["draft"]

    def test_source_is_none_when_no_sitemap(self):
        """无 sitemap 时 source 为 none"""
        # 使用不存在的站点
        result = generate_llms_txt_draft(
            origin="https://this-domain-does-not-exist-12345.com",
            site_name="Test",
            summary="Test"
        )

        assert result["source"] == "none"
        assert result["links_used"] == 0


class TestCheckAiCrawlerAccess:
    """主检查函数测试"""

    def test_returns_required_fields(self):
        """返回必需字段"""
        # 使用本地测试（会被 mock）
        result = check_ai_crawler_access("https://httpbin.org")

        assert "origin" in result
        assert "robots_txt" in result
        assert "agents" in result
        assert "llms_txt" in result
        assert "ua_list_version" in result
        assert "disclaimer" in result

    def test_agents_list_not_empty(self):
        """代理列表非空"""
        result = check_ai_crawler_access("https://httpbin.org")
        assert len(result["agents"]) > 0

    def test_gptbot_in_results(self):
        """结果包含 GPTBot"""
        result = check_ai_crawler_access("https://httpbin.org")
        tokens = [a["token"] for a in result["agents"]]
        assert "GPTBot" in tokens

    def test_disclaimer_contains_no_promise(self):
        """免责声明不包含承诺"""
        result = check_ai_crawler_access("https://httpbin.org")
        disclaimer = result["disclaimer"]
        # 不应包含"会引用"、"保证"等承诺性词语
        assert "保证" not in disclaimer
        assert "确保" not in disclaimer
