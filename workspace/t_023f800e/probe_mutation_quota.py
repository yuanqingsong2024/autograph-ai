#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立变异验证脚本（QA 自制，不复用上游变异模板）。

三个变异点：
  M1 命名绑定键名不匹配：占位符写 `:param_{i}`，绑定 dict 的键写成 `p_{i}`
     → SQLAlchemy 抛 "A value is required for bind parameter 'param_0'"
     （上游变异是把 execute 改回传 list；本变异保留 dict 形态，攻击「键名一致性」）
  M2 逐个替换语义被破坏：`.replace("?", f":param_{i}", 1)` 的 count 改成 0
     → 全部 `?` 被替换成同一个 `:param_0` → 占位符/参数不匹配
  M3 dict 入参形态被破坏：dict 分支不再原样绑定，而是走 list 分支的转换
     → dict 形态的 `:value` 命名参数被破坏
"""
import os
import sys
import uuid

ROOT = os.environ.get("AG_REPO_ROOT") or os.getcwd()
while not os.path.isdir(os.path.join(ROOT, "backend", "services")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
for p in (ROOT, os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("DATABASE_TYPE", "postgresql")
os.environ.setdefault("DATABASE_URL", os.environ.get("AG_TEST_DATABASE_URL", ""))

from sqlalchemy import text  # noqa: E402

from backend.core.database_config import db_manager  # noqa: E402
from backend.services import quota_engine  # noqa: E402

print("db_type =", getattr(db_manager, "db_type", "?"))

ORIGINAL = quota_engine._db_query_rows


def make_mutant(kind: str):
    """按 kind 构造一个变异的 _db_query_rows（保持其余行为一致）。"""

    def mutant(db_manager_, sql: str, params=None) -> list:
        if db_manager_.db_type == "sqlite":
            return ORIGINAL(db_manager_, sql, params)
        from sqlalchemy import text as _text

        session = db_manager_.get_postgresql_session()
        try:
            if params:
                if isinstance(params, (list, tuple)):
                    if kind == "M1":  # 键名不匹配
                        param_dict = {f"p_{i}": p for i, p in enumerate(params)}
                        formatted_sql = sql
                        for i in range(len(params)):
                            formatted_sql = formatted_sql.replace("?", f":param_{i}", 1)
                        rows = session.execute(_text(formatted_sql), param_dict)
                    elif kind == "M2":  # count=0 → 替换全部
                        param_dict = {f"param_{i}": p for i, p in enumerate(params)}
                        formatted_sql = sql
                        for i in range(len(params)):
                            formatted_sql = formatted_sql.replace("?", f":param_{i}")
                        rows = session.execute(_text(formatted_sql), param_dict)
                    elif kind == "M3":  # dict 形态也走 ? 转换
                        param_dict = {f"param_{i}": p for i, p in enumerate(params.items())}
                        formatted_sql = sql
                        for i in range(len(params)):
                            formatted_sql = formatted_sql.replace("?", f":param_{i}", 1)
                        rows = session.execute(_text(formatted_sql), param_dict)
                    else:
                        rows = session.execute(_text(sql), params)
                else:
                    if kind == "M3":  # dict 分支被破坏
                        rows = session.execute(_text(sql.replace(":", "«")), params)
                    else:
                        rows = session.execute(_text(sql), params)
            else:
                rows = session.execute(_text(sql))
            return [dict(r._mapping) for r in rows]
        finally:
            session.close()

    return mutant


def run_case(label, sql, params):
    try:
        rows = quota_engine._db_query_rows(db_manager, sql, params)
        print(f"  [{label}] OK rows={rows}")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  [{label}] RAISED {type(e).__name__}: {str(e)[:220]}")
        return False


CASES = [
    ("4参 SELECT（_get_db_usage 形态）",
     "SELECT ?::text AS st, ?::int AS sid, ?::text AS feature, ?::text AS month", None),
]


def real_cases():
    """用真实表跑，避免类型转换噪音。"""
    tbl = f"qa_mut_{uuid.uuid4().hex[:10]}"
    with db_manager.engine.begin() as conn:
        conn.execute(text(
            f"CREATE TABLE {tbl} (id SERIAL PRIMARY KEY, subject_type TEXT NOT NULL, "
            "subject_id INTEGER NOT NULL, feature TEXT NOT NULL, month TEXT NOT NULL, "
            "usage_count INTEGER NOT NULL)"))
    db_manager.execute_update(
        f"INSERT INTO {tbl} (subject_type, subject_id, feature, month, usage_count) "
        "VALUES (?, ?, ?, ?, ?)", ["user", 2, "citation_check", "2026-11", 3])
    return tbl, [
        ("4参 SELECT", f"SELECT usage_count FROM {tbl} WHERE subject_type = ? AND subject_id = ? "
                       f"AND feature = ? AND month = ?", ["user", 2, "citation_check", "2026-11"]),
        ("1参聚合", f"SELECT subject_type, SUM(usage_count) AS total FROM {tbl} WHERE month = ? "
                    f"GROUP BY subject_type", ["2026-11"]),
        ("dict 命名参数", "SELECT :value AS usage_count WHERE :value > :minimum",
         {"value": 7, "minimum": 0}),
    ]


tbl, cases = real_cases()
try:
    for kind in ["BASELINE", "M1", "M2", "M3"]:
        quota_engine._db_query_rows = ORIGINAL if kind == "BASELINE" else make_mutant(kind)
        print(f"--- 变异 {kind} ---")
        all_ok = True
        for label, sql, params in cases:
            ok = run_case(label, sql, params)
            all_ok = all_ok and ok
        print(f"  => {kind} 全部用例: {'全绿(无鉴别力!)' if all_ok else '有红(有鉴别力)'}")
        print()
finally:
    quota_engine._db_query_rows = ORIGINAL
    with db_manager.engine.begin() as conn:
        conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))
