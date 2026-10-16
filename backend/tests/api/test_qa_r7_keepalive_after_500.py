"""QA R7 BUG-038：500 之后同一 keep-alive 连接上的下一个请求不应被重置（真实 uvicorn + 原始套接字）。"""
import socket
import threading
import time

import pytest
import uvicorn
from fastapi import APIRouter


def _req(sock, path):
    sock.sendall(f"GET {path} HTTP/1.1\r\nHost: test\r\n\r\n".encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(65536)
        if not chunk:
            return None  # 连接被服务端关闭
        buf += chunk
    head, _, body = buf.partition(b"\r\n\r\n")
    lines = head.split(b"\r\n")
    length = int(next(l.split(b":", 1)[1] for l in lines if l.lower().startswith(b"content-length")))
    while len(body) < length:
        chunk = sock.recv(65536)
        if not chunk:
            return None
        body += chunk
    return int(lines[0].split()[1])


@pytest.fixture(scope="module")
def live_server(app):
    router = APIRouter()

    @router.get("/__qa_r7_boom")
    async def _boom():
        raise RuntimeError("qa r7 boom")

    app.include_router(router)
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="critical", lifespan="off"))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    deadline = time.time() + 15
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    assert server.started
    yield port
    server.should_exit = True
    t.join(timeout=10)
    app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", "") != "/__qa_r7_boom"]


def test_connection_survives_unhandled_500(live_server):
    with socket.create_connection(("127.0.0.1", live_server), timeout=10) as sock:
        assert _req(sock, "/__qa_r7_boom") == 500
        assert _req(sock, "/api/health") == 200, "500 后连接被关闭/重置"
        assert _req(sock, "/__qa_r7_boom") == 500
        assert _req(sock, "/api/health") == 200


def test_httpx_keepalive_client_reuses_connection(live_server):
    import httpx
    with httpx.Client(base_url=f"http://127.0.0.1:{live_server}",
                      limits=httpx.Limits(max_connections=1, max_keepalive_connections=1)) as c:
        assert c.get("/__qa_r7_boom").status_code == 500
        r = c.get("/api/health")
        assert r.status_code == 200
