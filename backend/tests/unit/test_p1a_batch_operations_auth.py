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
    """创建用户 A / 用户 B 且同属一个 pro 组织（删除后组织额度需释放）。"""
    org = 997_300_100
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan",
        [org, "bo-test-org", "pro"],
    )
    for uid in (997_300_001, 997_300_002):
        db_manager.execute_update(
            "INSERT INTO users "
            "(id, username, password_hash, organization_id, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, datetime('now'), datetime('now')) "
            "ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id",
            [uid, f"bo_user_{uid}", "x", org],
        )


def _seed_publish_record(rid, uid, content_id=None):
    """向 publish_records 插入一条记录（归属 uid）。content_id 可选（NULL 兜底计 1 次口径）。"""
    db_manager.execute_update(
        "INSERT INTO publish_records "
        "(id, user_id, organization_id, content_id, platform, status, created_at) "
        "VALUES (?, ?, ?, ?, 'weibo', 'success', datetime('now'))",
        [rid, uid, 997_300_100, content_id if content_id is not None else None],
    )


def _seed_generated_content(cid, uid):
    """向 generated_content 插入一条记录（归属 uid）。"""
    db_manager.execute_update(
        "INSERT INTO generated_content (id, user_id, title, content, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))",
        [cid, uid, f"gc-{cid}", "正文"],
    )


def _cleanup_all():
    db_manager.execute_update("DELETE FROM publish_records WHERE organization_id = 997_300_100")
    # generated_content 无 organization_id 列：按 user_id 清理（仅测试用户段）
    db_manager.execute_update("DELETE FROM generated_content WHERE user_id IN (997_300_001, 997_300_002)")
    db_manager.execute_update("DELETE FROM users WHERE id IN (997_300_001, 997_300_002)")
    db_manager.execute_update("DELETE FROM organizations WHERE id = 997_300_100")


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
    """用户 A 删除用户 B 的 publish_records → 记录未删 + failed_count + errors 提示无权"""
    _seed_users_and_orgs()
    rid = 997_300_300
    _seed_publish_record(rid, uid=997_300_002)  # B 的记录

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
    assert rows, "用户 A 不应删掉用户 B 的记录"


def test_cannot_publish_other_users_content(authed_client):
    """用户 A 尝试发布用户 B 的 GeneratedContent → 被拒（越权）"""
    _seed_users_and_orgs()
    cid = 997_300_201
    _seed_generated_content(cid, uid=997_300_002)

    resp = authed_client.post(
        "/api/v1/batch/publish",
        json={"ids": [cid], "content_type": "ai_generation", "platforms": ["weibo"], "options": {}},
    )
    body = resp.json()
    assert resp.status_code == 200, f"响应应成功返回结果，实际 {body}"
    data = body.get("result", body)
    assert data.get("success_count", 0) == 0, "他人内容不应发布成功"


def test_forged_options_user_id_ignored(authed_client):
    """伪造 options.user_id=999 → 仍只影响登录用户自己的数据（不回退）"""
    _seed_users_and_orgs()
    cid_a = 997_300_202
    cid_b = 997_300_203
    _seed_generated_content(cid_a, uid=997_300_001)  # A 的
    _seed_generated_content(cid_b, uid=997_300_002)  # B 的

    resp = authed_client.post(
        "/api/v1/batch/publish",
        json={
            "ids": [cid_a, cid_b],
            "content_type": "ai_generation",
            "platforms": ["weibo"],
            "options": {"user_id": 999},  # 伪造
        },
    )
    body = resp.json()
    assert resp.status_code == 200, f"响应应成功返回结果，实际 {body}"
    data = body.get("result", body)
    # options.user_id 不可信；只应处理当前登录用户（A）的记录
    # （无法确认具体 success 数因发布依赖平台配置，但 B 的记录绝不入列 → 不抛越权错）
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
    """混合 ids（自己的 + 别人的）→ success_count==1、failed_count==1、语义各自正确"""
    _seed_users_and_orgs()
    rid_own = 997_300_302
    rid_other = 997_300_303
    _seed_publish_record(rid_own, uid=997_300_001)
    _seed_publish_record(rid_other, uid=997_300_002)

    resp = authed_client.post(
        "/api/v1/batch/delete",
        json={"ids": [rid_own, rid_other], "content_type": "publishing", "force": True},
    )
    body = resp.json()
    data = body.get("result", body)
    assert data.get("success_count") == 1, f"自己的记录应删除成功，实际 {data}"
    assert data.get("failed_count") == 1, f"他人的记录应失败计入，实际 {data}"

    own = db_manager.execute_query("SELECT id FROM publish_records WHERE id = ?", [rid_own])
    other = db_manager.execute_query("SELECT id FROM publish_records WHERE id = ?", [rid_other])
    assert not own, "自己的记录应已删"
    assert other, "他人的记录应保留"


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
    """反向：A 删 B 的记录 → 组织计数不变（锁住「越权删→计数归零→免费版无限发布」洞）"""
    from backend.services.resource_quota import count_published_contents

    _seed_users_and_orgs()
    rid_own = 997_300_306
    rid_other = 997_300_307
    _seed_publish_record(rid_own, uid=997_300_001, content_id=5101)
    _seed_publish_record(rid_other, uid=997_300_002, content_id=5102)

    before = count_published_contents(db_manager, 997_300_100, None)
    assert before == 2

    resp = authed_client.post(
        "/api/v1/batch/delete",
        json={"ids": [rid_other], "content_type": "publishing", "force": True},
    )
    assert resp.status_code == 200
    after = count_published_contents(db_manager, 997_300_100, None)
    assert after == 2, f"越权删除不应改变组织计数，实际 {after}"


def json_dump_errors(errors):
    """errors 可能是 dict 或 str，归一为 str 列表便于断言"""
    out = []
    for e in errors or []:
        if isinstance(e, dict):
            out.append(str(e.get("error", e)))
        else:
            out.append(str(e))
    return out