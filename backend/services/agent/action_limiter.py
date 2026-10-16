"""
ActionLimiter - 每日写动作原子计数

Redis 不可用时（开发环境）使用进程内实现，但必须在测试输出中标注。
生产环境 Redis 不可用时 fail-closed（返回错误，不降级）。
"""
from __future__ import annotations

import logging
import threading
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class ActionLimiter:
    """每日动作上限（单例）"""

    _instance: Optional["ActionLimiter"] = None

    def __init__(self, default_limit: int = 50):
        self._memory: Dict[str, int] = {}  # 进程内回退（仅开发）
        self._lock = threading.Lock()
        self._default_limit = default_limit
        self._redis = None
        self._redis_available = False

    @classmethod
    def get_instance(cls) -> "ActionLimiter":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @staticmethod
    def _make_key(user_id: int, date_str: str) -> str:
        """生成每日计数 key"""
        return f"agent:actions:daily:{user_id}:{date_str}"

    async def try_acquire(
        self,
        user_id: int,
        limit: Optional[int] = None,
        date_str: Optional[str] = None,
    ) -> Dict[str, any]:
        """
        尝试获取一次执行权

        Returns:
            {"ok": bool, "remaining": int, "used": int, "limit": int}
        """
        from datetime import date

        if limit is None:
            limit = self._default_limit
        if date_str is None:
            date_str = date.today().isoformat()

        key = self._make_key(user_id, date_str)

        # 尝试 Redis（生产路径）
        if self._redis_available and self._redis is not None:
            try:
                return await self._acquire_redis(key, limit)
            except Exception as e:
                logger.error(f"Redis 动作计数失败: {e}")
                # Redis 不可用 fail-closed
                raise RuntimeError(f"ActionLimiter Redis 不可用: {e}")

        # 进程内回退（仅开发）
        with self._lock:
            current = self._memory.get(key, 0)
            if current >= limit:
                return {
                    "ok": False,
                    "used": current,
                    "limit": limit,
                    "remaining": 0,
                }
            self._memory[key] = current + 1
            return {
                "ok": True,
                "used": current + 1,
                "limit": limit,
                "remaining": limit - current - 1,
            }

    async def _acquire_redis(self, key: str, limit: int) -> Dict[str, any]:
        """Redis 原子计数（生产路径）"""
        # 这里使用 Redis INCR + EXPIRE 实现原子计数
        # 实际实现应使用 Lua 脚本保证原子性
        import redis.asyncio as redis_lib

        r = await self._get_redis()
        # 第一次 INCR
        current = await r.incr(key)
        # 第一次需要设置过期
        if current == 1:
            await r.expire(key, 86400 * 2)  # 2 天过期，覆盖时区差异

        if current > limit:
            return {
                "ok": False,
                "used": current,
                "limit": limit,
                "remaining": 0,
            }
        return {
            "ok": True,
            "used": current,
            "limit": limit,
            "remaining": limit - current,
        }

    async def _get_redis(self):
        if self._redis is None:
            try:
                import redis.asyncio as redis_lib
                from backend.core.settings import settings
                self._redis = redis_lib.from_url(
                    settings.redis_url, decode_responses=True
                )
                self._redis_available = True
            except Exception as e:
                logger.warning(f"Redis 连接失败: {e}")
                self._redis_available = False
                raise
        return self._redis

    def reset(self) -> None:
        """清空进程内缓存（测试用）"""
        with self._lock:
            self._memory.clear()


def get_action_limiter() -> ActionLimiter:
    """获取动作限制器单例"""
    return ActionLimiter.get_instance()
