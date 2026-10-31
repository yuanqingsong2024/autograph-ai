#!/usr/bin/env python3
"""兼容入口：委托项目正式的 Alembic 迁移系统。

语义：
- 显式 DATABASE_URL（任意 scheme，含 sqlite://）直接采用——本入口是
  「显式目标」迁移工具（既有测试锁定的契约），不能被 sqlite 默认遮蔽。
- 无显式 URL 时，默认决策（sqlite / PG_* / postgres URL 优先级）复用
  backend/core/db_url_resolution.resolve_db_url（与 alembic/env.py、
  core/database_config.py 同源，防分叉）。
本入口对 config 的设置会被 env.py 的决策覆盖
（command.upgrade 加载 env.py 再次 set_main_option），因此显式 URL 场景
在 env.py 侧同样被尊重（DATABASE_URL 存在时 env.py 也优先采用）。
"""
from __future__ import annotations

import os

from alembic import command
from alembic.config import Config


def run_migrations(*, dry_run: bool = False) -> None:
    """Run the canonical Alembic upgrade without executing shell commands."""
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    previous_dir = os.getcwd()
    try:
        os.chdir(backend_dir)
        config = Config(os.path.join(backend_dir, "alembic.ini"))
        # 显式 DATABASE_URL 直接采用（本入口是「显式目标」迁移工具，测试锁定契约：
        # 任意 scheme 的 URL 都应原样生效——包括 sqlite:// ——不能被 sqlite 默认遮蔽）
        database_url = os.getenv("DATABASE_URL", "").strip()
        if database_url:
            config.set_main_option("sqlalchemy.url", database_url)
        else:
            # 无显式 URL → 默认决策复用单一事实源（与 env.py 同源，防分叉）
            from backend.core.db_url_resolution import resolve_db_url

            db_url, _kind = resolve_db_url(
                database_type=os.getenv("DATABASE_TYPE"),
                database_url="",
                sqlite_database_file=os.getenv("SQLITE_DATABASE_FILE", ""),
                repo_dir=os.path.dirname(backend_dir),
                pg_host=os.getenv("PG_HOST", "localhost"),
                pg_port=os.getenv("PG_PORT", "5432"),
                pg_user=os.getenv("PG_USER", "postgres"),
                pg_password=os.getenv("PG_PASSWORD", "postgres"),
                pg_database=os.getenv("PG_DATABASE", "autograph"),
            )
            config.set_main_option("sqlalchemy.url", db_url)
        command.upgrade(config, "head", sql=dry_run)
    finally:
        os.chdir(previous_dir)


if __name__ == "__main__":
    run_migrations()
