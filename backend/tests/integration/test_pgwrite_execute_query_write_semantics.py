#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUG-PGWRITE-02 回归测试：`execute_query()` 的写操作不得静默丢失（针对根因）

缺陷根因（backend/core/database_config.py:225-258）：
- `_execute_postgresql_query()` 执行 SQL 后从不 commit ⇒ 退出 `with` 时事务被回滚；
  任何把 `execute_query` 当写操作（INSERT/UPDATE/delete）使用的代码在 PG 上写入静默丢失。
- 而 `_execute_sqlite_query()` 用 `sqlite3.connect(..., isolation_level=None)`
  （autocommit）⇒ SQLite 开发环境从不暴露该缺陷。

修复方案（本卡，方案 B）：
- `_execute_postgresql_query()` 执行后 `session.commit()`，使 execute_query 在两种方言下
  「执行即持久化」语义一致（不解析 SQL、不按语句类型分支——统一提交，非「看 SQL 猜行为」）。
- 现有调用点（QA 报告确认的 6 处写点）保持不变：它们经过 execute_query 的写操作
  在 PG 上从此真正落库，不再静默丢失（QA 回归用例 A 的模拟修复形态正是给
  _execute_postgresql_query 包装加 session.commit()，与本修复一致）。

本测试直接钉住根因：execute_query 跑写操作（INSERT）后，**独立新连接**必须能读回该行。
- SQLite：autocommit 本来就持久化（回归保障，防止未来方言分裂）；
- PostgreSQL：修复后与 SQLite 语义一致（修复前此处在 PG 上红——独立连接读回 0 行）。

变异鉴别力（开发时验证，见交接文档 fix-pg-write-commit.md）：
- 变异：把 `_execute_postgresql_query` 的 `session.commit()` 去掉
  → 本测试在 PG 下转红（独立连接读回 0 行）；改回后恢复绿（已实测
  1 failed / 1 passed → 2 passed）。

运行：
  # SQLite（任意环境，回归保障）
  backend/venv/bin/python -m pytest backend/tests/integration/test_pgwrite_execute_query_write_semantics.py -v

  # PostgreSQL（验证 PG 分支真持久化；库名需含 test 标识，见 conftest AG_TEST_DATABASE_URL）
  AG_TEST_DATABASE_URL='postgresql://<用户>:***@127.0.0.1:5434/xxx_test' \\
      backend/venv/bin/python -m pytest backend/tests/integration/test_pgwrite_execute_query_write_semantics.py -v
"""

import uuid

from sqlalchemy import text

from backend.core.database_config import db_manager


class TestExecuteQueryWriteNeverSilentlyDropped:
    """行为维度：execute_query 跑写操作后独立连接必须能读回（任一方言）。"""

    def test_execute_query_write_persists(self):
        """execute_query INSERT ... RETURNING 提交后，独立新连接必须读回该行。

        SQLite：autocommit 本来就持久化（回归保障）；
        PostgreSQL：BUG-PGWRITE 修复后与 SQLite 语义一致（修复前此处红）。
        """
        tbl = f"qa_pgw_sem_{uuid.uuid4().hex[:10]}"
        with db_manager.engine.begin() as conn:
            conn.execute(
                text(
                    f"CREATE TABLE {tbl} (id INTEGER PRIMARY KEY AUTOINCREMENT, marker TEXT NOT NULL)"
                    if db_manager.db_type == "sqlite"
                    else f"CREATE TABLE {tbl} (id SERIAL PRIMARY KEY, marker TEXT NOT NULL)"
                )
            )
        marker = "qa-pgw-sem-" + uuid.uuid4().hex
        try:
            rows = db_manager.execute_query(
                f"INSERT INTO {tbl} (marker) VALUES (?) RETURNING id", [marker]
            )
            assert rows, "execute_query 的 INSERT ... RETURNING 应返回新行（同一事务内可见）"
            found = db_manager.execute_query(
                f"SELECT marker FROM {tbl} WHERE marker = ?", [marker]
            )
            assert len(found) == 1, (
                "execute_query 的写操作被静默丢弃：独立连接读回 0 行。"
                "根因：_execute_postgresql_query 曾从不 commit，退出 with 时事务回滚；"
                "修复后 execute_query 在 PG 与 SQLite（autocommit）语义一致，写操作必须持久化。"
            )
        finally:
            with db_manager.engine.begin() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))