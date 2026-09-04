"""Skills 系统测试。"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from backend.services.skills import (
    LoadLevel,
    SkillLoader,
    SkillRegistry,
    SkillMetadata,
)
from backend.services.skills.parser import FrontmatterParser, MarkdownLinkExtractor
from backend.services.skills.types import Skill


class TestFrontmatterParser:
    """测试 Frontmatter 解析器。"""

    def test_parse_valid_frontmatter(self):
        """测试解析标准 frontmatter。"""
        content = """---
name: test-skill
description: "这是一个测试技能"
version: "1.0"
category: "test"
---
# Test Skill

This is the body content.
"""
        frontmatter, body = FrontmatterParser.parse_content(content)

        assert frontmatter["name"] == "test-skill"
        assert frontmatter["description"] == "这是一个测试技能"
        assert frontmatter["version"] == "1.0"
        assert frontmatter["category"] == "test"
        assert "Test Skill" in body

    def test_parse_no_frontmatter(self):
        """测试无 frontmatter 的内容。"""
        content = "# Just a title\n\nSome content."
        frontmatter, body = FrontmatterParser.parse_content(content)

        assert frontmatter == {}
        assert "Just a title" in body

    def test_parse_missing_name(self):
        """测试缺少 name 字段。"""
        content = """---
description: "没有 name"
---
# Test
"""
        with pytest.raises(ValueError, match="缺少 'name' 字段"):
            FrontmatterParser.parse_content(content)

    def test_parse_missing_description(self):
        """测试缺少 description 字段。"""
        content = """---
name: test
---
# Test
"""
        with pytest.raises(ValueError, match="缺少 'description' 字段"):
            FrontmatterParser.parse_content(content)

    def test_parse_allowed_tools_string(self):
        """测试 allowed_tools 字符串格式。"""
        content = """---
name: test
description: "Test"
allowed-tools: "read write execute"
---
# Test
"""
        frontmatter, _ = FrontmatterParser.parse_content(content)
        assert frontmatter["allowed_tools"] == ["read", "write", "execute"]

    def test_parse_allowed_tools_list(self):
        """测试 allowed_tools 列表格式。"""
        content = """---
name: test
description: "Test"
allowed-tools:
  - read
  - write
---
# Test
"""
        frontmatter, _ = FrontmatterParser.parse_content(content)
        assert frontmatter["allowed_tools"] == ["read", "write"]


class TestMarkdownLinkExtractor:
    """测试 Markdown 链接提取器。"""

    def test_extract_relative_links(self):
        """测试提取相对链接。"""
        body = """
请参阅 [E-E-A-T 指标](../references/eeat-metrics.md)。

更多详情见 [关键词策略](../references/keyword-strategy.md)。

外部链接: [Google](https://google.com) 不应被提取。
"""
        links = MarkdownLinkExtractor.extract_references(body)

        assert len(links) == 2
        assert links[0] == ("E-E-A-T 指标", "../references/eeat-metrics.md")
        assert links[1] == ("关键词策略", "../references/keyword-strategy.md")

    def test_resolve_reference_path(self):
        """测试引用路径解析。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            skill_dir = Path(tmpdir) / "test-skill"
            skill_dir.mkdir()

            refs_dir = skill_dir / "references"
            refs_dir.mkdir()

            ref_file = refs_dir / "test.md"
            ref_file.write_text("Test content")

            resolved = MarkdownLinkExtractor.resolve_reference_path(
                skill_dir, "../references/test.md"
            )
            assert resolved is not None
            assert resolved.name == ref_file.name


class TestSkillLoader:
    """测试 Skill 加载器。"""

    def test_discover_skills(self):
        """测试发现 Skills。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            # 创建测试 Skill 目录
            skill_dir = root / "skills" / "test-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: "一个测试技能"
---
# Test
""")

            loader = SkillLoader(search_paths=["skills"])
            metadata = loader.discover(root)

            assert len(metadata) == 1
            assert metadata[0].name == "test-skill"

    def test_load_skill_content(self):
        """测试加载 Skill 内容 (L2)。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "test-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: "一个测试技能"
---
# Test Skill Body

This is the detailed content.
""")

            loader = SkillLoader(search_paths=["skills"])
            loader.discover(root)

            skill = loader.load_skill("test-skill", LoadLevel.CONTENT)
            assert skill is not None
            assert "Test Skill Body" in skill.body
            assert len(skill.references) == 0

    def test_load_skill_full(self):
        """测试加载完整 Skill (L3)。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "test-skill"
            skill_dir.mkdir(parents=True)
            refs_dir = skill_dir / "references"
            refs_dir.mkdir()

            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: "一个测试技能"
---
# Test
""")
            (refs_dir / "guide.md").write_text("# Guide\n\nSome guide content.")

            loader = SkillLoader(search_paths=["skills"])
            loader.discover(root)

            skill = loader.load_skill("test-skill", LoadLevel.FULL)
            assert skill is not None
            assert "guide" in skill.references
            assert skill.references["guide"].content is None  # 未加载内容

    def test_get_skill_for_system_prompt(self):
        """测试生成系统提示词 XML。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "test-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: "一个测试技能"
---
# Test
""")

            loader = SkillLoader(search_paths=["skills"])
            loader.discover(root)

            xml = loader.get_skill_for_system_prompt()
            assert "<available_skills>" in xml
            assert "<skill>" in xml
            assert "test-skill" in xml
            assert "一个测试技能" in xml

    def test_get_by_category(self):
        """测试按分类获取 Skills。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            for name, category in [("skill-a", "analysis"), ("skill-b", "analysis"), ("skill-c", "generation")]:
                skill_dir = root / "skills" / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(f"""---
