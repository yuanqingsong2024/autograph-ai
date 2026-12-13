#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BE-R1 · Jina 取键接线（核心根因 A）+ 采样队列「排队中 → 终态」端到端。

**为什么必须补这两组用例**

1. **Jina 接线（C-S5 的真正根因）**：编排方读码更正后确认，主检测链路
   `CitationTracker()` 构造时**没传 jina_api_key** ⇒ 服务内 `self.jina_api_key`
   恒为 None ⇒ 请求不带 Authorization 头 ⇒ Jina 恒返回 401。配置了 key 也没用。
   修复是把「取键」收敛到路由唯一入口 `_jina_api_key()` / `_build_tracker()`。
   ⛔ 若只测服务层三态（test_be_r1_default_model_and_jina.py），**接线断了照样全绿** ——
   这就是必须补「取键 → 注入 tracker」用例的原因。

2. **排队中 → 终态（BE-R1-4 验收原句）**：单元用例证明了「终态带原因」，但没有用例
   证明「worker 真的把 queued 运行拾取并推进到终态」。这里用 `_process_one(db)`
   跑真实队列拾取路径（`_next_queued_run` → `_process_run`），断言状态离开 queued。

**变异鉴别力（变异了什么 → 哪条用例打红 → 还原后转绿）**
- 变异 A：把 `_build_tracker()` 改回 `CitationTracker()`（丢 key 注入）
  → `test_build_tracker_injects_settings_key` 打红 → 还原转绿。
- 变异 B：把 `_jina_api_key()` 改成 `return None`（永远取不到 key）
  → `test_build_tracker_injects_settings_key` 打红。
- 变异 C：把 `_raise_readable_jina_error` 的 503/502 分支合并成单一 500
  → `test_route_maps_three_jina_states_to_distinct_codes` 打红。
- 变异 D：`_process_one` 不调用 `_process_run`（只返回 True 不处理）
  → `test_queued_run_is_driven_to_terminal_by_queue_pickup` 打红（停留 queued）。

测试卫生：SQLite 内存库，独占 id 段 997_705_xxx；不触碰线上数据。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.models.db_models import Base
from backend.models.geo_trusted_models import (
    GEOQuestion,
    GEOSamplingResult,
    GEOSamplingRun,
)

USER_ID = 997_705_001
_ID = 997_705_000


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
        GEOSamplingRun.__table__,
        GEOSamplingResult.__table__,
        GEOQuestion.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


# ===========================================================================
# 1. Jina 取键接线（核心根因 A）
# ===========================================================================


def test_build_tracker_injects_settings_key(monkeypatch):
    """`_build_tracker()` 必须把 settings.JINA_READER_API_KEY 注入 CitationTracker。

    变异点：构造改回 `CitationTracker()` ⇒ tracker.jina_api_key 为 None ⇒ 本条打红。
    """
    from backend.routers import citation_tracker as ct

    monkeypatch.setattr(ct, "settings", SimpleNamespace(JINA_READER_API_KEY="jina-key-abc"))

    tracker = ct._build_tracker()

    assert tracker.jina_api_key == "jina-key-abc", (
        "主检测链路未把 JINA_READER_API_KEY 接进 CitationTracker —— 这就是 401 的根因"
    )


def test_jina_api_key_returns_none_when_settings_missing(monkeypatch):
    """settings 无该属性 ⇒ 取键返回 None（不抛），交由上层给可读错误。"""
    from backend.routers import citation_tracker as ct

    monkeypatch.setattr(ct, "settings", SimpleNamespace())

    assert ct._jina_api_key() is None
    assert ct._build_tracker().jina_api_key is None


@pytest.mark.parametrize(
    "raw_value",
    ["", "   ", "\t\n", None],
    ids=["empty", "spaces", "whitespace", "none"],
)
def test_jina_blank_key_is_normalized_to_unconfigured(monkeypatch, raw_value):
    """空白串必须归一成「未配置」，⛔ 不得被当成已配置的 key 发出去。

    为什么这条必须有：`docker-compose.test.yml` 的透传写法是
    `${JINA_READER_API_KEY:-}` —— 变量未设置时注入的是**空串**而不是 None。
    若实现把空串原样返回，下游任何 `is None` 判断都会误判成「已配置」⇒
    带 `Authorization: Bearer ` 空凭据打出去 ⇒ 用户看到「Jina 鉴权失败」
    而真相是「根本没配」，三态口径被破坏。

    变异点：把 `_jina_api_key` 改回 `return getattr(settings, ..., None)`
    （不 strip/不归一）⇒ 本条前三个参数化用例打红。
    """
    from backend.routers import citation_tracker as ct

    monkeypatch.setattr(
        ct, "settings", SimpleNamespace(JINA_READER_API_KEY=raw_value)
    )

    assert ct._jina_api_key() is None
    # 服务层据此走「未配置」预检，而不是发起请求
    assert ct._build_tracker().jina_api_key is None


