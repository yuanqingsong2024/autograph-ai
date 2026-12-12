#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R1 · A-S3 配置就绪度结构化接口（`/api/v1/ai/config-readiness`）。

**为什么需要**：前端「配置统计」此前只有 `/models` 的 total ⇒ 只能显示「AI模型 0/0
未设置默认模型」，无法结构化表达「缺什么、去哪配」。线上真实空态（三表 0 行）下
用户只能看到一个 0/0，无法自助。本用例锁定契约字段，防止前端 FE-R1e 接线时字段漂移。

**变异鉴别力**
- 变异 A：`ai.missing` 恒为空列表 ⇒ `test_empty_state_reports_structured_missing` 打红。
- 变异 B：`has_default_model` 恒 True ⇒ `test_default_model_true_only_when_configured` 打红。
- 变异 C：`providers` 计数去掉 `is_enabled` 过滤 ⇒ `test_disabled_provider_not_counted_as_ready` 打红。

测试卫生：SQLite 内存库，独占 id 段 997_706_xxx；不触碰线上数据。
"""

from __future__ import annotations

import asyncio

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import (
    AIProvider,
    AIProviderModel,
    AIModelConfig,
    APIKeyModel,
    Base,
)
from backend.routers.ai_models import get_config_readiness

USER_ID = 997_706_001
_ID = 997_706_000


def _next_id() -> int:
    global _ID
    _ID += 1
    return _ID


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [
        AIProvider.__table__,
        AIProviderModel.__table__,
        AIModelConfig.__table__,
        APIKeyModel.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def _isolate_manager(monkeypatch):
    """隔离进程内模型管理器单例（可能带着默认模型），保证用例与运行期无关。"""
    from backend.routers import ai_models as router_mod

    class _FakeManager:
        default_model = None

    monkeypatch.setattr(router_mod, "get_model_manager", lambda: _FakeManager())


def _call(db):
    """直接调用端点函数（绕过鉴权依赖），返回 data。"""
    result = asyncio.run(
        get_config_readiness(current_user={"id": USER_ID}, db=db)
    )
    assert result["success"] is True
    return result["data"]


def _add_provider(db, *, enabled: bool, with_model: bool, default: bool = False) -> int:
    pid = _next_id()
    db.add(
        AIProvider(
            id=pid,
            provider_key=f"p{pid}",
            display_name=f"P{pid}",
            api_key="sk-x",
            is_enabled=enabled,
            is_builtin=False,
        )
    )
    db.flush()
    if with_model:
        db.add(
            AIProviderModel(
                id=_next_id(),
                provider_id=pid,
                model_id=f"m{pid}",
                display_name=f"M{pid}",
                is_enabled=True,
                is_default=default,
            )
        )
    db.commit()
    return pid


# ================= 1. 空态必须结构化说明缺什么 =================


def test_empty_state_reports_structured_missing(db, monkeypatch):
    """线上真实空态（三表 0 行）⇒ 结构化 missing + next_action，而不是裸 0/0。

    变异点：`ai.missing` 恒空 ⇒ 本条打红（前端拿不到「缺什么」）。
    """
    _isolate_manager(monkeypatch)

    data = _call(db)

    ai = data["ai"]
    assert ai["providers"] == 0
    assert ai["models"] == 0
    assert ai["has_default_model"] is False
    # ⛔ 必须给出「缺什么」+「去哪配」
    assert ai["missing"], "空态必须结构化说明缺什么"
    assert any("供应商" in m for m in ai["missing"])
    assert "设置" in ai["next_action"] and "AI 模型" in ai["next_action"]
    # 未就绪
    assert data["ready"] is False
    assert data["missing"]


# ================= 2. 默认模型只在真的配置后为 True =================


def test_default_model_true_only_when_configured(db, monkeypatch):
    """有 provider+model 且 is_default=True ⇒ has_default_model 为 True（注入式）。

    变异点：`has_default_model` 恒 True ⇒ 空态那条打红；这里锁定正向路径。
    """
    _isolate_manager(monkeypatch)

    _add_provider(db, enabled=True, with_model=True, default=True)

    data = _call(db)
    assert data["ai"]["providers"] == 1
    assert data["ai"]["models"] == 1
    assert data["ai"]["has_default_model"] is True
    assert data["ai"]["default_model"]


def test_models_without_default_is_not_ready(db, monkeypatch):
    """有模型但未设默认 ⇒ missing 含「未设置默认模型」，与「完全没配」区分。"""
    _isolate_manager(monkeypatch)

    _add_provider(db, enabled=True, with_model=True, default=False)

    data = _call(db)
    assert data["ai"]["has_default_model"] is False
    assert any("默认模型" in m for m in data["ai"]["missing"])


# ================= 3. 禁用供应商不得被当成就绪 =================


def test_disabled_provider_not_counted_as_ready(db, monkeypatch):
    """供应商 is_enabled=False ⇒ 其模型不计入可用模型（与 ai_provider_service 加载条件一致）。

    变异点：计数去掉 `is_enabled` 过滤 ⇒ 本条打红（禁用供应商被算成就绪）。
    """
    _isolate_manager(monkeypatch)

    _add_provider(db, enabled=False, with_model=True, default=True)

    data = _call(db)
    assert data["ai"]["providers"] == 1
    assert data["ai"]["enabled_providers"] == 0
    assert data["ai"]["models"] == 0  # 仅统计启用供应商下的模型
    assert data["ai"]["has_default_model"] is False


# ================= 4. API 服务与平台各自结构化 =================


def test_api_keys_are_structured_by_provider(db, monkeypatch):
    """用户级 api_keys ⇒ api_services.types 按 provider 去重列出。"""
    _isolate_manager(monkeypatch)

    db.add(
        APIKeyModel(
            id=_next_id(),
            user_id=USER_ID,
            provider="dataforseo",
            key_name="k1",
            encrypted_api_key="enc",
            is_active=True,
        )
    )
    db.commit()

    data = _call(db)
    assert data["api_services"]["configured"] == 1
    assert "dataforseo" in data["api_services"]["types"]
