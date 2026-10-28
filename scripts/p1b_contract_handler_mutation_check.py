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
    """复制 backend/ + scripts/ + 根目录配置文件到隔离副本，清 pycache，返回副本根。

    pricing.json 必须带：backend.main 运行时读它（PricingService 事实源），
    缺了会 PricingConfigError → [4] 运行时假红（与门禁判据无关）。
    根目录配置文件用【白名单扫描】而非硬编码单个文件（§141.3：避免下次
    新增配置又踩同一个坑）。
    """
    dst = tmp / "repo"
    shutil.copytree(REPO / "backend", dst / "backend", ignore=shutil.ignore_patterns("*_tmp_*", "*.pyc"))
    shutil.copytree(REPO / "scripts", dst / "scripts", ignore=shutil.ignore_patterns("*_tmp_*", "*.pyc"))
    # ⭐ 根目录配置白名单（app 启动会读、缺则 fail-fast 的）
    for fname in ("pricing.json", ".env.example"):
        src = REPO / fname
        if src.exists():
            shutil.copy2(src, dst / fname)
    _clear_pycache(dst)
    return dst


def _run_gate(copy_root: pathlib.Path) -> tuple[int, str]:
    """在副本根运行门禁脚本，返回 (退出码, stdout)。"""
    env = dict(**__import__("os").environ)
    env["PYTHONPATH"] = f"{copy_root}:{copy_root / 'backend'}:{SDK_DIR}"
    proc = subprocess.run(
        [sys.executable, str(copy_root / "scripts" / "p1b_contract_handler_check.py")],
        cwd=copy_root,
        env=env,
        capture_output=True,
        text=True,
    )
    return proc.returncode, (proc.stdout or "")


