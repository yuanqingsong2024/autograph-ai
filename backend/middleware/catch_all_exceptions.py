"""QA R7 BUG-038：在应用内部吞掉未处理异常，避免连接在 500 后被重置。

Starlette 的 ServerErrorMiddleware 会先调用 `@app.exception_handler(Exception)` 发出 500 响应，
随后**重新抛出**异常；uvicorn 收到已发出响应之后的异常会直接关闭 TCP 连接，导致同一
keep-alive 连接上的下一个请求被重置（EOF / ConnectionReset）。

本中间件（纯 ASGI，非 BaseHTTPMiddleware）位于 ServerErrorMiddleware 内侧：捕获异常后调用
应用注册的 Exception 处理器发出同样的响应，并且不再向外抛出，从而连接保持可复用。
若响应已经开始发送，则无法再改写，只记录日志并结束（不抛出，避免关闭连接）。
"""
import logging

from starlette.requests import Request

logger = logging.getLogger(__name__)


class CatchAllExceptionMiddleware:
    def __init__(self, app, handler_lookup):
        self.app = app
        self._handler_lookup = handler_lookup  # () -> callable(request, exc)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def _send(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, _send)
        except Exception as exc:  # noqa: BLE001 —— 最后一道防线
            if started:
                logger.exception("响应已开始发送后发生未处理异常: %s", exc)
                return
            handler = self._handler_lookup()
            if handler is None:
                raise
            response = await handler(Request(scope, receive), exc)
            await response(scope, receive, send)
