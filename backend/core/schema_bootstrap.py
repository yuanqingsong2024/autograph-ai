#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
schema_bootstrap：历史库缺列自愈（P2 批次 2 丙，生产级缺陷修复）

背景
----
`saved_keywords` 历史库（`create_all` 建的早期库）缺 `organization_id` 列：
- 模型层 `db_models.py:348` 有该列（`Column(Integer, nullable=True, index=True)`）
- 但历史库表没有 → 4 个使用点报 `OperationalError: no such column`：
  `routers/seo_keywords.py:35/:56/:79` + `services/resource_quota.py:444`（关键词配额计数
  → Daniel 定的 free 档「5 关键词追踪」硬指标无法计量）

职责（架构 §17.4.1-b 全 7 条裁定）
---------------------------------
- 只做「缺列自愈」：列不存在 → `ALTER TABLE ... ADD COLUMN`；列存在 → 跳过（幂等）
- ⛔ 不做类型迁移（那是 alembic 的活，避免两套迁移面）
- ⛔ 不建索引（模型 index=True 属 alembic 职责；自愈只补列）
- ⛔ 不动 `alembic_version`（与 `alembic upgrade head` 互补，不替代）
- 每次启动调用，天然幂等（返回值空列表 = 无需变更）

接口契约（`a878def2` / `4cb768a5`）
-----------------------------------
    ensure_schema(conn) -> list[str]
        conn: SQLAlchemy 可执行连接（db_manager.engine.begin() 的 Connection）
        返回：实际执行的 DDL 描述列表（空 = 无变更）；判据不满足抛异常由调用方 fail-fast
"""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.exc import NoSuchTableError
from sqlalchemy.engine import Connection

#: 需自愈的「缺列」清单：{表名: [(列名, DDL 片段)]}
#: 只维护「历史库缺列导致功能故障」的最小集合；新迁移引入的列走 alembic。
_REQUIRED_COLUMNS: dict[str, list[tuple[str, str]]] = {
    "saved_keywords": [
        # 模型 db_models.py:348：Column(Integer, nullable=True, index=True)
        # ⓵ 不写 NOT NULL（历史行无该值）② 不建索引（属 alembic 职责，裁定③）
        ("organization_id", "organization_id INTEGER"),
    ],
}


def ensure_schema(conn: Connection) -> list[str]:
    """历史库缺列自愈（架构 §17.4.1-b / §17.4.2 裁定）。

    返回值：实际执行的 DDL 描述列表；空列表 = 无需变更（幂等判据）。
    表不存在：返回空列表（不做任何动作——建表由 create_all / alembic 负责，
    且当前模型建的表已含全部新列，无需自愈）。
    """
    applied: list[str] = []
    inspector = inspect(conn)

    for table, columns in _REQUIRED_COLUMNS.items():
        try:
            existing = {col["name"] for col in inspector.get_columns(table)}
        except NoSuchTableError:
            # 表不存在 → create_all 会按当前模型建（含新列），无需自愈；跳过
            continue
        except Exception:
            # 其他异常（方言不支持 etc.)：fail-fast —— 带着缺陷跑 = 额度静默失效
            raise

        for col_name, ddl_fragment in columns:
            if col_name in existing:
                continue
            ddl = f"ALTER TABLE {table} ADD COLUMN {ddl_fragment}"
            conn.execute(text(ddl))
            applied.append(ddl)

    return applied