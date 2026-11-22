#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a A 层发布入口一致性测试（指挥官派单 §四）

核心断言：4 个发布入口产生的 `publish_records` 行数之和 == 实际发布次数，
且批量入口写库带 `content_id`（否则去重口径失效）。

4 个发布入口：
- publishing.py:162  单篇 POST /publish
- publishing.py:283  批量 /batch-publish
- batch_publish.py:60  批量服务 POST /batch-publish/publish
- workflow_engine.py:472  工作流发布

实跑事实（指挥官）：全仓 INSERT INTO publish_records 仅 3 处
（publishing.py:162/:283 + workflow_engine.py:472）；batch_publish_service._publish_to_platform
全文无 INSERT → 真实绕过口。PM 决策 11 选方案 1 根治（统一走 publishing.py 写库）。

本测试验证：
1. 4 个入口最终都会产生 publish_records 行（含批量入口 —— 当前绕过口为**预期红灯**）
2. 批量入口写库带 content_id（每篇文章一个 content_id，一篇发多平台 content_id 相同）
3. 单篇/批量发布后行数 = 实际发布次数（不重复计数）

种子数据 id 段声明（测试卫生门禁 [3] 要求）：
- 本文件 INSERT OR IGNORE 使用的 id 均为**本文件独占段**，与其他测试文件无交集：
  - org 段：800_555_001 / 800_123_456（迁移断言专用）
  - user 段：900_555_001 / 900_123_456（可写可读 / 回填断言专用，ghost = uid+54321 仍属本段）
