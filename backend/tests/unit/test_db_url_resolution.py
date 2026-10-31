#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P0 修复判据：数据库 URL 决策（第二十八节——DATABASE_URL 被忽略缺陷）。

背景：railway.json releaseCommand = `cd backend && alembic upgrade head`，
原 env.py `os.getenv("DATABASE_TYPE", "sqlite")` 默认 sqlite → 首分支忽略
DATABASE_URL → 生产迁移落进容器内 SQLite 文件（RC=0 全绿但 PG 库一个字节
没变 = 稳定≠正确）。本判据守护单一事实源 backend/core/db_url_resolution.py。

判据（编排方派单验收标准，2026-10-30）：
① DATABASE_URL=postgresql://... 且**不设置** DATABASE_TYPE ⇒ 解析结果是 postgres URL
  （而非 sqlite）——Railway add-on 只注入 DATABASE_URL，不保证 DATABASE_TYPE。
② DATABASE_TYPE=sqlite ＋ postgres URL ⇒ 解析结果是 sqlite（本地语义不变，
  .env.example:11 就是 sqlite，本地开发/测试依赖）。
③ 只给 DATABASE_TYPE=postgresql 无 URL ⇒ 走 PG_* 回退分支（拼 postgresql://）。
④（补强）DATABASE_URL 非 postgres 开头（如 mysql://）⇒ 原样采用（兼容旧 elif _db_url 分支）。

⛔ 判据只构造假 URL（明显占位），绝不读真实 env / 不连真实库——
门禁环境无生产凭据，真实校验走部署前置预检脚本（p1a_deploy_preflight_check.py）。

变异自查（硬性）：把 `resolve_db_url` 中「postgres URL 优先」分支改回旧行为
（要求 DATABASE_TYPE=postgresql 才用 URL）⇒ 判据①必须转红。本文件内嵌
_legacy_resolve_db_url（旧实现）做同输入对照，断言两版行为不同 ⇒ 证明判据
对「DATABASE_URL 被忽略」有鉴别力（变异后仍绿 = 无鉴别力不算数）。
"""
from __future__ import annotations

import pytest

from backend.core.db_url_resolution import resolve_db_url

# 假 URL 占位（⛔ 非真实凭据）
_FAKE_PG = "postgresql://u:p@127.0.0.1:55432/dryrun"
_FAKE_SQLITE = "sqlite:///./database/autograph_ai.db"
_REPO = "."


def _legacy_resolve_db_url(
    *,
    database_type=None,
    database_url="",
    sqlite_database_file="",
    repo_dir=".",
):
    """旧实现（缺陷形态）：DATABASE_TYPE 缺省=sqlite → 首分支忽略 DATABASE_URL。

    用于变异对照：若新版退化成旧版，判据①应转红。
    """
    _db_type = (database_type or "sqlite").lower()
    _db_url = (database_url or "").strip()
    if _db_type == "sqlite":
        return f"sqlite:///{sqlite_database_file or str(_REPO + '/database/autograph_ai.db')}", "sqlite"
    if _db_type == "postgresql" and _db_url.startswith("postgres"):
        return _db_url, "postgresql"
    if _db_type == "postgresql":
        return "postgresql://postgres:postgres@localhost:5432/autograph", "postgresql"
    if _db_url:
        return _db_url, "postgresql"
    return f"sqlite:///{sqlite_database_file or str(_REPO + '/database/autograph_ai.db')}", "sqlite"


# ── 判据①：DATABASE_URL 生效（核心）────────────────────────────────────────

def test_postgres_url_without_database_type_uses_url():
    """① 只给 DATABASE_URL=postgresql://...，不给 DATABASE_TYPE ⇒ postgres URL。

    这是 Railway 主路径（add-on 只注入 DATABASE_URL）。旧实现此场景落 SQLite。
    """
    url, kind = resolve_db_url(database_url=_FAKE_PG, repo_dir=_REPO)
    assert url == _FAKE_PG, f"应原样采用 DATABASE_URL，实际 {url!r}"
    assert kind == "postgresql", f"类型应为 postgresql，实际 {kind!r}"


def test_postgres_url_without_type_differs_from_legacy():
    """①变异对照：同输入下旧实现返回 SQLite ⇒ 判据对缺陷有鉴别力。"""
    new_url, _ = resolve_db_url(database_url=_FAKE_PG, repo_dir=_REPO)
    old_url, old_kind = _legacy_resolve_db_url(database_url=_FAKE_PG)
    assert old_kind == "sqlite" and old_url.startswith("sqlite:///"), "前置：旧实现应落 SQLite"
    assert new_url != old_url, "变异：新版与旧版同输入必须不同（否则判据无鉴别力）"


# ── 判据②：显式 sqlite 保留本地语义 ────────────────────────────────────────

def test_explicit_sqlite_keeps_local_semantics():
    """② DATABASE_TYPE=sqlite ＋ postgres URL ⇒ sqlite（本地语义不变）。"""
    url, kind = resolve_db_url(
        database_type="sqlite",
        database_url=_FAKE_PG,
        repo_dir=_REPO,
    )
    assert kind == "sqlite", f"显式 sqlite 应保持 sqlite，实际 {kind!r}"
    assert url.startswith("sqlite:///"), f"应落到 sqlite 文件，实际 {url!r}"


# ── 判据③：DATABASE_TYPE=postgresql 无 URL → PG_* 回退 ─────────────────────

def test_postgresql_type_without_url_falls_back_to_pg_parts():
    """③ 只给 DATABASE_TYPE=postgresql（无 URL）⇒ 走 PG_* 回退拼装。"""
    url, kind = resolve_db_url(
        database_type="postgresql",
        database_url="",
        repo_dir=_REPO,
        pg_host="localhost",
        pg_port="5432",
        pg_user="postgres",
        pg_password="postgres",
        pg_database="autograph",
    )
    assert kind == "postgresql", f"类型应为 postgresql，实际 {kind!r}"
    assert url.startswith("postgresql://"), f"应拼 postgresql:// URL，实际 {url!r}"
    assert "localhost:5432" in url and "/autograph" in url


# ── 判据④：非 postgres URL 原样采用（兼容旧分支）───────────────────────────

def test_other_scheme_url_used_as_is():
    """④ DATABASE_URL 非 postgres 开头（mysql://）⇒ 原样采用（兼容旧 elif 分支）。"""
    url, kind = resolve_db_url(database_url="mysql://u:p@db:3306/app", repo_dir=_REPO)
    assert url == "mysql://u:p@db:3306/app"
    assert kind == "postgresql"  # 归类为「非 sqlite」= 按外部 URL 走


