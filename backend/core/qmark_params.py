"""SQL ``?`` 位置占位符 → 命名占位符的**引号感知**转换（BUG-QMARK-LITERAL-01）。

背景
----
PostgreSQL 分支里 SQLAlchemy ``text()`` 不识别 sqlite3 风格的 ``?`` 位置占位符，
必须先把 ``?`` 转成命名占位符（``:param_0`` / ``:param_1`` …）再按 dict 绑定。

历史实现是**逐字符位置替换**（``sql.replace('?', ':param_N', 1)``），**不感知引号边界**：

    原 SQL : SELECT 'why?' LIKE '%?%' AS lit, ? AS val      -- params = ['bound_value']
    旧转换 : SELECT 'why:param_0' LIKE '%?%' AS lit, ? AS val

字面量里的 ``?`` 排在真占位符之前时会被抢先替换 ⇒

1. 真占位符残留为**裸 ``?``**（PostgreSQL 里裸 ``?`` 是 JSONB 存在操作符，
   不是占位符 ⇒ 语法错误 / 语义错误）；
2. 字面量内容被污染（``'why?'`` → ``'why:param_0'``）。

本模块是**唯一事实源**：``backend/core/compat_db.py``（兼容连接层）、
``backend/core/database_config.py``（统一数据库管理门面）与
``backend/services/quota_engine.py``（配额引擎 PG 分支）共用同一套扫描逻辑，
避免多处口径分裂。

扫描规则
--------
* 单引号字符串内的 ``?`` 是字面量；``''`` 是转义的单引号（不结束字符串）。
* 双引号标识符内的 ``?`` 是字面量；``""`` 是转义的双引号。
* ``--`` 行注释、``/* ... */`` 块注释内的 ``?`` 是注释内容（PG 支持块注释嵌套）。
* 其余位置的 ``?`` 才是位置占位符。

⚠️ 已知边界（不在本卡范围）：PostgreSQL 的 **JSONB 存在操作符** ``data ? 'key'``
在引号之外，与位置占位符语法同形，无法区分 —— 本转换会把它当成占位符。
仓库内当前**没有任何** JSONB ``?`` 操作符用法（全仓 grep 无命中）。
"""

from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

__all__ = ["convert_qmarks", "named_bindings", "count_unquoted_qmarks"]


def convert_qmarks(sql: str, prefix: str = "param_") -> Tuple[str, int]:
    """把 SQL 里的**位置占位符** ``?`` 转成命名占位符 ``<prefix>0``、``<prefix>1``…

    引号内（字符串字面量 / 标识符）与注释内的 ``?`` **原样保留**。

    Args:
        sql: 原始 SQL（sqlite3 风格 ``?`` 占位符）。
        prefix: 命名占位符前缀（``param_`` → ``:param_0``；``_p`` → ``:_p0``）。

    Returns:
        ``(converted_sql, placeholder_count)`` —— ``placeholder_count`` 是**真实
        占位符个数**（引号/注释内的 ``?`` 不计入）。
    """
    if not sql:
        return sql, 0

    out: List[str] = []
    n = 0
    i = 0
    length = len(sql)

    while i < length:
        ch = sql[i]

        # ---- 单引号字符串（标准 SQL：'' 为转义单引号）----
        if ch == "'":
            out.append(ch)
            i += 1
            while i < length:
                c = sql[i]
                if c == "'":
                    # '' → 转义单引号，仍在字符串内
                    if i + 1 < length and sql[i + 1] == "'":
                        out.append("''")
                        i += 2
                        continue
                    out.append("'")
                    i += 1
                    break
                out.append(c)
                i += 1
            continue

        # ---- 双引号标识符（"" 为转义双引号）----
        if ch == '"':
            out.append(ch)
            i += 1
            while i < length:
                c = sql[i]
                if c == '"':
                    if i + 1 < length and sql[i + 1] == '"':
                        out.append('""')
                        i += 2
                        continue
                    out.append('"')
                    i += 1
                    break
                out.append(c)
                i += 1
            continue

        # ---- 行注释 ----
        if ch == "-" and i + 1 < length and sql[i + 1] == "-":
            j = sql.find("\n", i)
            if j == -1:
                out.append(sql[i:])
                i = length
            else:
                out.append(sql[i : j + 1])
                i = j + 1
            continue

        # ---- 块注释（PG 支持嵌套）----
        if ch == "/" and i + 1 < length and sql[i + 1] == "*":
            out.append("/*")
            i += 2
            depth = 1
            while i < length and depth > 0:
                if sql.startswith("/*", i):
                    depth += 1
                    out.append("/*")
                    i += 2
                    continue
                if sql.startswith("*/", i):
                    depth -= 1
                    out.append("*/")
                    i += 2
                    continue
                out.append(sql[i])
                i += 1
            continue

        # ---- 真实占位符 ----
        if ch == "?":
            out.append(f":{prefix}{n}")
            n += 1
            i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out), n


def named_bindings(params: Sequence[Any], prefix: str = "param_") -> Dict[str, Any]:
    """把位置参数序列转成 SQLAlchemy ``text()`` 可绑定的命名参数字典。

    键名必须与 :func:`convert_qmarks` 产出的占位符名一致（``<prefix>0``、``<prefix>1`` …）。
    """
    return {f"{prefix}{i}": p for i, p in enumerate(params)}


def count_unquoted_qmarks(sql: str) -> int:
    """统计 SQL 中**引号/注释之外**的 ``?`` 数量。

    用于自检：转换正确时该值必须为 0（残留裸 ``?`` ⇒ 真占位符没被替换干净）。
    """
    count = 0
    i = 0
    length = len(sql)
    while i < length:
        ch = sql[i]
        if ch == "'":
            i += 1
            while i < length:
                if sql[i] == "'":
                    if i + 1 < length and sql[i + 1] == "'":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            continue
        if ch == '"':
            i += 1
            while i < length:
                if sql[i] == '"':
                    if i + 1 < length and sql[i + 1] == '"':
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            continue
        if ch == "-" and i + 1 < length and sql[i + 1] == "-":
            j = sql.find("\n", i)
            i = length if j == -1 else j + 1
            continue
        if ch == "/" and i + 1 < length and sql[i + 1] == "*":
            i += 2
            depth = 1
            while i < length and depth > 0:
                if sql.startswith("/*", i):
                    depth += 1
                    i += 2
                    continue
                if sql.startswith("*/", i):
                    depth -= 1
                    i += 2
                    continue
                i += 1
            continue
        if ch == "?":
            count += 1
        i += 1
    return count
