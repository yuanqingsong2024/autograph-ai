#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GSC 凭据「按用户隔离」结构性探针（§201.5 串号判据 · @qa）。

判据：GSC_CRED_USER_SCOPED 必须是恒等式 == 0。
  - 路由层（backend/routers/gsc_auth.py）不得调用【无参全局凭据】函数：
        get_gsc_client()            （全局默认凭据，无 user_id）
        get_default_gsc_client()    （同上）
        init_gsc_client(...)        （写全局单例 _gsc_client → 用户间串号）
  - 路由层的 GSC 客户端必须【按用户取凭据】：
        get_gsc_client_for_user(user_id)   （纯新建 per-user）
        get_gsc_client_safe(user_id)       （按用户取凭据，未连接返回 None）

为什么用 AST 而不是 grep：§201.5 编排方建议的 grep 形态会把【注释里的
「get_gsc_client()」字样】误判成违规（gsc_auth.py 注释多处引用该名称），
AST 天然剥离 docstring 与注释，只认真正的调用节点。

为什么断结构而不是行为：串号的行为表现需要真实 Google 凭据，门禁环境不具备；
§206 确立原则 —— 门禁判据只能基于可静态判定的结构性质。

输出：单行 JSON（stdout 纯 JSON，日志不给 stdout）。
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TARGET = REPO / "backend" / "routers" / "gsc_auth.py"

#: ⛔ 无参全局凭据调用（命中即违规）
GLOBAL_CRED_CALLS = {"get_gsc_client", "get_default_gsc_client", "init_gsc_client"}
#: ✅ 按用户取凭据调用（必须被用上）
SCOPED_CALLS = {"get_gsc_client_for_user", "get_gsc_client_safe"}


def scan() -> dict:
    if not TARGET.exists():
        return {"error": f"目标文件不存在: {TARGET}", "gsc_cred_user_scoped_count": -1}
    tree = ast.parse(TARGET.read_text(encoding="utf-8"), filename=str(TARGET))
    violations: list[dict] = []
    scoped_seen: list[dict] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name):
            name = func.id
        elif isinstance(func, ast.Attribute):
            name = func.attr
        else:
            continue
        if name in GLOBAL_CRED_CALLS:
            violations.append({"line": node.lineno, "call": name,
                               "src": ast.get_source_segment(TARGET.read_text(encoding="utf-8"), node) or ""})
        elif name in SCOPED_CALLS:
            scoped_seen.append({"line": node.lineno, "call": name})
    return {
        "gsc_cred_user_scoped_count": len(violations),
        "gsc_cred_user_scoped_violations": violations,
        "scoped_calls": scoped_seen,
        "scoped_calls_total": len(scoped_seen),
    }


def main() -> int:
    result = scan()
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 1 if result.get("gsc_cred_user_scoped_count", 0) else 0


if __name__ == "__main__":
    sys.exit(main())