name: {name}
description: "测试"
category: "{category}"
---
# Test
""")

            loader = SkillLoader(search_paths=["skills"])
            loader.discover(root)

            analysis_skills = loader.get_by_category("analysis")
            assert len(analysis_skills) == 2


class TestIntentRouter:
    """测试意图路由。"""

    def test_route_seo_intent(self):
        """测试 SEO 相关意图路由。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "seo-analysis"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: seo-analysis
description: "SEO 分析技能"
---
# SEO Analysis
""")

            loader = SkillLoader(search_paths=["skills"])
            loader.discover(root)
            registry = SkillRegistry(loader)

            # 测试多种 SEO 相关表述
            for intent in ["分析 SEO", "SEO 优化建议", "关键词分析"]:
                match = registry.router.route(intent)
                assert match is not None
                assert match.skill.name == "seo-analysis"

    def test_route_geo_intent(self):
        """测试 GEO 相关意图路由。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "geo-optimization"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: geo-optimization
description: "GEO 优化技能"
---
# GEO Optimization
""")

            loader = SkillLoader(search_paths=["skills"])
            loader.discover(root)
            registry = SkillRegistry(loader)

            for intent in ["GEO 优化", "生成式引擎", "e-e-a-t"]:
                match = registry.router.route(intent)
                assert match is not None, f"Failed to match: {intent}"
                assert match.skill.name == "geo-optimization"

    def test_route_publish_intent(self):
        """测试发布相关意图路由。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "multi-platform-publish"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: multi-platform-publish
description: "多平台发布技能"
---
# Publish
""")

            loader = SkillLoader(search_paths=["skills"])
            loader.discover(root)
            registry = SkillRegistry(loader)

            for intent in ["发布到微博", "公众号发布", "多平台同步"]:
                match = registry.router.route(intent)
                assert match is not None
                assert match.skill.name == "multi-platform-publish"

    def test_get_all_matches(self):
        """测试获取所有匹配。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            for name, desc in [("skill-a", "SEO关键词分析"), ("skill-b", "内容生成系统")]:
                skill_dir = root / "skills" / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(f"""---
name: {name}
description: "{desc}"
---
# Test
""")

            loader = SkillLoader(search_paths=["skills"])
            loader.discover(root)
            registry = SkillRegistry(loader)

            matches = registry.router.get_all_matches("关键词分析", threshold=0.2)
            assert len(matches) >= 1


class TestSkillRegistry:
    """测试 Skill 注册表。"""

    def test_initialize(self):
        """测试注册表初始化。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "test-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: "测试"
---
# Test
""")

            registry = SkillRegistry(SkillLoader())
            count = registry.initialize(root)

            assert count == 1
            assert registry.get_statistics()["total_skills"] == 1

    def test_route_intent(self):
        """测试意图路由。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "seo-analysis"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: seo-analysis
description: "SEO 分析技能"
---
# SEO
""")

            registry = SkillRegistry(SkillLoader())
            registry.initialize(root)

            matched = registry.route_intent("分析文章 SEO")
            assert matched is not None
            assert matched.name == "seo-analysis"

    def test_load_skill(self):
        """测试加载 Skill。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "test-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: "测试"
---
# Body Content
""")

            registry = SkillRegistry(SkillLoader())
            registry.initialize(root)

            skill = registry.load_skill("test-skill", LoadLevel.CONTENT)
            assert skill is not None
            assert "Body Content" in skill.body

    def test_register_dynamic(self):
        """测试注册动态 Skill。"""
        registry = SkillRegistry(SkillLoader())

        metadata = SkillMetadata(
            name="dynamic-skill",
            description="动态注册的技能",
        )
        skill = Skill(metadata=metadata, body="Dynamic content")

        registry.register_dynamic(skill)

        loaded = registry.load_skill("dynamic-skill")
        assert loaded is not None
        assert loaded.body == "Dynamic content"

    def test_get_route_suggestions(self):
        """测试获取路由建议。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            for name, desc in [("seo-analysis", "SEO搜索引擎优化分析"), ("geo-optimization", "GEO生成式引擎优化")]:
                skill_dir = root / "skills" / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(f"""---