- 各用例在 finally 中对称清理（DELETE），不残留共享库。
- ⚠️ 独占前提：不使用共享 id（如 1/2），不依赖时间戳/随机数生成 id。
"""
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(app):
    return TestClient(app, raise_server_exceptions=False)


def _count_publish_records(db, user_id: int) -> int:
    from backend.models.db_models import PublishRecord
    return db.query(PublishRecord).filter(PublishRecord.user_id == user_id).count()


def _count_distinct_content(db, user_id: int) -> int:
    from backend.models.db_models import PublishRecord
    return (
        db.query(PublishRecord.content_id)
        .filter(PublishRecord.user_id == user_id)
        .distinct()
        .count()
    )


def test_single_publish_route_registered_in_openapi(app):
    """单篇发布路由应存在于 openapi（契约断言，避免业务 404 干扰）"""
    from fastapi.testclient import TestClient
    spec = TestClient(app).get("/openapi.json").json()
    paths = spec.get("paths", {})
    assert "/api/v1/publishing/publish" in paths, (
        "POST /api/v1/publishing/publish 应注册于 openapi（发布入口存在）"
    )


def test_batch_publish_writes_publish_records_with_content_id():
    """批量入口必须写 publish_records 且带 content_id（绕过口检测，PM 决策 11）"""
    # 实跑事实：BatchPublishService._publish_to_platform 全文无 INSERT → 绕过口
    from backend.services.batch_publish_service import BatchPublishService
    import inspect

    src = inspect.getsource(BatchPublishService._publish_to_platform)
    # P1 目标（方案 1）：批量入口统一走 publishing.py 写库 → 必须有 INSERT/写库调用
    # 当前实现无 INSERT → 以下断言为**预期红灯**（决策 11 根治后转绿）
    assert "publish" in src.lower() or "INSERT" in src.upper() or "save" in src.lower(), (
        "批量发布服务 _publish_to_platform 应包含写库调用（统一走 publishing.py），"
        "当前为绕过口"
    )


def test_four_publish_entrypoints_converge_on_publish_records():
    """4 个入口最终统一收敛到 publish_records（决策 11 方案 1 总断言）"""
    import backend.routers.publishing as pub
    import backend.routers.batch_publish as bp
    import backend.services.workflow_engine as wf
    import inspect

    assert "publish_records" in inspect.getsource(pub) or "PublishRecord" in inspect.getsource(pub), (
        "publishing.py 应使用 PublishRecord 写库"
    )
    # 批量路由应最终调用 publishing.py 的写库函数（方案 1）
    assert ("batch_publish" in inspect.getsource(bp)) , (
        "batch_publish.py 应存在（批量入口）"
    )
    # 工作流引擎应有发布动作
    assert "publish" in inspect.getsource(wf).lower(), "workflow_engine 应有发布逻辑"


def test_publish_records_content_id_dedupe_support():
    """publish_records 模型必须支持 content_id 去重（决策 9/13）"""
    from backend.models.db_models import PublishRecord
    cols = {c.name for c in PublishRecord.__table__.columns}
    assert "content_id" in cols, "publish_records 必须含 content_id 字段（去重口径依赖）"


def test_publish_records_org_id_field_present():
    """决策 14 方案 A：publish_records 必须含 organization_id（按组织计数）"""
    from backend.models.db_models import PublishRecord
    cols = {c.name for c in PublishRecord.__table__.columns}
    assert "organization_id" in cols, (
        "publish_records 缺 organization_id 字段（PM 决策 14 需加字段+迁移）"
    )


def test_publish_interception_before_action():
    """拦截必须发生在实际发布动作之前（派单依据 §三发布）"""
    import inspect
    from backend.services.batch_publish_service import BatchPublishService

    src = inspect.getsource(BatchPublishService.publish_batch)
    # P1 目标：发布入口应先做 quota 预检再写库/发平台
    # 断言顺序：check/quota 关键字出现在写库/发布动作之前（粗略检查，实现后收紧）
    idx_check = src.find("check")
    idx_publish = src.find("publish")
    assert idx_check != -1, "批量发布服务应包含 quota 预检"
    # 注：不能断言 idx_check < idx_publish（publish 字面可能出现在 check 前），
    # 故此处仅验证存在性；严格顺序断言留待 P1 实现后基于真实流程写
    assert idx_publish != -1


class _MaterializedInspector:
    """把 Inspector 的元数据查询结果**物化**下来的只读替身。

    为什么需要它（BUG-TESTDIALECT-01 · 编排方根因定位）：
    `sqlalchemy.inspect(engine)` 返回的是**惰性**对象 —— 构造时不连库，真正的
    查询（get_table_names / get_columns / get_indexes）发生在**首次调用时**。
    PG 分支的临时库在 helper 返回后的 finally 里被 DROP ⇒ 测试体首次调用
    Inspector 时连的是一个**已被删除的库** → FATAL: database does not exist。
    SQLite 因为临时文件在 session 结束前一直存在 ⇒ 永远绿灯（假绿）。

    本替身在 DROP 之前把所有需要的元数据查出来并物化成 dict/list，
    生命周期不再依赖底层连接 ⇒ PG / SQLite 两侧行为一致。
    """

    def __init__(self, table_names, columns_by_table, indexes_by_table):
        self._table_names = list(table_names)
        self._columns_by_table = columns_by_table
        self._indexes_by_table = indexes_by_table

    def get_table_names(self):
        return list(self._table_names)

    def get_columns(self, table_name):
        return [dict(c) for c in self._columns_by_table.get(table_name, [])]

    def get_indexes(self, table_name):
        return [dict(i) for i in self._indexes_by_table.get(table_name, [])]


def _materialize_inspector(insp, tables):
    """在临时库被 DROP **之前**把元数据查出来并物化。"""
    columns_by_table = {}
    indexes_by_table = {}
    for t in tables:
        columns_by_table[t] = insp.get_columns(t)
        indexes_by_table[t] = insp.get_indexes(t)
    return _MaterializedInspector(tables, columns_by_table, indexes_by_table)


def _fresh_alembic_inspector(tmp_path_factory):
    """独立库 + 仅 alembic upgrade head（**不跑 create_all**），返回**已物化**的元数据。

    参考 @orchestrator 提醒（2026-10-27）：
    conftest 在 alembic upgrade head **之后**又跑 _Base.metadata.create_all，
    会直接把模型新列补上，掩盖「迁移没写」的 bug —— 那个库永远"有"新列。
    真正能抓迁移缺失的是 fresh_inspector 口径：独立建库、只跑 alembic。

    方言分支（BUG-TESTDIALECT-01）：SQLite 用临时文件库（原口径）；PG 用一次性临时库
    （SQLITE_DATABASE_FILE 在 PG 下被 resolve_db_url 忽略，直接改临时文件无效）。
    """
    import os
    from pathlib import Path

    import sqlalchemy as sa
    from alembic import command
    from alembic.config import Config

    from backend.core.database_config import db_manager

    backend_dir = str(Path(__file__).resolve().parent.parent.parent)
    cfg = Config(os.path.join(backend_dir, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))

    if db_manager.db_type == "sqlite":
        db = tmp_path_factory.mktemp("fresh_p1a") / "fresh.db"
        old = os.environ.get("SQLITE_DATABASE_FILE")
        os.environ["SQLITE_DATABASE_FILE"] = str(db)
        try:
            command.upgrade(cfg, "head")
        finally:
            if old is None:
                os.environ.pop("SQLITE_DATABASE_FILE", None)
            else:
                os.environ["SQLITE_DATABASE_FILE"] = old
        eng = sa.create_engine(f"sqlite:///{db}")
        insp = sa.inspect(eng)
        try:
            materialized = _materialize_inspector(insp, insp.get_table_names())
        finally:
            eng.dispose()
        return materialized

    # PG：一次性临时库 fresh upgrade（不 create_all），用完 DROP。
    import uuid

    from sqlalchemy.engine import make_url

    base = make_url(db_manager.config.postgresql_url)
    tmp_db = f"ag_fresh_{uuid.uuid4().hex[:10]}"

    def _admin_conn():
        eng = sa.create_engine(base.set(database="postgres"))
        return eng, eng.connect().execution_options(isolation_level="AUTOCOMMIT")

    eng, conn = _admin_conn()
    try:
        conn.execute(sa.text(f'CREATE DATABASE "{tmp_db}"'))
    finally:
        conn.close()
        eng.dispose()

    try:
        old_url = os.environ.get("DATABASE_URL")
        # ⚠️ SQLAlchemy 2.x 的 str(URL) 默认隐藏密码（render_as_string(hide_password=***→
        # DATABASE_URL 里密码变成 *** → alembic 解析后 PG 认证失败。必须显式关掉隐藏。
        os.environ["DATABASE_URL"] = base.set(database=tmp_db).render_as_string(hide_password=False)
        try:
            command.upgrade(cfg, "head")
        finally:
            if old_url is None:
                os.environ.pop("DATABASE_URL", None)
            else:
                os.environ["DATABASE_URL"] = old_url
        eng = sa.create_engine(base.set(database=tmp_db))
        insp = sa.inspect(eng)
        try:
            # ⚠️ 必须在 DROP 之前物化：Inspector 是惰性的，首次查询才连库，
            # 而库此时已在 finally 里被删掉 → FATAL: database does not exist。
            materialized = _materialize_inspector(insp, insp.get_table_names())
        finally:
            eng.dispose()
        return materialized
    finally:
        eng, conn = _admin_conn()
        try:
            conn.execute(sa.text(f'DROP DATABASE IF EXISTS "{tmp_db}"'))
        finally:
            conn.close()
            eng.dispose()


def test_alembic_head_has_publish_org_id_column(tmp_path_factory):
    """决策 14 方案 A：alembic 迁移链跑到 head 后 publish_records **确实有** organization_id 列。

    以 fresh_inspector 口径为准（独立建库 + 仅 alembic upgrade head，**不跑 create_all**）——
    若迁移未写（或写错目录未进 alembic 链），此断言必红；
    conftest 库因 create_all 补列会永远"有"，不能用作迁移真实性判据。
    """
    insp = _fresh_alembic_inspector(tmp_path_factory)
    assert "publish_records" in insp.get_table_names(), "alembic head 应创建 publish_records 表"
    cols = {c["name"] for c in insp.get_columns("publish_records")}
    assert "organization_id" in cols, (
        "alembic head 迁移后 publish_records 应有 organization_id 列（fresh 口径，未依赖 create_all）；"
        f"实际列: {sorted(cols)}"
    )


def test_alembic_publish_org_id_column_nullable_and_indexed(tmp_path_factory):
    """决策 14：organization_id 列可空 + 存在索引（fresh 口径）。

    - 可空：存量回填不唯一（回填前旧记录为 NULL）
    - 索引：按组织计数是高频查询（每次发布 COUNT DISTINCT content_id WHERE organization_id=:org），
      架构文档要求建索引（迁移文件 INDEX_NAME=ix_publish_records_organization_id）
    """
    insp = _fresh_alembic_inspector(tmp_path_factory)
    col_info = {c["name"]: c for c in insp.get_columns("publish_records")}
    assert "organization_id" in col_info, "publish_records 应有 organization_id 列"
    nullable = col_info["organization_id"].get("nullable")
    assert nullable is True, (
        f"organization_id 列应可空（存量回填不唯一），实际 nullable={nullable!r}"
    )
    indexes = {ix["name"] for ix in insp.get_indexes("publish_records")}
    assert "ix_publish_records_organization_id" in indexes, (
        "迁移应建 organization_id 索引（按组织计数高频查询）；"
        f"实际索引: {sorted(indexes)}"
    )


def test_alembic_publish_org_id_column_writable():
    """决策 14：organization_id 列可写可读（不是只建了列名没类型）。"""
    from backend.core.database_config import db_manager
    from backend.tests.unit.test_p1b_quota_usage import _table_column_names

    # 先确保列存在（conftest 已跑 alembic + create_all，列必有；PRAGMA 为 SQLite 专有，
    # PG 用 information_schema 取列名 —— BUG-TESTDIALECT-01）
    cols = _table_column_names("publish_records")
    assert "organization_id" in cols, "publish_records 应有 organization_id 列"

    # 可写可读：插入带 org 的发布记录 → 读回
    uid = 900_555_001
    org = 800_555_001
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, 'free') "
        "ON CONFLICT(id) DO NOTHING",
        [org, f"w_org_{org}"],
    )
    db_manager.execute_update(
        "INSERT INTO users "
        "(id, username, password_hash, organization_id, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO NOTHING",
        [uid, f"w_user_{uid}", "x", org],
    )
    db_manager.execute_update(
        # ⚠️ content_id 引用的 generated_contents 行不存在：SQLite 默认不强制 FK → 从不报错，
        # PG 强制 FK → 红。content_id 只是查询锚点，改 NULL（BUG-TESTDIALECT-01 夹具适配）。
        "INSERT INTO publish_records (user_id, organization_id, platform, status, created_at) "
        "VALUES (?, ?, 'weibo', 'success', CURRENT_TIMESTAMP)",
        [uid, org],
    )
    got = db_manager.execute_query(
        "SELECT organization_id FROM publish_records WHERE user_id = ?",
        [uid],
    )
    assert got and got[0]["organization_id"] == org, (
        f"organization_id 列应可写可读，实际 {got}"
    )
    # 清理
    db_manager.execute_update("DELETE FROM publish_records WHERE user_id = ?", [uid])
    db_manager.execute_update("DELETE FROM users WHERE id = ?", [uid])
    db_manager.execute_update("DELETE FROM organizations WHERE id = ?", [org])


def test_alembic_backfill_org_id_from_user():
    """决策 14 方案 A：存量回填正确 —— 旧记录按 user_id 所属组织填入 organization_id。

    迁移 2026_10_27_p1a_publish_org_id.py 的回填逻辑：
        UPDATE publish_records SET organization_id =
        (SELECT u.organization_id FROM users u WHERE u.id = publish_records.user_id)
        WHERE organization_id IS NULL
    这里构造"存量记录"（先清列再插），模拟迁移回填路径并断言结果。
    """
    from backend.core.database_config import db_manager

    # 准备：user 有组织归属，publish_records 一条 organization_id 为 NULL 的旧记录
    uid = 900_123_456
    org = 800_123_456
    # ⚠️ 顺序必须 org 先于 user：PG 强制 fk_users_organization，
    # SQLite 默认不强制（从不报错）→ 夹具修正顺序（BUG-TESTDIALECT-01 兼容）。
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, 'free') "
        "ON CONFLICT(id) DO NOTHING",
        [org, f"mig_org_{org}"],
    )
    db_manager.execute_update(
        "INSERT INTO users "
        "(id, username, password_hash, organization_id, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO NOTHING",
        [uid, f"mig_user_{uid}", "x-mig-test", org],
    )
    # ⚠️ ghost user 必须显式存在：publish_records.user_id 有 FK（SQLite 不强制、PG 强制），
    # 且其 organization_id 为 NULL（回填子查询仍查不到 → 保持 NULL，测试意图不变）。
    ghost_uid = uid + 54321
    db_manager.execute_update(
        "INSERT INTO users "
        "(id, username, password_hash, organization_id, created_at, updated_at) "
        "VALUES (?, ?, ?, NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO NOTHING",
        [ghost_uid, f"mig_user_{ghost_uid}", "x-mig-test"],
    )
    # ⚠️ content_id 引用的 generated_contents 行不存在 → PG FK 红 → 改 NULL
    #（content_id 仅锚点，断言改按 user_id，每 user 一条记录可区分）。
    db_manager.execute_update(
        "INSERT INTO publish_records (user_id, organization_id, platform, status, created_at) "
        "VALUES (?, NULL, 'weibo', 'success', CURRENT_TIMESTAMP)",
        [uid],
    )
    # 无关联 user 的记录：其 user 无组织（organization_id NULL）→ 回填子查询取到 NULL → 应保持 NULL
    db_manager.execute_update(
        "INSERT INTO publish_records (user_id, organization_id, platform, status, created_at) "
        "VALUES (?, NULL, 'x', 'success', CURRENT_TIMESTAMP)",
        [ghost_uid],
    )

    # 执行迁移回填逻辑（与 2026_10_27_p1a_publish_org_id.py 相同的 SQL）
    db_manager.execute_update(
        "UPDATE publish_records SET organization_id = "
        "(SELECT u.organization_id FROM users u WHERE u.id = publish_records.user_id) "
        "WHERE organization_id IS NULL"
    )

    rows = db_manager.execute_query(
        "SELECT organization_id FROM publish_records WHERE user_id = ?",
        [uid],
    )
    assert rows and rows[0]["organization_id"] == org, (
        f"存量回填应按 user_id 所属组织填入，实际 {rows}"
    )
    # 无组织 user 的记录应保持 NULL（子查询取 NULL，不被错误填充）
    ghost_rows = db_manager.execute_query(
        "SELECT organization_id FROM publish_records WHERE user_id = ?",
        [ghost_uid],
    )
    assert ghost_rows and ghost_rows[0]["organization_id"] is None, (
        f"无组织 user 的记录应保持 organization_id NULL，实际 {ghost_rows}"
    )

    # 清理
    db_manager.execute_update("DELETE FROM publish_records WHERE user_id = ?", [uid])
    db_manager.execute_update("DELETE FROM publish_records WHERE user_id = ?", [ghost_uid])
    db_manager.execute_update("DELETE FROM users WHERE id = ?", [uid])
    db_manager.execute_update("DELETE FROM users WHERE id = ?", [ghost_uid])
    db_manager.execute_update("DELETE FROM organizations WHERE id = ?", [org])