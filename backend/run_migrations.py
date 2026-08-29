#!/usr/bin/env python3
"""兼容入口：委托项目正式的 Alembic 迁移系统。"""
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
        database_url = os.getenv("DATABASE_URL", "").strip()
        if database_url:
            config.set_main_option("sqlalchemy.url", database_url)
        elif os.getenv("DATABASE_TYPE", "sqlite").lower() == "sqlite":
            sqlite_path = os.getenv(
                "SQLITE_DATABASE_PATH",
                os.path.join(backend_dir, "database", "autograph_ai.db"),
            )
            config.set_main_option("sqlalchemy.url", f"sqlite:///{os.path.abspath(sqlite_path)}")
        elif os.getenv("DATABASE_TYPE", "sqlite").lower() == "postgresql":
            config.set_main_option(
                "sqlalchemy.url",
                "postgresql://{user}:{password}@{host}:{port}/{database}".format(
                    user=os.getenv("PG_USER", "postgres"),
                    password=os.getenv("PG_PASSWORD", "postgres"),
                    host=os.getenv("PG_HOST", "localhost"),
                    port=os.getenv("PG_PORT", "5432"),
                    database=os.getenv("PG_DATABASE", "autograph"),
                ),
            )
        command.upgrade(config, "head", sql=dry_run)
    finally:
        os.chdir(previous_dir)


if __name__ == "__main__":
    run_migrations()
