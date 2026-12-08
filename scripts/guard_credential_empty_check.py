#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
凭据门禁 `guard-credential-leak.sh` 第 1b 节「零值语义」双向自测

@背景（任务 t_ac5fb5ee）：第 1b 节原空转自检把「磁盘无凭据文件（合法）」与
「有凭据文件但过滤规则吃空（真·假绿灯）」混为一谈，导致干净 worktree 必须用
`--no-verify` 才能提交。修复后需用本自测永久锁定「区分两种零值」的语义。

⛔ 全部在【隔离临时仓库】执行，绝不碰工作区真实凭据文件；
   构造的「敏感值」均为占位/自造串，非任何真实凭据（红线：不得打印/落盘真实凭据）。

变异矩阵：
  A  环境无任何凭据文件                          → 期望 1b 节放行（合法空转），整体 exit=0
  B  存在凭据文件，但敏感值全被占位符过滤吃掉      → 期望 1b 节判红（真·过滤吃空），整体 exit=1
  C  存在凭据文件，且敏感值可正常参与比对          → 期望 1b 节放行且「比对了 N 个敏感值」N>0，整体 exit=0

用法（standalone，⛔ 非 pytest 收集）：
  python3 scripts/guard_credential_empty_check.py
  退出码 0 = 三项全部符合期望；非 0 = 语义回归（门禁失效或误判）。
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
GUARD = REPO / "scripts" / "guard-credential-leak.sh"

# ⛔ 临时凭据文件用的自造占位值（非真实凭据；仅为触发过滤/比对逻辑）
FAKE_ENV = """SMTP_PASSWORD={smtp_pw}
JWT_SECRET={jwt_secret}
GSC_CREDENTIALS_PATH=/some/path
"""

# 一个「可正常比对」的敏感值：>=8 字符、非占位符、不命中路径/布尔排除规则
COMPARABLE_VALUE = "selftest-not-a-real-secret-0123456789"
# 一个「会被占位符过滤吃掉」的敏感值：命中 case "$v" in your_*|YOUR_*) 过滤分支
FILTERED_VALUE = "YOUR_SELFTEST_PLACEHOLDER_VALUE"


def _run(cmd: list[str], cwd: pathlib.Path) -> tuple[int, str]:
    """在 cwd 下运行命令，返回 (退出码, 合并输出)。"""
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr)


def _init_sandbox() -> pathlib.Path:
    """建一个隔离 git 仓库：装好 .gitignore（覆盖凭据路径）+ 一个已跟踪占位文件。"""
    d = pathlib.Path(tempfile.mkdtemp(prefix="guard_empty_check_"))
    (d / "scripts").mkdir()
    shutil.copy2(GUARD, d / "scripts" / "guard-credential-leak.sh")
    (d / ".gitignore").write_text(
        "deploy/docker/.env.test\n"
        "deploy/docker/.env.qa-credentials\n"
        "backend/.env.production\n"
        "backend/.env\n"
        ".env\n",
        encoding="utf-8",
    )
    (d / "tracked.txt").write_text("占位已跟踪文件，便于 git grep 扫描\n", encoding="utf-8")
    (d / "deploy" / "docker").mkdir(parents=True, exist_ok=True)
    _run(["git", "init", "-q"], d)
    _run(["git", "config", "user.email", "selftest@example.invalid"], d)
    _run(["git", "config", "user.name", "selftest"], d)
    _run(["git", "add", ".gitignore", "tracked.txt"], d)
    _run(["git", "commit", "-q", "-m", "selftest sandbox"], d)
    return d


def _section_1b_output(out: str) -> str:
    """截取 1b「按值比对」节到下一节之间的输出，便于精确断言该节行为。"""
    start = out.find("真实凭据值是否出现在已跟踪内容中")
    if start == -1:
        return out
    rest = out[start:]
    nxt = rest.find("1c ·")
    return rest if nxt == -1 else rest[:nxt]


