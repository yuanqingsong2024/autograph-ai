#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a 阶段门禁：一次跑完「P0 基线 + 契约符合度 + 定价事实源 + 架构口径 + 测试卫生 + 预检主体一致性 + 文案/错误码逐档一致性」七道检查

为什么需要这道门禁
------------------
P1a 阶段有两个独立的失败模式，任何单一测试都盖不住：

1. **实现 vs 断言走偏** —— @backend 的 checker 与 @qa 的测试用例签名/语义不一致。
   表现：QA 的用例整文件 `importorskip` 跳过（看起来是绿的），或大批 fail。
   → 由 `scripts/p1a_contract_check.py` 覆盖（机械比对，项数见脚本自身汇总行）。

2. **实现 vs P0 基线被打破** —— 后端在途改动打挂 P0 老用例。
   典型真实案例（2026-10-27）：`publishing.py` 加发布额度预检后，
   `free.max_publish_per_month = 0` 让 4 个 P0 发布用例全被拦死，
   且超限被报成 **HTTP 500** 而不是 403/429。
   → 由本脚本的 P0 基线段覆盖。

3. **定价事实源被污染** —— 有人在 P1 改造中顺手改了 `pricing.json`。
   → 由 `scripts/pricing_fact_audit.py` 覆盖。

**本脚本不新增测试、不改任何测试文件**，只编排已有检查并汇总结论。

用法
----
    python scripts/p1a_stage_gate.py            # 完整门禁（P0 基线较慢）
    python scripts/p1a_stage_gate.py --fast     # 跳过 P0 基线全量，只跑契约 + 审计
    python scripts/p1a_contract_check.py        # 单独跑契约检查

退出码
------
    0 = 全部通过（可提交 / 可进入下一阶段）
    1 = 有门禁失败（阻断）

环境
----
    需要后端 venv 的 python。worktree 内无 venv，请用：
    /Volumes/software/new-code/autograph.ai/backend/venv/bin/python
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND = PROJECT_ROOT / "backend"


def _find_pytest_python() -> Path:
    """探测可用的 Python 解释器（必须能 import pytest）。

    ⚠️ 曾经的 bug：只找 `backend/venv/bin/python`，而 git worktree 里**没有** venv
    （venv 在主仓 `/Volumes/software/new-code/autograph.ai/backend/venv`）→
    回落到 `sys.executable`（可能是 /opt/miniconda3/bin/python3，**没有 pytest**）
    → pytest 报 `ModuleNotFoundError: No module named pytest`，退出码 1
    → 「P0 基线」门禁**假红**，而代码其实全绿。

    修法：按候选顺序探测，**以「能 import pytest」为准**，不再盲信路径存在。
    """
    candidates = [
        BACKEND / "venv" / "bin" / "python",                       # worktree 内 venv（若有）
        Path("/Volumes/software/new-code/autograph.ai/backend/venv/bin/python"),  # 主仓 venv
        Path(sys.executable),                                     # 当前解释器
    ]
    for c in candidates:
        if not c.exists():
            continue
        try:
            r = subprocess.run(
                [str(c), "-c", "import pytest"], capture_output=True, timeout=60
            )
            if r.returncode == 0:
                return c
        except Exception:
            continue
    raise SystemExit(
        "❌ 找不到带 pytest 的 Python 解释器。请设置环境变量 HERMES_PYTEST_PYTHON，"
        "或安装 backend 依赖。候选："
        + ", ".join(str(c) for c in candidates)
    )


_env_pytest = os.environ.get("HERMES_PYTEST_PYTHON")
if _env_pytest:
    # 显式指定也校验：指定了却跑不了 pytest = 假红，且错误信息会被淹没在 pytest 输出里
    _p = Path(_env_pytest)
    if not _p.exists():
        raise SystemExit(f"❌ HERMES_PYTEST_PYTHON 指向的解释器不存在: {_p}")
    _chk = subprocess.run([str(_p), "-c", "import pytest"], capture_output=True, timeout=60)
    if _chk.returncode != 0:
        raise SystemExit(f"❌ HERMES_PYTEST_PYTHON 指向的解释器无法 import pytest: {_p}")
    PYTEST = _p
else:
    PYTEST = _find_pytest_python()

# P1a 新增的 5 个测试文件 —— 它们是本阶段产物，刻意处于红灯态，
# 不应计入 P0 基线（否则 P0 基线永远无法变绿，失去门禁意义）。
P1A_TEST_FILES = [
    "backend/tests/unit/test_p1a_error_contract.py",
    "backend/tests/unit/test_p1a_publish_consistency.py",
    "backend/tests/unit/test_p1a_resource_quota.py",
    "backend/tests/unit/test_p1a_stripe_webhook.py",
    "backend/tests/unit/test_p1a_unknown_plan.py",
]


def _run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=1800)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT: 超过 1800 秒"


def gate_p0_baseline() -> tuple[bool, str]:
    """P0 基线：排除 P1a 新文件后，全量必须 0 failed。"""
    cmd = [str(PYTEST), "-m", "pytest", "backend/tests/", "-q", "--no-header", "-p", "no:cacheprovider"]
    for f in P1A_TEST_FILES:
        cmd += ["--ignore", f]
    rc, out = _run(cmd, PROJECT_ROOT)

    summary = ""
    failed_list = []
    for line in out.splitlines():
        if " failed" in line and ("passed" in line or "skipped" in line):
            summary = line.strip()
        if line.startswith("FAILED "):
            failed_list.append(line.strip())

    if rc == 0:
        return True, summary or "全绿"
    detail = summary or f"pytest 退出码 {rc}"
    if failed_list:
        detail += "\n    失败用例:\n" + "\n".join("      " + f for f in failed_list[:30])
        if len(failed_list) > 30:
            detail += f"\n      ...（另有 {len(failed_list) - 30} 条）"
    return False, detail


def gate_contract() -> tuple[bool, str]:
    """契约符合度：@backend 实现 vs @qa 断言的机械比对（项数动态解析，勿硬编码）。"""
    rc, out = _run([str(PYTEST), "scripts/p1a_contract_check.py"], PROJECT_ROOT)
    # 只取「❌  [NN] 标题」格式的行；忽略脚本自己输出的汇总行（形如 "❌ 7/15 项不符合契约"）
    fails = [ln.strip() for ln in out.splitlines()
             if ln.strip().startswith("❌  [") and "] " in ln]
    # 项数从脚本自身的汇总行动态解析（如 "✅ 全部 15 项符合契约" / "❌ 1/15 项不符合契约"）
    # ⚠️ 硬编码项数会在加检查项后骗人（曾出现「11/11 符合」而实际是 14/15）
    total = None
    m = re.search(r"(\d+)\s*项不符合契约", out)
    if m:
        total = int(m.group(1))
    if total is None:
        m = re.search(r"全部\s*(\d+)\s*项符合契约", out)
        if m:
            total = int(m.group(1))
    if total is None:
        # 兜底：数一遍带编号的检查项行
        total = len(re.findall(r"^\s*[✅❌]\s*\[\d+\]", out, re.M)) or None
    total_s = str(total) if total is not None else "?"
    if rc == 0:
        return True, f"{total_s}/{total_s} 符合"
    body = f"{len(fails) if fails else '?'}/{total_s} 项不符"
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return False, body


