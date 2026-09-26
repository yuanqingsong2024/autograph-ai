#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
配额引擎（AG-GAP-010）

- REDIS_ENABLE=true：使用 Redis 原子 Lua 扣减（生产推荐，多实例安全）
- REDIS_ENABLE=false：开发回退到进程内内存计数（单进程；不适合多 worker）
- 生产环境且 REDIS_ENABLE=true 但 Redis 不可达：拒绝扣减并给出明确错误
- 超额统一抛出 QuotaExceededError（code=QUOTA_EXCEEDED）供前端识别
"""

from __future__ import annotations

import os
import sys
import logging
from typing import Optional, Dict, Any, Tuple
from datetime import date
from threading import Lock

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

logger = logging.getLogger(__name__)

try:
    import redis.asyncio as redis
except ImportError:  # pragma: no cover
    redis = None  # type: ignore

from backend.core.exceptions import QuotaExceededError, AppException


class QuotaBackendUnavailableError(AppException):
    """配额后端不可用（生产 Redis 必选时）"""

    def __init__(self, message: str = "配额服务不可用：请启用并连接 Redis"):
        super().__init__(message, "QUOTA_BACKEND_UNAVAILABLE", 503)


class QuotaEngine:
    """配额引擎 - Redis 优先，开发可内存回退"""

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

    def __init__(
        self,
        redis_url: Optional[str] = None,
        redis_enabled: Optional[bool] = None,
        environment: Optional[str] = None,
    ):
        self.redis_url = redis_url or os.getenv("REDIS_URL") or self._url_from_env()
        if redis_enabled is None:
            raw = os.getenv("REDIS_ENABLE", os.getenv("REDIS_ENABLED", "false"))
            redis_enabled = str(raw).lower() in ("1", "true", "yes", "on")
        self.redis_enabled = bool(redis_enabled)
        self.environment = (environment or os.getenv("ENVIRONMENT", "development")).lower()
        self._redis = None
        self._memory: Dict[str, int] = {}
        self._memory_lock = Lock()
        self.backend = "redis" if self.redis_enabled else "memory"

    @staticmethod
    def _url_from_env() -> str:
        host = os.getenv("REDIS_HOST", "localhost")
        port = os.getenv("REDIS_PORT", "6379")
        db = os.getenv("REDIS_DB", "0")
        password = os.getenv("REDIS_PASSWORD", "")
        if password:
            return f"redis://:{password}@{host}:{port}/{db}"
        return f"redis://{host}:{port}/{db}"

    async def _get_redis(self):
        if redis is None:
            raise QuotaBackendUnavailableError("redis 包未安装")
        if self._redis is None:
            self._redis = redis.from_url(self.redis_url, decode_responses=True)
        return self._redis

    def _monthly_key(self, org_id: int, feature: str) -> str:
        return f"quota:{org_id}:{feature}:{date.today().strftime('%Y-%m')}"

    async def _get_quota_limit(self, org_id: int, plan: str, feature: str) -> int:
        _ = org_id
        limits = self.PLAN_LIMITS.get(plan, {}).get(feature, 0)
        return 999999999 if limits == -1 else limits

    def _memory_check_and_decrement(
        self, key: str, limit: int, amount: int
    ) -> Tuple[bool, int, int]:
        with self._memory_lock:
            current = self._memory.get(key, 0)
            if limit > 0 and current + amount > limit:
                return False, max(limit - current, 0), current
            new_val = current + amount
            self._memory[key] = new_val
            remaining = limit - new_val if limit > 0 else 999999999
            return True, remaining, new_val

    async def check_and_decrement(
        self, org_id: int, plan: str, feature: str, amount: int = 1
    ) -> Tuple[bool, int, Dict[str, Any]]:
        """
        原子性检查并扣减配额

        Returns:
            (成功, 剩余配额, 配额信息)
        """
        key = self._monthly_key(org_id, feature)
        limit = await self._get_quota_limit(org_id, plan, feature)

        if limit == 0:
            return False, 0, {
                "limit": 0,
                "used": 0,
                "remaining": 0,
                "backend": self.backend,
                "reset_at": self._get_reset_date().isoformat(),
            }

        if not self.redis_enabled:
            success, remaining, used = self._memory_check_and_decrement(key, limit, amount)
            return success, remaining, {
                "limit": limit,
                "used": used,
                "remaining": remaining,
                "backend": "memory",
                "reset_at": self._get_reset_date().isoformat(),
            }

        # Redis 路径
        try:
            r = await self._get_redis()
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
                "backend": "redis",
                "reset_at": self._get_reset_date().isoformat(),
            }
        except Exception as exc:
            logger.error("Redis 配额扣减失败: %s", exc)
            if self.environment == "production":
                raise QuotaBackendUnavailableError(
                    f"生产环境 Redis 不可用，拒绝放行配额检查: {exc}"
                ) from exc
            # 开发：降级内存并告警
            logger.warning("开发环境 Redis 不可达，降级为内存配额回退")
            self.backend = "memory_fallback"
            success, remaining, used = self._memory_check_and_decrement(key, limit, amount)
            return success, remaining, {
                "limit": limit,
                "used": used,
                "remaining": remaining,
                "backend": "memory_fallback",
                "reset_at": self._get_reset_date().isoformat(),
            }

    async def consume_or_raise(
        self, org_id: int, plan: str, feature: str, amount: int = 1
    ) -> Dict[str, Any]:
        """扣减成功返回配额信息；超额抛出 QuotaExceededError(QUOTA_EXCEEDED)。"""
        success, remaining, info = await self.check_and_decrement(
            org_id, plan, feature, amount
        )
        if not success:
            raise QuotaExceededError(
                quota_type=feature,
                limit=int(info.get("limit", 0)),
                current=int(info.get("used", 0)),
            )
        info["remaining"] = remaining
        return info

    async def get_usage(self, org_id: int, plan: str, feature: str) -> Dict[str, Any]:
        """获取当前配额使用情况"""
        key = self._monthly_key(org_id, feature)
        limit = await self._get_quota_limit(org_id, plan, feature)

        if not self.redis_enabled or self.backend.startswith("memory"):
            with self._memory_lock:
                current = self._memory.get(key, 0)
            return {
                "feature": feature,
                "used": current,
                "limit": limit,
                "remaining": limit - current if limit < 999999999 else limit,
                "reset_at": self._get_reset_date().isoformat(),
                "is_unlimited": limit == 999999999,
                "backend": self.backend,
            }

        try:
            r = await self._get_redis()
            current_raw = await r.get(key)
            current = int(current_raw) if current_raw else 0
        except Exception as exc:
            if self.environment == "production":
                raise QuotaBackendUnavailableError(str(exc)) from exc
            with self._memory_lock:
                current = self._memory.get(key, 0)

        return {
            "feature": feature,
            "used": current,
            "limit": limit,
            "remaining": limit - current if limit < 999999999 else limit,
            "reset_at": self._get_reset_date().isoformat(),
            "is_unlimited": limit == 999999999,
            "backend": "redis",
        }

    def _get_reset_date(self) -> date:
        year, month = date.today().year, date.today().month
        if month == 12:
            return date(year + 1, 1, 1)
        return date(year, month + 1, 1)

    async def reset(self, org_id: int, feature: str) -> None:
        """重置配额（管理员用）"""
        key = self._monthly_key(org_id, feature)
        with self._memory_lock:
            self._memory.pop(key, None)
        if self.redis_enabled:
            try:
                r = await self._get_redis()
                await r.delete(key)
            except Exception:
                pass

    async def close(self) -> None:
        if self._redis:
            await self._redis.close()
            self._redis = None


_quota_engine: Optional[QuotaEngine] = None


def get_quota_engine() -> QuotaEngine:
    global _quota_engine
    if _quota_engine is None:
        try:
            from backend.core.settings import settings
            _quota_engine = QuotaEngine(
                redis_url=settings.redis_url,
                redis_enabled=settings.redis_enabled,
                environment=settings.environment,
            )
        except Exception:
            _quota_engine = QuotaEngine()
    return _quota_engine


def reset_quota_engine_for_tests() -> None:
    """测试辅助：清空单例"""
    global _quota_engine
    _quota_engine = None
