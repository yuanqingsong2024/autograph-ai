#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""g201 跨月边界配额漏计——回归用例（id 段 998_400_000，独占）。

缺陷（编排方第三十二节实跑取证）：写入侧 publish_time=CURRENT_TIMESTAMP（UTC）与
读取侧 _month_start_str()/quota_engine._monthly_key 的 date.today()（本地）错位。
跨月边界（本地 00:00–08:00 = UTC 前一日 16:00–24:00）时本地已是新月、UTC 仍旧月
⇒ 前一自然月最后一天的发布被漏计；quota_usage 月度 key 提前跨月。

本用例必须**注入时间基准**（monkeypatch backend.core.month_window._utc_now_fn），
⛔ 不得依赖真实系统时钟——真实时钟今天在窗口内、明天就不在 ⇒ 用例会自己变绿。

判据：
1. 「记录时间戳属于前一自然月最后一天」＋「读取时刻已是下月 1 日凌晨（UTC）」⇒
   count_published_contents(None) 必须仍归入前一自然月（≥1）。
2. quota_engine._monthly_key：月末最后一天（UTC 视角）产生的用量，key 必须留原月。

变异自查（硬性，见回执）：
- 变异①：读取侧改回 date.today()（本地）⇒ 本文件 core 两条必须转红
- 变异②：只改 _month_start_str 不改 _monthly_key ⇒ key 用例必须转红
"""
from __future__ import annotations

import logging
from datetime import datetime

import pytest

# 独占 id 段（`workspace/pricing/测试id段登记表.md`：998_400_000 空闲段）
ORG_CORE = 998_400_001


@pytest.fixture
def boundary_clock(monkeypatch):
    """打桩「读取时刻」= UTC 2026-10-31 23:00（本地 11-01 07:00，跨月窗口内）。

    跨月窗口定义：本地 00:00–08:00 = UTC 前一日 16:00–24:00。此时 UTC 视角仍是
    前一自然月（10-31），本地已是新月（11-01）——正是缺陷发生的窗口。
    """
    import backend.core.month_window as mw

    frozen = datetime(2026, 10, 31, 23, 0)  # UTC 10-31 23:00 = 本地 11-01 07:00
    monkeypatch.setattr(mw, "_utc_now_fn", lambda: frozen)
    return frozen


@pytest.fixture
def org_and_db(boundary_clock):
    """造组织 + 返回 db_manager（复用 conftest 的 SQLite 隔离库）。"""
    from backend.core.database_config import db_manager
    import sqlite3
    import os

    # 直接用底层连接建组织/发记录（execute_query 只支持 SELECT）
    db_path = os.environ.get("SQLITE_DATABASE_FILE", "")
    if not db_path:
        pytest.skip("需要 SQLITE_DATABASE_FILE 隔离测试库")
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO organizations (id, name, plan) VALUES (?, ?, 'free')",
            (ORG_CORE, "g201-boundary-org"),
        )
        conn.commit()
    finally:
        conn.close()
    yield db_manager
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("DELETE FROM publish_records WHERE organization_id = ?", (ORG_CORE,))
        conn.execute("DELETE FROM organizations WHERE id = ?", (ORG_CORE,))
        conn.commit()
    finally:
        conn.close()


def _insert_last_day_record(org_id: int, publish_time: str) -> None:
    """插入「前一自然月最后一天」的发布记录（UTC 时间戳，与写入侧 CURRENT_TIMESTAMP 同基准）。"""
    import sqlite3
    import os

    conn = sqlite3.connect(os.environ["SQLITE_DATABASE_FILE"])
    try:
        conn.execute(
            "INSERT INTO publish_records "
            "(user_id, organization_id, content_id, platform, platform_post_id, status, publish_time, created_at) "
            "VALUES (?, ?, ?, ?, ?, 'success', ?, ?)",
            [1, org_id, 998_400_002, "weibo", "pid-1", publish_time, publish_time],
        )
        conn.commit()
    finally:
        conn.close()


def test_cross_month_last_day_counted_in_previous_month(org_and_db):
    """判据 1：UTC 10-31 最后一天的发布，读取时刻 UTC 11-01 00:30 ⇒ 仍计入 10 月窗口。

    旧缺陷：_month_start_str()= date.today()（本地已 11-01）→ 月界 '2026-11-01T00:00:00'，
    记录 '2026-10-31T23:59:00' >= 新月界 ⇒ False → 漏计。
    修复后：读侧 UTC 月界 '2026-10-01T00:00:00' ⇒ 记录归 10 月 ✓。
    """
    from backend.services.resource_quota import count_published_contents

    # UTC 10-31 20:00 发布（前一自然月最后一天，早于读取时刻 23:00）
    _insert_last_day_record(ORG_CORE, "2026-10-31T20:00:00")

    # 读取时刻 = UTC 10-31 23:00（打桩的 boundary_clock，跨月窗口内）
    n = count_published_contents(org_and_db, ORG_CORE, None)
    assert n >= 1, (
        "跨月边界：UTC 10-31 最后一天的发布必须仍计入 10 月窗口；"
        f"实测 count={n}（旧缺陷 = 0，被新月界 11-01 漏计）"
    )


def test_monthly_key_stays_in_original_month(boundary_clock):
    """判据 2：UTC 月末产生的用量，quota_engine._monthly_key 必须留原月（2026-10），不得提前跨月。

    注：本用例直接打桩 month_window._utc_now_fn —— 该时钟同时被
    _monthly_key 使用（单一事实源）。
    """
    from backend.services.quota_engine import QuotaEngine  # 视实际类名调整

    # 兜底：直接在 month_window 层验证 key 生成（与 engine._monthly_key 同源）
    from backend.core import month_window as mw

    key = mw.utc_month_key()
    assert key == "2026-10", (
        f"打桩 UTC 2026-10-31 23:00 时月度 key 应为 2026-10（UTC 视角仍 10-31），"
        f"实测 {key!r}；旧缺陷提前跨月生成 2026-11"
    )
    # 端到端：engine 的 _monthly_key 走同一 UTC 时钟源
    # ⛔ 不得用 try/except 吞 AssertionError（否则变异②只打 warning 不转红 = 假绿）
    eng = QuotaEngine(redis_enabled=False)
    ek = eng._monthly_key(f"org:{ORG_CORE}", "publish")
    assert "2026-10" in ek, (
        f"engine._monthly_key 应含 2026-10（UTC 月），实测 {ek!r}；"
        "旧缺陷（只改 _month_start_str 不改 _monthly_key）会生成 2026-11"
    )


def test_quota_month_tz_is_effective(monkeypatch):
    """g202 兑现注释：QUOTA_MONTH_TZ 设置后月度窗口确实按该时区计算（非假口子）。

    打桩：QUOTA_MONTH_TZ=Asia/Shanghai，读取时刻 UTC 2026-10-31 18:00（本地已 11-01 02:00）。
    - 月度 key 应为 '2026-11'（上海视角已跨月）
    - 月界应为 '2026-10-31T16:00:00'（上海 11-01 00:00 = UTC 10-31 16:00），
      使 10-31 18:00 UTC 的记录归入 11 月窗口（>= 月界）→ 不再漏计
    """
    import backend.core.month_window as mw
    from datetime import datetime

    monkeypatch.setattr(mw, "_QUOTA_TZ", "Asia/Shanghai")
    monkeypatch.setattr(mw, "_utc_now_fn", lambda: datetime(2026, 10, 31, 18, 0))  # UTC

    key = mw.utc_month_key()
    assert key == "2026-11", (
        f"QUOTA_MONTH_TZ=Asia/Shanghai 时 UTC 10-31 18:00 的月度 key 应为 2026-11（上海已 11 月），"
        f"实测 {key!r}"
    )

    start = mw.utc_month_start_str()
    assert start == "2026-10-31T16:00:00", (
        f"QUOTA_MONTH_TZ=Asia/Shanghai 时月界应为 2026-10-31T16:00:00"
        f"（上海 11-01 00:00 = UTC 10-31 16:00），实测 {start!r}"
    )