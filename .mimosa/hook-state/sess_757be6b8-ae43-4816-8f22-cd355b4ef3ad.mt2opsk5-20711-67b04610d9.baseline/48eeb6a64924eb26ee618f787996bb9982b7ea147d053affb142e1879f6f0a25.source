"""采样适配器注册表 — 单例模式"""
from __future__ import annotations

from typing import Dict, Optional
from backend.services.sampling.adapters.base import GEOSamplingAdapter, SamplingCapabilities


class GEOSamplingAdapterRegistry:
    """适配器注册表 — 设计 8.1"""

    _instance: Optional["GEOSamplingAdapterRegistry"] = None
    _adapters: Dict[str, GEOSamplingAdapter]

    def __new__(cls) -> "GEOSamplingAdapterRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._adapters = {}
        return cls._instance

    def register(self, source_type: str, adapter: GEOSamplingAdapter) -> None:
        """注册适配器"""
        if source_type in self._adapters:
            raise ValueError(f"Adapter already registered for source_type: {source_type}")
        self._adapters[source_type] = adapter

    def get(self, source_type: str) -> Optional[GEOSamplingAdapter]:
        """获取适配器"""
        return self._adapters.get(source_type)

    def list_available(self) -> list[dict]:
        """列出所有已注册适配器及其能力"""
        return [
            {"source_type": st, "capabilities": adapter.capabilities()}
            for st, adapter in self._adapters.items()
        ]

    def unregister(self, source_type: str) -> None:
        """注销适配器"""
        self._adapters.pop(source_type, None)

    def __contains__(self, source_type: str) -> bool:
        return source_type in self._adapters


# 全局单例
registry = GEOSamplingAdapterRegistry()