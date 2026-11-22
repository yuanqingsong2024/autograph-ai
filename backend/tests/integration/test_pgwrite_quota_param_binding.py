#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BUG-QUOTA-PG-01 回归测试：quota_engine._db_query_rows 的 PG 分支
必须正确绑定 SQLite 风格 `?` 位置占位符 + list 位置参数。

缺陷根因（backend/services/quota_engine.py:52-57，修复前）：
- 调用方 `_get_db_usage` / `rebuild_cache_from_db` 构造的是
  `?` 占位符 + list 位置参数（如
  "SELECT usage_count FROM quota_usage WHERE subject_type = ? AND ..."）。
- PG 分支 `session.execute(text(sql), params or {})`：
  * SQLAlchemy `text()` 不识别 `?` 占位符；
  * execute() 不接受 list 位置参数 → 抛
    `sqlalchemy.exc.ArgumentError: List argument must consist only of dictionaries`。
- SQLite 分支（sqlite3 原生支持 `?`+list）⇒ 从不暴露 ⇒ 缺陷只在 PG 分支。

修复：PG 分支与 db_manager._execute_postgresql_query 同一转换算法——
`?` → :param_N 命名占位符，list → dict 命名参数绑定（text() 绑定字典）。

影响面（修复前）：所有带 require_quota(...) 配额闸的端点在 PG 上消费配额时
HTTP 500（QA 实测 POST /api/v1/citation/track → 500）。

鉴别力（变异）自证（本文件内三态）：
  1. 当前代码（修复后）           → _db_query_rows 执行 `?`+list 返回行 → 绿
  2. 变异还原（改回传 list）      → ArgumentError → 红（证明用例能识别缺陷）
  3. quota 闸链路 consume_or_raise → 真实 PG 走通不抛 500 → 绿

运行（必须在 PostgreSQL 测试库，库名需含 test 标识，见 backend/tests/conftest.py
的 AG_TEST_DATABASE_URL 机制与 backend/core/quota_reset_guard.py 守卫）：

  cd <仓库根>
  AG_TEST_DATABASE_URL='postgresql://<user>:***@127.0.0.1:5434/autograph_test' \
      backend/venv/bin/python -m pytest backend/tests/integration/test_pgwrite_quota_param_binding.py -v

