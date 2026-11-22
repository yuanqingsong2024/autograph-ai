#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立探针：quota_engine._db_query_rows 的 `?` -> :param_N 转换安全性。

目标（编排方验收项）：
1. 自行构造一条 SQL，其**字面量中含 `?` 字符**，且字面量出现在占位符**之前**
   —— 逐个 replace('?', ..., 1) 若不做引号感知，就会误伤字面量里的 `?`。
2. 确认转换后参数个数与绑定 dict 一致。
3. 顺带记录：PG 中裸 `?` 是 JSONB 存在操作符（不是占位符），因此误伤的后果
   是「真占位符残留为 `?` → 被当作 JSONB 操作符 → 语法错误/语义错误」。
"""
import os
import sys

ROOT = os.environ.get("AG_REPO_ROOT") or os.getcwd()
while not os.path.isdir(os.path.join(ROOT, "backend", "services")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
for p in (ROOT, os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("DATABASE_TYPE", "postgresql")
os.environ.setdefault("DATABASE_URL", os.environ.get("AG_TEST_DATABASE_URL", ""))

from backend.services.quota_engine import _db_query_rows  # noqa: E402
from backend.core.database_config import db_manager  # noqa: E402

print("db_type =", getattr(db_manager, "db_type", "?"))
print()


def probe(name, sql, params):
    print("=" * 78)
    print("CASE:", name)
    print("  SQL   :", repr(sql))
    print("  params:", params)
    try:
        rows = _db_query_rows(db_manager, sql, params)
        print("  => OK, rows =", rows)
        return rows
    except Exception as e:  # noqa: BLE001
        print("  => RAISED", type(e).__name__, ":", str(e)[:500])
        return None


# ---- A 正常形态（无字面量问号）—— 修复后应绿 --------------------------------
probe("A 正常占位符（无字面量 ?）", "SELECT 1 AS a, 'x' AS b", [])

# ---- B 关键用例：字面量 ? 在占位符之前 -------------------------------------
probe(
    "B 字面量 ? 在占位符之前（LIKE '%?%'）",
    "SELECT 'abc?def' LIKE '%?%' AS lit, 1 AS val",
    [],
)

# ---- C 用真实参数绑定 + 字面量在前的 SQL ----------------------------------
#   期望：正确实现（引号感知）→ 参数绑定到 val，lit 保持字面量 '?'
probe(
    "C 参数绑定 + 字面量 ? 在前",
    "SELECT ? AS val, 'why?' LIKE '%?%' AS lit",
    ["bound_value"],
)

# ---- D 字面量 ? 在占位符之后 -----------------------------------------------
probe(
    "D 字面量 ? 在占位符之后",
    "SELECT ? AS val, 'why?' LIKE '%?%' AS lit",
    ["bound_value"],
)

# ---- E JSON 文本字面量含 ? -----------------------------------------------
probe(
    "E JSON 字面量含 ?",
    "SELECT ? AS val, '{\"q\":\"why?\"}' LIKE '%?%' AS lit",
    ["{}"],
)

# ---- F 真实执行：字面量 ? 在占位符之前 且 params 非空 --------------------
probe(
    "F 真实执行：字面量 ? 在占位符之前 + params 非空",
    "SELECT 'why?' LIKE '%?%' AS lit, ? AS val",
    ["bound_value"],
)

print("=" * 78)
print("CASE G：转换算法层（复刻 quota_engine._db_query_rows 当前实现，逐字读源码得到）")


def simulate_convert(sql, params):
    """复刻当前实现：for i in range(len(params)): sql = sql.replace('?', f':param_{i}', 1)"""
    param_dict = {f"param_{i}": p for i, p in enumerate(params)}
    formatted_sql = sql
    for i in range(len(params)):
        formatted_sql = formatted_sql.replace("?", f":param_{i}", 1)
    return formatted_sql, param_dict


cases = [
    ("F1 正常", "SELECT ? AS val, 'why?' LIKE '%?%' AS lit", ["v"]),
    ("F2 字面量在前", "SELECT 'why?' LIKE '%?%' AS lit, ? AS val", ["v"]),
    ("F3 两个占位符 + 字面量在前", "SELECT 'a?b' AS lit, ? AS v1, ? AS v2", [1, 2]),
]
for name, sql, params in cases:
    fs, pd = simulate_convert(sql, params)
    n_bind = len(pd)
    n_ph = fs.count(":param_")
    print(f"  {name}")
    print(f"    原 SQL      : {sql!r}")
    print(f"    转换后      : {fs!r}")
    print(f"    绑定 dict 数: {n_bind}   命名占位符数: {n_ph}   一致: {n_bind == n_ph}")
    print(f"    转换后残留裸 '?' 数: {fs.count('?')}  (原 SQL 中 '?' 总数 {sql.count('?')})")
    if fs.count("?") > 0:
        print("    ⚠️ 有裸 '?' 残留 → 在 PG 中会被当作 JSONB 存在操作符，不是占位符")
    print()
