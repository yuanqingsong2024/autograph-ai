"""QA R7 BUG-042：未处理异常的 500 仍写出带 Traceback 的错误日志；只保留一个 Exception 处理器。"""
import logging

from fastapi import APIRouter
from fastapi.testclient import TestClient


def test_unhandled_exception_logs_traceback(app, caplog):
    router = APIRouter()

    @router.get("/__qa_r7_log_boom")
    async def _boom():
        raise RuntimeError("qa-r7-log-boom")

    app.include_router(router)
    try:
        with caplog.at_level(logging.ERROR):
            r = TestClient(app).get("/__qa_r7_log_boom")
        assert r.status_code == 500
        assert r.headers.get("X-Correlation-ID")
        text = caplog.text
        assert "Traceback" in text and "qa-r7-log-boom" in text, text[-2000:]
    finally:
        app.router.routes[:] = [x for x in app.router.routes if getattr(x, "path", "") != "/__qa_r7_log_boom"]


def test_single_exception_handler(app):
    assert app.exception_handlers[Exception].__name__ == "rfc7807_exception_handler"
    import backend.main as m
    assert not hasattr(m, "general_exception_handler")
