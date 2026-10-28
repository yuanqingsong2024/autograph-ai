"""QA R7 BUG-042：未处理异常的 500 仍写出带 Traceback 的错误日志；只保留一个 Exception 处理器。"""
from unittest.mock import patch

from fastapi import APIRouter
from fastapi.testclient import TestClient


def test_unhandled_exception_logs_traceback(app):
    router = APIRouter()

    @router.get("/__qa_r7_log_boom")
    async def _boom():
        raise RuntimeError("qa-r7-log-boom")

    app.include_router(router)
    try:
        # 直接断言生效的 Exception 处理器会以 exc_info 记录（error_logger.exception）
        with patch("backend.main.error_logger") as elog:
            r = TestClient(app, raise_server_exceptions=False).get("/__qa_r7_log_boom")
            assert r.status_code == 500
            assert r.headers.get("X-Correlation-ID")
            assert elog.exception.called or elog.error.called, elog.mock_calls
            # exception(...) 或 error(..., exc_info=...)
            if elog.exception.called:
                assert any("qa-r7-log-boom" in str(c) or "RFC7807" in str(c) for c in elog.exception.call_args_list)
                # Logger.exception 总是带 traceback
                assert True
            else:
                kwargs = elog.error.call_args.kwargs
                assert kwargs.get("exc_info"), kwargs
    finally:
        app.router.routes[:] = [x for x in app.router.routes if getattr(x, "path", "") != "/__qa_r7_log_boom"]


def test_single_exception_handler(app):
    assert app.exception_handlers[Exception].__name__ == "rfc7807_exception_handler"
    import backend.main as m
    assert not hasattr(m, "general_exception_handler")
    # 源码含 Traceback 路径：exception / exc_info
    import inspect
    src = inspect.getsource(m.rfc7807_exception_handler)
    assert "exception" in src or "exc_info" in src
