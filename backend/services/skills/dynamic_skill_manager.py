"""动态 Skill 管理器 - 支持运行时热更新。

功能：
- 动态注册/注销 Skills
- Skill 版本管理
- 热更新（无需重启）
- Skill 依赖解析
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any
from dataclasses import dataclass, field
from threading import Lock

logger = logging.getLogger(__name__)


@dataclass
class SkillVersion:
    """Skill 版本信息。"""
    version: str
    registered_at: float
    checksum: str
    metadata: dict[str, Any]


@dataclass
class DynamicSkill:
    """动态注册 Skill 的完整信息。"""
    name: str
    description: str
    body: str
    version: str = "1.0.0"
    category: str = "dynamic"
    timeout: int = 30000
    dependencies: list[str] = field(default_factory=list)
    versions: dict[str, SkillVersion] = field(default_factory=dict)
    enabled: bool = True
    tags: list[str] = field(default_factory=list)

    def to_metadata(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "category": self.category,
            "timeout": self.timeout,
            "dependencies": self.dependencies,
            "enabled": self.enabled,
            "tags": self.tags,
            "versions": list(self.versions.keys()),
        }


class DynamicSkillManager:
    """动态 Skill 管理器。

    支持：
    - 动态注册新 Skill
    - 热更新现有 Skill
    - 版本历史管理
    - 依赖解析
    - Skill 启用/禁用
    """

    def __init__(self):
        self._skills: dict[str, DynamicSkill] = {}
        self._lock = Lock()
        self._update_callbacks: list[callable] = []

    def register(
        self,
        name: str,
        description: str,
        body: str,
        version: str = "1.0.0",
        category: str = "dynamic",
        dependencies: list[str] | None = None,
        tags: list[str] | None = None,
    ) -> DynamicSkill:
        """注册新的动态 Skill。

        Args:
            name: Skill 名称
            description: Skill 描述
            body: SKILL.md 正文内容
            version: 版本号 (默认 1.0.0)
            category: 分类
            dependencies: 依赖的其他 Skills
            tags: 标签

        Returns:
            注册的 DynamicSkill 对象
        """
        with self._lock:
            now = time.time()

            if name in self._skills:
                return self.update(name, description, body, version)

            skill = DynamicSkill(
                name=name,
                description=description,
                body=body,
                version=version,
                category=category,
                dependencies=dependencies or [],
                tags=tags or [],
            )
            skill.versions[version] = SkillVersion(
                version=version,
                registered_at=now,
                checksum=self._compute_checksum(body),
                metadata={},
            )

            self._skills[name] = skill
            self._notify_update("register", skill)

            logger.info(f"[DynamicSkillManager] 注册 Skill: {name} v{version}")
            return skill

    def update(
        self,
        name: str,
        description: str | None = None,
        body: str | None = None,
        version: str | None = None,
        category: str | None = None,
    ) -> DynamicSkill:
        """更新已注册的 Skill（热更新）。

        Args:
            name: Skill 名称
            description: 新描述
            body: 新正文内容
            version: 新版本号

        Returns:
            更新后的 DynamicSkill
        """
        with self._lock:
            if name not in self._skills:
                raise ValueError(f"Skill 未注册: {name}")

            skill = self._skills[name]
            now = time.time()

            if description is not None:
                skill.description = description
            if category is not None:
                skill.category = category
            if body is not None:
                skill.body = body

            if version is not None and version != skill.version:
                old_version = skill.version
                skill.version = version
                skill.versions[version] = SkillVersion(
                    version=version,
                    registered_at=now,
                    checksum=self._compute_checksum(body) if body else "",
                    metadata={"previous_version": old_version},
                )

            self._notify_update("update", skill)
            logger.info(f"[DynamicSkillManager] 更新 Skill: {name} v{skill.version}")
            return skill

    def unregister(self, name: str) -> bool:
        """注销 Skill。

        Args:
            name: Skill 名称

        Returns:
            是否成功注销
        """
        with self._lock:
            if name not in self._skills:
                return False

            skill = self._skills.pop(name)
            self._notify_update("unregister", skill)
            logger.info(f"[DynamicSkillManager] 注销 Skill: {name}")
            return True

    def enable(self, name: str) -> bool:
        """启用 Skill。"""
        with self._lock:
            if name not in self._skills:
                return False
            self._skills[name].enabled = True
            self._notify_update("enable", self._skills[name])
            return True

    def disable(self, name: str) -> bool:
        """禁用 Skill。"""
        with self._lock:
            if name not in self._skills:
                return False
            self._skills[name].enabled = False
            self._notify_update("disable", self._skills[name])
            return False

    def get(self, name: str) -> DynamicSkill | None:
        """获取 Skill 信息。"""
        with self._lock:
            return self._skills.get(name)

    def get_all(self, enabled_only: bool = True) -> list[DynamicSkill]:
        """获取所有注册的 Skills。"""
        with self._lock:
            skills = list(self._skills.values())
            if enabled_only:
                skills = [s for s in skills if s.enabled]
            return skills

    def list_names(self, enabled_only: bool = True) -> list[str]:
        """列出所有 Skill 名称。"""
        with self._lock:
            skills = self._skills.values()
            if enabled_only:
                skills = [s for s in skills if s.enabled]
            return [s.name for s in skills]

    def resolve_dependencies(self, name: str) -> list[str]:
        """解析 Skill 的依赖链。

        Args:
            name: Skill 名称

        Returns:
            依赖的 Skill 名称列表（去重）
        """
        with self._lock:
            if name not in self._skills:
                return []

            deps = set()
            self._resolve_recursive(name, deps)
            deps.discard(name)
            return list(deps)

    def _resolve_recursive(self, name: str, deps: set[str]) -> None:
        """递归解析依赖。"""
        if name not in self._skills:
            return
        skill = self._skills[name]
        for dep in skill.dependencies:
            deps.add(dep)
            self._resolve_recursive(dep, deps)

    def get_version_history(self, name: str) -> list[dict[str, Any]]:
        """获取 Skill 的版本历史。"""
        with self._lock:
            if name not in self._skills:
                return []
            skill = self._skills[name]
            return [
                {
                    "version": v.version,
                    "registered_at": v.registered_at,
                    "checksum": v.checksum,
                }
                for v in sorted(skill.versions.values(), key=lambda x: x.registered_at)
            ]

    def rollback(self, name: str, version: str) -> bool:
        """回滚到指定版本。

        Args:
            name: Skill 名称
            version: 目标版本

        Returns:
            是否成功回滚
        """
        with self._lock:
            if name not in self._skills:
                return False

            skill = self._skills[name]
            if version not in skill.versions:
                logger.warning(f"版本不存在: {name}@{version}")
                return False

            target_version = skill.versions[version]
            skill.version = version
            self._notify_update("rollback", skill)
            logger.info(f"[DynamicSkillManager] 回滚 Skill: {name} → v{version}")
            return True

    def export(self, name: str) -> dict[str, Any]:
        """导出 Skill 配置。"""
        with self._lock:
            if name not in self._skills:
                raise ValueError(f"Skill 未注册: {name}")
            skill = self._skills[name]
            return {
                "name": skill.name,
                "description": skill.description,
                "body": skill.body,
                "version": skill.version,
                "category": skill.category,
                "dependencies": skill.dependencies,
                "tags": skill.tags,
            }

    def import_skill(self, config: dict[str, Any]) -> DynamicSkill:
        """导入 Skill 配置。"""
        return self.register(
            name=config["name"],
            description=config["description"],
            body=config["body"],
            version=config.get("version", "1.0.0"),
            category=config.get("category", "dynamic"),
            dependencies=config.get("dependencies"),
            tags=config.get("tags"),
        )

    def register_update_callback(self, callback: callable) -> None:
        """注册更新回调。"""
        self._update_callbacks.append(callback)

    def _notify_update(self, event: str, skill: DynamicSkill) -> None:
        """通知更新事件。"""
        for callback in self._update_callbacks:
            try:
                callback(event, skill)
            except Exception as e:
                logger.error(f"更新回调失败: {e}")

    @staticmethod
    def _compute_checksum(content: str) -> str:
        """计算内容校验和。"""
        import hashlib
        return hashlib.md5(content.encode()).hexdigest()[:12]

    def get_statistics(self) -> dict[str, Any]:
        """获取统计信息。"""
        with self._lock:
            enabled = sum(1 for s in self._skills.values() if s.enabled)
            disabled = len(self._skills) - enabled

            categories: dict[str, int] = {}
            for skill in self._skills.values():
                categories[skill.category] = categories.get(skill.category, 0) + 1

            return {
                "total": len(self._skills),
                "enabled": enabled,
                "disabled": disabled,
                "by_category": categories,
                "callbacks_registered": len(self._update_callbacks),
            }


# 单例
_dynamic_skill_manager: DynamicSkillManager | None = None


def get_dynamic_skill_manager() -> DynamicSkillManager:
    """获取动态 Skill 管理器单例。"""
    global _dynamic_skill_manager
    if _dynamic_skill_manager is None:
        _dynamic_skill_manager = DynamicSkillManager()
    return _dynamic_skill_manager
