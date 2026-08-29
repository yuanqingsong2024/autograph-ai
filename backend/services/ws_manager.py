"""WebSocket handshake and optional Redis listener manager."""
import logging
from typing import Set

from fastapi import WebSocket

from backend.core.redis_config import RedisManager
from backend.core.settings import settings

logger = logging.getLogger(__name__)


class WSManager:
    def __init__(self):
        self.connections: Set[WebSocket] = set()
        self.redis_available = False

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.connections.add(websocket)
        await websocket.send_json({"type": "ready"})

    def disconnect(self, websocket: WebSocket):
        self.connections.discard(websocket)

    async def start_redis_listener(self) -> bool:
        if not settings.redis_enabled:
            self.redis_available = False
            logger.info("Redis listener disabled by configuration")
            return False
        try:
            redis = await RedisManager.get_instance()
            await redis.ping()
            self.redis_available = True
            logger.info("Redis listener connected")
            return True
        except Exception as exc:
            self.redis_available = False
            logger.warning("Redis listener unavailable; continuing without Redis: %s", exc)
            return False


manager = WSManager()
