"""Interrupt our own isolated server once after planning; require a real completed article."""

import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from unittest.mock import patch

import httpx

from backend.scripts.geo_industry_soak import run
from backend.scripts.geo_local_supervisor import supervise
from backend.services.sampling.adapters import local_draft


def main():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    os.environ.update(
        GEO_GENERATION_MODE="ollama",
        GEO_OLLAMA_PORT=str(port),
        GEO_LOCAL_STYLE="auto",
        GEO_DEEP_MODEL="geo-qwen:7b",
        OLLAMA_NUM_PARALLEL="1",
    )
    children = Queue()
    stop = threading.Event()
    original = local_draft._chat
    calls = 0
    failures = 0
    with ThreadPoolExecutor(max_workers=1) as executor:
        watcher = executor.submit(supervise, port, stop, on_start=children.put)
        try:
            first = children.get(timeout=5)
            with httpx.Client(timeout=1, trust_env=False) as client:
                for _ in range(80):
                    try:
                        client.get(
                            f"http://127.0.0.1:{port}/api/tags"
                        ).raise_for_status()
                        break
                    except httpx.TransportError:
                        time.sleep(0.1)
                else:
                    raise RuntimeError("模型服务未就绪")

            async def interrupt(p, request):
                nonlocal calls, failures
                calls += 1
                if calls == 2:
                    first.terminate()
                    first.wait(timeout=10)
                try:
                    return await original(p, request)
                except httpx.TransportError:
                    failures += 1
                    raise

            with patch.object(local_draft, "_chat", interrupt):
                row = run(1, strict=True)
            second = children.get(timeout=3)
            assert second.pid != first.pid and second.poll() is None
            assert row["usage"]["requests"] == calls and row["usage"]["tokens"] is None
            assert row["usage"]["known_tokens"] > 0 and row["usage"]["responses"] == calls - 1
            assert row["passed"] and failures == row["recoveries"] == 1, (
                row.get("error"),
                row.get("reason"),
                calls,
                failures,
            )
            print(
                "PASS: isolated model exit, respawn, one transport retry, strict article",
                row["units"],
                "units",
                calls,
                "calls",
                flush=True,
            )
        finally:
            stop.set()
            watcher.result(timeout=15)


if __name__ == "__main__":
    main()
