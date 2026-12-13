#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R1-1 · 「按用户取默认模型」的真实 DB 路径（注入式，非线上真实数据）。

**为什么必须补这一条**：`AIModelManager` 是进程内单例，`initialize()` 有
`_initialized` 早退守卫。线上真实空态是「启动时三表 0 行」⇒ 单例以 0 个适配器
定形；用户随后在【设置 → AI 模型】添加供应商 + Key + 模型并设为默认，DB 里有
数据了，但**单例永不重读 DB** ⇒ 业务链路持续报「未配置任何AI模型」，重启才生效。

本用例用**真实 SQLite(aiosqlite) 库**注入 provider + model(is_default=True)，
走真实 `_load_from_database` → `AIProviderService.get_enabled_providers_with_models`
→ `AdapterFactory.create` → `register_adapter` 全链路，证明：

1. `ensure_ready()` 能把 DB 里的默认模型补加载进单例（无需重启）；
2. `get_adapter()` 随后能取到该默认模型（业务链路可用）；
3. 幂等：已有默认模型时不再重复查库；
4. DB 仍为空时不造假成功，报错仍是可读可操作中文。

⛔ 不 mock 成「返回某个固定模型」：适配器是真的按 DB 行创建出来的。

测试卫生：独立 SQLite 内存库（aiosqlite + StaticPool），不触碰任何共享库。
"""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from backend.models.db_models import AIProvider, AIProviderModel, Base
from backend.services.ai_model_manager import AIModelManager

PROVIDER_KEY = "openai"
MODEL_ID = "gpt-4o-mini"
ADAPTER_NAME = f"{PROVIDER_KEY}/{MODEL_ID}"


@pytest.fixture()
async def session_factory(monkeypatch):
    """建独立 aiosqlite 内存库并把 AsyncSessionLocal 指向它。"""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(
            Base.metadata.create_all,
            tables=[AIProvider.__table__, AIProviderModel.__table__],
        )
    factory = async_sessionmaker(engine, expire_on_commit=False)
    # ensure_ready() 内部是函数级 import，patch 模块属性即可生效
    monkeypatch.setattr("backend.core.database.AsyncSessionLocal", factory)
    yield factory
    await engine.dispose()


async def _seed_provider_and_model(factory, *, default: bool = True) -> None:
    """写入「用户已配好供应商 + Key + 模型」的真实 DB 形态。"""
    from backend.services.config_manager import config_manager

    async with factory() as db:
        provider = AIProvider(
            provider_key=PROVIDER_KEY,
            display_name="OpenAI",
            # 与线上 UI 保存口径一致：密钥以 Fernet 密文落库
            api_key=config_manager.encrypt_api_key("sk-test-not-a-real-key"),
            is_enabled=True,
            is_builtin=False,
            sort_order=0,
        )
        db.add(provider)
        await db.flush()
        db.add(
            AIProviderModel(
                provider_id=provider.id,
                model_id=MODEL_ID,
                display_name="GPT-4o mini",
                is_enabled=True,
                is_default=default,
                is_builtin=False,
                sort_order=0,
            )
        )
        await db.commit()


def _frozen_manager() -> AIModelManager:
    """模拟「启动时 DB 还是空的，单例已定型」的现场。"""
    manager = AIModelManager()
    manager.adapters = {}
    manager.default_model = None
    manager._initialized = True
    manager._db_initialized = True
    return manager


async def test_ensure_ready_loads_default_model_from_db_without_restart(session_factory):
    """配置就绪 ⇒ `ensure_ready()` 补加载，`get_adapter()` 取到默认模型（无需重启）。

    变异点：`ensure_ready()` 直接 `return`（不查 DB）⇒ 本条打红（仍取不到模型）；
    或 `get_adapter()` 前的 `await self.ensure_ready()` 被删 ⇒ 本条打红。
    """
    await _seed_provider_and_model(session_factory, default=True)
    manager = _frozen_manager()

    await manager.ensure_ready()

    assert manager.default_model == ADAPTER_NAME, (
        f"单例未从 DB 补加载默认模型，实际 default_model={manager.default_model!r}"
    )
    assert ADAPTER_NAME in manager.adapters

    # 业务链路的取用入口：不传 model 时回落到默认模型
    adapter = manager.get_adapter()
    assert adapter is manager.adapters[ADAPTER_NAME]
    assert type(adapter).__name__ == "OpenAIAdapter"


async def test_ensure_ready_is_idempotent_when_already_loaded(session_factory):
    """已有默认模型 ⇒ 不再重复查库（幂等，避免每次业务调用都打 DB）。"""
    await _seed_provider_and_model(session_factory, default=True)
    manager = _frozen_manager()
    await manager.ensure_ready()

    sentinel = object()
    manager.adapters = {"sentinel/model": sentinel}
    manager.default_model = "sentinel/model"

    await manager.ensure_ready()

    assert manager.default_model == "sentinel/model"
    assert manager.adapters == {"sentinel/model": sentinel}


async def test_ensure_ready_keeps_empty_state_honest_when_db_empty(session_factory):
    """DB 仍为空 ⇒ 不造假成功：default_model 保持 None，`get_adapter()` 抛可读指引。

    变异点：`ensure_ready()` 在 DB 为空时也塞一个占位适配器 ⇒ 本条打红。
    """
    manager = _frozen_manager()

    await manager.ensure_ready()

    assert manager.default_model is None
    assert manager.adapters == {}

    from backend.services.ai_adapters.base_adapter import AIModelError

    with pytest.raises(AIModelError) as exc:
        manager.get_adapter()
    msg = str(exc.value)
    assert "设置" in msg and "AI 模型" in msg


async def test_model_without_default_still_usable_via_first_adapter(session_factory):
    """有模型但未设 is_default ⇒ 仍能被业务链路取到（取第一个），并说明取的是哪个。"""
    await _seed_provider_and_model(session_factory, default=False)
    manager = _frozen_manager()

    await manager.ensure_ready()

    assert manager.default_model == ADAPTER_NAME
    assert manager.get_adapter() is manager.adapters[ADAPTER_NAME]
