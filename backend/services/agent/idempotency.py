"""
IdempotencyCache - 幂等键缓存

- 同一 user_id + tool_id + confirmation_id + idempotency_key 重复提交 → 返回首次结果
- 跨用户、跨工具、跨 confirmation 复用同名键必须拒绝
- 支持按 TTL 过期清理
- 进程内内存实现（开发/单进程）
"""
from __future__ import annotations

import hashlib
import time
import threading
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class IdempotencyCache:
    """幂等键缓存（单例）"""

    _instance: Optional["IdempotencyCache"] = None

    def __init__(self, default_ttl_seconds: int = 86400):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._default_ttl = default_ttl_seconds

    @classmethod
    def get_instance(cls) -> "IdempotencyCache":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @staticmethod
    def hash_key(
        user_id: int,
        tool_id: str,
        idempotency_key: str,
    ) -> str:
        """
        生成幂等键的哈希

        Args:
            user_id: 用户 ID
            tool_id: 工具 ID
            idempotency_key: 客户端幂等键

        Returns:
            SHA-256 哈希字符串
        """
        # 哈希不含 confirmation_id（这样跨 confirmation 同 key 会命中同一 cache entry）
        # 跨 confirmation 拒绝通过 cache.get 时的元数据校验实现
        raw = f"{user_id}:{tool_id}:{idempotency_key}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(
        self,
        hash_value: str,
        *,
        user_id: Optional[int] = None,
        tool_id: Optional[str] = None,
        confirmation_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        获取缓存结果

        跨用户、跨工具、跨 confirmation 的同名键必须拒绝（即返回 None，不复用）。

        语义说明：
        - 同 user_id + tool_id + confirmation_id + 幂等键 → 返回缓存
        - 跨 confirmation_id + 同 key → 视为跨键复用，返回 None
        - 跨 user_id / tool_id + 同 key → 视为跨键复用，返回 None

        调用方应使用 `check_cross_key` 区分"不存在"和"跨键拒绝"两种 None 情况。

        Args:
            hash_value: 哈希值
            user_id: 当前用户 ID（校验归属）
            tool_id: 当前工具 ID（校验工具）
            confirmation_id: 当前 confirmation ID（校验绑定）

        Returns:
            缓存的结果数据（包含 result, status, created_at），或 None
        """
        with self._lock:
            entry = self._cache.get(hash_value)
            if not entry:
                return None

            # 检查是否过期
            if time.time() - entry.get("created_at", 0) > self._default_ttl:
                del self._cache[hash_value]
                return None

            # 元数据校验：跨用户/跨工具/跨 confirmation 必须拒绝
            if user_id is not None and entry.get("user_id") != user_id:
                logger.warning(
                    f"幂等键 user_id 不匹配: 期望 {entry.get('user_id')}, 实际 {user_id}"
                )
                return None

            if tool_id is not None and entry.get("tool_id") != tool_id:
                logger.warning(
                    f"幂等键 tool_id 不匹配: 期望 {entry.get('tool_id')}, 实际 {tool_id}"
                )
                return None

            if confirmation_id is not None and entry.get("confirmation_id") != confirmation_id:
                # 跨 confirmation_id 同名键：架构 5.1 要求拒绝
                logger.warning(
                    f"幂等键 confirmation_id 不匹配（跨键复用）: "
                    f"缓存 {entry.get('confirmation_id')}, 请求 {confirmation_id}"
                )
                return None

            return entry

    def exists_raw(self, hash_value: str) -> bool:
        """
        仅检查 hash 是否存在（不校验元数据）

        用于配合 get() 区分"不存在"和"跨键拒绝"两种 None 情况。
        """
        with self._lock:
            return hash_value in self._cache

    def get_metadata(self, hash_value: str) -> Optional[Dict[str, Any]]:
        """
        仅获取缓存元数据（用于跨键诊断，不返回 result）

        与 get 不同：始终返回 entry（如果存在且未过期），不校验 user_id / tool_id / confirmation_id。
        """
        with self._lock:
            entry = self._cache.get(hash_value)
            if not entry:
                return None
            if time.time() - entry.get("created_at", 0) > self._default_ttl:
                return None
            # 返回元数据副本
            return {
                "user_id": entry.get("user_id"),
                "tool_id": entry.get("tool_id"),
                "confirmation_id": entry.get("confirmation_id"),
                "status": entry.get("status"),
            }

    def set(
        self,
        hash_value: str,
        result: Any,
        status: str = "success",
        *,
        user_id: Optional[int] = None,
        tool_id: Optional[str] = None,
        confirmation_id: Optional[str] = None,
    ) -> None:
        """
        缓存结果（同时记录元数据用于跨键校验）

        Args:
            hash_value: 哈希值
            result: 结果数据
            status: 状态（success/failed）
            user_id: 关联用户 ID
            tool_id: 关联工具 ID
            confirmation_id: 关联 confirmation ID
        """
        with self._lock:
            self._cache[hash_value] = {
                "result": result,
                "status": status,
                "created_at": time.time(),
                "user_id": user_id,
                "tool_id": tool_id,
                "confirmation_id": confirmation_id,
            }

    def exists(
        self,
        hash_value: str,
        *,
        user_id: Optional[int] = None,
        tool_id: Optional[str] = None,
        confirmation_id: Optional[str] = None,
    ) -> bool:
        """检查幂等键是否已存在（同时校验元数据）"""
        return self.get(
            hash_value,
            user_id=user_id,
            tool_id=tool_id,
            confirmation_id=confirmation_id,
        ) is not None

    def clear(self) -> None:
        """清空缓存（测试用）"""
        with self._lock:
            self._cache.clear()

    def clear_entry(self, hash_value: str) -> None:
        """清空单条缓存项"""
        with self._lock:
            self._cache.pop(hash_value, None)

    def stats(self) -> Dict[str, int]:
        """统计信息"""
        with self._lock:
            now = time.time()
            active = sum(
                1 for e in self._cache.values()
                if now - e.get("created_at", 0) <= self._default_ttl
            )
            return {
                "total": len(self._cache),
                "active": active,
                "expired": len(self._cache) - active,
            }


def get_idempotency_cache() -> IdempotencyCache:
    """获取幂等键缓存单例"""
    return IdempotencyCache.get_instance()
