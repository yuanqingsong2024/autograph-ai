"""
MCP 服务器实现

提供基于 SSE (Server-Sent Events) 的 MCP 协议服务。
"""
import asyncio
import json
import logging
from typing import Any, Optional

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from sse_starlette import EventSourceResponse

from mcp.server import Server
from mcp.types import (
    Tool,
    ListToolsRequest,
    ListToolsResult,
    CallToolRequest,
    CallToolResult,
    TextContent,
)
from mcp.server.sse import SseServerTransport

try:
    from backend.mcp_integration.auth import get_mcp_auth
    from backend.mcp_integration.tools import (
        rank_tracking,
        keyword_research,
        competitor,
        site_audit,
        google_search_console,
    )
except ImportError:
    from mcp.auth import get_mcp_auth
    from mcp.tools import (
        rank_tracking,
        keyword_research,
        competitor,
        site_audit,
        google_search_console,
    )


# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MCP 服务器实例
SERVER_NAME = "autograph-seo"
mcp_server = Server(name=SERVER_NAME)


# =============================================================================
# 工具注册
# =============================================================================

def get_all_tools() -> list[Tool]:
    """获取所有注册的 MCP 工具"""
    tools = []

    # 添加排名追踪工具
    tools.extend(rank_tracking.get_tools())

    # 添加关键词研究工具
    tools.extend(keyword_research.get_tools())

    # 添加竞争对手分析工具
    tools.extend(competitor.get_tools())

    # 添加网站审计工具
    tools.extend(site_audit.get_tools())

    # 添加 Google Search Console 工具
    tools.extend(google_search_console.get_tools())

    return tools


# =============================================================================
# MCP 协议处理
# =============================================================================

@mcp_server.list_tools()
async def list_tools() -> ListToolsResult:
    """列出所有可用的 MCP 工具"""
    tools = get_all_tools()
    return ListToolsResult(tools=tools)


@mcp_server.call_tool()
async def call_tool(
    name: str,
    arguments: dict
) -> list[TextContent]:
    """执行指定的 MCP 工具"""
    auth = get_mcp_auth()

    # 从 arguments 中获取用户 ID
    user_id = arguments.pop("_user_id", None)

    if not user_id:
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": "User authentication required. Please provide a valid token."
            }, ensure_ascii=False)
        )]

    # 根据工具名称路由到对应的执行函数
    tool_modules = [
        rank_tracking,
        keyword_research,
        competitor,
        site_audit,
        google_search_console,
    ]

    for module in tool_modules:
        # 获取模块中的所有工具定义
        if hasattr(module, 'execute_tool'):
            try:
                result = await module.execute_tool(name, arguments, user_id)
                return result
            except Exception as e:
                logger.error(f"Error executing tool {name}: {e}")
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "success": False,
                        "error": str(e)
                    }, ensure_ascii=False)
                )]

    return [TextContent(
        type="text",
        text=json.dumps({
            "success": False,
            "error": f"Unknown tool: {name}"
        }, ensure_ascii=False)
    )]


# =============================================================================
# SSE 传输层
# =============================================================================

class MCPSseTransport:
    """MCP SSE 传输层"""

    def __init__(self):
        self.transport = SseServerTransport("/messages/")
        self._clients: dict[str, asyncio.Queue] = {}
        self._user_sessions: dict[str, dict] = {}

    def register_client(self, client_id: str, queue: asyncio.Queue):
        """注册客户端"""
        self._clients[client_id] = queue

    def unregister_client(self, client_id: str):
        """注销客户端"""
        if client_id in self._clients:
            del self._clients[client_id]
        if client_id in self._user_sessions:
            del self._user_sessions[client_id]

    def set_user_session(self, client_id: str, user_id: int):
        """设置用户会话"""
        self._user_sessions[client_id] = {"user_id": user_id}

    def get_user_id(self, client_id: str) -> Optional[int]:
        """获取用户 ID"""
        session = self._user_sessions.get(client_id)
        return session.get("user_id") if session else None