def test_jina_real_key_is_passed_through_stripped(monkeypatch):
    """已配置的真 key 必须原样（去首尾空白后）注入 tracker —— 接线不能吞掉 key。

    变异点：`_build_tracker` 改回 `CitationTracker()`（不传 key）⇒ 本条打红。
    """
    from backend.routers import citation_tracker as ct

    monkeypatch.setattr(
        ct, "settings", SimpleNamespace(JINA_READER_API_KEY="  jina-probe-key  ")
    )

    assert ct._jina_api_key() == "jina-probe-key"
    assert ct._build_tracker().jina_api_key == "jina-probe-key"


def test_route_maps_three_jina_states_to_distinct_codes():
    """未配置 / key 无效 / 上游故障 三态必须映射成**可区分**的 HTTP 错误。

    变异点：三态合并成单一 500 ⇒ 本条打红（用户无法区分「自己配错」还是「服务故障」）。

    注意：三态由异常上的机读 `state` 判定（⛔ 不嗅探中文文案），因此这里显式传
    state —— 若实现退化成按中文文案判断，第二条会掉进「未配置」分支而打红。
    """
    from backend.routers import citation_tracker as ct
    from backend.services.citation_tracker_service import JinaAuthError

    # ① 未配置 ⇒ 503 + 可读文案（写明未配置 Jina）
    with pytest.raises(HTTPException) as unconfigured:
        ct._raise_readable_jina_error(
            JinaAuthError(
                "未配置 Jina reader key：请到 设置 → API 服务 配置 JINA_READER_API_KEY 后重试",
                state="unconfigured",
            )
        )
    assert unconfigured.value.status_code == 503
    assert unconfigured.value.detail["error_code"] == "CITATION_PROVIDER_UNAVAILABLE"
    assert "未配置" in unconfigured.value.detail["message"]

    # ② key 无效 ⇒ 502 + 鉴权文案（与「未配置」文案不同）
    with pytest.raises(HTTPException) as invalid:
        ct._raise_readable_jina_error(
            JinaAuthError("Jina reader key 无效或已过期（HTTP 401）", state="invalid_key")
        )
    assert invalid.value.status_code == 502
    assert invalid.value.detail["error_code"] == "CITATION_PROVIDER_AUTH_FAILED"
    assert "鉴权失败" in invalid.value.detail["message"]

    # ③ 上游故障 ⇒ 502 + 上游文案（与鉴权文案不同）
    with pytest.raises(HTTPException) as upstream:
        ct._raise_readable_jina_error(Exception("Jina 检索服务上游故障（HTTP 503）"))
    assert upstream.value.status_code == 502
    assert upstream.value.detail["error_code"] == "CITATION_PROVIDER_ERROR"
    assert "暂时不可用" in upstream.value.detail["message"]

    # 三态文案互不相同（否则等于没区分）
    messages = {
        unconfigured.value.detail["message"],
        invalid.value.detail["message"],
        upstream.value.detail["message"],
    }
    assert len(messages) == 3


# ===========================================================================
# 2. 采样队列：queued 运行必须被拾取并推进到终态（BE-R1-4 验收原句）
# ===========================================================================


def _make_run(db, *, status: str = "queued", source_type: str = "model_api") -> GEOSamplingRun:
    now = datetime.now(timezone.utc)
    run = GEOSamplingRun(
        id=_next_id(),
        user_id=USER_ID,
        campaign_id=1,
        question_set_id=1,
        question_set_version=1,
        set_hash="h" * 64,
        source_type=source_type,
        sample_label=source_type,
        purpose="ad_hoc",
        status=status,
        window_start=now,
        window_end=now + timedelta(hours=1),
        config_hash="c" * 64,
        request_hash=uuid.uuid4().hex * 2,
        config_snapshot={"schema_version": 1},
        total_count=0,
        succeeded_count=0,
        failed_count=0,
        created_at=now,
        updated_at=now,
    )
    db.add(run)
    db.commit()
    return run


def test_queued_run_is_driven_to_terminal_by_queue_pickup(db, monkeypatch):
    """`_process_one` 走真实队列拾取路径：queued 运行必须离开 queued 并落可读终态。

    变异点：`_process_one` 不调用 `_process_run` ⇒ 运行停留 queued ⇒ 本条打红。
    （用空 registry 让适配器缺失分支命中，从而不触外部 API。）
    """
    from backend.workers import geo_sampling_worker, sampling_queue_runner

    class _EmptyRegistry:
        def get(self, _source_type):
            return None

    monkeypatch.setattr(geo_sampling_worker, "registry", _EmptyRegistry())
    # register_sampling_adapters 会重建 registry，这里直接短路，保持空 registry 生效
    monkeypatch.setattr(
        "backend.services.sampling.bootstrap.register_sampling_adapters", lambda: None
    )

    run = _make_run(db, status="queued")

    processed = sampling_queue_runner._process_one(db)

    assert processed is True, "队列应拾取到刚创建的 queued 运行"
    db.expire_all()
    reloaded = db.query(GEOSamplingRun).filter(GEOSamplingRun.id == run.id).one()
    # ⛔ 不得永久停留「排队中」
    assert reloaded.status != "queued"
    assert reloaded.status == "failed"
    assert reloaded.completed_at is not None
    # 失败必须带可读原因（不是空串）
    assert reloaded.error_summary and reloaded.error_summary.strip()
    assert reloaded.error_code == "ADAPTER_NOT_CONFIGURED"
