#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Redis 配额引擎

提供基于 Redis 的原子性配额检查和扣减
"""

import os
import sys
from typing import Optional, Dict, Any
from datetime import date

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redis.asyncio as redis


class QuotaEngine:
    """Redis 配额引擎 - 原子性检查和扣减"""

    PLAN_LIMITS = {
        "free": {
            "keyword_analysis": 5,
            "ai_generation": 1,
            "content_optimize": 10,
        },
        "pro": {
            "keyword_analysis": -1,
            "ai_generation": 100,
            "content_optimize": -1,
        },
        "agency": {
            "keyword_analysis": -1,
            "ai_generation": -1,
            "content_optimize": -1,
        },
        "enterprise": {
            "keyword_analysis": -1,
            "ai_generation": -1,
            "content_optimize": -1,
        },
    }

    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._redis: Optional[redis.Redis] = None

    async def _get_redis(self) -> redis.Redis:
        if self._redis is None:
            self._redis = redis.from_url(self.redis_url, decode_responses=True)
        return self._redis

    def _monthly_key(self, org_id: int, feature: str) -> str:
        return f"quota:{org_id}:{feature}:{date.today().strftime('%Y-%m')}"

    async def _get_quota_limit(self, org_id: int, plan: str, feature: str) -> int:
        limits = self.PLAN_LIMITS.get(plan, {}).get(feature, 0)
        return 999999999 if limits == -1 else limits

    async def check_and_decrement(
        self, org_id: int, plan: str, feature: str, amount: int = 1
    ) -> tuple[bool, int, Dict[str, Any]]:
        """
        原子性检查并扣减配额

        Returns:
            (成功, 剩余配额, 配额信息)
        """
        r = await self._get_redis()
        key = self._monthly_key(org_id, feature)
        limit = await self._get_quota_limit(org_id, plan, feature)

        if limit == 0:
            return False, 0, {"limit": 0, "used": 0, "remaining": 0}

        lua_script = """
        local key = KEYS[1]
        local limit = tonumber(ARGV[1])
        local decrement = tonumber(ARGV[2])
        local ttl = tonumber(ARGV[3])

        local current = tonumber(redis.call('GET', key)) or 0

        if limit > 0 and current + decrement > limit then
            return {0, limit - current, current}
        end

        local new_val = redis.call('INCRBY', key, decrement)
        if ttl > 0 then
            redis.call('EXPIRE', key, ttl)
        end

        return {1, limit - new_val, new_val}
        """

        ttl = 35 * 24 * 60 * 60
        result = await r.eval(lua_script, 1, key, limit, amount, ttl)
        success = bool(result[0])
        remaining = int(result[1])
        used = int(result[2])

        return success, remaining, {
            "limit": limit,
            "used": used,
            "remaining": remaining,
            "reset_at": self._get_reset_date().isoformat(),
        }

    async def get_usage(self, org_id: int, plan: str, feature: str) -> Dict[str, Any]:
        """获取当前配额使用情况"""
        r = await self._get_redis()
        key = self._monthly_key(org_id, feature)
        current = await r.get(key)
        limit = await self._get_quota_limit(org_id, plan, feature)

        return {
            "feature": feature,
            "used": int(current) if current else 0,
            "limit": limit,
            "remaining": limit - (int(current) if current else 0),
            "reset_at": self._get_reset_date().isoformat(),
            "is_unlimited": limit == 999999999,
        }

    def _get_reset_date(self) -> date:
        year, month = date.today().year, date.today().month
        if month == 12:
            return date(year + 1, 1, 1)
        return date(year, month + 1, 1)

    async def reset(self, org_id: int, feature: str) -> None:
        """重置配额（管理员用）"""
        r = await self._get_redis()
        key = self._monthly_key(org_id, feature)
        await r.delete(key)

    async def close(self) -> None:
        if self._redis:
            await self._redis.close()
            self._redis = None


_quota_engine: Optional[QuotaEngine] = None


def get_quota_engine() -> QuotaEngine:
    global _quota_engine
    if _quota_engine is None:
        _quota_engine = QuotaEngine()
    return _quota_engine
