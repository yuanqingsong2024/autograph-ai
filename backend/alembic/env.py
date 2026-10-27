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
from backend.models.db_models import Base

# 导入所有服务模型，触发其 Base 注册，使 autogenerate 能看到全部表
# 注意：必须使用 backend. 前缀完整路径，与项目其余代码保持一致；
# 若混用短路径(services.ai_provider_service)会产生两个模块对象，
# 同一 Base 上重复注册相同表名的模型，导致 mapper 初始化失败。
from backend.services.ai_provider_service import AIProvider, AIProviderModel  # noqa: F401
from backend.services.ai_model_service import AIModelConfig  # noqa: F401
# 以下模型已统一归集到 models.db_models，直接从 db_models 导入触发注册
from backend.models.db_models import (  # noqa: F401
    APIKeyModel,
    UsageRecordModel,
    QuotaModel,
    OptimizationHistoryModel,
    SEOQuotaModel,
)

config = context.config

# ── 数据库 URL 决策逻辑 ─────────────────────────────────────────────────────
# 优先级：命令行 --postgres > DATABASE_TYPE > DATABASE_URL > 默认 SQLite
# Railway 生产使用 DATABASE_URL（由 PostgreSQL add-on 自动注入），
# 开发环境默认 SQLite，DATABASE_TYPE=postgresql 时回退到本地 PostgreSQL。
_db_type = os.getenv("DATABASE_TYPE", "sqlite").lower()
_db_url = os.getenv("DATABASE_URL", "").strip()

# 优先使用 DATABASE_TYPE 判断
if _db_type == "sqlite":
    # SQLite 模式，忽略 DATABASE_URL
    # 与应用一致：允许 SQLITE_DATABASE_FILE 覆盖（QA-1016）
    _db_file = os.getenv("SQLITE_DATABASE_FILE") or (REPO_DIR / "database" / "autograph_ai.db")
    DB_URL = f"sqlite:///{_db_file}"
elif _db_type == "postgresql" and _db_url.startswith("postgres"):
    # QA R4: DATABASE_TYPE=postgresql 且给了 DATABASE_URL 时以 URL 为准（与应用 database_config 一致）
    DB_URL = _db_url
elif _db_type == "postgresql":
    _pg_host = os.getenv("PG_HOST", "localhost")
    _pg_port = os.getenv("PG_PORT", "5432")
    _pg_user = os.getenv("PG_USER", "postgres")
    _pg_pass = os.getenv("PG_PASSWORD", "postgres")
    _pg_db = os.getenv("PG_DATABASE", "autograph")
    DB_URL = f"postgresql://{_pg_user}:{_pg_pass}@{_pg_host}:{_pg_port}/{_pg_db}"
elif _db_url:
    # 显式指定了 DATABASE_URL（Railway 生产路径）
    DB_URL = _db_url
else:
    # 默认 SQLite（开发环境）
    # 与应用一致：允许 SQLITE_DATABASE_FILE 覆盖（QA-1016）
    _db_file = os.getenv("SQLITE_DATABASE_FILE") or (REPO_DIR / "database" / "autograph_ai.db")
    DB_URL = f"sqlite:///{_db_file}"

config.set_main_option("sqlalchemy.url", DB_URL)

if config.config_file_name is not None:
    # disable_existing_loggers=False：fileConfig 默认 True，会禁用所有已存在的 logger，
    # 导致后续测试的 caplog 捕获失效（alembic upgrade head 触发 → 测试顺序依赖）。
    fileConfig(config.config_file_name, disable_existing_loggers=False)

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
    section = config.get_section(config.config_ini_section, {})
    # QA R9 BUG-047: PG 会话时区强制 UTC（迁移里的 server_default CURRENT_TIMESTAMP / 回填同样按 UTC）
    try:
        from backend.core.db_timezone import pg_utc_connect_args
    except ImportError:  # pragma: no cover
        from core.db_timezone import pg_utc_connect_args
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        connect_args=pg_utc_connect_args(section.get("sqlalchemy.url", "")),
    )
    with connectable.connect() as connection:
        # PG 验证：部分 revision id 超过 alembic 默认 version_num VARCHAR(32)，
        # 在 PostgreSQL 上预先建表/放宽为 VARCHAR(255)，否则升级到长 id 时报 StringDataRightTruncation。
        if connection.dialect.name == "postgresql":
            from sqlalchemy import text as _text
            connection.execute(_text(
                "CREATE TABLE IF NOT EXISTS alembic_version ("
                "version_num VARCHAR(255) NOT NULL, "
                "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))"
            ))
            connection.execute(_text(
                "ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(255)"
            ))
            connection.commit()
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