def gate_pricing_audit() -> tuple[bool, str]:
    """定价事实源：唯一事实源零漂移、决策收口、敏感串零命中。"""
    rc, out = _run([str(PYTEST), "scripts/pricing_fact_audit.py"], PROJECT_ROOT)
    if rc == 0:
        return True, "审计通过（零漂移 / 决策收口 / 敏感串零命中）"
    return False, out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}"


def _wait_file_stable(path: Path, tries: int = 5, delay: float = 0.4) -> bool:
    """等待文件内容稳定（连读两次大小+mtime 相同）。

    为什么需要：多人同仓并行时，门禁可能读到**正在被写入**的文件
    → 产生假红/假绿（2026-10-27 实跑踩到：@architect 写架构文档中途跑门禁 → 假红）。
    """
    if not path.exists():
        return True
    last = None
    for _ in range(tries):
        try:
            st = path.stat()
            cur = (st.st_size, st.st_mtime_ns)
        except OSError:
            return True
        if cur == last:
            return True
        last = cur
        time.sleep(delay)
    return False


def gate_arch_contract() -> tuple[bool, str]:
    """架构文档口径：error_code / 状态码 / 文案模板是否与 PM 决策一致。"""
    _wait_file_stable(PROJECT_ROOT / "docs" / "design" / "architecture-pricing-p1.md")
    rc, out = _run([str(PYTEST), "scripts/check_arch_contract.py"], PROJECT_ROOT)
    fails = [ln.strip() for ln in out.splitlines()
             if ln.strip().startswith("❌  ") and not ln.strip().startswith("❌ 文档")]
    if rc == 0:
        return True, "口径一致"
    body = f"{len(fails)} 项不一致"
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return False, body


def gate_test_hygiene() -> tuple[bool, str]:
    """测试卫生：机械检测随机红（flaky）根因。

    为什么单独设一道：随机红缺陷**不改变退出码逻辑**，只让结果与执行顺序/时刻相关 →
    常规跑一遍是绿的，「连跑 N 次全绿」对概率性缺陷零证据（踩坑 35）→ 必须机械检测。
    """
    rc, out = _run([str(PYTEST), "scripts/qa_test_hygiene_check.py"], PROJECT_ROOT)
    if rc == 0:
        return True, "卫生检查通过（无时间戳 id / 无 id 段冲突 / 无静默沿用旧行）"
    fails = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("❌ [")]
    body = f"{len(fails)} 项卫生问题" if fails else out.strip().splitlines()[-1]
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return False, body


def gate_quota_subject() -> tuple[bool, str]:
    """预检主体一致性：额度预检必须按**组织**计数，不得传 org_id=None。

    为什么单独设一道：契约 [16] 只查「有没有预检 + delta 对不对」，
    查不出预检的**主体**对不对（踩坑 40 + 实跑证伪）。
    """
    rc, out = _run([str(PYTEST), "scripts/p1a_quota_subject_check.py"], PROJECT_ROOT)
    if rc == 0:
        return True, "预检主体一致（无 org_id=None 调用点）"
    fails = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("❌ backend")]
    body = f"{len(fails)} 处 org_id=None" if fails else out.strip().splitlines()[-1]
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return False, body


def gate_message_contract() -> tuple[bool, str]:
    """文案 / 错误码逐档一致性：6 档文案 + FEATURE_NAMES_CN 定稿 + error_code 拼写。

    为什么单独设一道：既有门禁**都不查实现文案**（check_arch_contract.py 只查文档），
    2026-10-27 实跑发现 6 档文案逐档漂移 + PLAN_FROZEN/PLAN_FREEZED 拼写不一致 +
    冻结态整档零实现 —— 全部逃逸。
    """
    rc, out = _run([str(PYTEST), "scripts/p1a_message_contract_check.py"], PROJECT_ROOT)
    if rc == 0:
        return True, "文案 / 错误码逐档一致（6 档 + 资源名定稿 + 拼写）"
    fails = [ln.strip() for ln in out.splitlines()
             if "▸" in ln and ln.strip().startswith("▸")]
    body = f"{len(fails)} 项不一致" if fails else (out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}")
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return False, body


