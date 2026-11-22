#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUG-QMARK-LITERAL-01 回归测试：`?` → `:param_N` 转换必须**感知引号边界**。

缺陷根因
--------
PostgreSQL 分支里 SQLAlchemy ``text()`` 不识别 sqlite3 风格的 ``?`` 位置占位符，
必须先把 ``?`` 转成命名占位符（``:param_0`` …）。历史实现按**字符位置**逐个替换：

    formatted_sql = sql
    for i in range(len(params)):
        formatted_sql = formatted_sql.replace("?", f":param_{i}", 1)

⇒ SQL **字面量里含 `?`** 且该字面量排在真占位符**之前**时：

1. 真占位符被字面量里的 `?` 抢先替换掉 ⇒ 真占位符残留为**裸 `?`**；
   PostgreSQL 里裸 `?` 是 **JSONB 存在操作符**，不是占位符 ⇒ 语法/语义错误；
2. 字面量内容被污染（``'why?'`` → ``'why:param_0'``）。

真实 PostgreSQL 16 上的实测（修复前）::

    SQL   : "SELECT 'why?' LIKE '%?%' AS lit, ? AS val"
    params: ['bound_value']
    => psycopg2.errors.SyntaxError: syntax error at or near "AS"
    LINE 1: SELECT 'why:param_0' LIKE '%?%' AS lit, ? AS val

⚠️ **判据不是「绑定参数个数 == 占位符个数」** —— 两者都由 ``len(params)`` 推导，
恒成立（缺陷版同样「一致」）。唯一有效的判据是：

    **转换后残留裸 `?` 数 == 0**（裸 `?` = 真占位符没被替换干净）

修复
----
三条 PG 路径统一改用**引号感知**的转换（唯一事实源
``backend/core/qmark_params.py``）：

* ``backend/services/quota_engine.py::_db_query_rows``
* ``backend/core/database_config.py::_execute_postgresql_query``
* ``backend/core/database_config.py::_execute_postgresql_update``
  （附 ``execute_insert`` —— 同一算法、同一缺陷）

鉴别力自证（变异）：把转换改回 ``replace("?", ..., 1)`` 逐个替换 ⇒ 本文件用例必须变红
（见 ``test_mutation_*``：用「旧算法复刻器」在真实 PG 上跑同一 SQL，必须抛错）。

运行（必须在 PostgreSQL 测试库 —— SQLite 的 sqlite3 原生支持 `?`+list，
不会暴露本缺陷）::

    cd backend && env -u PYTHONPATH PYTHONPATH= \\
      AG_TEST_DATABASE_URL='postgresql://[REDACTED]@127.0.0.1:55432/[REDACTED]' \\
      <主仓>/backend/venv/bin/python -m pytest \\
          tests/integration/test_qmark_literal_conversion.py -v
