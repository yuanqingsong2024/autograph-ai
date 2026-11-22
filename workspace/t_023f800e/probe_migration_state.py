#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立探针：迁移链未回归 —— alembic_version + 真实表/列数。

要求「修复前后必须都取数并标注时刻」⇒ 本脚本打印取数时刻，重复执行即可前后对比。
"""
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

print(f"取数时刻(UTC) = {datetime.now(timezone.utc).isoformat()}")
print(f"取数时刻(本机) = {datetime.now().astimezone().isoformat()}")

rows = db_manager.execute_query("SELECT version_num FROM alembic_version")
print(f"alembic_version = {[r['version_num'] for r in rows]}")

tbls = db_manager.execute_query(
    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' "
    "AND table_type = 'BASE TABLE' ORDER BY table_name"
)
print(f"public schema 表数 = {len(tbls)}")

cols = db_manager.execute_query(
    "SELECT table_name, count(*) AS n FROM information_schema.columns "
    "WHERE table_schema = 'public' GROUP BY table_name ORDER BY table_name"
)
total_cols = sum(int(r["n"]) for r in cols)
print(f"public schema 列总数 = {total_cols}")
print("  逐表列数：")
for r in cols:
    print(f"    {r['table_name']}: {r['n']}")
