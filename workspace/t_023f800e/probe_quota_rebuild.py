#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立探针：quota 修复的线上等价性 —— 启动重建（回填 N 个 key）+ 落库核对。"""
import asyncio
import os
import sys
from datetime import datetime, timezone

ROOT = os.environ.get("AG_REPO_ROOT") or os.getcwd()
while not os.path.isdir(os.path.join(ROOT, "backend", "services")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
for p in (ROOT, os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("DATABASE_TYPE", "postgresql")
os.environ.setdefault("DATABASE_URL", os.environ.get("AG_TEST_DATABASE_URL", ""))

from backend.core.database_config import db_manager  # noqa: E402
from backend.services.quota_engine import get_quota_engine  # noqa: E402
from backend.core.month_window import utc_month_key  # noqa: E402

print("db_type =", getattr(db_manager, "db_type", "?"))
print("utc_month_key =", utc_month_key())

rows = db_manager.execute_query(
    "SELECT subject_type, subject_id, feature, month, usage_count FROM quota_usage "
    "WHERE month = ? ORDER BY subject_type, subject_id, feature",
    [utc_month_key()],
)
print(f"quota_usage 本月行数 = {len(rows)}")
for r in rows:
    print("   ", dict(r))

n = asyncio.get_event_loop().run_until_complete(get_quota_engine().rebuild_cache_from_db())
print(f"rebuild_cache_from_db() 回填 key 数 = {n}")

# 再查一次表，确认重建未改动数据
rows2 = db_manager.execute_query(
    "SELECT subject_type, subject_id, feature, month, usage_count FROM quota_usage "
    "WHERE month = ? ORDER BY subject_type, subject_id, feature",
    [utc_month_key()],
)
print(f"重建后 quota_usage 本月行数 = {len(rows2)}")
for r in rows2:
    print("   ", dict(r))

print(f"取数时刻(UTC) = {datetime.now(timezone.utc).isoformat()}")