# 全局传输实例
_mcp_transport: Optional[MCPSseTransport] = None


def get_transport() -> MCPSseTransport:
    """获取 MCP 传输层实例"""
    global _mcp_transport
    if _mcp_transport is None:
        _mcp_transport = MCPSseTransport()
    return _mcp_transport


# =============================================================================
# FastAPI 集成
# =============================================================================

def create_mcp_app() -> FastAPI:
    """创建 MCP FastAPI 应用"""

    app = FastAPI(
        title="Autograph SEO MCP Server",
        description="MCP 服务器，为 AI Agent 提供 SEO 工具调用能力",
        version="1.0.0",
    )

    # 添加 CORS 中间件
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/mcp")
    async def mcp_info():
        """MCP 服务器信息"""
        tools = get_all_tools()
        return {
            "name": SERVER_NAME,
            "version": "1.0.0",
            "description": "Autograph SEO MCP Server - AI Agent SEO Tools",
            "tool_count": len(tools),
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description,
                }
                for tool in tools
            ],
        }

    @app.get("/mcp/sse")
    async def mcp_sse_endpoint(request: Request):
        """MCP SSE 端点 - 建立 SSE 连接"""

        # 获取认证
        auth = get_mcp_auth()
        try:
            user = await auth.get_current_user(request)
            user_id = int(user.get("user_id", 0))
        except HTTPException:
            # 允许匿名连接，但需要后续认证
            user_id = 0

        # 生成客户端 ID
        client_id = f"client_{id(request)}"
        queue = asyncio.Queue()

        transport = get_transport()
        transport.register_client(client_id, queue)
        transport.set_user_session(client_id, user_id)

        async def event_generator():
            try:
                while True:
                    try:
                        message = await asyncio.wait_for(queue.get(), timeout=30)
                        yield {
                            "event": "message",
                            "data": json.dumps(message, ensure_ascii=False),
                        }
                    except asyncio.TimeoutError:
                        # 发送心跳
                        yield {
                            "event": "ping",
                            "data": "",
                        }
            except asyncio.CancelledError:
                pass
            finally:
                transport.unregister_client(client_id)

        return EventSourceResponse(event_generator())

    @app.post("/mcp/messages/{client_id}")
    async def mcp_messages_endpoint(
        client_id: str,
        request: Request
    ):
        """MCP 消息端点 - 接收来自客户端的消息"""

        transport = get_transport()

        if client_id not in transport._clients:
            raise HTTPException(status_code=404, detail="Client not found")

        body = await request.json()
        method = body.get("method")

        if method == "tools/list":
            # 列出工具
            result = await list_tools()
            return JSONResponse(content={
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "result": {
                    "tools": [
                        {
                            "name": t.name,
                            "description": t.description,
                            "inputSchema": t.inputSchema,
                        }
                        for t in result.tools
                    ]
                }
            })

        elif method == "tools/call":
            # 调用工具
            tool_name = body.get("params", {}).get("name")
            arguments = body.get("params", {}).get("arguments", {})

            # 添加用户 ID 到参数
            user_id = transport.get_user_id(client_id)
            if user_id:
                arguments["_user_id"] = user_id

            result = await call_tool(tool_name, arguments)
            return JSONResponse(content={
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "result": {
                    "content": [
                        {"type": "text", "text": r.text}
                        for r in result
                    ]
                }
            })

        else:
            return JSONResponse(content={
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }
            })

    @app.get("/health")
    async def health_check():
        """健康检查"""
        return {"status": "healthy", "service": SERVER_NAME}

    return app


# =============================================================================
# 独立运行
# =============================================================================

async def run_server(host: str = "0.0.0.0", port: int = 8765):
    """运行独立的 MCP 服务器"""
    import uvicorn

    app = create_mcp_app()

    config = uvicorn.Config(
        app,
        host=host,
        port=port,
        log_level="info",
    )
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(run_server())