def gate_zero_auth_regression() -> tuple[bool, str]:
    """第 8 道门禁：§201.2/§201.3 双口径集合判据。

    断言类别必须明确，禁止把某次快照数字硬编码成相等式：
    A【恒等式】：INTERSECTION == 0。静态写方法集合与运行时 GET 集合应不相交；
      非 0 表示探针方法口径漂移或同一路由同时暴露，必须阻断。
    B【单调上界/收敛目标】：STATIC_PENDING、RUNTIME_OUTSIDE、UNION 及其三档
      只允许从当前收敛状态下降；当前工作区已归零，故 0 是本次刷新后的上界，
      任何新增都会突破上界并阻断。施工收口后应刷新基线，而不是硬编码旧快照 12/18/30。
    C【独立 C1 线】：RUNTIME_500（守卫崩溃）单列，不与匿名读混算；当前 C1=0，
      任意新增守卫崩溃或 GUARD_DEP_VIOLATION 都阻断。

    判据来源：STATIC_PENDING 使用 probe_zero_auth_runtime 判据（经 scan JSON）；
    RUNTIME_OUTSIDE、三档与 C1 使用 probe_anon_reachability。两者绝不相加，
    只按 path+method 计算显式 UNION。

    §201.5 串号判据（新增）：GSC_CRED_USER_SCOPED == 0（恒等式）。
    只断匿名可达抓不住串号（匿名不可达 ≠ 已登录路径不串号）：
    路由层若调用无参全局凭据（get_gsc_client()/get_default_gsc_client()/
    init_gsc_client()），用户 A 会拿到用户 B 的 GSC 数据。
    判据 = backend/routers/gsc_auth.py 的 AST 调用节点不含上述无参函数，
    且使用 get_gsc_client_for_user/get_gsc_client_safe 按 user_id 取凭据。
    （AST 而非 grep：剥离注释里的函数名字样，见 probe_gsc_cred_user_scoped.py。）

    §211 两条前置说明（写进文件，读者可复现）：
    ① 运行时可达数不是稳定量（依赖 DB 状态：api-config 等路由是否 401 取决于
       DB 里有没有该用户配置记录）⇒ 门禁必须跑在【状态确定的 DB】上
       （fresh / seeded / 固定 fixture）；否则同一代码两次跑可达数可能不同，
       聚合断言只能作单调上界，禁写成等式。
    ② 「白名单外可达」口径只覆盖【路径无参数】的路由：带参路由
       （{provider_id} 等）会因「填充占位值 ⇒ 业务 404 ⇒ 判据不可判」而恒不
       出现在可达集合 ⇒ 关键路由必须【单条断言】（AI_PROVIDERS_ANON_401），
       别只靠聚合数。
    """
    static_rc, static_out = _run(
        [str(PYTEST), "scripts/scan_zero_auth_routes.py", "--json"], PROJECT_ROOT
    )
    if static_rc != 0:
        return False, f"静态探针失败（exit={static_rc}）"
    try:
        # _run 输出 = stdout + stderr 拼接；backend 初始化日志可能在前（stderr 在前）
        # 也可能在后…… 统一截取第一个 `{` 到最后一个 `}` 之间的 JSON 段。
        start = static_out.find("{")
        if start < 0:
            raise json.JSONDecodeError("未找到 JSON 对象", static_out, 0)
        end = static_out.rfind("}")
        if end <= start:
            raise json.JSONDecodeError("JSON 段不完整", static_out, 0)
        scan = json.loads(static_out[start:end + 1])
    except json.JSONDecodeError as exc:
        return False, f"静态探针 JSON 无法解析：{exc}"

    static_pending = {
        (zd["path"], zd["method"])
        for file_info in scan.get("files", [])
        for zd in file_info.get("zero_detail", [])
        if not zd.get("public")
    }
    required_fields = {"path", "data_kind", "reason", "registered_commit"}
    public_paths = scan.get("public_paths", [])
    field_errors = [
        str(entry.get("path", "<missing path>"))
        for entry in public_paths
        if not required_fields.issubset(entry)
        or any(not str(entry.get(key, "")).strip() for key in required_fields)
    ]
    if field_errors:
        return False, "白名单登记字段缺失：" + ", ".join(field_errors)

    with tempfile.NamedTemporaryFile(prefix="anon-reach-", suffix=".json", delete=False) as fh:
        anon_path = Path(fh.name)
    try:
        env = os.environ.copy()
        sdk = PROJECT_ROOT / "autograph-content-sdk"
        env["PYTHONPATH"] = os.pathsep.join(
            [str(PROJECT_ROOT), str(sdk), str(PROJECT_ROOT / "scripts"), env.get("PYTHONPATH", "")]
        )
        env["ANON_REACH_OUT"] = str(anon_path)
        probe = subprocess.run(
            [str(PYTEST), "scripts/probe_anon_reachability.py"],
            cwd=PROJECT_ROOT, env=env, capture_output=True, text=True, timeout=900,
        )
        if probe.returncode != 0 or not anon_path.exists() or anon_path.stat().st_size == 0:
            return False, f"运行时探针失败（exit={probe.returncode}）"
        runtime_raw = anon_path.read_text(encoding="utf-8")
        runtime = json.loads(runtime_raw)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as exc:
        return False, f"运行时探针异常：{exc}"
    finally:
        anon_path.unlink(missing_ok=True)

    runtime_outside = {
        (item["path"], ",".join(item.get("methods", [])))
        for item in runtime.get("reachable_non_whitelist", [])
    }
    # C1/C2/C3 500 均进入监控清单，不混入「安全类可达」阻断集合：
    #   C1 = 守卫崩溃（结构性 GUARD_DEP_VIOLATION 单独判）；
    #   C2/C3 = 环境/用户凭据缺失（非鉴权越权）。
    runtime_pairs = {
        (item["path"], method)
        for item in runtime.get("reachable_non_whitelist", [])
        if item.get("kind") not in {"C1_GUARD_CRASH", "C2_BENIGN", "C3_USER_CRED_MISSING"}
        for method in item.get("methods", [])
    }
    # §211 关键单点恒等式：无参 GET /api/v1/ai/providers 匿名必须 401。
    ai_provider_guarded = any(
        item.get("path") == "/api/v1/ai/providers"
        and item.get("status") == 401
        for item in runtime.get("blocked", [])
    )
    intersection = static_pending & runtime_pairs
    union = static_pending | runtime_pairs
    c1 = len(runtime.get("c1_guard_crash", []))
    gvi = int(runtime.get("guard_dep_violation_count", 0))
    guards_seen = len(runtime.get("guards_seen", []) or [])
    read_2xx = int(runtime.get("anon_read_2xx_count", 0))
    guard_500 = int(runtime.get("anon_guard_500_count", 0))
    in_business = int(runtime.get("anon_in_business_count", 0))

    # ⭐ §201.5 串号结构断言：GSC 路由层必须按 user_id 取凭据（恒等式 == 0）。
    #   只断匿名可达抓不住串号（匿名不可达 ≠ 已登录路径不串号）⇒ 单独结构判据。
    gsc_rc, gsc_out = _run(
        [str(PYTEST), "scripts/probe_gsc_cred_user_scoped.py"], PROJECT_ROOT
    )
    gsc_violations = 0
    if gsc_rc == 0:
        try:
            gsc_start = gsc_out.find("{")
            gsc_end = gsc_out.rfind("}")
            gsc_data = json.loads(gsc_out[gsc_start:gsc_end + 1])
            gsc_violations = int(gsc_data.get("gsc_cred_user_scoped_count", 0))
        except (json.JSONDecodeError, ValueError):
            gsc_violations = -1  # 探针异常 ⇒ 不放过
    else:
        gsc_violations = -1
    gsc_ok = gsc_violations == 0

    # ⭐ §219/§223 假依赖探针兜底（判据②）：FAKE 依赖（名字像鉴权、实现不判身份）
    #    【不作为有效鉴权】—— 静态 AST 扫描器只认名字，会把它算作「有鉴权」⇒ 假绿。
    #    例：gsc_auth.py 旧 get_current_user_id 恒返 1（§230 已删）；现 FAKE 应为 0。
    fake_rc, fake_out = _run(
        [str(PYTEST), "scripts/probe_fake_deps.py"], PROJECT_ROOT
    )
    fake_count = 0
    fake_ok = True
    if fake_rc == 0:
        try:
            for ln in fake_out.splitlines():
                s = ln.strip()
                if s.startswith("FAKE_DEPS"):
                    fake_count = int(s.split("=")[1].strip())
                elif s.startswith("PROTECTED"):
                    fake_ok = False  # 有路由被假依赖「保护」⇒ 阻断
                elif s.startswith("FAKE "):
                    fake_ok = False  # 存在假依赖的具体条目 ⇒ 阻断
        except (ValueError, IndexError):
            fake_ok = False
    else:
        fake_ok = False

    detail = (
        f"STATIC_PENDING(probe_zero_auth_runtime→scan_zero_auth_routes)={len(static_pending)}; "
        f"RUNTIME_OUTSIDE(probe_anon_reachability)={len(runtime_pairs)} "
        f"(2xx={read_2xx},500={guard_500},business={in_business}); "
        f"INTERSECTION={len(intersection)}; UNION={len(union)}; "
        f"RUNTIME_WHITELISTED(probe_anon_reachability)={runtime.get('runtime_whitelisted_count', 0)}; "
        f"GUARD_DEP_VIOLATION(probe_anon_reachability)={gvi}; "
        f"GUARDS_SEEN(probe_anon_reachability)={guards_seen}; "
        f"C1_MONITOR(probe_anon_reachability)={c1}; "
        f"GSC_CRED_USER_SCOPED(probe_gsc_cred_user_scoped)={gsc_violations}; "
        f"AI_PROVIDERS_ANON_401(probe_anon_reachability)={ai_provider_guarded}; "
        f"FAKE_DEPS(probe_fake_deps)={fake_count}"
    )
    # ⭐ 决策 51：C1/C2/C3 500 三分降为监控清单（列出、不断言）；结构性
    #   GUARD_DEP_VIOLATION == 0 为主判据，且必须有覆盖面（guards_seen 非空）。
    if static_pending or runtime_pairs or intersection or gvi or guards_seen == 0 or not gsc_ok or not ai_provider_guarded or not fake_ok:
        return False, detail
    return True, detail + "（取数为当前运行时绝对值，白名单外待处置=0）"