def _run_pytest(copy_root: pathlib.Path, node_id: str) -> tuple[int, str]:
    """在副本根跑单个 pytest 节点（变异 E/F/G 用：重复注册测试期望 FAILED）。"""
    env = dict(**__import__("os").environ)
    env["PYTHONPATH"] = f"{copy_root}:{copy_root / 'backend'}:{SDK_DIR}"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", node_id, "-q", "--no-header",
         "-p", "no:cacheprovider", "--tb=no", "-W", "ignore::DeprecationWarning"],
        cwd=copy_root,
        env=env,
        capture_output=True,
        text=True,
    )
    return proc.returncode, (proc.stdout or "")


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

        # ── ⭐ 阳性对照（§141.3 最关键）：未变异的副本必须先绿。
        #    无此对照无法区分「门禁失效」与「副本坏了」（缺根目录配置 →
        #    PricingConfigError 假红）；已红 ⇒ 立即中止，后续变异无意义 ──
        root = _make_copy(tmp)
        rc, out = _run_gate(root)
        status = "✅" if rc == 0 else f"❌（REAL_EXIT={rc}）"
        print(f"阳性对照  未变异            → REAL_EXIT={rc}  期望 0  {status}")
        if rc != 0:
            print("❌ 副本本身跑不绿（多半是缺根目录配置文件）→ 中止，后续变异结果无意义")
            print("--- 副本门禁输出（前 10 行）---")
            for ln in out.splitlines()[:10]:
                print(f"  | {ln}")
            print(f"  | ❌ 计数: {out.count('❌')}")
            return 1
        shutil.rmtree(root, ignore_errors=True)

        # ── 变异 A：不注册 handler（合法路径，必须绿）──
        root = _make_copy(tmp)
        main_py = root / "backend" / "main.py"
        _mutate(
            main_py,
            "register_contract_handlers(app)",
            "# MUTATION-A: register_contract_handlers(app)（模拟不注册路径）",
        )
        rc, out = _run_gate(root)
        status = "✅" if rc == 0 else f"❌（REAL_EXIT={rc}）"
        print(f"变异 A  不注册 handler      → REAL_EXIT={rc}  期望 0  {status}")
        if rc != 0:
            problems.append(f"变异 A 期望 REAL_EXIT=0，实际 {rc}（[1] 仍在阻断？）")
        shutil.rmtree(root, ignore_errors=True)

        # ── 变异 B：扁平 JSONResponse（应红，且红在对的原因）──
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
        rc, out = _run_gate(root)
        status = "✅" if rc != 0 else "❌（漏检）"
        print(f"变异 B  扁平 JSONResponse    → REAL_EXIT={rc}  期望非0  {status}")
        if rc == 0:
            problems.append(f"变异 B 期望 REAL_EXIT≠0，实际 0（[4] 未抓形态）")
        elif "❌" not in out:
            problems.append("变异 B 红，但没有 ❌ 条目 —— 可能红在错误的原因上（副本缺配置假红？）")
        else:
            n = out.count("❌")
            print(f"        （红条数 = {n}，含形态断言命中）")
        shutil.rmtree(root, ignore_errors=True)

        # ── 变异 C：顶层 data 改嵌套（应红）──
        root = _make_copy(tmp)
        ch = root / "backend" / "core" / "contract_handlers.py"
        _mutate(
            ch,
            "content=problem.to_dict(),",
            'content={"error": problem.to_dict()},',
        )
        rc, out = _run_gate(root)
        status = "✅" if rc != 0 else "❌（漏检）"
        print(f"变异 C  顶层 data 改嵌套    → REAL_EXIT={rc}  期望非0  {status}")
        if rc == 0:
            problems.append(f"变异 C 期望 REAL_EXIT≠0，实际 0（[4] 未抓嵌套）")
        elif "❌" not in out:
            problems.append("变异 C 红，但没有 ❌ 条目 —— 可能红在错误的原因上（副本缺配置假红？）")
        else:
            n = out.count("❌")
            print(f"        （红条数 = {n}，含嵌套形态断言命中）")
        shutil.rmtree(root, ignore_errors=True)

        # ── 变异 D（§143）：删 api_response.py 最终装配点 reset_at + contact_sales。
        #    必须红（证明 7 键基线 / 分档断言真实生效）；绿 = 断言没打对（应回 §2 重来）──
        root = _make_copy(tmp)
        ar = root / "backend" / "models" / "api_response.py"
        _mutate(
            ar,
            '                        "reset_at": _details.get("reset_at", ""),\n',
            "                        # MUTATION-D: reset_at 已删\n",
        )
        _mutate(
            ar,
            '                        "contact_sales": _details.get("contact_sales"),\n',
            "                        # MUTATION-D: contact_sales 已删\n",
        )
        rc, out = _run_gate(root)
        status = "✅" if rc != 0 else "❌（漏检）"
        print(f"变异 D  api_response 删两字段 → REAL_EXIT={rc}  期望非0  {status}")
        if rc == 0:
            problems.append(f"变异 D 期望 REAL_EXIT≠0，实际 0 —— 打点位置错？应删 api_response.py 装配点")
        elif "❌" not in out:
            problems.append("变异 D 红，但没有 ❌ 条目 —— 可能红在错误的原因上（副本缺配置假红？）")
        else:
            n = out.count("❌")
            print(f"        （红条数 = {n}，含 reset_at/contact_sales 断言命中）")
        shutil.rmtree(root, ignore_errors=True)

        # ── 变异 E/F/G（§144）：重复注册判据防假绿 —— 注入「物理副本双注册」→
        #    test_no_duplicate_registration_across_dual_imports 必须 FAILED。
        #    §144 实锤：旧判据用 "core.exceptions" in module 识别双份 → 对新模块名
        #    （F）/物理副本（G）假绿。修后判据 = 类名 + 源码内容 sha256 → 三变异全红。──
        DUP_TEST = "backend/tests/unit/test_p1b_quota_contract.py::test_no_duplicate_registration_across_dual_imports"
        dup_cases = [
            # (label, 副本文件路径, 注入 import 语句, 注入注册语句)
            ("E", "backend/core/exceptions_alias.py",
             "from backend.core.exceptions_alias import QuotaExceededError as _CoreQuotaExceededError",
             "app.add_exception_handler(_CoreQuotaExceededError, quota_exceeded_handler)"),
            ("F", "backend/core/exc_dup.py",
             "from backend.core.exc_dup import QuotaExceededError as _DupQuotaExceededError",
             "app.add_exception_handler(_DupQuotaExceededError, quota_exceeded_handler)"),
            ("G", "backend/exceptions.py",
             "from backend.exceptions import QuotaExceededError as _HistQuotaExceededError",
             "app.add_exception_handler(_HistQuotaExceededError, quota_exceeded_handler)"),
        ]
        for label, dup_path, imp_stmt, reg_stmt in dup_cases:
            root = _make_copy(tmp)
            # 物理副本：复制 exceptions.py 到目标路径（E/F/G 三种形态）
            src_exc = root / "backend" / "core" / "exceptions.py"
            dst_exc = root / dup_path
            dst_exc.parent.mkdir(parents=True, exist_ok=True)
            dst_exc.write_bytes(src_exc.read_bytes())
            # 注入：main.py 的 register_contract_handlers(app) 之后加 import + 注册
            main_py = root / "backend" / "main.py"
            _mutate(
                main_py,
                "register_contract_handlers(app)",
                f"{imp_stmt}\n{reg_stmt}\nregister_contract_handlers(app)",
            )
            rc, out = _run_pytest(root, DUP_TEST)
            status = "✅" if rc != 0 else "❌（漏检=假绿）"
            print(f"变异 {label}  重复注册物理副本   → pytest_rc={rc}  期望FAILED  {status}")
            if rc == 0:
                problems.append(f"变异 {label} 期望重复注册测试 FAILED，实际 passed（判据未识破物理副本）")
            shutil.rmtree(root, ignore_errors=True)

    print()
    if problems:
        print("❌ 变异自测未通过：")
        for p in problems:
            print(f"  ▸ {p}")
        return 1
    print("✅ 变异自测全部符合期望（阳性对照绿 + A 绿 + B/C 红 + D/E/F/G 红且红在正确原因）—— 门禁有效")
    return 0


if __name__ == "__main__":
    sys.exit(run())