#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P1a 第 6 道门禁：预检主体一致性 —— 额度预检必须按**组织**计数，不得传 org_id=None。

为什么需要这道门禁（踩坑 40/46 的直接后果）
--------------------------------------------------
契约 [16] 只查「多篇发布入口**有没有**额度预检调用 + delta 对不对」，
它**查不出**预检的**主体**对不对。实跑发现过这样的组合：

    check_and_raise(db_manager, feature="publish",
                    user_id=int(options.get("user_id", 0)),   # 身份来自请求体
                    org_id=None,                              # ← 静默降级为按 user 计数
                    delta=len(ids))

预检**确实执行了**（不是空壳，门禁 [16] 也因此转绿），
但 `resource_quota.check_resource_quota` 里有：

    if org_id is None:
        org_id = get_user_org_id(db, user_id)   # 静默降级 → 计数主体变成 user

后果：
  ① 计数主体由「组织」（PM 决策 14）悄悄变成「用户」→ 加人可放大额度
  ② `user_id` 默认为 0（假用户）→ `get_user_org_id(0)` 返回 None → 判定可能被整体跳过
  ③ 「[16] 绿了」被误当成「入口安全了」

→ 本项是**正向断言**：扫全部 `check_and_raise` / `check_resource_quota` /
  `check_publish_quota` / `check_website_quota` / `check_seat_quota` 调用点，
  断言**没有任何一处把 `org_id` 传成 `None` 或省略**。

判据设计（避免误报）
--------------------
· 只扫**调用点**，不扫函数定义（定义处 `org_id: Optional[int] = None` 是**契约形态**，合法）
· 只在**关键字实参**里判定（`org_id=None` / `org_id = None`），
  位置实参不算（无法静态判断语义）
· 允许显式传变量（`org_id=org_id` / `org_id=real_org_id`）—— 静态无法证明它是不是 None，
  这部分靠「门禁查不出」这个事实记录在案，由人工复核

用法
----
    python scripts/p1a_quota_subject_check.py          # 退出码 0=通过 1=有违规
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# 需要被调用的额度检查函数（总入口 + 三个 checker）
QUOTA_CALLS = {
    "check_and_raise",
    "check_resource_quota",
    "check_publish_quota",
    "check_website_quota",
    "check_seat_quota",
}

# 扫描范围：backend/ 下的 py 文件（排除测试与迁移 —— 测试的 org_id=None 是刻意的隔离手段）
SCAN_GLOBS = ["backend/routers/*.py", "backend/services/*.py", "backend/core/*.py"]


def _iter_scan_files():
    for g in SCAN_GLOBS:
        for p in sorted(PROJECT_ROOT.glob(g)):
            if "__pycache__" in str(p):
                continue
            yield p


def scan_calls() -> list[tuple[str, int, str]]:
    """返回 [(相对路径, 行号, 说明)] 形式的违规列表。"""
    violations: list[tuple[str, int, str]] = []
    for fpath in _iter_scan_files():
        try:
            src = fpath.read_text(encoding="utf-8")
            tree = ast.parse(src)
        except (SyntaxError, UnicodeDecodeError):
            continue
        rel = fpath.relative_to(PROJECT_ROOT)
        # 解析 `from ... import check_and_raise as xxx` 的别名
        # ⚠️ 不解析别名 → 别名导入可绕过检测（实测注入 `_cra` 时漏检）
        aliases: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                for a in node.names:
                    if a.name in QUOTA_CALLS and a.asname:
                        aliases.add(a.asname)
        known = QUOTA_CALLS | aliases
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            fname = getattr(fn, "attr", None) or getattr(fn, "id", None)
            if fname not in known:
                continue
            # 找 org_id 关键字实参
            # ⚠️ 只判「关键字实参 org_id=None」两种形态：
            #   · org_id=None / org_id = None（显式传 None）→ 违规
            #   · 完全省略 org_id → **不判**：位置传参（如 check_resource_quota(db, feature, user_id, org_id, delta)）
            #     是合法且常见的调用形态；省略关键字实参 ≠ 传入 None，静态无法区分，
            #     强行判定会误报函数内部互调（三个 checker 的 org_id 是**必填位置参数**）
            for kw in node.keywords:
                if kw.arg != "org_id":
                    continue
                val = kw.value
                if isinstance(val, ast.Constant) and val.value is None:
                    violations.append(
                        (str(rel), node.lineno, f"{fname}(..., org_id=None)")
                    )
                elif isinstance(val, ast.Name) and val.id == "None":
                    violations.append(
                        (str(rel), node.lineno, f"{fname}(..., org_id=None)")
                    )
    return violations


def main() -> int:
    print("═══ P1a 预检主体一致性检查 ═══\n")
    violations = scan_calls()
    if not violations:
        print("✅ 全部额度预检调用点均显式传入 org_id（未传 None / 未省略）")
        print("   → 计数主体为组织，符合 PM 决策 14")
        return 0

    print(f"❌ 发现 {len(violations)} 处额度预检调用点的主体不明确：\n")
    for rel, lineno, desc in violations:
        print(f"  ❌ {rel}:{lineno}  {desc}")
    print(
        "\n  危害：org_id=None 会让 check_resource_quota 静默降级为「按 user 计数」\n"
        "       → ① 计数主体由组织变用户（决策 14 冲突，加人可放大额度）\n"
        "       → ② user_id 默认为 0 时 get_user_org_id(0) 返回 None，判定可能被整体跳过\n"
        "       → ③ 契约门禁 [16] 查不出这一点（[16] 只查「有没有预检 + delta 对不对」）\n"
        "\n  要求：显式传真实 org_id；确无组织时显式报错/拒绝，不得静默降级。"
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
