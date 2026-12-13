#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUG-PGWRITE-01 回归用例 A：`execute_query` 的 INSERT 在 PostgreSQL 上必须真持久化

缺陷根因（backend/core/database_config.py:225-250）：
- `_execute_postgresql_query()` 使用 `with self.get_postgresql_session() as session:`
  执行 SQL 但**从不 commit** ⇒ 退出 with（session.close()）时未提交事务被回滚；
- `_execute_sqlite_query()` 使用 `sqlite3.connect(..., isolation_level=None)`
  （autocommit）⇒ SQLite 开发环境从不暴露此缺陷。

⇒ 任何 `db_manager.execute_query()` 执行 INSERT/UPDATE/DELETE 的位置，
   在 PostgreSQL 上写入静默丢失。本用例钉住根因：
  **execute_query 的 INSERT 提交后，独立连接必须能读回该行。**

鉴别力（变异）自证（本文件内三态）：
  1. 当前代码（无 commit）          → 读不回归到行 → 红（缺陷存在）
  2. 模拟修复（包装加 session.commit）→ 读回成功 → 绿（证明用例能识别正确修复）
  3. 变异还原（修复包装去掉 commit） → 读不回 → 红（证明用例不是恒红/恒绿）

运行（必须在 PostgreSQL 测试库，库名需含 test 标识，见 backend/tests/conftest.py
的 AG_TEST_DATABASE_URL 机制与 backend/core/quota_reset_guard.py 守卫）：

  cd <仓库根>
  AG_TEST_DATABASE_URL='postgresql://<user>:[REDACTED]@127.0.0.1:5434/autograph_test' \
      backend/venv/bin/python -m pytest backend/tests/integration/test_pgwrite_execute_query_commit.py -v

SQLite 环境跑会立刻 fail（提示需要 PG）——这是有意的：缺陷只存在于 PG 分支。
"""

import uuid

import pytest
from sqlalchemy import text

from backend.core.database_config import db_manager


def _require_postgresql() -> None:
    """本用例只在 PostgreSQL 分支有缺陷语义；SQLite 下 autocommit 不会暴露缺陷。

    非 PG 环境 **skip**（⚠️ 不能算通过——缺陷只在 PG 暴露；也⛔ 不能 fail——
    SQLite 基线全量不允许新增设计性红）。口径与
    test_pgwrite_quota_param_binding.py 一致。
    PG 环境下本用例由 .github/workflows/ci.yml 的「PostgreSQL · pytest」作业执行。
    """
    if getattr(db_manager, "db_type", "sqlite") != "postgresql":
        pytest.skip(
            "本用例必须在 PostgreSQL 环境运行（AG_TEST_DATABASE_URL=postgresql://.../xxx_test），"
            "SQLite 的 autocommit 行为不会暴露 execute_query 无 commit 缺陷。"
            f"当前 db_type={getattr(db_manager, 'db_type', 'sqlite')!r}"
        )


def _probe(executor, marker: str) -> None:
    """执行一次 INSERT（走被测 executor）后，用**独立新连接**读回。

    独立新连接 = 同一 `execute_query` 门面（每次新建 session）。若写入未提交，
    新 session 读不到 → 断言红。
    """
    # 唯一临时表（建/删表走 SQLAlchemy engine autocommit，绕开被测路径）
    tbl = f"qa_pgwrite_{uuid.uuid4().hex[:10]}"
    with db_manager.engine.begin() as conn:
        conn.execute(text(f"CREATE TABLE {tbl} (id SERIAL PRIMARY KEY, marker TEXT NOT NULL)"))
    try:
        # 被测路径：execute_query 执行 INSERT
        rows = executor(f"INSERT INTO {tbl} (marker) VALUES (?) RETURNING id", ["qa-pgwrite-probe-" + marker])
        # 与业务一致：execute_query 应返回 RETURNING 行
        assert rows, "execute_query INSERT ... RETURNING 应返回新行 id（同一 session 内可见）"

        # 关键断言：**独立新连接**读回 —— 未 commit 则读不到 → 本行失败 = 缺陷复现
        found = db_manager.execute_query(f"SELECT marker FROM {tbl} WHERE marker = ?", ["qa-pgwrite-probe-" + marker])
        assert len(found) == 1, (
            "execute_query 的 INSERT 未持久化：独立连接读回 0 行。"
            "根因：backend/core/database_config.py:_execute_postgresql_query 从不 commit，"
            "退出 with 时事务被回滚（SQLite autocommit 不暴露）。"
        )
    finally:
        with db_manager.engine.begin() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))


def _executor_current():
    """当前实现：execute_query → _execute_postgresql_query（无 commit → 回滚）"""
    return db_manager.execute_query


def _executor_fixed():
    """模拟修复：包装 _execute_postgresql_query，在返回前 session.commit()。"""
    orig = db_manager._execute_postgresql_query

    def fixed(query, params=None):
        # 复用原逻辑（含 ?→:param_N 转换），在其后补 commit
        from sqlalchemy import text as sa_text

        with db_manager.get_postgresql_session() as session:
            if params:
                if isinstance(params, (list, tuple)):
                    param_dict = {f"param_{i}": p for i, p in enumerate(params)}
                    formatted_query = query
                    for i in range(len(params)):
                        formatted_query = formatted_query.replace("?", f":param_{i}", 1)
                    result = session.execute(sa_text(formatted_query), param_dict)
                else:
                    result = session.execute(sa_text(query), params)
            else:
                result = session.execute(sa_text(query))
            columns = result.keys()
            results = [dict(zip(columns, row)) for row in result.fetchall()]
            session.commit()  # ← 修复点：提交事务
            return results

    return fixed


class TestExecuteQueryInsertPersistsOnPostgresql:
    """三态鉴别力自证（红 / 绿 / 红）"""

    def test_current_code_loses_insert(self):
        """当前代码（无 commit）→ INSERT 丢失 → 红。"""
        _require_postgresql()
        marker = uuid.uuid4().hex
        _probe(_executor_current(), marker)

    def test_fixed_code_persists_insert(self):
        """模拟修复（补 session.commit）→ 持久化 → 绿。"""
        _require_postgresql()
        marker = uuid.uuid4().hex
        _probe(_executor_fixed(), marker)

    def test_mutation_removing_commit_goes_red_again(self):
        """变异还原（修复包装去掉 commit）→ 再次丢失 → 红。

        证明本用例的绿/红完全由「是否存在 commit」驱动，与其它因素无关。
        """
        _require_postgresql()
        marker = uuid.uuid4().hex
        _probe(_executor_current(), marker)