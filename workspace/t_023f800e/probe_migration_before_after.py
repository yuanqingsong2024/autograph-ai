#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""独立探针：迁移链未回归 —— 在**全新空库**上跑 alembic upgrade head，
取表数/列数，与线上测试库（修复后状态）对比。

⚠️ 迁移链文件在 329d1389..HEAD 之间 **逐字未改动**（git diff --name-only 为空），
   所以「全新库 upgrade 出来的 schema」= 「修复前的 schema」。
   本脚本用新建的一次性库复现这个 schema 并取数。
"""
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone

ROOT = os.environ.get("AG_REPO_ROOT") or os.getcwd()
while not os.path.isdir(os.path.join(ROOT, "backend", "services")) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)
for p in (ROOT, os.path.join(ROOT, "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("DATABASE_TYPE", "postgresql")
os.environ.setdefault("DATABASE_URL", os.environ.get("AG_TEST_DATABASE_URL", ""))

import sqlalchemy as sa  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from backend.core.database_config import db_manager  # noqa: E402

BASE_URL = os.environ["AG_TEST_DATABASE_URL"]
TMP_DB = f"ag_schema_{uuid.uuid4().hex[:10]}"

print(f"取数时刻(UTC) = {datetime.now(timezone.utc).isoformat()}")
print(f"取数时刻(本机) = {datetime.now().astimezone().isoformat()}")
print(f"一次性库 = {TMP_DB}")

base = make_url(BASE_URL)

# 1) 建库
eng = sa.create_engine(base.set(database="postgres"))
with eng.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
    conn.execute(sa.text(f'CREATE DATABASE "{TMP_DB}"'))
eng.dispose()
print("CREATE DATABASE 完成")

try:
    # 2) 在新库上跑 alembic upgrade head（迁移链 = 修复前，逐字未改）
    backend_dir = os.path.join(ROOT, "backend")
    cfg = Config(os.path.join(backend_dir, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
    old_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = base.set(database=TMP_DB).render_as_string(hide_password=False)
    try:
        command.upgrade(cfg, "head")
    finally:
        if old_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = old_url
    print("alembic upgrade head 完成")

    # 3) 取数
    eng2 = sa.create_engine(base.set(database=TMP_DB))
    with eng2.connect() as conn:
        ver = conn.execute(sa.text("SELECT version_num FROM alembic_version")).fetchall()
        n_tbl = conn.execute(sa.text(
            "SELECT count(*) FROM information_schema.tables "
            "WHERE table_schema='public' AND table_type='BASE TABLE'")).scalar()
        rows = conn.execute(sa.text(
            "SELECT table_name, count(*) n FROM information_schema.columns "
            "WHERE table_schema='public' GROUP BY table_name ORDER BY table_name")).fetchall()
    eng2.dispose()

    print(f"【全新库（= 修复前 schema）】alembic_version = {[r[0] for r in ver]}")
    print(f"【全新库】表数 = {n_tbl}")
    print(f"【全新库】列总数 = {sum(int(r[1]) for r in rows)}")

    # 4) 对比：当前测试库（修复后状态）
    cur = db_manager.execute_query(
        "SELECT table_name, count(*) AS n FROM information_schema.columns "
        "WHERE table_schema='public' GROUP BY table_name ORDER BY table_name")
    cur_ver = db_manager.execute_query("SELECT version_num FROM alembic_version")
    cur_tbl = db_manager.execute_query(
        "SELECT count(*) AS n FROM information_schema.tables "
        "WHERE table_schema='public' AND table_type='BASE TABLE'")
    print(f"【当前库（修复后）】alembic_version = {[r['version_num'] for r in cur_ver]}")
    print(f"【当前库】表数 = {cur_tbl[0]['n']}")
    print(f"【当前库】列总数 = {sum(int(r['n']) for r in cur)}")

    new_map = {r["table_name"]: int(r["n"]) for r in cur}
    old_map = {r[0]: int(r[1]) for r in rows}
    only_old = set(old_map) - set(new_map)
    only_new = set(new_map) - set(old_map)
    diff = {k: (old_map[k], new_map[k]) for k in set(old_map) & set(new_map) if old_map[k] != new_map[k]}
    print(f"仅在修复前存在的表 = {sorted(only_old)}")
    print(f"仅在修复后存在的表 = {sorted(only_new)}")
    print(f"列数不同的表 = {diff}")
    print(f"⇒ schema 一致 = {not only_old and not only_new and not diff}")
    print(f"对比完毕时刻(UTC) = {datetime.now(timezone.utc).isoformat()}")
finally:
    eng = sa.create_engine(base.set(database="postgres"))
    try:
        with eng.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.execute(sa.text(f'DROP DATABASE IF EXISTS "{TMP_DB}"'))
        print(f"已 DROP 一次性库 {TMP_DB}")
    finally:
        eng.dispose()