SQLite 环境跑会 skip 并提示需要 PG——这是有意的：缺陷只在 PG 分支暴露，SQLite 会掩盖它。
"""

import uuid

import pytest
from sqlalchemy import text

from backend.core.database_config import db_manager
from backend.services.quota_engine import _db_query_rows


def _require_postgresql() -> None:
    """本用例只在 PostgreSQL 分支有缺陷语义；SQLite 下 sqlite3 原生支持
    `?`+list 不会暴露缺陷。非 PG 环境 skip（⚠️ 不能算通过——缺陷只在 PG
    暴露；也⛔ 不能 fail——SQLite 基线全量不允许新增设计性红）。"""
    if getattr(db_manager, "db_type", "sqlite") != "postgresql":
        pytest.skip(
            "本用例必须在 PostgreSQL 环境运行（AG_TEST_DATABASE_URL=postgresql://.../xxx_test），"
            "SQLite 的 sqlite3 `?`+list 原生支持不会暴露参数绑定缺陷。"
            f"当前 db_type={getattr(db_manager, 'db_type', 'sqlite')!r}"
        )


def _pg_session():
    """被测路径同款 PG session 获取方式（quota_engine._db_query_rows PG 分支）。"""
    return db_manager.get_postgresql_session()


class _BrokenExecutor:
    """变异执行器：复刻 BUG-QUOTA-PG-01 修复前的 PG 分支写法——

    session.execute(text(sql), params or {}) —— 对 list 位置参数必抛
    ArgumentError。用于证明测试用例的鉴别力（把 PG 分支改回此写法 ⇒ 用例红）。
    """

    @staticmethod
    def execute(sql: str, params):
        session = _pg_session()
        try:
            rows = session.execute(text(sql), params or {})
            return [dict(r._mapping) for r in rows]
        finally:
            session.close()


class TestDbQueryRowsParamBindingOnPostgresql:
    """三态鉴别力自证（红 / 绿 / 红）——针对 _db_query_rows PG 分支参数绑定。"""

    def test_fixed_code_reads_rows_with_qmark_list(self):
        """当前代码（修复后）：_db_query_rows 必须能执行 `?`+list 位置参数。

        复刻 _get_db_usage 的 4 参形态（subject_type/subject_id/feature/month）
        与 rebuild_cache_from_db 的 1 参形态（month），断言返回正确行。
        """
        _require_postgresql()
        tbl = f"qa_quota_{uuid.uuid4().hex[:10]}"
        with db_manager.engine.begin() as conn:
            conn.execute(
                text(
                    f"CREATE TABLE {tbl} (id SERIAL PRIMARY KEY, subject_type TEXT NOT NULL, "
                    "subject_id INTEGER NOT NULL, feature TEXT NOT NULL, month TEXT NOT NULL, "
                    "usage_count INTEGER NOT NULL)"
                )
            )
        try:
            # 造数：INSERT 走 db_manager.execute_update 写门面（BUG-PGWRITE-02 后
            # PG 分支已 commit；与线上 _persist_usage 用 execute_update 一致）。
            # ⛔ 不可用 execute_query：它是查询门面，无 RETURNING 的 INSERT 在 PG
            # 上无行返回 → ResourceClosedError；⛔ 也不可用 _db_query_rows 造数——
            # 它是只读辅助，PG session 不 commit，新 session SELECT 读不到。
            db_manager.execute_update(
                f"INSERT INTO {tbl} (subject_type, subject_id, feature, month, usage_count) "
                "VALUES (?, ?, ?, ?, ?)",
                ["user", 2, "citation_check", "2026-11", 3],
            )

            # 复刻 _get_db_usage 的 4 参 SELECT 形态（最贴近线上配额读取）
            rows = _db_query_rows(
                db_manager,
                f"SELECT usage_count FROM {tbl} "
                "WHERE subject_type = ? AND subject_id = ? AND feature = ? AND month = ?",
                ["user", 2, "citation_check", "2026-11"],
            )
            assert len(rows) == 1 and int(rows[0]["usage_count"]) == 3, (
                "_db_query_rows PG 分支 `?`+list SELECT 未返回正确行："
                f"got={rows!r}"
            )

            # 复刻 rebuild_cache_from_db 的 1 参形态（聚合查询）
            agg = _db_query_rows(
                db_manager,
                f"SELECT subject_type, SUM(usage_count) AS total FROM {tbl} WHERE month = ? "
                "GROUP BY subject_type",
                ["2026-11"],
            )
            assert len(agg) == 1 and int(agg[0]["total"]) == 3, (
                "_db_query_rows PG 分支 1 参 `?` 聚合查询未返回正确行："
                f"got={agg!r}"
            )
        finally:
            with db_manager.engine.begin() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))

    def test_dict_named_params_remain_compatible_on_postgresql(self):
        """dict 命名参数（`:name` SQL）保持原样绑定，覆盖非 list 入参形态。"""
        _require_postgresql()
        rows = _db_query_rows(
            db_manager,
            "SELECT :value AS usage_count WHERE :value > :minimum",
            {"value": 7, "minimum": 0},
        )
        assert rows == [{"usage_count": 7}]

    def test_mutation_revert_to_list_passing_goes_red(self):
        """变异还原（改回 `session.execute(text(sql), params or {})`）：必抛
        ArgumentError → 用例红。证明测试用例对目标缺陷有鉴别力（不是恒绿假用例）。"""
        _require_postgresql()
        tbl = f"qa_quota_broken_{uuid.uuid4().hex[:10]}"
        with db_manager.engine.begin() as conn:
            conn.execute(
                text(
                    f"CREATE TABLE {tbl} (id SERIAL PRIMARY KEY, marker TEXT NOT NULL)"
                )
            )
        try:
            with pytest.raises(Exception) as ei:
                _BrokenExecutor.execute(
                    f"SELECT id FROM {tbl} WHERE marker = ?", ["qa-quota-broken"]
                )
            assert "List argument must consist only of dictionaries" in str(ei.value), (
                "变异执行器应抛 ArgumentError（List argument must consist only "
                f"of dictionaries），实际={ei.value!r}"
            )
            # 用例确实能区分好/坏实现：同一 SQL，修复后实现必须能执行
            rows = _db_query_rows(db_manager, "SELECT 1 AS ok WHERE ? = ?", [1, 1])
            assert rows[0]["ok"] == 1
        finally:
            with db_manager.engine.begin() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))


    @pytest.mark.asyncio
    async def test_quota_gate_consume_or_raise_on_pg_not_500(self):
        """配额闸链路冒烟：真实 QuotaEngine + consume_or_raise（DB 权威读）在
        PG 上必须走通，不抛 ArgumentError（修复前此处=配额闸端点 500 的根因）。"""
        from backend.core.month_window import utc_month_key
        from backend.services.quota_engine import QuotaEngine

        _require_postgresql()
        engine = QuotaEngine(db=db_manager, redis_enabled=False)
        month = utc_month_key()
        subj = f"user:{uuid.uuid4().int % 10**9}"
        # consume_or_raise：先 _get_db_usage（DB 权威读）→ 再 _persist_usage（DB 写），
        # 返回 dict（含 remaining）。修复前此处 = ArgumentError → 配额闸端点 500 的根因。
        info = await engine.consume_or_raise(
            subject=subj, plan="pro", feature="citation_check", amount=1
        )
        assert info.get("remaining") is not None, f"PG 上 consume_or_raise 应返回配额信息：{info!r}"
        # 验证 DB 权威值确实落库（且可被 _db_query_rows 读回 —— 覆盖
        # _get_db_usage → _db_query_rows PG 分支的完整读取链路）
        rows = _db_query_rows(
            db_manager,
            "SELECT usage_count FROM quota_usage "
            "WHERE subject_type = ? AND subject_id = ? AND feature = ? AND month = ?",
            ["user", int(subj.split(":")[1]), "citation_check", month],
        )
        assert rows and int(rows[0]["usage_count"]) == 1, (
            "consume_or_raise 后 DB 权威值应为 1（配额闸 PG 读链路完整）："
            f"got={rows!r}"
        )