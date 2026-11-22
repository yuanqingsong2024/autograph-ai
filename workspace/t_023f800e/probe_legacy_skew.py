#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立探针：生产存量行的时区误判窗口量化。

场景：
  旧实现写入的 expires_at = **进程本地墙钟**（CST）字面量（无偏移）
  修复后判定侧把 naive 一律按 **UTC 墙钟** 解读
  ⇒ 存量行的绝对过期时刻被推后 8 小时 ⇒ 最长 8 小时内「已过期」被误判为「未过期」

本脚本对给定的存量墙钟值计算：
  · 旧语义下的真实绝对过期时刻（把墙钟当 CST 解释）
  · 新语义下判定为「已过期」的时刻（把墙钟当 UTC 解释）
  · 误判窗口（两者之差）
"""
import os
import sys
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8), name="CST")
UTC = timezone.utc


def analyze(wall: str, label: str):
    """wall = 库里的 expires_at 字面量（naive 墙钟）。"""
    naive = datetime.fromisoformat(wall)
    old_abs = naive.replace(tzinfo=CST)      # 旧实现写入时的真实绝对时刻（本地墙钟）
    new_abs = naive.replace(tzinfo=UTC)      # 修复后判定侧的解释
    skew = new_abs - old_abs                 # 误判窗口
    # 判定为「已过期」的时刻：now > expires
    old_expire_at = old_abs                  # 旧判定（naive now vs naive 值）在 UTC 进程下等价于此
    new_expire_at = new_abs                  # 新判定
    print(f"[{label}]")
    print(f"  库内墙钟字面量        = {wall!r}（naive，无偏移）")
    print(f"  旧语义真实绝对时刻    = {old_abs.isoformat()}  （把墙钟当 CST 解释）")
    print(f"  新语义判定绝对时刻    = {new_abs.isoformat()}  （把墙钟当 UTC 解释）")
    print(f"  ⇒ 误判窗口（多判未过期）= {skew}")
    print(f"  ⇒ 该存量行在 [{old_expire_at.isoformat()} , {new_expire_at.isoformat()}) 区间内")
    print(f"    会被新实现误判为「未过期」")
    print()


print("=" * 78)
print("生产存量行的时区误判窗口量化（假设生产进程 TZ = Asia/Shanghai）")
print("=" * 78)

now_utc = datetime.now(UTC)
print(f"取数时刻(UTC) = {now_utc.isoformat()}")
print(f"取数时刻(本机) = {datetime.now().astimezone().isoformat()}")
print()

# 场景 A：存量行是 24h 有效期、写入时刻距今 20h（已过期 4h 的真实情形）
written = now_utc - timedelta(hours=20)
wall = written.astimezone(CST).replace(tzinfo=None).isoformat()
analyze(wall, "场景 A：20h 前写入、真实过期 4h")

# 场景 B：存量行写入时刻距今 22h（真实过期 2h）
written_b = now_utc - timedelta(hours=22)
wall_b = written_b.astimezone(CST).replace(tzinfo=None).isoformat()
analyze(wall_b, "场景 B：22h 前写入、真实过期 2h")

# 场景 C：边界 —— 存量行真实过期 0h（恰好此刻）
written_c = now_utc - timedelta(hours=24)
wall_c = written_c.astimezone(CST).replace(tzinfo=None).isoformat()
analyze(wall_c, "场景 C：24h 前写入、真实过期 0h（边界）")

print("=" * 78)
print("结论：误判窗口恒为 +8h（Asia/Shanghai 部署），与存量行的年龄无关。")
print("      ⇒ 若不迁移存量 expires_at，真实已过期的会话最长会被多保留 8 小时。")
print("      ⇒ 若生产进程 TZ = UTC（与 PG 会话时区一致），则无偏移，窗口 = 0。")
