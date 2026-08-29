"""WebSocket handshake route."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.services.ws_manager import manager

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except (WebSocketDisconnect, RuntimeError, ValueError):
        manager.disconnect(websocket)
