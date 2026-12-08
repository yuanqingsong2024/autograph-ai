#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""L1-STRIP 变异验证：证明 test_login_strip.py 对目标缺陷有鉴别力。

做法：对 backend/routers/auth.py 依次施加 3 个「还原成旧代码」的变异，
每跑一次关键用例，断言其**转红**；最后从备份还原，断言**转绿**。
任何一步不符 ⇒ 脚本退出码非 0。⛔ 结束时必须把源码还原到 git HEAD 态。
"""
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("/Volumes/software/new-code/autograph.ai/.worktrees/t_l1_fix_strip")
AUTH = REPO / "backend/routers/auth.py"
TEST = "backend/tests/unit/test_login_strip.py"
PY = "/Volumes/software/new-code/autograph.ai/backend/venv/bin/python"

# 三个变异：(名称, 定位串, 替换串, 预期转红的用例表达式)
MUTATIONS = [
    (
        "M1: 去掉 username strip（还原 user_login.username 直入查询）",
        'login_username = (user_login.username or "").strip()',
        'login_username = user_login.username',
        "test_username_leading_space_succeeds or test_username_trailing_space_succeeds",
    ),
    (
        "M2: 还原单阶段口令比对（去掉两阶段空白容忍）",
        "if not _password_matches_with_whitespace_tolerance(",
        "if not verify_password(",
        "test_password_with_surrounding_space_succeeds",
    ),
    (
        "M3: 拒登不写审计日志（audit 变 no-op）",
        "    logger.warning(\n        \"登录被拒（reason=%s, username=%r, elapsed_ms=%.1f）\",\n        reason,\n        username,\n        elapsed_ms,\n    )",
        "    pass  # 变异：审计被移除",
        "test_user_not_found_logs_reason or test_password_mismatch_logs_reason",
    ),
]


def run(expr: str) -> tuple:
    """跑指定用例表达式，返回 (exit_code, tail)。"""
    cmd = ["env", "-u", "PYTHONPATH", "-u", "VIRTUAL_ENV", PY, "-m", "pytest",
           TEST, "-q", "-p", "no:cacheprovider", "-k", expr]
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=300)
    tail = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode, (tail[-1] if tail else "")


def main() -> int:
    backup = AUTH.with_suffix(".py.l1_backup")
    shutil.copy2(AUTH, backup)
    original = backup.read_text(encoding="utf-8")

    failures = []
    try:
        # 基线：还原态应全绿
        AUTH.write_text(original, encoding="utf-8")
        code, tail = run("TestStripFix or TestRejectObservability or TestTimingFingerprint or TestStillRejected")
        print(f"[基线·还原态] exit={code} {tail}")
        if code != 0:
            failures.append("基线（还原态）应全绿，实际转红")

        for name, old, new, expr in MUTATIONS:
            mutated = original.replace(old, new, 1)
            if mutated == original:
                failures.append(f"{name} → 定位串未命中，变异未生效")
                continue
            AUTH.write_text(mutated, encoding="utf-8")
            code, tail = run(expr)
            verdict = "转红✓" if code != 0 else "仍绿✗(无鉴别力)"
            print(f"[{name}] exit={code} {tail}  → {verdict}")
            if code == 0:
                failures.append(f"{name} 变异后关键用例仍绿（无鉴别力）")

        # 还原
        AUTH.write_text(original, encoding="utf-8")
        code, tail = run("TestStripFix or TestRejectObservability or TestTimingFingerprint or TestStillRejected")
        print(f"[还原后] exit={code} {tail}")
        if code != 0:
            failures.append("还原后应转绿，实际仍红（还原失败）")
    finally:
        # ⛔ 无论成败都还原源码
        shutil.copy2(backup, AUTH)
        backup.unlink(missing_ok=True)

    if failures:
        print("\n=== 变异验证未通过 ===")
        for f in failures:
            print(" -", f)
        return 1
    print("\n=== 变异验证通过：3 个变异均被关键用例捕获，还原后转绿 ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())