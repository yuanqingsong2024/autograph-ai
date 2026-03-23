from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from ypy_websocket.websocket_server import WebsocketServer
import logging

# 初始化日志
logger = logging.getLogger(__name__)

router = APIRouter(tags=["协同编辑"])

# 创建 Ypy WebSocket 服务器实例
# auto_clean_rooms=True 会在房间无连接时自动清理，节省内存
websocket_server = WebsocketServer(auto_clean_rooms=True)

@router.websocket("/ws/collaboration/{room_name}")
async def collaboration_endpoint(websocket: WebSocket, room_name: str):
    """
    协同编辑 WebSocket 端点
    
    使用 ypy-websocket 处理 Yjs 协议同步
    room_name: 文档ID或房间名
    """
    try:
        # 接受连接
        await websocket.accept()
        
        # 将 FastAPI 的 websocket 交给 ypy-websocket 处理
        # ypy-websocket 的 serve 方法接受一个 compatible websocket object
        await websocket_server.serve(websocket)
        
    except WebSocketDisconnect:
        # FastAPI 会自动处理断开，ypy-websocket 内部也会处理
        logger.info(f"Client disconnected from room {room_name}")
    except Exception as e:
        logger.error(f"Collaboration error in room {room_name}: {str(e)}")
        # 尝试优雅关闭
        try:
            await websocket.close()
        except Exception:
            pass