"""

import uuid

import pytest
from sqlalchemy import text

from backend.core.database_config import db_manager
from backend.core.qmark_params import convert_qmarks, count_unquoted_qmarks
from backend.services.quota_engine import _db_query_rows


def _require_postgresql() -> None:
    """本缺陷只在 PG 分支暴露（SQLite 的 sqlite3 原生支持 `?`+list）。

    非 PG 环境 skip（⚠️ skip ≠ 通过；也⛔ 不能 fail —— SQLite 基线全量不允许新增红）。
    """
    if getattr(db_manager, "db_type", "sqlite") != "postgresql":
        pytest.skip(
            "本用例必须在 PostgreSQL 环境运行（AG_TEST_DATABASE_URL=postgresql://.../xxx_test）；"
            "SQLite 的 sqlite3 `?`+list 原生支持不会暴露占位符转换缺陷。"
            f"当前 db_type={getattr(db_manager, 'db_type', 'sqlite')!r}"
        )


# ---------------------------------------------------------------------------
# 旧算法复刻器（变异对照）：BUG-QMARK-LITERAL-01 修复前的**逐字符位置替换**
# ---------------------------------------------------------------------------

def _legacy_convert(sql: str, params) -> str:
    """复刻修复前的转换算法（按字符位置逐个 replace）。

    用于证明「本文件用例对目标缺陷有鉴别力」——把实现改回这段代码 ⇒ 用例必红。
    """
    formatted = sql
    for i in range(len(params)):
        formatted = formatted.replace("?", f":param_{i}", 1)
    return formatted


class _LegacyExecutor:
    """复刻修复前 ``quota_engine._db_query_rows`` 的 PG 分支（用旧转换算法）。"""

    @staticmethod
    def execute(sql: str, params):
        session = db_manager.get_postgresql_session()
        try:
            formatted = _legacy_convert(sql, params)
            param_dict = {f"param_{i}": p for i, p in enumerate(params)}
            rows = session.execute(text(formatted), param_dict)
            return [dict(r._mapping) for r in rows]
        finally:
            session.close()


# ---------------------------------------------------------------------------
# 判据工具
# ---------------------------------------------------------------------------

def _assert_clean_conversion(sql: str, params) -> str:
    """断言转换正确：① 占位符数 == 参数数；② **残留裸 `?` 数 == 0**。

    返回转换后的 SQL（供断言字面量内容未被污染）。
    """
    converted, n = convert_qmarks(sql, prefix="param_")
    assert n == len(params), (
        f"占位符数应等于参数数：n={n} params={len(params)} sql={sql!r}"
    )
    residual = count_unquoted_qmarks(converted)
    assert residual == 0, (
        "转换后仍残留裸 `?`（= 真占位符没被替换干净；PG 里裸 `?` 是 JSONB 存在"
        f"操作符，不是占位符）：residual={residual} converted={converted!r} "
        f"原 SQL={sql!r}"
    )
    return converted


class TestConvertQmarksUnit:
    """纯算法层（不依赖 DB，两种方言下都跑）——转换本身的行为。"""

    def test_literal_qmark_before_placeholder_is_not_touched(self):
        sql = "SELECT 'why?' LIKE '%?%' AS lit, ? AS val"
        converted = _assert_clean_conversion(sql, ["bound_value"])
        assert "'why?'" in converted, f"字面量内容被污染：{converted!r}"
        assert "'%?%'" in converted, f"字面量内容被污染：{converted!r}"
        assert ":param_0 AS val" in converted, converted

    def test_two_placeholders_with_leading_literal(self):
        sql = "SELECT 'a?b' AS lit, ? AS v1, ? AS v2"
        converted = _assert_clean_conversion(sql, ["x", "y"])
        assert "'a?b'" in converted
        assert ":param_0 AS v1" in converted and ":param_1 AS v2" in converted

    def test_no_placeholder_at_all(self):
        sql = "SELECT 'has ? inside' AS lit"
        converted, n = convert_qmarks(sql, prefix="param_")
        assert n == 0
        assert converted == sql
        assert count_unquoted_qmarks(converted) == 0

    def test_double_quoted_identifier_is_literal(self):
        sql = 'SELECT "we?ird" AS lit, ? AS v'
        converted = _assert_clean_conversion(sql, ["v"])
        assert '"we?ird"' in converted

    def test_escaped_single_quote_keeps_string_open(self):
        """``'it''s ok?'`` —— 转义单引号不结束字符串 ⇒ 末尾的 `?` 是字面量。"""
        sql = "SELECT 'it''s ok?' AS lit, ? AS v"
        converted = _assert_clean_conversion(sql, ["v"])
        assert "'it''s ok?'" in converted
        assert ":param_0 AS v" in converted

    def test_comments_are_not_placeholders(self):
        sql = "SELECT 1 -- comment ? here\n, ? AS v"
        converted = _assert_clean_conversion(sql, ["v"])
        assert "-- comment ? here" in converted

        sql2 = "SELECT 1 /* block ? */ , ? AS v"
        converted2 = _assert_clean_conversion(sql2, ["v"])
        assert "/* block ? */" in converted2

    def test_legacy_algorithm_would_corrupt_literal(self):
        """对照：旧算法（逐字符 replace）在同一输入上**确实**会污染字面量。

        这条断言把「旧实现的行为」固化下来 —— 证明本文件的判据有鉴别力
        （旧实现跑同一 SQL ⇒ 字面量被污染 + 残留裸 `?`）。

        ⚠️ 口径：`count_unquoted_qmarks` 只数**引号/注释之外**的 `?`
        （= 裸 `?`，PG 里会被当 JSONB 存在操作符）。旧算法把真占位符让给了
        字面量里的 `?` ⇒ 真占位符残留为 1 个裸 `?`（引号内那个已被替换掉）。
        """
        sql = "SELECT 'why?' LIKE '%?%' AS lit, ? AS val"
        legacy = _legacy_convert(sql, ["bound_value"])
        assert "'why:param_0'" in legacy, legacy
        assert count_unquoted_qmarks(legacy) == 1, (
            f"旧算法应残留 1 个裸 `?`（真占位符被字面量里的 `?` 抢先替换）：{legacy!r}"
        )
        # 对照：修复后的转换在同一输入上残留 0 个裸 `?`
        fixed = _assert_clean_conversion(sql, ["bound_value"])
        assert count_unquoted_qmarks(fixed) == 0, fixed


class TestDbQueryRowsLiteralQmarkOnPostgresql:
    """真实 PostgreSQL —— ``quota_engine._db_query_rows`` PG 分支。"""

    def test_literal_qmark_before_placeholder_executes_correctly(self):
        """① 执行结果正确 ② 残留裸 `?` == 0 ③ 参数数 == 占位符数。"""
        _require_postgresql()
        sql = "SELECT 'why?' LIKE '%?%' AS lit, ? AS val"
        _assert_clean_conversion(sql, ["bound_value"])

        rows = _db_query_rows(db_manager, sql, ["bound_value"])
        assert len(rows) == 1, rows
        assert rows[0]["lit"] is True, f"字面量表达式结果应正确：{rows!r}"
        assert rows[0]["val"] == "bound_value", f"绑定值应正确：{rows!r}"

    def test_two_placeholders_with_leading_literal_executes_correctly(self):
        _require_postgresql()
        sql = "SELECT 'a?b' AS lit, ? AS v1, ? AS v2"
        _assert_clean_conversion(sql, ["x", "y"])

        rows = _db_query_rows(db_manager, sql, ["x", "y"])
        assert len(rows) == 1, rows
        assert rows[0]["lit"] == "a?b", f"字面量内容被污染：{rows!r}"
        assert rows[0]["v1"] == "x" and rows[0]["v2"] == "y", rows

    def test_mutation_legacy_replace_algorithm_goes_red(self):
        """变异鉴别力：把转换改回 ``replace("?", ..., 1)`` ⇒ 用例必须变红。

        旧算法在真实 PG 上执行同一 SQL ⇒ 真占位符残留为裸 `?` ⇒ PG 抛错
        （裸 `?` 是 JSONB 存在操作符）。
        """
        _require_postgresql()
        sql = "SELECT 'why?' LIKE '%?%' AS lit, ? AS val"

        with pytest.raises(Exception) as ei:
            _LegacyExecutor.execute(sql, ["bound_value"])
        assert "?" in str(ei.value) or "JSONB" in str(ei.value), (
            f"旧算法在真实 PG 上应抛错（裸 `?` 语法/语义错误），实际={ei.value!r}"
        )
        # 对照：修复后的实现必须能执行同一 SQL
        rows = _db_query_rows(db_manager, sql, ["bound_value"])
        assert rows[0]["val"] == "bound_value"


class TestExecutePostgresqlFacadeOnPostgresql:
    """真实 PostgreSQL —— ``database_config`` 门面（execute_query / execute_update）。"""

    def test_execute_query_with_leading_literal_qmark(self):
        _require_postgresql()
        sql = "SELECT 'why?' LIKE '%?%' AS lit, ? AS val"
        _assert_clean_conversion(sql, ["bound_value"])

        rows = db_manager.execute_query(sql, ["bound_value"])
        assert len(rows) == 1, rows
        assert rows[0]["lit"] is True, rows
        assert rows[0]["val"] == "bound_value", rows

    def test_execute_update_with_leading_literal_qmark(self):
        _require_postgresql()
        tbl = f"qa_qmark_{uuid.uuid4().hex[:10]}"
        with db_manager.engine.begin() as conn:
            conn.execute(text(f"CREATE TABLE {tbl} (id SERIAL PRIMARY KEY, note TEXT NOT NULL)"))
        try:
            # 字面量 `?` 排在真占位符之前；UPDATE 的 SET 子句带字面量
            rc = db_manager.execute_update(
                f"UPDATE {tbl} SET note = 'why? fixed' WHERE note = ?",
                ["why? old"],
            )
            assert rc == 0 or rc == 1, rc  # 无匹配行时 PG 返回 0；有匹配时返回 1

            # 插一行再改，验证字面量内容与绑定值都正确
            db_manager.execute_update(
                f"INSERT INTO {tbl} (note) VALUES (?)", ["why? old"]
            )
            rc2 = db_manager.execute_update(
                f"UPDATE {tbl} SET note = 'why? fixed' WHERE note = ?",
                ["why? old"],
            )
            assert rc2 == 1, f"UPDATE 应更新 1 行，实际 {rc2}"

            rows = db_manager.execute_query(f"SELECT note FROM {tbl}", [])
            assert rows and rows[0]["note"] == "why? fixed", (
                f"字面量内容被污染或绑定值错误：{rows!r}"
            )
        finally:
            with db_manager.engine.begin() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))

    def test_execute_insert_with_leading_literal_qmark(self):
        """``execute_insert`` 同一算法、同一缺陷 —— 一并覆盖。"""
        _require_postgresql()
        tbl = f"qa_qmark_ins_{uuid.uuid4().hex[:10]}"
        with db_manager.engine.begin() as conn:
            conn.execute(text(f"CREATE TABLE {tbl} (id SERIAL PRIMARY KEY, note TEXT NOT NULL)"))
        try:
            new_id = db_manager.execute_insert(
                f"INSERT INTO {tbl} (note) SELECT 'why?' WHERE ? = ?", ["v", "v"]
            )
            assert new_id is not None, "execute_insert 应返回新行主键"
            rows = db_manager.execute_query(f"SELECT note FROM {tbl}", [])
            assert rows and rows[0]["note"] == "why?", f"字面量内容被污染：{rows!r}"
        finally:
            with db_manager.engine.begin() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))