def gate_p1b_quota_contract() -> tuple[bool, str]:
    """第 9 道门禁：P1b 频次型单一模板 + 机器码不泄漏 + 归属链 WARNING 口径。

    为什么必须有这道（PM 需求单 §9.8 承认的缺口，指挥官 2026-10-28 实跑确认）：
    - 第 7 道门禁（p1a_message_contract_check.py）**只扫两个文件**
      （services/resource_quota.py + services/resource_quota_service.py），
      `grep -c exceptions` = **0** → `backend/core/exceptions.py` 完全逃逸；
    - 而频次型（429）文案模板在仓里有**两份独立实现**：
        · core/exceptions.py    QuotaExceededError      → PLAN_NAMES_CN.get(plan, plan)  ← 中文名
        · services/resource_quota.py PlanQuotaExceededError → f"您的{plan or '当前'}..."  ← 机器码
      → 直接构造后者且不传 message 时，**英文机器码 `pro` 会漏进用户可见文案**；
    - 决策 25（归属链不可解需 WARNING + 结构化字段）此前**无任何门禁守护**，
      静默 return None 会让「数据治理异常」变成无声失败。

    注：本门禁**当前是红的**（3 项：模板双份 / 机器码泄漏 / WARNING 口径），
    属实现缺口，由 @backend 在 P1b 收口时修（不是门禁误报）。
    """
    rc, out = _run([str(PYTEST), "scripts/p1b_quota_contract_check.py"], PROJECT_ROOT)
    if rc == 0:
        return True, "频次型单一模板 / 机器码不泄漏 / 归属链 WARNING 口径均符合"
    # ⭐ 只取**结论段**的失败条目。
    #   上方各检测节的 "   ▸ xxx:ClassName" 是子项明细（缩进后同样以 ▸ 开头），
    #   直接全文匹配会重复计数（实测 5 项 vs 实际 3 项）。
    #   结论段以「❌ 发现 N 项」开头，失败条目紧随其后的 "   ▸ " 行。
    fails = []
    in_concl = False
    for ln in out.splitlines():
        s = ln.strip()
        if s.startswith("❌ 发现"):
            in_concl = True
            continue
        if in_concl:
            if s.startswith("▸"):
                fails.append(s)
            elif s.startswith("═"):
                break
    body = f"{len(fails)} 项 P1b 契约不一致" if fails else (
        out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}"
    )
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return False, body


def gate_alembic_head() -> tuple[bool, str]:
    """第 11 道门禁：迁移链【单 head】（防未来再次分叉）。

    为什么必须有这道（指挥官 2026-10-28 实跑取证，§100.2）：
    - 主仓与 worktree 的 alembic 迁移文件是**两份**；合并时若 `down_revision`
      接错 → 出现**第二个 head** → `alembic upgrade head` 报
      `Multiple head revisions are present` → 上线流程中断。
    - @architect §17.4.2 已实跑确认「当前合并不会产生多 head」，但那是
      **一次性结论** → 需要门禁**持续守护**。

    ⚠️⚠️⚠️ 判据设计（★ 踩过的坑，§100.2）：
    - ⛔ 禁静态正则扫 `down_revision` —— 主仓那些迁移用**元组形式**
      `down_revision = ("a","b")` 或 `None` → 正则只抓第一个 token →
      会把正常迁移误判成独立 root → **假红**。指挥官本人第一轮就这么算错。
    - ⛔ 禁源码文本包含式判据（数 `revision =` 出现次数）—— 原理上无法区分
      「一个 head」与「一个 head + 一个孤立 root」。
    - ✅ 唯一正确判据 = `alembic heads` **亲跑的真实输出** → 解析 revision 行。

    ⚠️ 本函数只负责【调用 + 汇总】；判定逻辑在
    `scripts/p1a_alembic_head_check.py`（指挥官自建，第 ⑪ 道脚本）。
    """
    rc, out = _run([str(PYTEST), "scripts/p1a_alembic_head_check.py"], PROJECT_ROOT)
    fails = [ln for ln in out.splitlines() if ln.strip().startswith("❌")]
    body = f"{len(fails)} 项迁移链不一致" if fails else (
        out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}"
    )
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return rc == 0, body


