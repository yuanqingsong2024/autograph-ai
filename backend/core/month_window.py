#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""月度窗口时界单一事实源（g201 跨月边界缺陷修复）。

背景（编排方第三十二节实跑取证，2026-11-01）：
- 配额写入侧（`publish_records.publish_time` = CURRENT_TIMESTAMP / `utcnow()`）
  是 **UTC**；读取侧（`_month_start_str()` / `quota_engine._monthly_key`）
  用 `date.today()`（服务器**本地**时区），且两侧用 ISO 字符串做字典序比较。
- 跨月边界（本地 00:00–08:00 = UTC 前一日 16:00–24:00）时：本地已是 11-01，
  UTC 仍是 10-31 ⇒ 前一自然月最后一天的记录 `'2026-10-31T16:27:03' >= '2026-11-01T00:00:00'`
  比较为 False ⇒ 漏计；`quota_usage` 月度 key 提前跨月。

修法（第三十二节裁定）：**全链路统一 UTC 月界**——
- 写入侧本来就是 UTC（CURRENT_TIMESTAMP），不动；
- 读取侧 `_month_start_str()` / `_monthly_key()` / `_get_reset_date()` /
  `_next_month_first()` 统一切到 UTC 月界，与写入侧同基准。
- ⛔ 不得只改 `_month_start_str` 一处（`quota_engine._monthly_key` 是同源，
  不改它 ⇒ 新月 key 仍然提前跨月）。

本模块为纯函数（零副作用、不读 env、不连库），`now` 可注入（测试打桩，
⛔ 不能依赖真实系统时钟——真实时钟今天在窗口内、明天就不在，用例会自己变绿）。
存量兼容性：存量 `quota_usage.month` 字段是按本地日期生成的（`date.today()`），
换 UTC 后与写入侧（UTC）同基准 ⇒ 存量数据口径一致，不产生错月。

用法：
    from backend.core.month_window import utc_month_start_str, utc_month_key
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

# 统一时间基准：UTC（与写入侧 publish_time=CURRENT_TIMESTAMP 同基准）。
# 测试通过 now 参数注入，生产走缺省（真实 UTC 时钟）。
# 模块级可替换时钟源：测试 monkeypatch `_utc_now_fn` 即可注入「读取时刻」，
# ⛔ 不依赖真实系统时钟（真实时钟今天在跨月窗口内、明天就不在 ⇒ 用例自己变绿）。
_utc_now_fn = None  # 简化：None = 真实时钟


def _now(now: Optional[datetime]) -> datetime:
    """归一化「当前时刻」：显式注入优先；其次测试时钟（_utc_now_fn）；缺省真实 UTC。"""
    if now is not None:
        return now
    if _utc_now_fn is not None:
        return _utc_now_fn()
    return datetime.now(timezone.utc).replace(tzinfo=None)


def utc_today(now: Optional[datetime] = None) -> datetime:
    """当前 UTC 日期（缺省真实时钟；测试注入 now）。用于与 date.today() 同位置的替换。"""
    return _now(now)


def utc_month_start_str(now: Optional[datetime] = None) -> str:
    """本 UTC 自然月起点的 ISO 字符串（'YYYY-MM-01T00:00:00'）。

    与写入侧 publish_time（UTC）同基准的月界；跨月边界时仍归前一月（UTC 视角）。
    ⛔ 不得用 date.today()（本地）——那是缺陷根因（第三十二节实证）。
    """
    n = _now(now)
    return f"{n.year:04d}-{n.month:02d}-01T00:00:00"


def utc_next_month_first(now: Optional[datetime] = None) -> datetime:
    """下个 UTC 自然月 1 日（重置时间；与 quota_engine._get_reset_date 同语义但 UTC 基准）。"""
    n = _now(now)
    if n.month == 12:
        return datetime(n.year + 1, 1, 1)
    return datetime(n.year, n.month + 1, 1)


def utc_month_key(now: Optional[datetime] = None) -> str:
    """当前 UTC 月的 'YYYY-MM'（quota_usage.month 字段 / Redis 月度 key）。"""
    n = _now(now)
    return f"{n.year:04d}-{n.month:02d}"


def utc_previous_month_key(now: Optional[datetime] = None) -> str:
    """当前 UTC 月的上一自然月 'YYYY-MM'（月度窗口单一事实源，供测试期望/回滚推演）。"""
    n = _now(now)
    if n.month == 1:
        return f"{n.year - 1:04d}-12"
    return f"{n.year:04d}-{n.month - 1:02d}"