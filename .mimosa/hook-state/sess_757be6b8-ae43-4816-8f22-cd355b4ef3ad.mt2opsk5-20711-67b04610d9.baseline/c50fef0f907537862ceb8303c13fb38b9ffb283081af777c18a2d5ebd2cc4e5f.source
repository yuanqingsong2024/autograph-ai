"""可信 GEO 闭环 API 的临时服务存储。

真实 repository/service 完成前，使用进程内存储提供稳定的路由契约和状态迁移。
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)  # noqa: MUTABLE_OK
class GeoPromotionStore:
    """为 API 桩提供用户隔离的临时资源存储。"""

    records: dict[str, dict[int, dict[str, Any]]] = field(default_factory=dict)
    counters: dict[str, int] = field(default_factory=dict)
    idempotency: dict[tuple[int, str], tuple[str, int, dict[str, Any]]] = field(default_factory=dict)

    def create(self, kind: str, user_id: int, **fields: Any) -> dict[str, Any]:
        """创建一条带有用户归属和时间戳的记录。"""
        record_id = self.counters.get(kind, 0) + 1
        self.counters[kind] = record_id
        record = {
            "id": record_id,
            "user_id": user_id,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "version": 1,
            **fields,
        }
        self.records.setdefault(kind, {})[record_id] = record
        return deepcopy(record)

    def get(self, kind: str, record_id: int, user_id: int) -> dict[str, Any] | None:
        """按资源 ID 和用户 ID 获取记录，避免资源枚举。"""
        record = self.records.get(kind, {}).get(record_id)
        if record is None or record["user_id"] != user_id:
            return None
        return deepcopy(record)

    def list(self, kind: str, user_id: int, *, limit: int, offset: int, **filters: Any) -> tuple[list[dict[str, Any]], int]:
        """按用户隔离并分页返回记录。"""
        records = [
            record
            for record in self.records.get(kind, {}).values()
            if record["user_id"] == user_id
            and all(value is None or record.get(key) == value for key, value in filters.items())
        ]
        records.sort(key=lambda item: item["id"], reverse=True)
        total = len(records)
        return deepcopy(records[offset : offset + limit]), total

    def update(self, kind: str, record_id: int, user_id: int, **fields: Any) -> dict[str, Any] | None:
        """更新可变记录并递增资源版本。"""
        record = self.records.get(kind, {}).get(record_id)
        if record is None or record["user_id"] != user_id:
            return None
        record.update(fields)
        record["version"] += 1
        record["updated_at"] = datetime.now(timezone.utc)
        return deepcopy(record)


store = GeoPromotionStore()
