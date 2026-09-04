"""Skills 系统类型定义。"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class LoadLevel(Enum):
    """Skill 加载层级。"""

    METADATA = "metadata"  # L1: name + description
    CONTENT = "content"  # L2: SKILL.md body
    FULL = "full"  # L3: references + scripts


@dataclass
class SkillMetadata:
    """Skill 元数据 (L1)。"""

    name: str
    description: str
    version: str = "1.0"
    category: str = "general"
    timeout: int = 30000  # ms
    allowed_tools: list[str] | None = None
    disable_auto_discovery: bool = False
    file_path: Path | None = None
    base_dir: Path | None = None

    def to_system_prompt_xml(self) -> str:
        """转换为系统提示词 XML 格式。"""
        location = str(self.file_path) if self.file_path else ""
        return f"""<skill>
    <name>{self.name}</name>
    <description>{self.description}</description>
    <location>{location}</location>
</skill>"""


@dataclass
class SkillReference:
    """Skill 参考文档。"""

    name: str
    path: Path
    content: str | None = None


@dataclass
class Skill:
    """完整 Skill 结构。"""

    metadata: SkillMetadata
    body: str = ""  # SKILL.md 正文
    references: dict[str, SkillReference] = field(default_factory=dict)
    scripts: dict[str, Path] = field(default_factory=dict)

    def load_reference(self, ref_name: str) -> str | None:
        """按需加载参考文档。"""
        if ref_name in self.references:
            ref = self.references[ref_name]
            if ref.content is None and ref.path.exists():
                ref.content = ref.path.read_text(encoding="utf-8")
            return ref.content
        return None


@dataclass
class SkillExecutionResult:
    """Skill 执行结果。"""

    success: bool
    skill_name: str
    output: Any = None
    error: str | None = None
    tokens_consumed: int = 0
    execution_time_ms: int = 0


@dataclass
class RouteMatch:
    """意图路由匹配结果。"""

    skill: SkillMetadata
    confidence: float
    reason: str
