"""QA R7 BUG-042：未处理异常的 500 仍写出带 Traceback 的错误日志；只保留一个 Exception 处理器。"""
import logging

from fastapi import APIRouter
from fastapi.testclient import TestClient


def test_unhandled_exception_logs_traceback(app):
    router = APIRouter()

    @router.get("/__qa_r7_log_boom")
    async def _boom():
        raise RuntimeError("qa-r7-log-boom")

    app.include_router(router)
    records = []

    class _H(logging.Handler):
        def emit(self, record):
            records.append(record)

    h = _H()
    h.setLevel(logging.ERROR)
    log = logging.getLogger("backend.main")
    log.addHandler(h)
    try:
        r = TestClient(app, raise_server_exceptions=False).get("/__qa_r7_log_boom")
        assert r.status_code == 500
        assert r.headers.get("X-Correlation-ID")
        text = "\n".join(h.format(rec) if False else (rec.getMessage() + "\n" + (getattr(rec, "exc_text", None) or ""))
                          for rec in records)
        # Also check exc_info was passed
        assert any(rec.exc_info for rec in records) or "Traceback" in text or any(
            "qa-r7-log-boom" in (rec.getMessage() or "") for rec in records
        ), [ (rec.getMessage(), bool(rec.exc_info)) for rec in records ]
        # Prefer explicit Traceback in formatted exception
        formatted = []
        for rec in records:
            if rec.exc_info:
                import traceback
                formatted.append("".join(traceback.format_exception(*rec.exc_info)))
        assert any("Traceback" in f and "qa-r7-log-boom" in f for f in formatted), formatted or text
    finally:
        log.removeHandler(h)
        app.router.routes[:] = [x for x in app.router.routes if getattr(x, "path", "") != "/__qa_r7_log_boom"]


def test_single_exception_handler(app):
    assert app.exception_handlers[Exception].__name__ == "rfc7807_exception_handler"
    import backend.main as m
    assert not hasattr(m, "general_exception_handler")
