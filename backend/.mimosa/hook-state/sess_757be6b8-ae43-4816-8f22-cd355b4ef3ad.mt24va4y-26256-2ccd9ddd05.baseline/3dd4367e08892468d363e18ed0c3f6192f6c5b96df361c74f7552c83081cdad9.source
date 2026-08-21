import os
import redis.asyncio as redis
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class RedisManager:
    _instance: Optional[redis.Redis] = None
    
    @classmethod
    async def get_instance(cls) -> redis.Redis:
        if cls._instance is None:
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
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
