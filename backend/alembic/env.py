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

# alembic/  →  backend/  →  repo root
REPO_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = REPO_DIR / "backend"
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv(REPO_DIR / ".env")

# 导入 ORM 模型的 Base（Alembic 需要 metadata 来做 autogenerate）
from models.db_models import Base

# 导入所有服务模型，触发其 Base 注册，使 autogenerate 能看到全部表
# ai_provider_service 使用 backend.core.database.Base (same as models.db_models)
from services.ai_provider_service import AIProvider, AIProviderModel  # noqa: F401
from services.ai_model_service import AIModelConfig  # noqa: F401
# 服务本地 Base 的模型（各自有独立的 declarative_base）
from services.api_key_manager import APIKeyModel  # noqa: F401
from services.usage_tracker import UsageRecordModel, QuotaModel  # noqa: F401
from services.content_optimizer import OptimizationHistoryModel  # noqa: F401
from services.seo_quota import SEOQuotaModel  # noqa: F401

config = context.config

# 数据库 URL — 与 database_config.py 的 SQLITE_DATABASE_FILE 保持一致
_db_file = REPO_DIR / "database" / "autograph_ai.db"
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
