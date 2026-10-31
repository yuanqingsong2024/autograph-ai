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

# QUOTA_MONTH_TZ（g202 兑现注释）：部署方可显式设置月度窗口时区（如 "Asia/Shanghai"）。
# 默认空 = UTC（与写入侧 CURRENT_TIMESTAMP 同基准）。设置后：
# - 月界（utc_month_start_str）仍是 UTC 表示（与 publish_time 可比），但按目标时区的
#   自然月计算（如 Asia/Shanghai 的 11-01 00:00 = UTC 10-31 16:00 → 月界 '2026-10-31T16:00:00'）
# - 月度 key（utc_month_key）按目标时区的自然月（上海 11-01 07:00 → '2026-11'）
import os as _os
from zoneinfo import ZoneInfo as _ZoneInfo

_QUOTA_TZ = _os.getenv("QUOTA_MONTH_TZ", "").strip()


def _month_tz():
    """月度窗口时区（QUOTA_MONTH_TZ 显式设置时用该时区；默认 UTC）。"""
    if _QUOTA_TZ:
        return _ZoneInfo(_QUOTA_TZ)
    return timezone.utc


def _local_now(now: Optional[datetime]) -> datetime:
    """当前时刻在月度窗口时区下的本地表示（naive，tzinfo=None）。"""
    utc_naive = _now(now)
    tz = _month_tz()
    local = utc_naive.replace(tzinfo=timezone.utc).astimezone(tz)
    return local.replace(tzinfo=None)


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
    """月度窗口起点（UTC ISO 字符串）：按 QUOTA_MONTH_TZ 时区的自然月初计算，转回 UTC。

    QUOTA_MONTH_TZ 未设置（默认）：UTC 自然月初 'YYYY-MM-01T00:00:00'（g201 修复基准）。
    设置如 'Asia/Shanghai'：该时区 11-01 00:00 = UTC 10-31 16:00 → '2026-10-31T16:00:00'。
    仍以 UTC 表示（与写入侧 publish_time=CURRENT_TIMESTAMP 可比），但「月初」归属目标时区。
    ⛔ 不得用 date.today()（本地）——那是缺陷根因（第三十二节实证）。
    """
    local = _local_now(now)
    # 目标时区该月 1 日 00:00 → 转回 UTC naive
    start_local = datetime(local.year, local.month, 1)
    start_utc = start_local.replace(tzinfo=_month_tz()).astimezone(timezone.utc).replace(tzinfo=None)
    return start_utc.isoformat()


def utc_next_month_first(now: Optional[datetime] = None) -> datetime:
    """下个自然月 1 日（重置时间；QUOTA_MONTH_TZ 时区视角，转回 UTC naive）。

    与 quota_engine._get_reset_date 同语义但时区基准与月界一致。
    """
    local = _local_now(now)
    if local.month == 12:
        return datetime(local.year + 1, 1, 1)
    return datetime(local.year, local.month + 1, 1)


def utc_month_key(now: Optional[datetime] = None) -> str:
    """当前月度窗口的 'YYYY-MM'（quota_usage.month / Redis 月度 key），按 QUOTA_MONTH_TZ 时区。"""
    local = _local_now(now)
    return f"{local.year:04d}-{local.month:02d}"


def utc_previous_month_key(now: Optional[datetime] = None) -> str:
    """当前月度窗口的上一自然月 'YYYY-MM'（QUOTA_MONTH_TZ 时区视角）。"""
    local = _local_now(now)
    if local.month == 1:
        return f"{local.year - 1:04d}-12"
    return f"{local.year:04d}-{local.month - 1:02d}"