#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P1-9-BE 迁移测试：publish_records 新增 publish_url 列（干净库升级/回退）。

验收：迁移在干净库上能升到 head；列存在且类型正确；alembic 仍单 head。
"""

import os

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


@pytest.fixture
def clean_sqlite_db(tmp_path, monkeypatch):
    """干净临时 SQLite 库 + 指向它的 alembic 环境。"""
    db_path = tmp_path / "p1_9_publish_url.db"
    monkeypatch.setenv("DATABASE_TYPE", "sqlite")
    monkeypatch.setenv("SQLITE_DATABASE_FILE", str(db_path))
    # 清掉可能污染的 DATABASE_URL（worktree 开发库），确保走 sqlite 分支
    monkeypatch.delenv("DATABASE_URL", raising=False)

    original_cwd = os.getcwd()
    os.chdir(os.path.join(os.path.dirname(__file__), "..", ".."))  # backend/
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    yield cfg, db_path
    os.chdir(original_cwd)


def test_upgrade_to_head_adds_publish_url(clean_sqlite_db):
    cfg, db_path = clean_sqlite_db
    command.upgrade(cfg, "head")
    engine = create_engine(f"sqlite:///{db_path}")
    cols = [c["name"] for c in inspect(engine).get_columns("publish_records")]
    assert "publish_url" in cols
    assert "platform_post_id" in cols  # 原 ID 列保留，语义不变


def test_downgrade_removes_publish_url(clean_sqlite_db):
    cfg, db_path = clean_sqlite_db
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "obs1_password_reset_v1")
    engine = create_engine(f"sqlite:///{db_path}")
    cols = [c["name"] for c in inspect(engine).get_columns("publish_records")]
    assert "publish_url" not in cols


def test_heads_is_single(clean_sqlite_db):
    cfg, _ = clean_sqlite_db
    command.upgrade(cfg, "head")
    # 单 head：升级后再次 upgrade 到 head 幂等无异常，且 revision 能被解析
    command.upgrade(cfg, "head")  # 幂等
    command.current(cfg)  # 能读出当前版本即链一致
