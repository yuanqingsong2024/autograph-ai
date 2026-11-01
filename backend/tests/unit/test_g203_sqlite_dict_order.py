#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""g203 SQLite 月度配额漏计（分隔符字典序）回归用例。

缺陷（编排方 §32·五 实跑取证）：读取侧月界 'YYYY-MM-DD**T**HH:MM:SS'（T=0x54）
vs 写入侧存储 'YYYY-MM-DD** **HH:MM:SS'（空格=0x20）。SQLite TEXT 字典序下
' '(0x20) < 'T'(0x54) ⇒ 与月界**同一天**写入的记录恒被判为早于月界 ⇒ 月度配额漏计
（PG 列是 timestamp，参数按时间比较，不受影响）。

判据：与月界同一天写入的记录必须被计入月度计数。

⛔ 不依赖真实系统时钟（month_start 显式传入 + 记录时间固定）。
⛔ 不得改写入侧、不得改测试断言迁就实现、不得加方言分支。
"""
from __future__ import annotations

import sqlite3
import os

import pytest

# 独占 id 段：998_400_100 起（g201 用 998_400_001-002，本文件错开）
ORG_G203 = 998_400_101


@pytest.fixture
def g203_db():
    """隔离测试库（conftest 的 SQLITE_DATABASE_FILE 已指向 ag-pytest 临时库）。"""
    from backend.core.database_config import db_manager

    db_path = os.environ.get("SQLITE_DATABASE_FILE", "")
    if not db_path:
        pytest.skip("需要 SQLITE_DATABASE_FILE 隔离测试库")
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO organizations (id, name, plan) VALUES (?, ?, 'free')",
            (ORG_G203, "g203-dict-order-org"),
        )
        conn.commit()
    finally:
        conn.close()
    yield db_manager
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("DELETE FROM publish_records WHERE organization_id = ?", (ORG_G203,))
        conn.execute("DELETE FROM organizations WHERE id = ?", (ORG_G203,))
        conn.commit()
    finally:
        conn.close()


def _insert_publish(org_id: int, publish_time: str) -> None:
    """插入一条发布记录（publish_time = 写入侧存储格式，空格分隔）。"""
    conn = sqlite3.connect(os.environ["SQLITE_DATABASE_FILE"])
    try:
        conn.execute(
            "INSERT INTO publish_records (user_id, organization_id, content_id, platform, "
            "platform_post_id, status, publish_time, created_at) "
            "VALUES (?, ?, ?, ?, ?, 'success', ?, ?)",
            [1, org_id, 998_400_102, "weibo", "pid-g203", publish_time, publish_time],
        )
        conn.commit()
    finally:
        conn.close()


def test_same_day_record_counted_with_t_str(g203_db):
    """判据：month_start 以 ISO 'T' 字符串传入，与月界同一天写入的记录必须计入。

    存储 '2026-11-01 01:00:00'（空格）；月界 '2026-11-01T00:00:00'（T）。
    修复前（不归一）：' '(0x20) < 'T'(0x54) ⇒ '2026-11-01 01:00:00' < '2026-11-01T00:00:00'
    ⇒ False ⇒ 漏计 = 0。修复后（T→空格归一）⇒ 月界 '2026-11-01 00:00:00' ≤ 记录 ⇒ =1。
    """
    from backend.services.resource_quota import count_published_contents

    _insert_publish(ORG_G203, "2026-11-01 01:00:00")  # 与月界同一天（本月 1 号）

    n = count_published_contents(g203_db, ORG_G203, "2026-11-01T00:00:00")
    assert n == 1, (
        f"与月界（2026-11-01）同一天写入的记录必须计入月度计数；实测 count={n} "
        f"（g203 缺陷：'T' 0x54 > 空格 0x20 ⇒ 字典序漏计）"
    )


def test_same_day_record_counted_with_datetime(g203_db):
    """判据：month_start 以 datetime 传入（None 分支之外的第二分支），同天记录必须计入。"""
    from datetime import datetime as _dt
    from backend.services.resource_quota import count_published_contents

    _insert_publish(ORG_G203, "2026-11-01 03:30:00")

    n = count_published_contents(g203_db, ORG_G203, _dt(2026, 11, 1))
    assert n == 1, f"datetime 月界 + 同天记录应计入；实测 count={n}"


def test_normalize_strips_tz_suffix():
    """归一函数：T→空格 + 时区后缀剥离（+08:00 / Z）+ datetime 路径。"""
    from backend.services.resource_quota import (
        _normalize_month_start_str,
        _normalize_month_start,
    )
    from datetime import datetime as _dt

    assert _normalize_month_start_str("2026-11-01T00:00:00") == "2026-11-01 00:00:00"
    assert _normalize_month_start_str("2026-11-01T00:00:00+08:00") == "2026-11-01 00:00:00"
    assert _normalize_month_start_str("2026-11-01T00:00:00Z") == "2026-11-01 00:00:00"
    assert _normalize_month_start(_dt(2026, 11, 1)) == "2026-11-01 00:00:00"