name: {name}
description: "{desc}"
---
# Test
""")

            registry = SkillRegistry(SkillLoader())
            registry.initialize(root)

            suggestions = registry.get_route_suggestions("SEO搜索引擎优化分析")
            assert len(suggestions) >= 1
            assert suggestions[0]["name"] in ["seo-analysis", "geo-optimization"]


class TestSkillWorkflowExecutor:
    """测试 SkillWorkflowExecutor。"""

    def test_initialize(self):
        """测试初始化。"""
        from backend.services.skills.skill_workflow_executor import SkillWorkflowExecutor

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "test-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: "测试技能"
---
# Test
""")

            executor = SkillWorkflowExecutor(skills_root=skill_dir.parent)
            count = executor.initialize(root)

            assert count >= 1

    def test_route_intent(self):
        """测试意图路由。"""
        from backend.services.skills.skill_workflow_executor import SkillWorkflowExecutor

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            for name, desc in [("seo-analysis", "SEO 搜索引擎优化分析")]:
                skill_dir = root / "skills" / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(f"""---
name: {name}
description: "{desc}"
---
# Test
""")

            executor = SkillWorkflowExecutor()
            executor.initialize(root)

            matched = executor.route_intent("分析这篇 SEO 文章")
            assert matched == "seo-analysis"

    def test_get_skill_info(self):
        """测试获取 Skill 信息。"""
        from backend.services.skills.skill_workflow_executor import SkillWorkflowExecutor

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            skill_dir = root / "skills" / "test-info"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-info
description: "测试信息"
version: "2.0"
category: "test"
---
# Test
""")

            executor = SkillWorkflowExecutor()
            executor.initialize(root)

            info = executor.get_skill_info("test-info")
            assert info is not None
            assert info["name"] == "test-info"
            assert info["version"] == "2.0"

    def test_list_skills(self):
        """测试列出所有 Skills。"""
        from backend.services.skills.skill_workflow_executor import SkillWorkflowExecutor

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            for name in ["skill-a", "skill-b"]:
                skill_dir = root / "skills" / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(f"""---
name: {name}
description: "测试"
---
# Test
""")

            executor = SkillWorkflowExecutor()
            executor.initialize(root)

            skills = executor.list_skills()
            assert len(skills) >= 2
            names = [s["name"] for s in skills]
            assert "skill-a" in names
            assert "skill-b" in names

    def test_suggest_next_skill(self):
        """测试建议下一个 Skill。"""
        from backend.services.skills.skill_workflow_executor import SkillWorkflowExecutor

        executor = SkillWorkflowExecutor()

        next_skill = executor.suggest_next_skill("seo-analysis", {})
        assert next_skill == "geo-optimization"

        next_skill = executor.suggest_next_skill("geo-optimization", {})
        assert next_skill == "content-generation"


class TestWorkflowEngineSkills:
    """测试 WorkflowEngine 与 Skills 集成。"""

    def test_get_available_node_types_includes_skills(self):
        """测试可用节点类型包含 Skills 相关节点。"""
        from backend.services.workflow_engine import WorkflowEngine

        node_types = WorkflowEngine.get_available_node_types()
        types = [n["type"] for n in node_types]

        assert "skill" in types
        assert "seo_analyze" in types
        assert "geo_optimize" in types
        assert "content_generate" in types
        assert "multi_publish" in types

    def test_node_types_have_required_fields(self):
        """测试所有节点类型都有必需字段。"""
        from backend.services.workflow_engine import WorkflowEngine

        node_types = WorkflowEngine.get_available_node_types()

        for node_type in node_types:
            assert "type" in node_type
            assert "label" in node_type
            assert "description" in node_type
            assert "params_schema" in node_type
