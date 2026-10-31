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
# 优先级（P0 修复兑现注释，第二十八节）：显式 DATABASE_TYPE=sqlite（本地语义）
#   > DATABASE_URL 以 postgres 开头（Railway 主路径，不再要求 DATABASE_TYPE）
#   > 显式 postgresql 的 PG_* 回退
#   > 其他 DATABASE_URL > 默认 SQLite
# 单一事实源：backend/core/db_url_resolution.resolve_db_url（env.py 与
# database_config.py 共用；纯函数，可直接单测；判据测试见
# backend/tests/unit/test_db_url_resolution.py）。
# ⚠️ 历史缺陷（已修）：原代码 `os.getenv("DATABASE_TYPE", "sqlite")` 默认 sqlite，
# 使 DATABASE_URL 被首分支忽略 → Railway 迁移落进容器内 SQLite（RC=0 但 PG 未变）。
from backend.core.db_url_resolution import resolve_db_url as _resolve_db_url

DB_URL, _chosen_type = _resolve_db_url(
    database_type=os.getenv("DATABASE_TYPE"),
    database_url=os.getenv("DATABASE_URL", ""),
    sqlite_database_file=os.getenv("SQLITE_DATABASE_FILE", ""),
    repo_dir=str(REPO_DIR),
    pg_host=os.getenv("PG_HOST", "localhost"),
    pg_port=os.getenv("PG_PORT", "5432"),
    pg_user=os.getenv("PG_USER", "postgres"),
    pg_password=os.getenv("PG_PASSWORD", "postgres"),
    pg_database=os.getenv("PG_DATABASE", "autograph"),
)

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
    from backend.core.db_timezone import pg_utc_connect_args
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