def scenario_a_no_files() -> tuple[bool, str]:
    """A：环境无任何凭据文件 ⇒ 1b 节合法空转放行，整体 exit=0。"""
    d = _init_sandbox()
    try:
        rc, out = _run(["bash", "scripts/guard-credential-leak.sh"], d)
        sec = _section_1b_output(out)
        checks = [
            ("整体 exit=0", rc == 0),
            ("1b 节报『合法空转』", "环境无凭据文件，本节无值可比对（合法空转）" in sec),
            ("1b 节未判『空转假绿灯』", "空转假绿灯" not in sec),
            ("1b 节未判红", "[不通过]" not in sec),
            # 合法空转时不应谎报「已跟踪内容中未出现真实凭据值」（没比对就没依据）
            ("零值时不谎报『未出现真实凭据值』", "已跟踪内容中未出现真实凭据值" not in sec),
        ]
        return all(ok for _, ok in checks), "\n".join(
            f"    {'PASS' if ok else 'FAIL'} {name}" for name, ok in checks
        ) + f"\n    (exit={rc})"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def scenario_b_filtered_to_zero() -> tuple[bool, str]:
    """B（变异）：存在凭据文件但敏感值全被过滤吃掉 ⇒ 1b 节判红，整体 exit=1。"""
    d = _init_sandbox()
    try:
        # 写入敏感键，但值全部命中占位符/路径过滤 ⇒ value_checked 仍为 0
        (d / "deploy" / "docker" / ".env.test").write_text(
            FAKE_ENV.format(smtp_pw=FILTERED_VALUE, jwt_secret=FILTERED_VALUE),
            encoding="utf-8",
        )
        rc, out = _run(["bash", "scripts/guard-credential-leak.sh"], d)
        sec = _section_1b_output(out)
        checks = [
            ("整体 exit=1（判红）", rc == 1),
            ("1b 节判『空转假绿灯』", "空转假绿灯" in sec),
            ("1b 节点明『存在凭据文件』", "存在" in sec and "凭据文件" in sec),
            ("1b 节有 [不通过]", "[不通过]" in sec),
            # 确认不是误报「无凭据文件」——文件确实在，应走判红分支而非放行
            ("未走合法空转放行", "环境无凭据文件" not in sec),
        ]
        return all(ok for _, ok in checks), "\n".join(
            f"    {'PASS' if ok else 'FAIL'} {name}" for name, ok in checks
        ) + f"\n    (exit={rc})"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def scenario_c_comparable() -> tuple[bool, str]:
    """C：存在凭据文件且敏感值可正常比对 ⇒ 1b 节放行且计数 > 0，整体 exit=0。"""
    d = _init_sandbox()
    try:
        # 用可正常比对的自造值（非占位符）⇒ value_checked > 0
        (d / "deploy" / "docker" / ".env.test").write_text(
            FAKE_ENV.format(smtp_pw=COMPARABLE_VALUE, jwt_secret=COMPARABLE_VALUE),
            encoding="utf-8",
        )
        rc, out = _run(["bash", "scripts/guard-credential-leak.sh"], d)
        sec = _section_1b_output(out)
        checks = [
            ("整体 exit=0", rc == 0),
            ("1b 节报『比对了 N 个敏感值』", "本节实际比对了" in sec and "个敏感值" in sec),
            # 计数必须 > 0：解析「比对了 N 个」里的 N
            ("比对计数 > 0", _parsed_count(sec) > 0),
            ("1b 节未判红", "[不通过]" not in sec),
            ("报『已跟踪内容中未出现真实凭据值』", "已跟踪内容中未出现真实凭据值" in sec),
        ]
        return all(ok for _, ok in checks), "\n".join(
            f"    {'PASS' if ok else 'FAIL'} {name}" for name, ok in checks
        ) + f"\n    (exit={rc}, 计数={_parsed_count(sec)})"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _parsed_count(sec: str) -> int:
    """从 1b 节输出解析『本节实际比对了 N 个敏感值』中的 N；解析失败返回 -1。"""
    marker = "本节实际比对了"
    if marker not in sec:
        return -1
    tail = sec.split(marker, 1)[1]
    num = ""
    for ch in tail:
        if ch.isdigit():
            num += ch
        elif num:
            break
    return int(num) if num else -1


def main() -> int:
    if not GUARD.is_file():
        print(f"⛔ 找不到门禁脚本：{GUARD}")
        return 2
    print("== 凭据门禁 1b 节「零值语义」自测（隔离临时仓库）\n")
    scenarios = [
        ("A 环境无凭据文件 ⇒ 合法空转放行", scenario_a_no_files),
        ("B 有凭据文件但过滤吃空 ⇒ 判红（变异）", scenario_b_filtered_to_zero),
        ("C 有凭据文件且可正常比对 ⇒ 放行且计数>0", scenario_c_comparable),
    ]
    failed = 0
    for title, fn in scenarios:
        ok, detail = fn()
        print(f"  [{'PASS' if ok else 'FAIL'}] {title}")
        print(detail)
        print()
        if not ok:
            failed += 1
    if failed:
        print(f"⛔ {failed} 项不符合期望 ⇒ 1b 节零值语义回归")
        return 1
    print("✅ 三项全部符合期望：区分『合法空转』与『真·过滤吃空』，检测强度未降级。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
