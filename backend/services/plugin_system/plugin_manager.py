#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
插件市场基础设施（实验 / 规划中 — AG-GAP-012）

仅有进程内注册表与 Manifest 骨架，**未**提供商店前端、持久化安装、
沙箱隔离落地或对外「插件市场上线」能力。请勿在 README/定价中宣称已交付。
"""

import os
import sys
import json
import hashlib
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)


class PluginCapability(str, Enum):
    READ_KEYWORDS = "read:keywords"
    WRITE_CONTENT = "write:content"
    READ_SEO = "read:seo"
    WRITE_SEO = "write:seo"
    API_EXTERNAL = "api:external"


@dataclass
class PluginManifest:
    id: str
    name: str
    version: str
    author: str
    description: str
    permissions: List[str]
    capabilities: List[str]
    entry_point: str
    icon: Optional[str] = None
    homepage: Optional[str] = None
    license: str = "MIT"

    @classmethod
    def from_dict(cls, data: Dict) -> "PluginManifest":
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            version=data.get("version", "1.0.0"),
            author=data.get("author", ""),
            description=data.get("description", ""),
            permissions=data.get("permissions", []),
            capabilities=data.get("capabilities", []),
            entry_point=data.get("entry_point", ""),
            icon=data.get("icon"),
            homepage=data.get("homepage"),
            license=data.get("license", "MIT"),
        )

    def to_dict(self) -> Dict:
        return asdict(self)


class PluginRegistry:
    """插件注册表"""

    def __init__(self):
        self._plugins: Dict[str, PluginManifest] = {}
        self._installs: Dict[str, List[int]] = {}

    def register(self, manifest: PluginManifest) -> None:
        self._plugins[manifest.id] = manifest

    def get(self, plugin_id: str) -> Optional[PluginManifest]:
        return self._plugins.get(plugin_id)

    def list_all(self) -> List[PluginManifest]:
        return list(self._plugins.values())

    def verify_manifest(self, data: Dict) -> tuple[bool, Optional[str]]:
        required = ["id", "name", "version", "author", "capabilities", "entry_point"]
        for field in required:
            if field not in data:
                return False, f"Missing required field: {field}"

        if not isinstance(data.get("capabilities", []), list):
            return False, "capabilities must be an array"

        return True, None

    def install(self, org_id: int, manifest: PluginManifest) -> bool:
        if manifest.id not in self._plugins:
            return False

        if org_id not in self._installs:
            self._installs[org_id] = []
        if manifest.id not in self._installs[org_id]:
            self._installs[org_id].append(manifest.id)
        return True

    def uninstall(self, org_id: int, plugin_id: str) -> bool:
        if org_id in self._installs and plugin_id in self._installs[org_id]:
            self._installs[org_id].remove(plugin_id)
            return True
        return False

    def get_installed(self, org_id: int) -> List[PluginManifest]:
        if org_id not in self._installs:
            return []
        return [self._plugins[pid] for pid in self._installs[org_id] if pid in self._plugins]


class PluginSandbox:
    """插件沙箱隔离执行"""

    def __init__(self):
        self._execution_limits = {
            "max_cpu_time": 5.0,
            "max_memory_mb": 128,
            "max_network_requests": 10,
        }

    def validate_permissions(self, manifest: PluginManifest, requested: List[str]) -> tuple[bool, Optional[str]]:
        for perm in requested:
            if perm not in manifest.permissions:
                return False, f"Permission denied: {perm}"
        return True, None

    async def execute(
        self,
        plugin: PluginManifest,
        action: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        if action not in plugin.capabilities:
            return {"error": f"Action '{action}' not allowed"}

        if action not in plugin.permissions and action not in plugin.capabilities:
            return {"error": f"Permission denied for action: {action}"}

        return {
            "success": True,
            "plugin_id": plugin.id,
            "action": action,
            "result": f"Plugin {plugin.name} executed {action}",
        }


_registry = PluginRegistry()
_sandbox = PluginSandbox()


def get_plugin_registry() -> PluginRegistry:
    return _registry


def get_plugin_sandbox() -> PluginSandbox:
    return _sandbox