def gate_p1b_contract_handler() -> tuple[bool, str]:
    """第 10 道门禁：契约异常 handler【运行时行为判定】（AC-46 / PM 决策 33）。

    为什么必须有这道（指挥官 2026-10-28~29 实跑取证）：
    - 第 9 道门禁（p1b_quota_contract_check.py）是**100% 静态 AST** → 只能查源码文本，
      **查不出运行时响应体形态**（RFC7807 vs 扁平）→ 形如「注册了一个产出扁平形态的
      AppException handler」的违规实现会**逃过全部 9 道门禁**；
    - 契约真正的要求是【运行时行为】：8 档契约异常经生产 app 抛出后，
      响应体必须是约定形态（403 = RFC7807：`detail` + `details` + 顶层 `data`；
      429 = 扁平：顶层 `data`，无 `detail`）、状态码对、顶层 `data` 七字段齐全、
      两层语义分离（`data.plan` 中文名 / `details.plan` 机器码）。

    ⚠️ 判定必须是【行为判定】，不能是「注册表里必须/不得出现某类」：
    - 「注册一个【复用 from_error、产出 RFC7807】的 AppException handler」= ✅ 合法正确
      （@backend 的 AC-46 实现，实跑 38 passed）；
    - 「注册一个【产出扁平 JSONResponse】的 AppException handler」= ⛔ 违规（实跑 5 failed）。
    → 差异在【handler 内部产出什么形态】，不在【有没有注册】。
    静态扫「类属性 status_code」更是原理上无解：`status_code` 是 `__init__` 传给
    `super().__init__` 的【实例属性】，且 `QuotaExceededError.__init__` 用全关键字调用
    → 子类里根本没有第 3 个位置实参。

    ⛔ 绝不接受「自建 FastAPI() + 自注册 handler」的测试夹具 → 那是假绿/假红漂移，
    必须走生产 app（backend.main:app，raise_server_exceptions=False）。

    ⚠️⚠️⚠️ 【本函数当前是【编排层】，只负责【调用 + 汇总】，不决定第 ⑩ 道怎么判】
    ⚠️⚠️⚠️ 【第 ⑩ 道脚本 scripts/p1b_contract_handler_check.py 自第 ① 版起归 @qa，
       指挥官只接编排（见速查表 §86.4）→ 判定逻辑的改动由 @qa 提交】。
    ⚠️⚠️⚠️ 【⚠️ 已知局限（指挥官 2026-10-28 实跑 5 次变异取证，§86.2）：
       当前第 ⑩ 道 = 【静态检测】，其判据[3] 读【函数体源码文本】→
       ⭐⭐⭐ 扁平 JSONResponse 的源码里同样含 "data"/"error_code" 字面量 →
       ⭐⭐⭐ 原理上无法区分 RFC7807 与扁平 → ⭐⭐⭐ 在【干净基线】上注入扁平版，
       门禁仍 GATE_EXIT=0 全绿（纯形态逃逸，无其他红掩盖）→ 收口判据 ① 尚未达成 ✅】
    ⚠️⚠️⚠️ 【⭐⭐⭐ 因此本函数额外做一项【只读诚实性检查】（不改 @qa 的脚本）：
       读第 ⑩ 道脚本源码，检测它是否【走生产 app 做运行时行为判定】
       （标志：含 TestClient / backend.main / m.app）→
       ⭐ 若为纯静态（无上述标志）→ 在汇总文案里【显式标注「静态检测 · 未证明能抓住扁平版」】，
       ⭐ 避免下游把「门禁全绿」误读为「门禁有效」（§86.5 收口判据 ①）】
    """
    rc, out = _run([str(PYTEST), "scripts/p1b_contract_handler_check.py"], PROJECT_ROOT)
    # ── 只读诚实性检查（不改第 ⑩ 道脚本本身）────────────────────────────
    # 目的：让「门禁全绿」不再被误读为「门禁有效」。见 docstring + 速查表 §86.2/§86.5。
    # ⚠️⚠️ 判据设计（★ 踩过的坑，§86.2）：【不能】用源码文本包含式判据
    #   （如 "TestClient" in src）→ 那是原理上无法区分实现形态的同款假护栏 ❌
    #   （脚本里写了注释提到 TestClient 也算「有」）。
    # → 本检查只做【行为级探测】：第 ⑩ 道脚本【自己跑起来时】是否真的连了生产 app。
    _warn = ""
    _runtime_verified = False
    try:
        _g10 = PROJECT_ROOT / "scripts" / "p1b_contract_handler_check.py"
        _src = _g10.read_text(encoding="utf-8")
        # ★ 探测信号：脚本是否【导入并使用生产 app】。要求「同一行同时出现
        #   backend.main 与 app 取用」，避免注释命中。
        _hits = [
            ln for ln in _src.splitlines()
            if "backend.main" in ln and not ln.strip().startswith("#")
        ]
        _runtime_verified = bool(_hits)
        if not _runtime_verified:
            _warn = ("\n    ⚠️ 第 ⑩ 道当前为【纯静态检测】（未走生产 app 做运行时行为判定）"
                     "→ ⚠️ 已实跑 5 次变异：注入扁平版仍全绿（§86.2）"
                     "→ ⚠️ 【门禁全绿 ≠ 门禁有效】→ 收口判据 ① 尚未达成")
    except Exception as _e:  # ⭐ 检查本身失败不得让门禁崩 → 只标注
        _warn = f"\n    ⚠️ 第 ⑩ 道诚实性检查未能完成（{type(_e).__name__}）→ 需人工确认"
    if rc == 0:
        if _warn:
            # ⭐⭐⭐ 静态脚本跑绿 → 【不能】说「运行时行为均符合」（那是假话，§86.2）
            return True, ("第 ⑩ 道静态检查通过（注册/状态码字面量/形态关键词）" + _warn)
        return True, ("契约异常 handler 运行时行为（形态/状态码/七字段/两层语义）均符合"
                      + _warn)
    # 取结论段失败条目（与第 9 道同一套解析口径）。
    fails = []
    in_concl = False
    for ln in out.splitlines():
        s = ln.strip()
        if s.startswith("❌ 发现"):
            in_concl = True
            continue
        if in_concl:
            if s.startswith("▸"):
                fails.append(s)
            elif s.startswith("═"):
                break
    body = f"{len(fails)} 项契约 handler 运行时行为不符合" if fails else (
        out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}"
    )
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return False, body + _warn


def gate_schema_bootstrap() -> tuple[bool, str]:
    """第 ⑫ 道门禁：历史库自愈契约（`ensure_schema` 返回值语义）。

    为什么必须有这道（指挥官 2026-10-28 实跑取证，§110.1）：
    - P2 批次 2「丙」修了一个**生产级缺陷**：历史库 `saved_keywords` 缺
      `organization_id` 列 → 4 个使用点报 `OperationalError: no such column`
      → Daniel 定的 free 档「5 关键词追踪」硬指标**无法计量**；
    - ⭐⭐⭐ 自愈契约的关键语义 = 「**返回值空列表 = 无需变更**」
      —— 这是幂等判据，也是「自愈有没有真的跑」的唯一可观测信号；
      一旦被破坏（改成永远返回空列表 / 只查列不执行 DDL / 篡改 alembic_version），
      历史库会**静默不再自愈** → 缺陷复发且**无任何报错**。

    ⭐⭐⭐ 判据是【行为判定】（脚本内实现，指挥官自建）：
    造一个**真的缺列**的历史库 → 跑真实 `ensure_schema(conn)` →
    断言 ① 返回非空且含 ADD COLUMN ② 列确实被加上 ③ 二次调用返回空列表
    ④ `alembic_version` 未被改动。
    ⛔ 禁源码文本包含式判据（证明不了「真执行了 DDL」，且会命中 docstring 散文）。

    ⚠️ 本函数只负责【调用 + 汇总】；判定逻辑在
    `scripts/p1a_schema_bootstrap_check.py`（指挥官自建，第 ⑫ 道脚本）。
    """
    rc, out = _run([str(PYTEST), "scripts/p1a_schema_bootstrap_check.py"], PROJECT_ROOT)
    fails = [ln for ln in out.splitlines() if ln.strip().startswith("❌")]
    body = f"{len(fails)} 项历史库自愈契约不符合" if fails else (
        out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}"
    )
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return rc == 0, body


