# -*- coding: utf-8 -*-
"""回归测试：Procfile 声明的 web 启动命令必须能在当前代码上成功启动应用。

背景（BUG-PROCFILE-01）：
  旧 Procfile 为 `cd backend && uvicorn main:app`。backend/main.py:13 使用包绝对导入
  `from backend.middleware.auth_middleware import get_current_user`，且该 import 发生在
  main.py 内 sys.path 注入（第 33-39 行）之前；backend/ 无 __init__.py，依赖 Python 3
  隐式命名空间包 ⇒ 必须让仓库根位于 sys.path。cd backend 后 backend 顶层包不可见，
  启动必然 ModuleNotFoundError。

本测试从 Procfile 解析 web 命令（工作目录 + uvicorn 模块目标），并在子进程中用真实
uvicorn 复现该启动方式，断言应用能起来。这是「变异鉴别」对象：
  - Procfile 改回旧写法（cd backend && uvicorn main:app）⇒ 子进程 import main 立即
    ModuleNotFoundError ⇒ 本测试变红。
  - 修复写法（仓库根 + uvicorn backend.main:app）⇒ Uvicorn running ⇒ 本测试绿。
"""

import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

# 仓库根 = backend/tests/smoke/ → backend/tests/ → backend/ → 仓库根（parents[3]）
REPO_ROOT = Path(__file__).resolve().parents[3]
PROCFILE = REPO_ROOT / "Procfile"
READY_MARKER = "Uvicorn running on"
BOOT_TIMEOUT_S = 45


def _parse_procfile_web_command() -> tuple[Path, str]:
    """解析 Procfile 的 web 命令，返回 (启动工作目录, uvicorn 模块目标)。

    支持两种形态：
      - 缺陷（旧）: web: cd backend && uvicorn main:app ... → (backend/, main:app)
      - 修复（新）: web: uvicorn backend.main:app ...      → (仓库根/, backend.main:app)

    只取「决定 import 成败」的两个要素：启动工作目录与 uvicorn 模块目标。
    --host/--port 等运行时参数（含 Railway 注入的 $PORT）不影响应用能否 import，
    故不逐字复刻，统一用 127.0.0.1 + 随机端口。
    """
    lines = [ln for ln in PROCFILE.read_text(encoding="utf-8").splitlines()
             if ln.strip().startswith("web:")]
    if not lines:
        raise AssertionError(f"Procfile 缺少 web 进程声明: {PROCFILE}")
    command = lines[0].split("web:", 1)[1].strip()

    cwd = REPO_ROOT
    m = re.match(r"^cd\s+(\S+)\s*&&\s*", command)
    if m:
        cwd = REPO_ROOT / m.group(1)
    parts = shlex.split(command)
    if "uvicorn" not in parts:
        raise AssertionError(f"web 命令不含 uvicorn: {command!r}")
    idx = parts.index("uvicorn")
    if idx + 1 >= len(parts):
        raise AssertionError(f"web 命令缺少 uvicorn 模块目标: {command!r}")
    target = parts[idx + 1]
    return cwd, target


def test_procfile_web_command_starts_app():
    """Procfile 声明的启动方式必须在当前代码上真实启动应用（回归 BUG-PROCFILE-01）。"""
    cwd, target = _parse_procfile_web_command()
    assert cwd.is_dir(), f"web 命令声明的启动目录不存在: {cwd}"
    assert ":" in target, f"uvicorn 目标缺少 :app 段: {target!r}"

    env = dict(os.environ)
    env.pop("PYTHONPATH", None)  # 与真实部署一致：不依赖外部 PYTHONPATH

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", target, "--host", "127.0.0.1", "--port", "0"],
        cwd=str(cwd),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    logs: list[str] = []
    started = False
    deadline = time.monotonic() + BOOT_TIMEOUT_S
    out = proc.stdout  # Popen 指定了 stdout=PIPE，实际非 None；此处收窄类型以过静态检查
    try:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                break
            if out is None:
                break
            try:
                line = out.readline()
            except Exception:  # noqa: BLE001 —— 子进程异常关闭时快速结束
                break
            if not line:
                break
            logs.append(line.rstrip("\n"))
            if READY_MARKER in line:
                started = True
                break
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)

    joined = "\n".join(logs)
    assert started, (
        f"Procfile web 启动命令未能把应用跑起来。\n"
        f"启动目录: {cwd}\n目标模块: {target}\n"
        f"进程退出码: {proc.returncode}\n"
        f"启动日志:\n{joined}"
    )