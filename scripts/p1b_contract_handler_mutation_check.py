#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
第 ⑩ 道门禁 · 契约 handler 双向变异自测（§126 终版订正 · 永久守护）

@orchestrator 派单（方法 C）：把「门禁有效」从一次性取证变成 CI 永久守护。

判据（§126 终版订正，取代 §85 旧口径）：
- [1] 注册表内容【不是】判据（A 注册基类 handler / B 靠 Exception 兜底 +
  from_error 均产出 RFC7807 = 两种合法路径）→ 变异 A 必须绿
- [4] 运行时响应体形态 = 唯一硬判据 → 扁平 / 嵌套变异必须红

变异矩阵（⛔ 全部在【隔离副本】执行，绝不碰工作区生产文件）：
  A  注释 register_contract_handlers(app)（= 不注册 handler）→ 期望 REAL_EXIT=0
  B  handler 内部改扁平 JSONResponse                        → 期望 REAL_EXIT=1
  C  顶层 data 改嵌套（"error": ...）                       → 期望 REAL_EXIT=1

纪律：
- 副本必须清 __pycache__/*.pyc（否则 Python 加载旧字节码 → 变异不生效 → 结论失真）
- 每项变异前 assert 锚点在原文件（防静默失败假绿）
- 全部结束后 rm -rf 副本（零残留）

用法（standalone，⛔ 非 pytest 收集）：
  export PYTHONPATH="$PWD/autograph-content-sdk"
  /Volumes/software/new-code/autograph.ai/backend/venv/bin/python \
      scripts/p1b_contract_handler_mutation_check.py
  退出码 0 = 三项全部符合期望；非 0 = 有变异漏检（门禁失效）。
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
GATE = REPO / "scripts" / "p1b_contract_handler_check.py"
SDK_DIR = REPO / "autograph-content-sdk"


def _clear_pycache(dst: pathlib.Path) -> None:
    """清副本里的 __pycache__/*.pyc（隔离副本法铁律：旧字节码会让变异不生效）。"""
    for p in dst.rglob("__pycache__"):
        shutil.rmtree(p, ignore_errors=True)
    for p in dst.rglob("*.pyc"):
        p.unlink(missing_ok=True)


def _make_copy(tmp: pathlib.Path) -> pathlib.Path:
    """复制 backend/ + scripts/ + pricing.json 到隔离副本，清 pycache，返回副本根。

    pricing.json 必须带：backend.main 运行时读它（PricingService 事实源），
    缺了会 PricingConfigError → [4] 运行时假红（与门禁判据无关）。
    """
    dst = tmp / "repo"
    shutil.copytree(REPO / "backend", dst / "backend", ignore=shutil.ignore_patterns("*_tmp_*", "*.pyc"))
    shutil.copytree(REPO / "scripts", dst / "scripts", ignore=shutil.ignore_patterns("*_tmp_*", "*.pyc"))
    if (REPO / "pricing.json").exists():
        shutil.copy2(REPO / "pricing.json", dst / "pricing.json")
    _clear_pycache(dst)
    return dst


def _run_gate(copy_root: pathlib.Path) -> int:
    """在副本根运行门禁脚本，返回退出码。"""
    env = dict(**__import__("os").environ)
    env["PYTHONPATH"] = f"{copy_root}:{copy_root / 'backend'}:{SDK_DIR}"
    return subprocess.run(
        [sys.executable, str(copy_root / "scripts" / "p1b_contract_handler_check.py")],
        cwd=copy_root,
        env=env,
        capture_output=True,
        text=True,
    ).returncode


def _mutate(path: pathlib.Path, old: str, new: str) -> None:
    """锚点断言 + 替换（防静默失败：锚点不在 → 直接报错）。"""
    src = path.read_text(encoding="utf-8")
    assert old in src, f"❌ 变异锚点未找到（{path.name} 已变化？）：{old[:60]}..."
    assert src.count(old) == 1, f"❌ 锚点不唯一（{src.count(old)} 处）：{old[:60]}..."
    path.write_text(src.replace(old, new), encoding="utf-8")


def run() -> int:
    print(f"═══ 第⑩道门禁 契约 handler 双向变异自测（§126）═══\n")
    problems = []

    with tempfile.TemporaryDirectory(prefix="gate10_mut_") as td:
        tmp = pathlib.Path(td)

        # ── 变异 A：不注册 handler（合法路径，必须绿）──
        root = _make_copy(tmp)
        main_py = root / "backend" / "main.py"
        _mutate(
            main_py,
            "register_contract_handlers(app)",
            "# MUTATION-A: register_contract_handlers(app)（模拟不注册路径）",
        )
        rc = _run_gate(root)
        status = "✅" if rc == 0 else f"❌（REAL_EXIT={rc}）"
        print(f"变异 A  不注册 handler      → REAL_EXIT={rc}  期望 0  {status}")
        if rc != 0:
            problems.append(f"变异 A 期望 REAL_EXIT=0，实际 {rc}（[1] 仍在阻断？）")
        shutil.rmtree(root, ignore_errors=True)

        # ── 变异 B：扁平 JSONResponse（应红）──
        root = _make_copy(tmp)
        ch = root / "backend" / "core" / "contract_handlers.py"
        _mutate(
            ch,
            """    problem = RFC7807ProblemDetails.from_error(
        error=exc,
        instance=str(request.url.path) if request is not None else "",
        correlation_id=str(uuid.uuid4()),
    )
    return JSONResponse(
        status_code=problem.status,
        content=problem.to_dict(),
        headers={"X-Correlation-ID": problem.correlation_id},
    )""",
            """    return JSONResponse(
        status_code=getattr(exc, "status_code", 500),
        content={"success": False, "status": getattr(exc, "status_code", 500),
                 "error_code": getattr(exc, "code", ""), "message": str(getattr(exc, "message", exc)),
                 "data": {"quota_type": "", "limit": 0, "current": 0, "reset_at": "",
                          "plan": "", "plan_id": "", "upgrade_url": "/pricing"}},
    )""",
        )
        rc = _run_gate(root)
        status = "✅" if rc != 0 else "❌（漏检）"
        print(f"变异 B  扁平 JSONResponse    → REAL_EXIT={rc}  期望非0  {status}")
        if rc == 0:
            problems.append(f"变异 B 期望 REAL_EXIT≠0，实际 0（[4] 未抓形态）")
        shutil.rmtree(root, ignore_errors=True)

        # ── 变异 C：顶层 data 改嵌套（应红）──
        root = _make_copy(tmp)
        ch = root / "backend" / "core" / "contract_handlers.py"
        _mutate(
            ch,
            "content=problem.to_dict(),",
            'content={"error": problem.to_dict()},',
        )
        rc = _run_gate(root)
        status = "✅" if rc != 0 else "❌（漏检）"
        print(f"变异 C  顶层 data 改嵌套    → REAL_EXIT={rc}  期望非0  {status}")
        if rc == 0:
            problems.append(f"变异 C 期望 REAL_EXIT≠0，实际 0（[4] 未抓嵌套）")
        shutil.rmtree(root, ignore_errors=True)

    print()
    if problems:
        print("❌ 变异自测未通过：")
        for p in problems:
            print(f"  ▸ {p}")
        return 1
    print("✅ 三项变异全部符合期望 —— 门禁有效（[4] 运行时形态唯一硬判据）")
    return 0


if __name__ == "__main__":
    sys.exit(run())