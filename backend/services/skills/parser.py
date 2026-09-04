"""SKILL.md YAML Frontmatter 解析器。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml


class FrontmatterParser:
    """解析 Markdown 文件的 YAML Frontmatter。"""

    FRONTMATTER_PATTERN = re.compile(
        r"^---\s*\n(.*?)\n---\s*\n(.*)$",
        re.DOTALL | re.MULTILINE,
    )

    @classmethod
    def parse_file(cls, file_path: Path) -> tuple[dict[str, Any], str]:
        """解析文件，返回 (frontmatter_dict, body)。

        Args:
            file_path: SKILL.md 文件路径

        Returns:
            (元数据字典, 正文内容)

        Raises:
            ValueError: Frontmatter 格式错误
        """
        content = file_path.read_text(encoding="utf-8")
        return cls.parse_content(content)

    @classmethod
    def parse_content(cls, content: str) -> tuple[dict[str, Any], str]:
        """解析内容字符串。

        Args:
            content: Markdown 内容

        Returns:
            (元数据字典, 正文内容)
        """
        match = cls.FRONTMATTER_PATTERN.match(content.strip())
        if not match:
            # 没有 frontmatter，整个内容作为正文
            return {}, content.strip()

        frontmatter_str = match.group(1)
        body = match.group(2).strip()

        try:
            frontmatter = yaml.safe_load(frontmatter_str) or {}
        except yaml.YAMLError as e:
            raise ValueError(f"Frontmatter YAML 解析失败: {e}")

        # 标准化字段
        normalized = cls._normalize_frontmatter(frontmatter)
        return normalized, body

    @staticmethod
    def _normalize_frontmatter(frontmatter: dict[str, Any]) -> dict[str, Any]:
        """标准化 frontmatter 字段。

        - 字段名转小写
        - 填充默认值
        - 验证必需字段
        """
        result = {}

        # 必需字段
        result["name"] = str(frontmatter.get("name", "")).lower()
        result["description"] = str(frontmatter.get("description", ""))

        if not result["name"]:
            raise ValueError("SKILL.md 缺少 'name' 字段")
        if not result["description"]:
            raise ValueError("SKILL.md 缺少 'description' 字段")

        # 可选字段
        result["version"] = str(frontmatter.get("version", "1.0"))
        result["category"] = str(frontmatter.get("category", "general"))
        result["timeout"] = int(frontmatter.get("timeout", 30000))

        allowed_tools_raw = frontmatter.get("allowed_tools") or frontmatter.get("allowed-tools")
        if isinstance(allowed_tools_raw, str):
            result["allowed_tools"] = allowed_tools_raw.split()
        elif isinstance(allowed_tools_raw, list):
            result["allowed_tools"] = [str(x) for x in allowed_tools_raw]
        else:
            result["allowed_tools"] = None

        # disable-model-invocation → disable_auto_discovery
        result["disable_auto_discovery"] = bool(
            frontmatter.get("disable-model-invocation", False)
        )

        return result


class MarkdownLinkExtractor:
    """提取 Markdown 中的链接和引用。"""

    LINK_PATTERN = re.compile(r"\[([^\]]+)\]\(([^\)]+)\)")

    @classmethod
    def extract_references(cls, body: str) -> list[tuple[str, str]]:
        """提取 Markdown 中的相对链接。

        Args:
            body: Markdown 正文

        Returns:
            [(显示文本, URL/路径), ...]
        """
        matches = cls.LINK_PATTERN.findall(body)
        return [(text, url) for text, url in matches if not url.startswith(("http:", "https:"))]

    @classmethod
    def resolve_reference_path(cls, skill_dir: Path, link: str) -> Path | None:
        """解析引用路径为绝对路径。

        Args:
            skill_dir: Skill 目录
            link: 相对链接

        Returns:
            解析后的绝对路径，如果不存在则返回 None
        """
        # 解析为绝对路径
        resolved = (skill_dir / link).resolve()

        # 检查两种可能：
        # 1. 完整相对路径
        if resolved.exists():
            return resolved

        # 2. 尝试 references/ 子目录
        refs_dir = skill_dir / "references"
        link_basename = link.split("/")[-1]
        resolved_in_refs = (refs_dir / link_basename).resolve()
        if resolved_in_refs.exists():
            return resolved_in_refs

        return None