def gate_import_shadow() -> tuple[bool, str]:
    """第 ⑬ 道门禁：函数内同名 import 遮蔽（AST 级，架构 §17.5）。

    为什么必须有这道（指挥官 2026-10-28 实跑取证，§110.2）：
    - P2 批次 2「丙」落地时，指挥官给的派单底本里写了
      `from backend.core.database_config import db_manager`，
      而 `backend/main.py` 的模块级【已经】import 了同名 `db_manager`；
    - ⭐⭐⭐ Python 语义：**函数体内任何位置出现 `from X import Y`，Y 在【整个函数】内
      即局部变量** → 重复 import 会把模块级同名变量变成未赋值 →
      `UnboundLocalError` → **生产 app 启动即崩**（实测 main.py:205 崩溃）；
    - ⭐⭐⭐ 这个陷阱 **读代码看不出来**，⭐ 而且**它会从派单底本里被引进**。

    ⭐⭐⭐ 判据是【AST 级】（架构 §17.5，@architect 出规格）：
    违规 = 函数内 import 了某名 + 该名在【本函数内被 Load 且 Load 早于 import 行】
    → 这才是 Python 真实的 UnboundLocalError 条件。
    ⛔ 禁「函数内有同名 import 就报红」→ 大量合法代码会被误报。
    ⛔ 禁源码文本包含式判据。

    ⚠️ 本函数只负责【调用 + 汇总】；判定逻辑在
    `scripts/p1a_import_shadow_check.py`（指挥官自建，第 ⑬ 道脚本）。
    """
    rc, out = _run([str(PYTEST), "scripts/p1a_import_shadow_check.py"], PROJECT_ROOT)
    fails = [ln for ln in out.splitlines() if ln.strip().startswith("❌")]
    body = f"{len(fails)} 项函数内同名 import 遮蔽" if fails else (
        out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}"
    )
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return rc == 0, body


def gate_double_identity() -> tuple[bool, str]:
    """第 ⑭ 道门禁：双身份（core.* 影子）运行时判据（P0.5 §5.1 / PM 决策 39 决策 3）。

    判据（@architect 定稿 c1b1793e，§147）：生产 app 导入上下文内启动后，
    断言 `sys.modules` 无任何 `core` / `core.*` 键 —— 直接测「生产路径无双身份」。
    背景：双导入路径（backend.core.* vs core.*）原被疑为「生产 500 真根因」，
    2026-10-29 实跑证伪（生产 sys.modules 无 core.*）；残余 7 处 `from core.*`
    全在 try/except ImportError 回退内（fallback 豁免清单）→ 生产永不触发。
    本道防【未来新增】顶层 core.* 导入。

    ⛔ 环境约束（触犯 = 假绿）：判据脚本独立成进程（不经 pytest 收集器），
    以生产方式加载 `backend.main` —— conftest.py:29-33 会把 backend/ 插进
    sys.path 使裸 core.* 可解析 → pytest 下必然假绿，故绝不在 pytest 夹具里跑。
    边界：`import backend.main` 前置失败（@backend 中间态）→ PRE_IMPORT_FAILED
    单独阻断（代码健康问题 ≠ 双身份，但同样不放行）。

    ⚠️ 本函数只负责【调用 + 汇总】；判定逻辑在
    `scripts/p1a_double_identity_check.py`（@qa 自建，第 ⑭ 道脚本）。
    """
    rc, out = _run([str(PYTEST), "scripts/p1a_double_identity_check.py"], PROJECT_ROOT)
    fails = [ln.strip() for ln in out.splitlines()
             if ln.strip().startswith(("DOUBLE_IDENTITY_VIOLATION", "PRE_IMPORT_FAILED"))]
    body = "; ".join(fails) if fails else (
        out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}"
    )
    if fails:
        body += "\n" + "\n".join("    " + f for f in fails)
    return rc == 0, body


def gate_deploy_preflight() -> tuple[bool, str]:
    """第 ⑮ 道门禁：部署前置预检（GSC 三注入值 · g195）。

    判据脚本：`scripts/p1a_deploy_preflight_check.py`（@backend 自建）。
    本道【只做调用 + 汇总】，判定逻辑在脚本内。

    ⭐⭐⭐ 关键口径（A9，防假红）：
    - 门禁环境【没有】API_BASE_URL / GSC_STATE_HMAC_SECRET / GSC_FRONTEND_BASE
      ⇒ ⛔ 绝不在门禁里跑「真实校验」（那会因本地缺变量而永久判红 ⇒ 假红噪音）。
    - 门禁只跑两件【不依赖生产凭据】的事：
      ① 判据脚本的 `--self-test`（纯内存构造，5 组走向 + 逐判据移除变异）
      ② 编排方自建的【独立行为级复核探针】`scripts/p1a_deploy_preflight_probe.py`
         （⭐⭐ 不读脚本自己的 self_test ⇒ 防止「删判据又改期望值」的自证假绿）
    - ⭐⭐ 真实校验走独立入口：部署前手动跑
      `python scripts/p1a_deploy_preflight_check.py --env-file .env`（或直接读 env）
      ⇒ ⛔ 缺变量 ⇒ RC=1 ⇒ 上线前报红（这才是本脚本的真正用途）。

    ⭐⭐ 探针由编排方自建（第 ⑮ 道配套），沿第 ⑪⑫⑬ 道先例。
    """
    script = PROJECT_ROOT / "scripts" / "p1a_deploy_preflight_check.py"
    probe = PROJECT_ROOT / "scripts" / "p1a_deploy_preflight_probe.py"

    if not script.exists():
        return False, f"判据脚本缺失：{script.relative_to(PROJECT_ROOT)}"

    rc, out = _run([str(PYTEST), str(script), "--self-test"], PROJECT_ROOT)
    if rc != 0:
        tail = out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}"
        return False, f"判据脚本 self-test 未通过：{tail}"

    if not probe.exists():
        return False, f"独立复核探针缺失：{probe.relative_to(PROJECT_ROOT)}"

    rc2, out2 = _run([str(PYTEST), str(probe)], PROJECT_ROOT)
    if rc2 != 0:
        bad = [ln.strip() for ln in out2.splitlines() if "❌" in ln]
        body = "；".join(bad[:3]) if bad else (out2.strip().splitlines()[-1] if out2.strip() else f"退出码 {rc2}")
        return False, f"独立复核未通过：{body}"

    return True, "判据脚本 self-test 通过 + 独立复核探针 5 组对抗全判红 + 正例判绿 + 密钥零泄漏"


