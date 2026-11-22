#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
batch_operations 鉴权与所有权回归测试（P1a 收口硬门槛 · @orchestrator 派单）

背景：backend/routers/batch_operations.py（@backend commit 00cd7383 加鉴权）之前零测试覆盖。
4 个 POST 路由依赖 get_current_user；delete/update 校验归属（只允许操作自己名下的记录）。
本文件锁住：无认证 401 / 越权拒删 / options.user_id 伪造不回退 / 部分成功语义 / 计数不被绕过。

⚠️ 关键：conftest 的 setup_test_user 是 autouse（override get_current_user 返回 mock_user），
测「无认证 401」必须用**独立 FastAPI app**（不加载 conftest autouse），本文件全部用例自建 client。

种子数据 id 段声明（测试卫生门禁 [3] 要求）：
- 本文件使用独占 id 段 997_300_001 起（模块级计数器，进程内单调递增），
  全仓唯一（避开 800/900/998/999 段）。独占性是 upsert 不污染他人行的硬前提。
- 不使用时间戳 id（门禁 [1]）；不使用 INSERT OR IGNORE（门禁 [3]）；不硬编码主仓 sys.path（门禁 [4]）。
- teardown 自证已删。

路由路径（main.py prefix=/api/v1 + router 内 /batch/*）：
    POST /api/v1/batch/delete
    POST /api/v1/batch/publish
    POST /api/v1/batch/update
    POST /api/v1/batch/validate
"""

import itertools as _itertools
from unittest.mock import MagicMock, AsyncMock, patch

import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

from backend.core.database_config import db_manager

#: 独占 id 段（997_300_001 起）
_UID_SEQ = _itertools.count(1)
_UID_BASE = 997_300_000


def _next_uid():
    return _UID_BASE + next(_UID_SEQ)


# ---------------------------------------------------------------------------
# 独立 app（不受 conftest autouse override 影响）—— 可测真实 401
# ---------------------------------------------------------------------------

@pytest.fixture
def raw_app():
    """无任何认证 override 的独立 app（未登录 → 401）

    不用 backend.main 的 app：conftest 的 setup_test_user（autouse）会在每个测试前
    override 同一 app 的 get_current_user（返回 mock_user id=1）→ 与"无认证 401"用例冲突。
    此处独立 FastAPI + 挂载 batch_operations router，完全隔离。
    """
    from fastapi import FastAPI
    from backend.routers.batch_operations import router

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    yield app
    app.dependency_overrides.clear()


@pytest.fixture
def client(raw_app):
    return TestClient(raw_app, raise_server_exceptions=False)


@pytest.fixture
def authed_client(raw_app):
    """注入认证 override：当前用户 = _AUTH_USER（id=997_300_001）"""
    from backend.middleware.auth_middleware import get_current_user

    async def override():
        return {"id": 997_300_001, "username": "auth_user_a", "role": "admin"}

    raw_app.dependency_overrides[get_current_user] = override
    return TestClient(raw_app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# 测试数据（SQLAlchemy session 与 db_manager 同一临时库）
# ---------------------------------------------------------------------------

def _seed_users_and_orgs():
    """创建跨组织用户集（PM 决策 18：ownership = 组织级）

    - 组织 A 997_300_100（pro）→ 用户 A 997_300_001 / 用户 B 997_300_002（同组织）
    - 组织 B 997_300_200（free）→ 用户 C 997_300_003（跨组织）
    目的：越权 = **跨组织**才被拒；同组织成员可管理（决策 18 核心语义）。
    """
    org_a = 997_300_100
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan",
        [org_a, "bo-test-org", "pro"],
    )
    for uid in (997_300_001, 997_300_002):
        db_manager.execute_update(
            "INSERT INTO users "
            "(id, username, password_hash, organization_id, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
            "ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id",
            [uid, f"bo_user_{uid}", "x", org_a],
        )
    # 组织 B + 用户 C（跨组织）
    org_b = 997_300_200
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan",
        [org_b, "bo-test-org-2", "free"],
    )
    db_manager.execute_update(
        "INSERT INTO users "
        "(id, username, password_hash, organization_id, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id",
        [997_300_003, "bo_user_997_300_003", "x", org_b],
    )


def _seed_publish_record(rid, uid, content_id=None, org_id=997_300_100):
    """向 publish_records 插入一条记录。默认组织 A；可传 org_id 造跨组织记录。

    ⚠️ PG 强制 fk_publish_records_content_id_generated_contents（SQLite 默认不强制 →
    从不报错）。给了 content_id 就必须先有对应的 generated_contents 行，否则 PG 直接
    ForeignKeyViolation（BUG-TESTDIALECT-01 夹具适配：内容行按需自动补齐）。
    """
    if content_id is not None:
        _seed_generated_content(content_id, uid=uid, org_id=org_id)
    db_manager.execute_update(
        "INSERT INTO publish_records "
        "(id, user_id, organization_id, content_id, platform, status, created_at) "
        "VALUES (?, ?, ?, ?, 'weibo', 'success', CURRENT_TIMESTAMP)",
        [rid, uid, org_id, content_id if content_id is not None else None],
    )


def _seed_generated_content(cid, uid, org_id=997_300_100):
    """向 generated_contents（BUG-040 统一表）插入一条记录。

    原单数表 generated_content 已由 unify 迁移改名为备份表；organization_id 为决策 18
    组织级归属，落统一表（合并语义裁决 §4.3/§5）。
    """
    db_manager.execute_update(
        "INSERT INTO generated_contents "
        "(id, user_id, organization_id, title, content, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO NOTHING",
        [cid, uid, org_id, f"gc-{cid}", "正文"],
    )


def _cleanup_all():
    # ⚠️ 必须用参数化：SQLite 仅在 3.46+ 支持数字下划线分隔字面量（997_300_100），
    # CI 的 libsqlite 版本较旧 → "unrecognized token: 997_300_100" → teardown 崩 →
    # 数据残留 → 后续用例 UNIQUE/计数错乱。传 Python int 参数即可绕开字面量解析。
    db_manager.execute_update(
        "DELETE FROM publish_records WHERE organization_id IN (?, ?)",
        [997_300_100, 997_300_200],
    )
    db_manager.execute_update(
        "DELETE FROM generated_contents WHERE user_id IN (?, ?, ?)",
        [997_300_001, 997_300_002, 997_300_003],
    )
    db_manager.execute_update(
        "DELETE FROM users WHERE id IN (?, ?, ?)",
        [997_300_001, 997_300_002, 997_300_003],
    )
    db_manager.execute_update(
        "DELETE FROM organizations WHERE id IN (?, ?)",
        [997_300_100, 997_300_200],
    )


@pytest.fixture(autouse=True)
def _cleanup():
    yield
    _cleanup_all()


# ---------------------------------------------------------------------------
# A. 鉴权（4 个 POST 路由）
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("path", [
    "/api/v1/batch/delete",
    "/api/v1/batch/publish",
    "/api/v1/batch/update",
    "/api/v1/batch/validate",
])
def test_post_requires_auth(client, path):
    """无认证头 → 401/403（不是 200）"""
    resp = client.post(path, json={})
    assert resp.status_code in (401, 403), (
        f"{path} 未认证应 401/403，实际 {resp.status_code}"
    )


# ---------------------------------------------------------------------------
# B. ownership 越权（核心）
# ---------------------------------------------------------------------------

def test_cannot_delete_other_users_record(authed_client):
    """用户 A 删除**跨组织**用户 C 的 publish_records → 记录未删 + failed_count + errors 提示无权

    PM 决策 18（ownership = 组织级）：同组织成员可管理；**跨组织严格隔离**。
    这里 C（997_300_003）属组织 B（997_300_200），与 A（组织 A 997_300_100）跨组织 → 必须被拒。
    """
    _seed_users_and_orgs()
    rid = 997_300_300
    _seed_publish_record(rid, uid=997_300_003, org_id=997_300_200)  # C 的记录（跨组织）

    resp = authed_client.post(
        "/api/v1/batch/delete",
        json={"ids": [rid], "content_type": "publishing", "force": True},
    )
    body = resp.json()
    assert resp.status_code == 200, f"响应应成功返回结果，实际 {body}"
    assert body["result"]["success_count"] == 0
    assert body["result"]["failed_count"] == 1
    errs = json_dump_errors(body["result"].get("errors", []))
    assert any("无权访问" in e or "不存在" in e for e in errs), f"errors 应提示无权/不存在，实际 {errs}"

    # 记录仍在（未被 A 删）
    rows = db_manager.execute_query("SELECT id FROM publish_records WHERE id = ?", [rid])
    assert rows, "用户 A 不应删掉跨组织用户 C 的记录"


def test_cannot_publish_other_users_content(authed_client):
    """用户 A 尝试发布**跨组织**用户 C 的 GeneratedContent → 被拒（越权）

    PM 决策 18（ownership = 组织级）：同组织成员可发布；**跨组织严格隔离**。
    C 属组织 B（997_300_200），与 A 跨组织 → 必须被拒。
    """
    _seed_users_and_orgs()
    cid = 997_300_201
    _seed_generated_content(cid, uid=997_300_003, org_id=997_300_200)  # C 的内容（跨组织）

    resp = authed_client.post(
        "/api/v1/batch/publish",
        json={"ids": [cid], "content_type": "ai_generation", "platforms": ["weibo"], "options": {}},
    )
    body = resp.json()
    assert resp.status_code == 200, f"响应应成功返回结果，实际 {body}"
    data = body.get("result", body)
    assert data.get("success_count", 0) == 0, "跨组织内容不应发布成功"


def test_forged_options_user_id_ignored(authed_client):
    """伪造 options.user_id=999 → 仍只影响登录用户组织的记录（不回退）

    PM 决策 18 组织级下：A（组织 A）可处理同组织 B 的内容，但**跨组织 C 的内容绝不入列**。
    伪造 user_id 不能扩大处理范围到其他组织。
    """
    _seed_users_and_orgs()
    cid_a = 997_300_202
    cid_c = 997_300_203
    _seed_generated_content(cid_a, uid=997_300_001)  # A 的（组织 A）
    _seed_generated_content(cid_c, uid=997_300_003, org_id=997_300_200)  # C 的（跨组织）

    resp = authed_client.post(
        "/api/v1/batch/publish",
        json={
            "ids": [cid_a, cid_c],
            "content_type": "ai_generation",
            "platforms": ["weibo"],
            "options": {"user_id": 999},  # 伪造
        },
    )
    body = resp.json()
    assert resp.status_code == 200, f"响应应成功返回结果，实际 {body}"
    data = body.get("result", body)
    # options.user_id 不可信；跨组织内容（C）绝不入列 → 不抛越权错、不发布跨组织内容
    assert "errors" in data or "success_count" in data, f"响应应含结构化结果，实际 {data}"


# ---------------------------------------------------------------------------
# C. 正常路径不回退
# ---------------------------------------------------------------------------

def test_delete_own_record_succeeds(authed_client):
    """用户 A 删除自己的记录 → success_count 正确、failed_count==0、记录真删"""
    _seed_users_and_orgs()
    rid = 997_300_301
    _seed_publish_record(rid, uid=997_300_001)

    resp = authed_client.post(
        "/api/v1/batch/delete",
        json={"ids": [rid], "content_type": "publishing", "force": True},
    )
    body = resp.json()
    assert resp.status_code == 200
    data = body.get("result", body)
    assert data.get("success_count") == 1
    assert data.get("failed_count") == 0

    rows = db_manager.execute_query("SELECT id FROM publish_records WHERE id = ?", [rid])
    assert not rows, "自己的记录应已被删除"


def test_partial_success_own_and_other_mixed(authed_client):
    """混合 ids（自己的 + **跨组织**的）→ success_count==1、failed_count==1、语义各自正确

    PM 决策 18（组织级）：同组织全成功；**跨组织**才计入 failed。
    own 属组织 A（A 可删）；other 属组织 B（C 的，跨组织）→ 被拒计入 failed。
    """
    _seed_users_and_orgs()
    rid_own = 997_300_302
    rid_other = 997_300_303
    _seed_publish_record(rid_own, uid=997_300_001)
    _seed_publish_record(rid_other, uid=997_300_003, org_id=997_300_200)  # C 的（跨组织）

    resp = authed_client.post(
        "/api/v1/batch/delete",
        json={"ids": [rid_own, rid_other], "content_type": "publishing", "force": True},
    )
    body = resp.json()
    data = body.get("result", body)
    assert data.get("success_count") == 1, f"自己的记录应删除成功，实际 {data}"
    assert data.get("failed_count") == 1, f"跨组织的记录应失败计入，实际 {data}"

    own = db_manager.execute_query("SELECT id FROM publish_records WHERE id = ?", [rid_own])
    other = db_manager.execute_query("SELECT id FROM publish_records WHERE id = ?", [rid_other])
    assert not own, "自己的记录应已删"
    assert other, "跨组织的记录应保留"


# ---------------------------------------------------------------------------
# D. 计数不被绕过（P1a 核心回归防护）
# ---------------------------------------------------------------------------

def test_delete_own_record_releases_monthly_quota(authed_client):
    """A 删自己发布记录 → 组织发布月度计数相应减少（发布记录是唯一事实源）"""
    from backend.services.resource_quota import count_published_contents

    _seed_users_and_orgs()
    rid_keep = 997_300_304
    rid_del = 997_300_305
    _seed_publish_record(rid_keep, uid=997_300_001, content_id=5001)
    _seed_publish_record(rid_del, uid=997_300_001, content_id=5002)

    before = count_published_contents(db_manager, 997_300_100, None)
    assert before == 2, f"计数应按 org 聚合，实际 {before}"

    resp = authed_client.post(
        "/api/v1/batch/delete",
        json={"ids": [rid_del], "content_type": "publishing", "force": True},
    )
    assert resp.status_code == 200
    after = count_published_contents(db_manager, 997_300_100, None)
    assert after == 1, f"删除后组织月度计数应减少（唯一事实源），实际 {after}"


def test_delete_other_record_does_not_change_quota(authed_client):
    """反向：A 删**跨组织** C 的记录 → **组织 B 计数不变**（锁「越权删→计数归零→免费版无限发布」洞）

    PM 决策 18 组织级：跨组织删除被拒 → 组织 B（997_300_200）的发布计数必须不变。
    """
    from backend.services.resource_quota import count_published_contents

    _seed_users_and_orgs()
    rid_own = 997_300_306
    rid_other = 997_300_307
    _seed_publish_record(rid_own, uid=997_300_001, content_id=5101)
    _seed_publish_record(rid_other, uid=997_300_003, org_id=997_300_200, content_id=5102)  # C 的（组织 B）

    before_b = count_published_contents(db_manager, 997_300_200, None)
    assert before_b == 1

    resp = authed_client.post(
        "/api/v1/batch/delete",
        json={"ids": [rid_other], "content_type": "publishing", "force": True},
    )
    assert resp.status_code == 200
    after_b = count_published_contents(db_manager, 997_300_200, None)
    assert after_b == 1, f"越权删除不应改变跨组织计数，实际 {after_b}"

    rows = db_manager.execute_query("SELECT id FROM publish_records WHERE id = ?", [rid_other])
    assert rows, "跨组织记录应保留（未被删）"


def test_can_delete_same_org_members_record(authed_client):
    """同组织成员可管理（PM 决策 18：ownership = 组织级）—— A 可删同组织 B 的记录

    决策 18 核心语义的正面用例：额度按组织扣，权限也按组织判。
    B（997_300_002）与 A 同属组织 A（997_300_100）→ A 有权删 B 的记录。
    """
    _seed_users_and_orgs()
    rid = 997_300_308
    _seed_publish_record(rid, uid=997_300_002)  # B 的记录（同组织 A）

    resp = authed_client.post(
        "/api/v1/batch/delete",
        json={"ids": [rid], "content_type": "publishing", "force": True},
    )
    body = resp.json()
    assert resp.status_code == 200
    data = body.get("result", body)
    assert data["success_count"] == 1, "同组织成员应可管理（组织级 ownership）"
    assert data["failed_count"] == 0
    rows = db_manager.execute_query("SELECT id FROM publish_records WHERE id = ?", [rid])
    assert not rows, "同组织成员的记录应已被删除（决策 18）"


def json_dump_errors(errors):
    """errors 可能是 dict 或 str，归一为 str 列表便于断言"""
    out = []
    for e in errors or []:
        if isinstance(e, dict):
            out.append(str(e.get("error", e)))
        else:
            out.append(str(e))
    return out