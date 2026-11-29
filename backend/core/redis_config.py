import os
import redis.asyncio as redis
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def _resolve_redis_url() -> str:
    """解析 Redis 连接 URL。

    ⛔ 过去只读 REDIS_URL，缺失时静默回落到 "redis://localhost:6379/0"。
    线上 compose 只设了 REDIS_HOST=redis / REDIS_PORT=6379（没设 REDIS_URL）⇒
    GSC OAuth 实际连的是【容器自己】的 localhost:6379 ⇒ 必然 Connection refused，
    于是所有 OAuth state 降级到进程内存（TTL 60s），多副本部署时回调必失败。
    同仓库 quota_engine._url_from_env() 早已按 REDIS_HOST/PORT/DB/PASSWORD 组装，
    此处对齐该口径：REDIS_URL 优先，其次按分项环境变量组装。
    """
    url = (os.getenv("REDIS_URL") or "").strip()
    if url:
        return url

    host = (os.getenv("REDIS_HOST") or "localhost").strip() or "localhost"
    port = (os.getenv("REDIS_PORT") or "6379").strip() or "6379"
    db = (os.getenv("REDIS_DB") or "0").strip() or "0"
    password = (os.getenv("REDIS_PASSWORD") or "").strip()
    if password:
        return f"redis://:{password}@{host}:{port}/{db}"
    return f"redis://{host}:{port}/{db}"


class RedisManager:
    _instance: Optional[redis.Redis] = None
    
    @classmethod
    async def get_instance(cls) -> redis.Redis:
        if cls._instance is None:
            redis_url = _resolve_redis_url()
            try:
                cls._instance = redis.from_url(
                    redis_url, 
                    encoding="utf-8", 
                    decode_responses=True,
                    socket_timeout=5.0
                )
                await cls._instance.ping()
                logger.info(f"Connected to Redis at {redis_url}")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                raise e
        return cls._instance

    @classmethod
    async def close(cls):
        if cls._instance:
            await cls._instance.close()
            cls._instance = None
            logger.info("Redis connection closed")

async def get_redis() -> redis.Redis:
    return await RedisManager.get_instance()