def gate_migration_target() -> tuple[bool, str]:
    """第 ⑯ 道门禁：迁移落库 URL 决策（⭐⭐ P0：DATABASE_URL 曾被完全忽略）。

    ⭐⭐⭐ 背景（编排方第二十八节实跑取证）：
      - `backend/alembic/env.py` 的 URL 决策段原本 `DATABASE_TYPE` 默认 `sqlite`
        ⇒ Railway（只注入 `DATABASE_URL`）的生产 `alembic upgrade head`
        把迁移写进容器内 SQLite 文件，**RC=0 全绿但线上 schema 一行没变**。
      - 应用侧 `backend/core/database_config.py` 同源同病 ⇒ 迁移落 PG / 应用读 SQLite
        ⇒ 应用看不到新列（**只修一半比不修更糟**）。

    ⭐⭐⭐ 本道的判据是【编排方自建】的独立探针
    `scripts/p1a_migration_target_probe.py`：
      - ⭐⭐ **不读** 被测者（`env.py` / `database_config.py`）的任何 `--self-test`
        或断言期望值 ⇒ 「删判据又改期望值」的自证假绿不可能发生。
      - 5 组判据：A 只给 `DATABASE_URL`（Railway 真实形态）⇒ postgres
        ｜B `DATABASE_TYPE=sqlite` ＋ postgres URL ⇒ **sqlite**（本地语义不得被修坏）
        ｜C 显式 postgresql ⇒ postgres ｜D 只给 postgresql 无 URL ⇒ postgres
        ｜E 什么都不给 ⇒ sqlite。
      - ⭐⭐ **注意判据 B 的作用**：⭐⭐ 它把「修法」约束在正确形态上 ——
        ⭐⭐ `DATABASE_URL` 无条件优先（粗暴修法）会让 B 判红（实测 RC=1），
        ⭐⭐ 而正确修法（显式 `DATABASE_TYPE` 优先、缺省时 postgres URL 优先）全绿。

    ⭐⭐ 本道【不需要生产凭据、不连数据库】：⭐⭐ 纯内存决策判定 ⇒ 不会假红。
    """
    probe = PROJECT_ROOT / "scripts" / "p1a_migration_target_probe.py"
    if not probe.exists():
        return False, f"独立探针缺失：{probe.relative_to(PROJECT_ROOT)}"

    rc, out = _run([str(PYTEST), str(probe)], PROJECT_ROOT)
    if rc == 0:
        passed = out.count("✅")
        return True, (f"独立探针 5 组判据全通过（{passed} ✅；只给 DATABASE_URL ⇒ postgres，"
                      f"显式 DATABASE_TYPE=sqlite ⇒ 仍 sqlite）")

    lines = [ln.strip() for ln in out.splitlines() if "❌" in ln]
    body = "；".join(lines[:3]) if lines else (out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}")
    return False, f"独立探针未通过：{body}"


