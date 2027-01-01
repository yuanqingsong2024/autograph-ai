"""Opt-in foreground supervisor for one dedicated loopback-only Ollama child."""

import argparse
import os
import signal
import socket
import subprocess
import threading
import time
from collections import deque


def supervise(port, stop, *, on_start=None, cooldown=0.15):
    if not 1024 <= port <= 65535:
        raise ValueError("请指定专用非特权端口")
    recent = deque()
    env = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{port}", OLLAMA_NO_CLOUD="1")
    while not stop.is_set():
        now = time.monotonic()
        while recent and now - recent[0] >= 60:
            recent.popleft()
        if len(recent) >= 4:
            raise RuntimeError("本机模型一分钟内连续退出，停止自动重启")
        # Never attach to or terminate an existing server.
        with socket.socket() as check:
            check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            check.bind(("127.0.0.1", port))
        child = subprocess.Popen(["ollama", "serve"], env=env)
        recent.append(now)
        try:
            if on_start:
                on_start(child)
            while child.poll() is None and not stop.wait(0.05):
                pass
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
        if not stop.is_set():
            print(f"模型进程退出 {child.returncode}，准备重启", flush=True)
            stop.wait(cooldown * 2 ** (len(recent) - 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    supervise(parser.parse_args().port, stop)


if __name__ == "__main__":
    main()
