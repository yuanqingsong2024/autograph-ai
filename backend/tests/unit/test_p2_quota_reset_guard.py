#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
reset_quota_engine_for_tests 守卫纯函数单测（P2 批次2 甲 · @orchestrator 派单）

职责：@backend 实现 check_reset_safety（backend/core/quota_reset_guard.py），
**@qa 守护**（指挥官 §17.4.3-c：「守卫的守护者应该是测试角色」）。

判据（@architect a1f08c77 / 714eeafb §17.4.3-c 统一）：
- SQLite 分支：① 路径位于 ag-pytest- 前缀临时目录 ② alembic_version 含 p1b_*
- PG 分支：③ AG_TEST_DATABASE_URL 与当前 URL 相等 且 URL 库名含显式测试标识
  （test/ag_test/_test，host/密码不算）

⛔ 纯函数内禁 IO / env 读取 → 单测纯内存构造入参喂组合断言 raise/不 raise，
   零生产代码变异（1192 errors 教训）。
"""

import pytest

from backend.core.quota_reset_guard import check_reset_safety, _has_test_marker


def _tmp_path(name="test_autograph.db"):
    """ag-pytest- 前缀临时目录内的路径（满足守卫①）。"""
    import pathlib
    return str(pathlib.Path("/tmp/ag-pytest-xyz") / name)


# ---------------------------------------------------------------------------
# SQLite 分支
# ---------------------------------------------------------------------------

class TestSqliteBranch:
    def test_normal_test_db_allowed(self):
        """正常测试库（ag-pytest- 目录 + p1b_ alembic）→ 放行不抛。"""
        check_reset_safety(
            sqlite_path=_tmp_path(),
            db_type="sqlite",
            alembic_version="p1b_saved_keywords_org_v1",
            test_pg_url=None,
        )  # 无异常 = 通过

    def test_unify_head_allowed(self):
        """BUG-040 合入后链头（unify_generated_content_v1，ag-pytest- 目录）→ 放行不抛。

        合并语义裁决 §1.1：唯一 head 从 p1b_saved_keywords_org_v1 变为
        unify_generated_content_v1；守卫判据②随之认识新链头。
        """
        check_reset_safety(
            sqlite_path=_tmp_path(),
            db_type="sqlite",
            alembic_version="unify_generated_content_v1",
            test_pg_url=None,
        )  # 无异常 = 通过

    def test_ai_visibility_head_allowed(self):
        """AI Visibility P0 合入后链头（geo_ai_visibility_p0_v1）→ 放行不抛。

        2026-11-13 AI-VIS-B-01 新增迁移 geo_ai_visibility_p0_v1，唯一 head
        从 unify_generated_content_v1 变为 geo_ai_visibility_p0_v1；守卫判据②
        随之认识新链头（与 BUG-040 时相同模式）。
        """
        check_reset_safety(
            sqlite_path=_tmp_path(),
            db_type="sqlite",
            alembic_version="geo_ai_visibility_p0_v1",
            test_pg_url=None,
        )  # 无异常 = 通过

    def test_non_test_dir_raises(self):
        """非 ag-pytest- 目录 → 拒绝（守卫①）。"""
        with pytest.raises(RuntimeError, match="ag-pytest-"):
            check_reset_safety(
                sqlite_path="/Users/me/db/prod.db",
                db_type="sqlite",
                alembic_version="p1b_x",
                test_pg_url=None,
            )

    def test_traversal_path_raises(self):
        """路径穿越（../ 逃出测试目录）→ 拒绝（守卫① realpath 防穿越）。"""
        with pytest.raises(RuntimeError, match="ag-pytest-"):
            check_reset_safety(
                sqlite_path="/tmp/ag-pytest-xyz/../../prod.db",
                db_type="sqlite",
                alembic_version="p1b_x",
                test_pg_url=None,
            )

    def test_historical_db_raises(self):
        """alembic_version 不含 p1b_* → 历史库 → 拒绝（守卫②）。"""
        with pytest.raises(RuntimeError, match="历史库"):
            check_reset_safety(
                sqlite_path=_tmp_path(),
                db_type="sqlite",
                alembic_version="geo_mentions_sentiment_v1",
                test_pg_url=None,
            )

    def test_no_version_raises(self):
        """无 alembic_version（None/空）→ 视为历史库 → 拒绝。"""
        with pytest.raises(RuntimeError, match="历史库"):
            check_reset_safety(
                sqlite_path=_tmp_path(),
                db_type="sqlite",
                alembic_version=None,
                test_pg_url=None,
            )


# ---------------------------------------------------------------------------
# PG 分支
# ---------------------------------------------------------------------------

class TestPostgresBranch:
    def test_matching_test_url_allowed(self):
        """AG_TEST_DATABASE_URL = 当前 URL 且库名含 test → 放行。"""
        url = "postgresql://u:p@host:5432/ag_test_db"
        check_reset_safety(
            sqlite_path=None,
            db_type="postgresql",
            alembic_version=None,
            test_pg_url=url,
            current_pg_url=url,
        )  # 无异常 = 通过

    def test_missing_test_url_raises(self):
        """未设 AG_TEST_DATABASE_URL → 拒绝（防生产 PG 被 DELETE）。"""
        with pytest.raises(RuntimeError, match="AG_TEST_DATABASE_URL"):
            check_reset_safety(
                sqlite_path=None,
                db_type="postgresql",
                alembic_version=None,
                test_pg_url=None,
                current_pg_url="postgresql://prod:5432/prod",
            )

    def test_url_mismatch_raises(self):
        """test_url ≠ 当前 URL → 拒绝（防 test_url 指向别的库的绕过口）。"""
        with pytest.raises(RuntimeError, match="不一致"):
            check_reset_safety(
                sqlite_path=None,
                db_type="postgresql",
                alembic_version=None,
                test_pg_url="postgresql://u:p@h:5432/ag_test_db",
                current_pg_url="postgresql://u:p@h:5432/production_db",
            )

    def test_production_url_no_test_marker_raises(self):
        """URL 相等但库名不含 test 标识 → 拒绝（守卫③收紧判据：防把生产库
        名设进 AG_TEST_DATABASE_URL）。host 含 test 但库名不含 → 也拒绝。"""
        # 库名 production → 无标识 → raise
        with pytest.raises(RuntimeError, match="测试标识"):
            check_reset_safety(
                sqlite_path=None,
                db_type="postgresql",
                alembic_version=None,
                test_pg_url="postgresql://u:p@test-host:5432/production",
                current_pg_url="postgresql://u:p@test-host:5432/production",
            )
        # 库名 app（无 test 子串）→ raise
        with pytest.raises(RuntimeError, match="测试标识"):
            check_reset_safety(
                sqlite_path=None,
                db_type="postgresql",
                alembic_version=None,
                test_pg_url="postgresql://u:p@localhost:5432/app",
                current_pg_url="postgresql://u:p@localhost:5432/app",
            )

    def test_test_marker_in_dbname_allowed(self):
        """库名含 test 标识（_test/ag-test 等）→ 放行（host/密码含 test 不算）。"""
        for dbname in ("ag_test_db", "qa_test", "tmp_test", "mytest", "autograph_test"):
            url = f"postgresql://u:p@prod-host:5432/{dbname}"
            check_reset_safety(
                sqlite_path=None,
                db_type="postgresql",
                alembic_version=None,
                test_pg_url=url,
                current_pg_url=url,
            )  # 无异常 = 通过
    def test_password_contains_test_but_dbname_not_raises(self):
        """密码位含 test 字样但库名无 test → 必须拒绝（只认库名标识）。"""
        with pytest.raises(RuntimeError, match="测试标识"):
            check_reset_safety(
                sqlite_path=None,
                db_type="postgresql",
                alembic_version=None,
                test_pg_url="postgresql://u:testxxx@prod-host:5432/production",
                current_pg_url="postgresql://u:testxxx@prod-host:5432/production",
            )
        with pytest.raises(RuntimeError, match="测试标识"):
            check_reset_safety(
                sqlite_path=None,
                db_type="postgresql",
                alembic_version=None,
                test_pg_url="postgresql://u:testxxx@prod-host:5432/myapp",
                current_pg_url="postgresql://u:testxxx@prod-host:5432/myapp",
            )

    def test_has_test_marker_only_checks_dbname(self):
        """_has_test_marker 纯函数直接单测（交叉复核：直接 import，零 mock）。"""
        for url in (
            "postgresql://u:p@host:5432/autograph_test",
            "postgresql://u:p@host:5432/ag_test_db",
            "postgresql://u:p@host:5432/qa_test",
        ):
            assert _has_test_marker(url) is True, f"库名含 test 应为 True：{url}"
        for url in (
            "postgresql://u:testxxx@prod-host:5432/production",
            "postgresql://u:testxxx@prod-host:5432/myapp",
            "postgresql://u:p@test-host:5432/production",
            "postgresql://u:p@prod-host:5432/autograph",
        ):
            assert _has_test_marker(url) is False, f"库名无 test 应为 False：{url}"
        assert _has_test_marker(None) is False
        assert _has_test_marker("") is False

    def test_case_insensitive_url_equal_allowed(self):
        """⑧ URL 大小写不同但内容一致 → 不 raise（.strip().lower() 比较，语义不敏感）。

        @backend 实现用 .strip().lower() 判相等：大小写差异不构成「不一致」，
        库名含 test 标识时放行。"""
        url_lower = "postgresql://u:p@prod-host:5432/ag_test_db"
        url_upper = "postgresql://u:p@prod-host:5432/AG_TEST_DB"
        check_reset_safety(
            sqlite_path=None,
            db_type="postgresql",
            alembic_version=None,
            test_pg_url=url_upper,
            current_pg_url=url_lower,
        )  # 无异常 = 通过

