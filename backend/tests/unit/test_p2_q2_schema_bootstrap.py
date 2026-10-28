#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
历史库缺列自愈行为级测试（P2 批次2 · 任务 Q2 · @orchestrator 派单 a66339a9）

判据（⛔ 禁源码文本包含式）—— 必须是【行为级】：
1. 造一个【无 organization_id 列】的 saved_keywords 历史库 → 跑 ensure_schema
   → 断言【该列在库里真的存在】—— 用 sqlalchemy inspect.get_columns 读元数据
   （读元数据允许；⛔ 禁的是用 PRAGMA 做改表）
2. 正常库（已含列）→ 无多余 DDL（返回空列表）
3. 幂等：重复调用 → 无异常、无重复 DDL

⛔ 不数源码出现次数 / 不 grep "ADD COLUMN" —— 判据覆盖调用链下游（列存在）。
"""

import sqlalchemy as sa
import sqlalchemy.engine


def _make_historical_db(tmp_path):
    """造一个无 organization_id 列的 saved_keywords 历史库。

    用最小 DDL 建表（模拟 create_all 早期库，缺 organization_id 列），
    其他表不建（ensure_schema 只处理列自愈，表不存在时跳过——建表归 create_all）。
    """
    db_file = tmp_path / "historical_autograph.db"
    engine = sa.create_engine(f"sqlite:///{db_file}")
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                "CREATE TABLE saved_keywords ("
                "  id INTEGER PRIMARY KEY,"
                "  user_id INTEGER NOT NULL,"
                "  keyword VARCHAR(255) NOT NULL"
                ")"
            )
        )
        # 历史库版本基线：自愈只能补列，禁止篡改 alembic_version（验收判据②）。
        conn.execute(sa.text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"))
        conn.execute(sa.text("INSERT INTO alembic_version(version_num) VALUES ('p1a_publish_batch_id_v1')"))
    return engine, db_file


def _columns_of(engine, table: str):
    """读元数据拿列名集合（行为级判据：列存在与否）。"""
    inspector = sa.inspect(engine)
    return {col["name"] for col in inspector.get_columns(table)}


def test_ensure_schema_adds_missing_org_column(tmp_path):
    """历史库缺组织列 → ensure_schema 必须把列补上（列真的存在，非源码文本）。"""
    from backend.core.schema_bootstrap import ensure_schema

    engine, db_file = _make_historical_db(tmp_path)

    before = _columns_of(engine, "saved_keywords")
    assert "organization_id" not in before, "前置：造的历史库必须缺 organization_id"

    with engine.begin() as conn:
        applied = ensure_schema(conn)

    # ① 行为级：列在库里真的存在
    after = _columns_of(engine, "saved_keywords")
    assert "organization_id" in after, (
        f"自愈后 saved_keywords 应有 organization_id 列，实际 {sorted(after)}"
    )
    # ② 产生过 DDL（返回非空 = 执行了动作；空 = 什么都没做）
    assert applied and any("ADD COLUMN organization_id" in d for d in applied), (
        f"ensure_schema 应执行 ADD COLUMN organization_id，实际 {applied}"
    )
    engine.dispose()


def test_ensure_schema_idempotent(tmp_path):
    """幂等：第二次调用无变更、无异常。"""
    from backend.core.schema_bootstrap import ensure_schema

    engine, db_file = _make_historical_db(tmp_path)

    with engine.begin() as conn:
        first = ensure_schema(conn)
    assert any("organization_id" in d for d in first), f"第一次应补列：{first}"

    # 第二次：列为空返回（幂等判据 = 返回空列表）
    with engine.begin() as conn:
        second = ensure_schema(conn)
    assert second == [], f"幂等：第二次应为空列表（无多余 DDL），实际 {second}"

    # 列仍存在
    assert "organization_id" in _columns_of(engine, "saved_keywords")
    engine.dispose()


def test_ensure_schema_does_not_touch_alembic_version(tmp_path):
    """验收判据②：自愈【只补列，不改 alembic_version】（schema_bootstrap 与
    alembic upgrade head 互补，不替代）。"""
    from backend.core.schema_bootstrap import ensure_schema

    engine, db_file = _make_historical_db(tmp_path)

    def _version():
        with engine.connect() as conn:
            row = conn.execute(sa.text("SELECT version_num FROM alembic_version")).fetchone()
            return row[0] if row else None

    before = _version()
    with engine.begin() as conn:
        applied = ensure_schema(conn)
    after = _version()

    # 版本不变（原值保留）
    assert before == "p1a_publish_batch_id_v1"
    assert after == before, f"自愈后 alembic_version 应不变：before={before} after={after}"
    # 列确实补上了（自愈生效）
    assert "organization_id" in _columns_of(engine, "saved_keywords")
    engine.dispose()


def test_ensure_schema_normal_db_no_extra_ddl(tmp_path):
    """正常库（已含列）→ 无多余 DDL（返回空列表）。"""
    from backend.core.schema_bootstrap import ensure_schema

    db_file = tmp_path / "normal_autograph.db"
    engine = sa.create_engine(f"sqlite:///{db_file}")
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                "CREATE TABLE saved_keywords ("
                "  id INTEGER PRIMARY KEY,"
                "  user_id INTEGER NOT NULL,"
                "  keyword VARCHAR(255) NOT NULL,"
                "  organization_id INTEGER"
                ")"
            )
        )
    with engine.begin() as conn:
        applied = ensure_schema(conn)
    assert applied == [], f"正常库不应产生任何 DDL，实际 {applied}"
    assert "organization_id" in _columns_of(engine, "saved_keywords")
    engine.dispose()


def test_ensure_schema_missing_table_skips(tmp_path):
    """表不存在 → 跳过（建表归 create_all/alembic，自愈只补列），返回空。"""
    from backend.core.schema_bootstrap import ensure_schema

    db_file = tmp_path / "empty_autograph.db"
    engine = sa.create_engine(f"sqlite:///{db_file}")
    with engine.begin() as conn:
        applied = ensure_schema(conn)
    assert applied == [], f"空库不应产生 DDL，实际 {applied}"
    engine.dispose()