# ── 判据⑤：sqlite 类型 + 显式 sqlite URL ⇒ URL 优先（g202 回归修复）──────────

def test_sqlite_type_with_explicit_sqlite_url_prefers_url():
    """⑤ DATABASE_TYPE=sqlite ＋ DATABASE_URL=sqlite:///... ⇒ URL 优先（路径由 URL 指定）。

    g202 回归锁：run_migrations 测试锁定「DATABASE_URL=sqlite:////tmp/test-migrations.db
    ⇒ 用该 URL 路径」；与 §29 探针用例 B（sqlite 类型 + postgres URL ⇒ sqlite 文件）不冲突。
    """
    _SQLITE_URL = "sqlite:////tmp/test-migrations.db"
    url, kind = resolve_db_url(
        database_type="sqlite",
        database_url=_SQLITE_URL,
        sqlite_database_file="__should_not_use__",
        repo_dir=".",
    )
    assert url == _SQLITE_URL, (
        f"sqlite 类型 + 显式 sqlite URL ⇒ URL 优先（路径由 URL 指定），"
        f"实测 {url!r}"
    )
    assert kind == "sqlite"


def test_sqlite_type_with_postgres_url_still_uses_file():
    """⑤-2 对照：sqlite 类型 + postgres URL ⇒ 仍走配置的 sqlite 文件（§29 探针用例 B 不破）。"""
    url, kind = resolve_db_url(
        database_type="sqlite",
        database_url=_FAKE_PG,
        sqlite_database_file="custom.db",
        repo_dir=".",
    )
    assert kind == "sqlite" and url.endswith("custom.db"), f"应走 sqlite 文件，实测 {url!r}"


# ── 无任何配置 → 默认 SQLite（开发环境）─────────────────────────────────────

def test_no_config_defaults_to_sqlite():
    """⑤ 无 DATABASE_TYPE、无 DATABASE_URL ⇒ 默认 SQLite（开发环境）。"""
    url, kind = resolve_db_url(repo_dir=_REPO)
    assert kind == "sqlite"
    assert url.startswith("sqlite:///")