"""QA R7：对运行时代码里的完整原始 SQL 字符串逐条 EXPLAIN（尽力而为）。

- 收集 routers/services/repositories/core/middleware 下以 SELECT/INSERT/UPDATE/DELETE/WITH 开头的字符串常量；
- `?` 占位符替换为 NULL，在当前测试库（SQLite 临时库，或 AG_TEST_DATABASE_URL 指向的 PG）上 EXPLAIN；
- EXPLAIN 不执行写操作，且每条语句在回滚的连接中运行；
- 被字符串拼接/ f-string 补全的片段（"syntax error at end of input" / "incomplete input"）视为片段跳过；
- 明确的方言分支（sqlite_master / PRAGMA，行内有 `sql-portability: sqlite-branch` 标记）跳过。
能抓到：不存在的表/列、列名歧义、布尔/整数/字符串类型不匹配（PG）、SQLite 专有函数（PG）。
"""
import ast
import os
import re
from pathlib import Path

import sqlalchemy as sa

BACKEND = Path(__file__).resolve().parents[2]
SCAN_DIRS = ("routers", "services", "repositories", "core", "middleware")
START = re.compile(r"^\s*(SELECT|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|WITH)\b", re.I | re.S)
FRAGMENT_ERRORS = ("syntax error at end of input", "incomplete input")
DIALECT_BRANCH = re.compile(r"\bsqlite_master\b|\bPRAGMA\b|\bpg_tables\b|information_schema|\blastval\s*\(|\bsetval\s*\(", re.I)


def _sql_strings():
    for d in SCAN_DIRS:
        for p in (BACKEND / d).rglob("*.py"):
            try:
                tree = ast.parse(p.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for n in ast.walk(tree):
                if isinstance(n, ast.Constant) and isinstance(n.value, str) and START.match(n.value):
                    yield f"{p.relative_to(BACKEND)}:{n.lineno}", n.value


def _engine():
    url = os.environ.get("AG_TEST_DATABASE_URL", "").strip()
    if url:
        return sa.create_engine(url)
    return sa.create_engine(f"sqlite:///{os.environ['SQLITE_DATABASE_FILE']}")


def test_all_raw_sql_explains_on_current_db():
    eng = _engine()
    is_pg = eng.dialect.name == "postgresql"
    checked, bad = 0, []
    try:
        for loc, sql in _sql_strings():
            if DIALECT_BRANCH.search(sql) or ".*" in sql:  # 方言分支 / 正则文本
                continue
            q = sql.replace("?", "NULL")
            if re.search(r"%\(\w+\)s|\{\w*\}|(?<!:):\w+\b", q):  # 其他占位符风格，跳过
                continue
            if is_pg:
                q = q.replace("%", "%%")
            with eng.connect() as conn:
                try:
                    conn.exec_driver_sql("EXPLAIN " + q)
                    checked += 1
                except Exception as e:  # noqa: BLE001
                    msg = str(getattr(e, "orig", e)).splitlines()[0]
                    if not any(f in msg for f in FRAGMENT_ERRORS):
                        bad.append(f"{loc}: {msg[:160]}")
                finally:
                    conn.rollback()
    finally:
        eng.dispose()
    assert checked > 200, checked  # 非空检查：确实检查了大量语句
    assert not bad, "\n".join(bad)
