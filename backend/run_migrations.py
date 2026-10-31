#!/usr/bin/env python3
"""兼容入口：委托项目正式的 Alembic 迁移系统。

URL 决策委托 backend/core/db_url_resolution.resolve_db_url（g200 缺口 3
防分叉：与 alembic/env.py、core/database_config.py 共用单一事实源，
避免本入口与正式入口指向不同库）。本入口对 config 的设置会被 env.py
的决策覆盖（command.upgrade 加载 env.py 再次 set_main_option），因此
保持同一决策源即可保证一致。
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
        from backend.core.db_url_resolution import resolve_db_url

        db_url, _kind = resolve_db_url(
            database_type=os.getenv("DATABASE_TYPE"),
            database_url=os.getenv("DATABASE_URL", ""),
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
