"""
Alembic 迁移环境配置

自动检测 ORM 模型变更并生成迁移脚本
"""
from logging.config import fileConfig
import os
import sys
from pathlib import Path

from sqlalchemy import engine_from_config, pool
from alembic import context

# 确保 backend 目录在 sys.path 中
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

# 导入 ORM 模型的 Base（Alembic 需要 metadata 来做 autogenerate）
from models.db_models import Base

config = context.config

# 数据库 URL — 使用项目 SQLite 路径（与 database_config 一致）
_db_file = BACKEND_DIR.parent / "database" / "autograph_ai.db"
DB_PATH = f"sqlite:///{_db_file}"
config.set_main_option("sqlalchemy.url", DB_PATH)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# autogenerate 需要的 metadata
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """离线模式 — 生成 SQL 脚本，不需要实际数据库连接"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """在线模式 — 连接数据库并执行迁移"""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # SQLite 不支持 ALTER，需要 batch 模式
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
