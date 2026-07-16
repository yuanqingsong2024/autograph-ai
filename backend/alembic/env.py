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

# ── 数据库 URL 决策逻辑 ─────────────────────────────────────────────────────
# 优先级：命令行 --postgres > 环境变量 DATABASE_URL > DATABASE_TYPE > 默认 SQLite
# Railway 生产使用 DATABASE_URL（由 PostgreSQL add-on 自动注入），
# 开发环境默认 SQLite，DATABASE_TYPE=postgresql 时回退到本地 PostgreSQL。
_db_type = os.getenv("DATABASE_TYPE", "sqlite").lower()
_db_url = os.getenv("DATABASE_URL", "").strip()

if _db_url:
    # 显式指定了 DATABASE_URL（Railway 生产路径）
    DB_URL = _db_url
elif _db_type == "postgresql":
    _pg_host = os.getenv("PG_HOST", "localhost")
    _pg_port = os.getenv("PG_PORT", "5432")
    _pg_user = os.getenv("PG_USER", "postgres")
    _pg_pass = os.getenv("PG_PASSWORD", "postgres")
    _pg_db = os.getenv("PG_DATABASE", "autograph")
    DB_URL = f"postgresql://{_pg_user}:{_pg_pass}@{_pg_host}:{_pg_port}/{_pg_db}"
else:
    # 默认 SQLite（开发环境）
    _db_file = REPO_DIR / "database" / "autograph_ai.db"
    DB_URL = f"sqlite:///{_db_file}"

config.set_main_option("sqlalchemy.url", DB_URL)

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