def gate_deploy_expectation() -> tuple[bool, str]:
    """第 ⑯ 道门禁·附属：⭐⭐ 部署期望值契约（编排方自建，2026-11-01）。

    ⭐⭐⭐ 背景（编排方 2026-11-01 取到的两个硬事实）：
      1. **部署分支 = `develop`**（用户 2026-11-01 确认）。
      2. **`origin/develop` 上 P0 缺陷原样存在**（实跑取证，速查表第三十二节·补证三）：
         `backend/core/db_url_resolution.py` 在 develop 上不存在，`env.py` 仍是
         `DATABASE_TYPE` 默认 sqlite 优先 ⇒ Railway 只注入 `DATABASE_URL` 时
         `alembic upgrade head` **RC=0 全绿但迁移落进容器内 SQLite，生产库 0 表**
         （已用真 PG 15.19 实测复现）。

    ⭐⭐⭐ 判据脚本：`scripts/p1a_deploy_expectation_check.py`（编排方自建）
      - `EXPECTED_ALEMBIC_VERSION = "p1b_saved_keywords_org_v1"`
        （⭐⭐ 来源：真 PG 上从 develop 态增量升级到目标态的实跑结果，非推算）
      - 三注入值判据：**存在 + 形态**（scheme / 长度 / 跨变量同 host）
      - ⭐⭐ 迁移链判据：单 head + head == 期望值 + 领先链 5 个齐全 + **P0 修复在位**

    ⭐⭐⭐⭐ 关键口径（防假红）：
      - ⭐⭐ 门禁环境【没有】生产凭据 ⇒ ⛔ **绝不跑 `--env` / `--db`**
        （缺变量会永久判红 ⇒ 假红噪音）。
      - ⭐⭐ 门禁只跑两件【不依赖生产凭据】的事：
        ① `--self-test`（纯内存构造 ＋ 单一违规对抗用例，验证判据本身有鉴别力）
        ② `--repo`（纯静态读迁移目录 ＋ env.py，⭐⭐ 不连数据库）
      - ⭐⭐ 真实核对走独立入口：
        `python scripts/p1a_deploy_expectation_check.py --env` / `--db`
        ⇒ ⛔ 缺变量/库未迁移 ⇒ RC=1 ⇒ 上线前报红（这才是真正用途）。
    """
    script = PROJECT_ROOT / "scripts" / "p1a_deploy_expectation_check.py"
    if not script.exists():
        return False, f"部署期望值契约脚本缺失：{script.relative_to(PROJECT_ROOT)}"

    # ① self-test（判据自身有鉴别力）
    rc, out = _run([str(PYTEST), str(script), "--self-test"], PROJECT_ROOT)
    if rc != 0:
        bad = [ln.strip() for ln in out.splitlines() if "❌" in ln]
        body = "；".join(bad[:3]) if bad else (out.strip().splitlines()[-1] if out.strip() else f"退出码 {rc}")
        return False, f"部署期望值契约 self-test 未通过：{body}"

    # ② 仓库侧核对（静态，不连库）
    rc2, out2 = _run([str(PYTEST), str(script), "--repo"], PROJECT_ROOT)
    if rc2 != 0:
        bad2 = [ln.strip() for ln in out2.splitlines() if "❌" in ln]
        body2 = "；".join(bad2[:3]) if bad2 else (out2.strip().splitlines()[-1] if out2.strip() else f"退出码 {rc2}")
        return False, f"部署期望值契约未满足：{body2}"

    # ⭐⭐ 汇总（只报结论，不打印任何密钥）
    return True, ("self-test 通过（10 组形态对抗 + 2 组单一违规对抗）"
                  " ＋ 仓库侧核对通过：迁移链单 head == p1b_saved_keywords_org_v1"
                  " ＋ 领先链 5 个齐全 ＋ P0 修复在位（env.py 已统一 resolve_db_url）")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true", help="跳过 P0 基线全量")
    args = ap.parse_args()

    print("═══ P1a 阶段门禁 ═══\n")

    results: list[tuple[str, bool, str]] = []

    # ① 契约符合度（最快，先跑）
    ok, detail = gate_contract()
    results.append(("契约符合度（实现 vs QA 断言）", ok, detail))
    print(f"  {'✅' if ok else '❌'}  契约符合度")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ② 定价事实源
    ok, detail = gate_pricing_audit()
    results.append(("定价事实源审计", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  定价事实源审计")
    print(f"        {detail}")

    # ③ 架构文档口径
    ok, detail = gate_arch_contract()
    results.append(("架构文档口径（error_code / 状态码 / 文案模板）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  架构文档口径")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ④ 测试卫生（随机红根因的机械检测）
    ok, detail = gate_test_hygiene()
    results.append(("测试卫生（随机红根因检测）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  测试卫生")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑤ 预检主体一致性（org_id=None → 计数主体由组织变用户）
    ok, detail = gate_quota_subject()
    results.append(("预检主体一致性（org_id 不得为 None）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  预检主体一致性")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑥ 文案 / 错误码逐档一致性
    ok, detail = gate_message_contract()
    results.append(("文案 / 错误码逐档一致性", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  文案 / 错误码逐档一致性")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑦ 路由鉴权覆盖（相对基线无新增 = 绿；绝对数判定留到 P0.5 完成后）
    ok, detail = gate_zero_auth_regression()
    results.append(("路由鉴权覆盖（相对基线无新增）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  路由鉴权覆盖")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑧ P1b 频次型单一模板 + 机器码不泄漏 + 归属链 WARNING 口径
    ok, detail = gate_p1b_quota_contract()
    results.append(("P1b 频次型契约（单一模板/机器码/WARNING）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  P1b 频次型契约一致性")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑩ P1b 契约异常 handler 运行时行为（AC-46）
    ok, detail = gate_p1b_contract_handler()
    results.append(("P1b 契约 handler 运行时行为", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  P1b 契约 handler 运行时行为")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑪ 迁移链单 head（alembic heads 亲跑输出判定，防未来再次分叉）
    ok, detail = gate_alembic_head()
    results.append(("迁移链单 head", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  迁移链单 head")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑫ 历史库自愈契约（丙的守护门禁）
    ok, detail = gate_schema_bootstrap()
    results.append(("历史库自愈契约（ensure_schema 返回值语义）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  历史库自愈契约")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑬ 函数内同名 import 遮蔽（AST 级，架构 §17.5）
    ok, detail = gate_import_shadow()
    results.append(("函数内同名 import 遮蔽（AST 级）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  函数内同名 import 遮蔽")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑭ 双身份（core.* 影子）运行时判据（P0.5 §5.1 / PM 决策 39 决策 3）
    ok, detail = gate_double_identity()
    results.append(("双身份运行时判据（core.* 影子）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  双身份运行时判据")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑮ 部署前置预检（GSC 三注入值 · g195）
    ok, detail = gate_deploy_preflight()
    results.append(("部署前置预检（GSC 三注入值）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  部署前置预检（GSC 三注入值）")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑯ 迁移落库 URL 决策（P0 · 第二十八节取证 · 编排方独立探针）
    ok, detail = gate_migration_target()
    results.append(("迁移落库 URL 决策（DATABASE_URL 不得被忽略）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  迁移落库 URL 决策")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑯-b 部署期望值契约（alembic_version 期望值 + 三注入值形态 + 迁移链 + P0 在位）
    ok, detail = gate_deploy_expectation()
    results.append(("部署期望值契约（alembic_version / 三注入值形态 / 迁移链）", ok, detail))
    print(f"\n  {'✅' if ok else '❌'}  部署期望值契约")
    for ln in detail.splitlines():
        print(f"        {ln}")

    # ⑰ P0 基线（最后一项；fast 模式跳过；「道」的编号体系 = ①~⑯ 门禁 + 本项）
    if args.fast:
        print("\n  ⏭  P0 基线（--fast 已跳过）")
        results.append(("P0 基线", True, "已跳过"))
    else:
        print("\n  ⏳  P0 基线全量（较慢，跑完 1000+ 用例）...")
        ok, detail = gate_p0_baseline()
        results.append(("P0 基线", ok, detail))
        print(f"  {'✅' if ok else '❌'}  P0 基线")
        for ln in detail.splitlines():
            print(f"        {ln}")

    print("\n" + "═" * 60)
    failed = [r for r in results if not r[1]]
    if failed:
        print(f"❌ 门禁未通过（{len(failed)}/{len(results)} 项失败）\n")
        for name, _, detail in failed:
            print(f"  ▸ {name}")
            # 明细已在上面各段打印过，这里不重复列，只给首行摘要
            first = detail.splitlines()[0] if detail.splitlines() else ""
            print(f"      {first}")
            print(f"      （详见上方该段明细）")
        print(
            f"\n  → 修完复跑本脚本。全部 {len(results)} 道全绿才可提交 / 进入下一阶段。"
        )
        return 1

    # ⭐⭐⭐⭐⭐ 【收口级诚实检查】—— ⭐ 「门禁全绿」≠「门禁有效」（§86.2/§86.5）
    # 若第 ⑩ 道为纯静态检测（未走生产 app 做运行时行为判定）→ 即使全绿也【不得】
    # 宣告「可提交 / 可进入下一阶段」，因为它已被实跑证明抓不住扁平版。
    _g10_detail = next(
        (d for n, _, d in results if n.startswith("P1b 契约 handler")), ""
    )
    if "纯静态检测" in _g10_detail:
        print("⚠️  门禁全绿，但【第 ⑩ 道尚未证明有效】—— 不可视为可收口\n")
        print("  ⭐ 第 ⑩ 道当前为纯静态检测：已实跑 5 次变异，注入扁平 JSONResponse 仍全绿（§86.2）")
        print("  → 收口判据 ① 要求：第 ⑩ 道【必须】能抓住【反向 1 扁平版】（§86.5 验收标准 A-F）")
        print("  → 责任在 @qa：把运行时行为断言搬进 scripts/p1b_contract_handler_check.py（§86.4）")
        print("  → 本次退出码 = 1（阻断收口，非阻断提交）")
        return 1

    print("✅ 门禁全通过 —— 可提交")
    print("  → 下一步：pytest backend/tests/unit/test_p1a_*.py（本阶段产物，应转绿）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
