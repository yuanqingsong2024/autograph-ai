#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据库 URL 决策单一事实源（P0 修复：DATABASE_URL 在 Railway 上被忽略）。

背景（编排方第二十八节实证，2026-10-30）：
- `railway.json` releaseCommand = `cd backend && alembic upgrade head`
- 原 `env.py:48` 默认 `DATABASE_TYPE=sqlite` → `if _db_type == "sqlite":` 首分支
  直接把 `DATABASE_URL` 忽略 → 生产迁移落进容器内 SQLite 文件（RC=0 全绿、
  PG 库一行没变 = 稳定≠正确教科书案例）。应用侧 database_config.py 同样缺陷。
- Railway PostgreSQL add-on 只注入 `DATABASE_URL`（不保证 `DATABASE_TYPE`）。

决策优先级（兑现 env.py:45 注释 + 保留本地 sqlite 语义）：
1. 显式 `DATABASE_TYPE=sqlite`          → SQLite（本地/测试语义，忽略 URL）
2. `DATABASE_URL` 以 `postgres` 开头     → 用该 URL（Railway 主路径，不再要求 DATABASE_TYPE）
3. 显式 `DATABASE_TYPE=postgresql`（无 URL 或非 postgres URL）→ PG_* 拼装/原样 URL
4. 其他显式 DATABASE_URL（非 postgres 开头）→ 原样 URL（兼容旧 `elif _db_url:` 分支）
5. 无任何配置                          → 默认 SQLite（开发环境）

本模块为纯函数、无副作用（不读 os.environ、不连库），供 alembic/env.py 与
database_config.py 共用，且可直接被 pytest 单测（用构造的假 URL）。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional


def resolve_db_url(
    *,
    database_type: Optional[str] = None,
    database_url: str = "",
    sqlite_database_file: str = "",
    repo_dir: str = ".",
    pg_host: str = "localhost",
    pg_port: str = "5432",
    pg_user: str = "postgres",
    pg_password: str = "postgres",
    pg_database: str = "autograph",
) -> tuple[str, str]:
    """解析数据库 URL 与最终类型。

    参数均显式传入（不读环境），以便纯函数单测；
    env.py / database_config.py 负责从 os.environ 取值后调用。

    返回 (DB_URL, chosen_type)，chosen_type ∈ {"sqlite", "postgresql"}。
    """
    _db_type_raw = (database_type or "").strip().lower()
    _db_url = (database_url or "").strip()

    # 1) 显式 sqlite：本地开发 / 测试语义（即使给了 postgres URL 也不采用）
    if _db_type_raw == "sqlite":
        _db_file = sqlite_database_file or str(Path(repo_dir) / "database" / "autograph_ai.db")
        return f"sqlite:///{_db_file}", "sqlite"

    # 2) DATABASE_URL 以 postgres 开头 → 优先采用（Railway add-on 只注入此变量）
    if _db_url.startswith("postgres"):
        return _db_url, "postgresql"

    # 3) 显式 postgresql + 非 postgres URL / 无 URL → PG_* 回退拼装（原语义）
    if _db_type_raw == "postgresql":
        if _db_url:
            return _db_url, "postgresql"
        _pg_url = (
            f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_database}"
        )
        return _pg_url, "postgresql"

    # 4) 其他显式 DATABASE_URL（非 postgres 开头）→ 原样采用（兼容旧 elif _db_url: 分支）
    if _db_url:
        return _db_url, "postgresql"

    # 5) 无任何配置 → 默认 SQLite（开发环境）
    _db_file = sqlite_database_file or str(Path(repo_dir) / "database" / "autograph_ai.db")
    return f"sqlite:///{_db_file}", "sqlite"