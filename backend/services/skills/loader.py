"""Skill 加载器 - 渐进式加载引擎。"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from .parser import FrontmatterParser, MarkdownLinkExtractor
from .types import (
    LoadLevel,
    Skill,
    SkillMetadata,
    SkillReference,
)

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class SkillLoader:
    """Skill 渐进式加载器。

    实现三层加载机制：
    - L1: 只加载 name + description (~100 token)
    - L2: 按需加载 SKILL.md 正文 (<5k token)
    - L3: 按需加载 references/ 和 scripts/
    """

    # 搜索路径列表
    DEFAULT_SEARCH_PATHS: list[str] = [
        "skills",  # 项目本地
        ".pi/skills",
        ".agents/skills",
    ]

    def __init__(self, search_paths: list[str] | None = None):
        """初始化加载器。

        Args:
            search_paths: 额外的搜索路径列表
        """
        self._search_paths = search_paths or self.DEFAULT_SEARCH_PATHS.copy()
        self._cache: dict[str, Skill] = {}  # name → Skill
        self._metadata_cache: dict[str, SkillMetadata] = {}  # name → metadata
        self._discovered = False

    def add_search_path(self, path: str | Path) -> None:
        """添加搜索路径。

        Args:
            path: 搜索路径
        """
        self._search_paths.append(str(path))
        self._discovered = False  # 需要重新发现

    def discover(self, root_dir: Path) -> list[SkillMetadata]:
        """发现所有可用的 Skills (L1 加载)。

        Args:
            root_dir: 项目根目录

        Returns:
            所有发现的 Skill 元数据列表
        """
        if self._discovered and self._metadata_cache:
            return list(self._metadata_cache.values())

        discovered: list[SkillMetadata] = []

        for search_path in self._search_paths:
            skill_dir = root_dir / search_path
            if not skill_dir.exists():
                continue

            logger.debug(f"扫描 Skill 目录: {skill_dir}")
            discovered.extend(self._scan_directory(skill_dir))

        self._discovered = True
        return discovered

    def _scan_directory(self, directory: Path) -> list[SkillMetadata]:
        """递归扫描目录发现 Skills。

        Args:
            directory: 要扫描的目录

        Returns:
            发现的 Skill 元数据列表
        """
        metadata_list: list[SkillMetadata] = []

        for item in directory.iterdir():
            if item.is_dir():
                skill_md = item / "SKILL.md"
                if skill_md.exists():
                    # 发现 Skill 目录
                    metadata = self._load_metadata(skill_md)
                    if metadata:
                        metadata_list.append(metadata)
                else:
                    # 递归扫描子目录
                    metadata_list.extend(self._scan_directory(item))
            elif item.is_file() and item.suffix == ".md":
                # 根目录的 .md 文件也可能被发现 (某些规范)
                metadata = self._load_metadata(item)
                if metadata and metadata.description:
                    metadata_list.append(metadata)

        return metadata_list

    def _load_metadata(self, skill_md: Path) -> SkillMetadata | None:
        """加载单个 Skill 的元数据 (L1)。

        Args:
            skill_md: SKILL.md 文件路径

        Returns:
            Skill 元数据，解析失败返回 None
        """
        try:
            frontmatter, _ = FrontmatterParser.parse_file(skill_md)

            metadata = SkillMetadata(
                name=frontmatter["name"],
                description=frontmatter["description"],
                version=frontmatter.get("version", "1.0"),
                category=frontmatter.get("category", "general"),
                timeout=frontmatter.get("timeout", 30000),
                allowed_tools=frontmatter.get("allowed_tools"),
                disable_auto_discovery=frontmatter.get("disable_auto_discovery", False),
                file_path=skill_md,
                base_dir=skill_md.parent,
            )

            # 缓存
            self._metadata_cache[metadata.name] = metadata
            logger.debug(f"发现 Skill: {metadata.name}")

            return metadata

        except (ValueError, Exception) as e:
            logger.warning(f"解析 SKILL.md 失败 {skill_md}: {e}")
            return None

    def load_skill(
        self,
        skill_name: str,
        level: LoadLevel = LoadLevel.CONTENT,
    ) -> Skill | None:
        """按需加载 Skill (L2/L3)。

        Args:
            skill_name: Skill 名称
            level: 加载层级

        Returns:
            完整 Skill 结构
        """
        # 检查缓存
        if skill_name in self._cache:
            skill = self._cache[skill_name]
            # 如果缓存是 L1，需要升级
            if level == LoadLevel.FULL and not skill.references:
                self._load_full(skill)
            return skill

        # 从 metadata 缓存构建
        if skill_name not in self._metadata_cache:
            logger.warning(f"Skill 未发现: {skill_name}")
            return None

        metadata = self._metadata_cache[skill_name]
        if not metadata.file_path:
            return None

        skill = Skill(metadata=metadata)
        self._cache[skill_name] = skill

        if level in (LoadLevel.CONTENT, LoadLevel.FULL):
            self._load_content(skill)

        if level == LoadLevel.FULL:
            self._load_full(skill)

        return skill

    def _load_content(self, skill: Skill) -> None:
        """加载 SKILL.md 正文 (L2)。

        Args:
            skill: Skill 对象
        """
        if not skill.metadata.file_path:
            return

        try:
            _, body = FrontmatterParser.parse_file(skill.metadata.file_path)
            skill.body = body
            logger.debug(f"加载 Skill 内容: {skill.metadata.name} ({len(body)} chars)")
        except Exception as e:
            logger.error(f"加载 Skill 正文失败: {skill.metadata.name}: {e}")

    def _load_full(self, skill: Skill) -> None:
        """加载 references 和 scripts (L3)。

        Args:
            skill: Skill 对象
        """
        if not skill.metadata.base_dir:
            return

        base_dir = skill.metadata.base_dir

        # 扫描 references/ 目录
        refs_dir = base_dir / "references"
        if refs_dir.exists():
            for ref_file in refs_dir.glob("*.md"):
                ref_name = ref_file.stem  # xxx.md -> xxx
                skill.references[ref_name] = SkillReference(
                    name=ref_name,
                    path=ref_file,
                )
                logger.debug(f"发现参考文档: {skill.metadata.name}/{ref_name}")

        # 扫描 scripts/ 目录
        scripts_dir = base_dir / "scripts"
        if scripts_dir.exists():
            for script_file in scripts_dir.iterdir():
                if script_file.is_file():
                    skill.scripts[script_file.name] = script_file
                    logger.debug(f"发现脚本: {skill.metadata.name}/{script_file.name}")

    def get_skill_for_system_prompt(self) -> str:
        """生成系统提示词中的可用 Skills XML。

        Returns:
            XML 格式的 Skills 列表
        """
        if not self._discovered:
            return ""

        lines = [
            "",
            "The following skills provide specialized instructions for specific tasks.",
            "Use the read tool to load a skill's file when the task matches its description.",
            "",
            "<available_skills>",
        ]

        for metadata in self._metadata_cache.values():
            if not metadata.disable_auto_discovery:
                lines.append(metadata.to_system_prompt_xml())

        lines.append("</available_skills>")
        return "\n".join(lines)

    def preload(self, root_dir: Path) -> int:
        """预加载所有 Skills (发现 + L1)。

        Args:
            root_dir: 项目根目录

        Returns:
            发现的 Skills 数量
        """
        self.discover(root_dir)
        return len(self._metadata_cache)

    def get_all_metadata(self) -> list[SkillMetadata]:
        """获取所有 Skills 的元数据。"""
        return list(self._metadata_cache.values())

    def get_by_category(self, category: str) -> list[SkillMetadata]:
        """按分类获取 Skills。"""
        return [
            m for m in self._metadata_cache.values()
            if m.category == category
        ]
