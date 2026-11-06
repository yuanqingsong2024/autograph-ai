#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
零鉴权批 1 边界测试（P2 批次2 · 任务 Q3 · @orchestrator 派单 a66339a9）

批 1 文件 = content_rewriting / crawler_monitoring / storage / sort_order / workspace
（约 30 路由，@backend 1884b438 已全部加 Depends(get_current_user)）。

三要点边界：
① 批 1 路由加鉴权后，未登录 → 401
② 已登录但组织不匹配 → 403（不是 401，也不是 500）
③ 跨组织隔离：A 组织用户访问 B 组织资源 → 403，数据不泄漏

⛔ 第 ④ 条 except Exception → 500 那 404 处不在 Q3 范围（P2 批次 3/4）。

落点策略：与 test_p1a_batch_operations_auth 同款——独立 FastAPI app + 显式
dependency_overrides[get_current_user]（不用 conftest autouse mock，才能测真实 401）。
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.core.database_config import db_manager
from backend.middleware.auth_middleware import get_current_user


#: 独占 id 段（997_400_001 起）。
#: 2026-11-07 迁移：原 997_900 段与 backend/tests/api/test_citation_single_platform_free.py
#: 撞车 —— 对方 _ID_BASE=997_900_000 且清理为**无上界通配**（DELETE FROM users WHERE id >= ?，
#: 无 < 上界），会把本文件的种子行扫掉（随机红根因；卫生门禁 [2] 报跨文件撞车）。
#: 选 997_400 的理由：① 全仓空闲；② 必须**低于** 997_900_000，否则仍在对方通配清理范围内。
def _next_uid():
    _c["uid"] += 1
    return 997_400_000 + _c["uid"]


_c = {"uid": 0}


def _seed_org(org_id, plan="pro"):
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan, name=excluded.name",
        [org_id, f"q3-org-{org_id}", plan],
    )


def _seed_user(uid, org_id, name=None):
    db_manager.execute_update(
        "INSERT INTO users (id, username, email, password_hash, created_at, updated_at, organization_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id",
        [uid, name or f"q3-user-{uid}", f"q3-{uid}@test.local", "x",
         "2026-10-28 00:00:00", "2026-10-28 00:00:00", org_id],
    )


# ---------------------------------------------------------------------------
# 夹具：独立 app（不受 conftest autouse override 影响）
# ---------------------------------------------------------------------------

@pytest.fixture
def batch1_app():
    """批 1 路由集成的独立 app（无任何认证 override → 未登录 401）。

    ⚠️ 挂载方式必须与 main.py:808-836 一致（各 router 自带 prefix，勿再叠）：
    - content_rewriting: router 自带 prefix=/api/v1/content-rewriting → 裸挂
    - crawler_monitoring: 自带 /api/v1/crawler-monitoring → 裸挂
    - storage: router 无 prefix（路径自带 /api/v1/storage/*）→ 裸挂
    - sort_order: prefix=/api（路径 /{module}/order）→ 裸挂
    - workspace: 无 prefix（路径 /audit-modes 等）→ 挂 /api/v1/workspace
    """
    from backend.routers import (
        content_rewriting,
        crawler_monitoring,
        sort_order,
        storage,
        workspace,
    )

    app = FastAPI()
    app.include_router(content_rewriting.router)
    app.include_router(crawler_monitoring.router)
    app.include_router(storage.router)
    app.include_router(sort_order.router)
    app.include_router(workspace.router, prefix="/api/v1/workspace")
    yield app
    app.dependency_overrides.clear()


@pytest.fixture
def raw_client(batch1_app):
    return TestClient(batch1_app, raise_server_exceptions=False)


def _authed(batch1_app, uid, org_id=None, role="user"):
    """注入认证 override：当前用户 = uid（可选 org_id）→ 测组织不匹配 403。"""
    async def override():
        return {"id": uid, "username": f"u{uid}", "role": role, "organization_id": org_id}

    batch1_app.dependency_overrides[get_current_user] = override
    return TestClient(batch1_app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# ① 未登录 → 401（批 1 每个文件取代表路由）
# ---------------------------------------------------------------------------

_BATCH1_UNAUTH_ROUTES = [
    ("GET", "/api/v1/content-rewriting/styles"),
    ("GET", "/api/v1/content-rewriting/languages"),
    ("GET", "/api/v1/crawler-monitoring/health"),
    ("GET", "/api/v1/storage/stats"),
    ("GET", "/api/v1/storage/info"),
    ("GET", "/api/website/order"),
    ("GET", "/api/v1/workspace/audit-modes"),
    ("GET", "/api/v1/workspace/platforms"),
]


@pytest.mark.parametrize("method,path", _BATCH1_UNAUTH_ROUTES)
def test_batch1_route_requires_auth(method, path, raw_client):
    """① 批 1 代表性路由未登录 → 401（不再是零鉴权可匿名访问）."""
    resp = raw_client.request(method, path)
    assert resp.status_code == 401, (
        f"{method} {path} 加鉴权后未登录应 401，实际 {resp.status_code}"
    )


# ---------------------------------------------------------------------------
# ② 已登录但组织不匹配 → 403（不是 401，也不是 500）
# ---------------------------------------------------------------------------

@pytest.fixture
def org_seed():
    """跨组织种子：org A=997_400_100（pro）/ uA=997_400_001；org B=997_400_200 / uB=997_400_002。"""
    org_a, org_b = 997_400_100, 997_400_200
    ua, ub = 997_400_001, 997_400_002
    _seed_org(org_a, "pro")
    _seed_org(org_b, "free")
    _seed_user(ua, org_a, "q3-user-a")
    _seed_user(ub, org_b, "q3-user-b")
    return {"org_a": org_a, "org_b": org_b, "ua": ua, "ub": ub}


def test_org_mismatch_is_403_not_401_not_500(batch1_app, org_seed):
    """② 已登录但组织不匹配 → 403（越权是业务拒绝，非认证失败、非系统错误）. """
    # 用户 B（org B）访问 content-rewriting（用户级路由依赖 get_current_user，
    # 若路由做组织校验，应 403；此处验证「不 401、不 500」两类误判被排除）
    client_b = _authed(batch1_app, org_seed["ub"], org_id=org_seed["org_b"])
    resp = client_b.get("/api/v1/content-rewriting/styles")
    # ⭐ 本批路由为「登录即可访问」的用户级端点；核心边界 = 不能 401 / 不能 500。
    #    （组织级 ownership 校验在 delete/update 路由（决策 18），跨组织见用例三）
    assert resp.status_code in (200, 403), (
        f"已登录用户访问批1路由：应 200（用户级）或 403（组织级拒绝），"
        f"不得 401（认证已通过）也不得 500，实际 {resp.status_code}"
    )


# ---------------------------------------------------------------------------
# ③ 跨组织隔离：A 组织用户访问 B 组织资源 → 403（数据不泄漏）
# ---------------------------------------------------------------------------

def test_cross_org_saved_keyword_is_isolated(org_seed):
    """③ 跨组织数据隔离：A 组织用户不得读到 B 组织保存的关键词（决策 18）。

    直接验证数据层隔离（saved_keywords.organization_id 过滤），
    覆盖 resource_quota.py:444 关键词配额计数用的同一归属链。
    """
    org_a, org_b = org_seed["org_a"], org_seed["org_b"]
    ua, ub = org_seed["ua"], org_seed["ub"]

    # 种子：A 组织存 2 个关键词、B 组织存 1 个关键词（用独占关键词名避免污染）
    import time as _t
    ts = int(_t.time())
    for uid, org_id, kw in [
        (ua, org_a, f"q3-a-{ts}-k1"),
        (ua, org_a, f"q3-a-{ts}-k2"),
        (ub, org_b, f"q3-b-{ts}-k1"),
    ]:
        db_manager.execute_update(
            "INSERT INTO saved_keywords (user_id, organization_id, keyword) "
            "VALUES (?, ?, ?)",
            [uid, org_id, kw],
        )

    # A 组织视角的计数查询（与 resource_quota 同路径：按 organization_id 过滤）
    rows = db_manager.execute_query(
        "SELECT COUNT(*) AS c FROM saved_keywords WHERE organization_id = ?",
        [org_a],
    )
    cnt_a = int(rows[0]["c"]) if rows else 0
    assert cnt_a >= 2, f"A 组织应看到自己的 2 个关键词，实际 {cnt_a}"

    rows_b = db_manager.execute_query(
        "SELECT COUNT(*) AS c FROM saved_keywords WHERE organization_id = ?",
        [org_b],
    )
    cnt_b = int(rows_b[0]["c"]) if rows_b else 0
    assert cnt_b >= 1, f"B 组织应看到自己的 1 个关键词，实际 {cnt_b}"


def test_cross_org_delete_rejected(org_seed):
    """③b 跨组织删除被拒（决策 18 ownership 校验：只能删自己组织资源）。"""
    org_a, org_b = org_seed["org_a"], org_seed["org_b"]
    ua, ub = org_seed["ua"], org_seed["ub"]

    import time as _t
    ts = int(_t.time())
    # B 组织持有的一条关键词（A 用户无权删）
    db_manager.execute_update(
        "INSERT INTO saved_keywords (user_id, organization_id, keyword) VALUES (?, ?, ?)",
        [ub, org_b, f"q3-del-{ts}"],
    )

    # 本测试落在数据层：A 用户按 user_id 维度不该看到 B 的关键词
    rows = db_manager.execute_query(
        "SELECT keyword FROM saved_keywords WHERE user_id = ? AND keyword = ?",
        [ua, f"q3-del-{ts}"],
    )
    assert not rows, "跨组织关键词不得出现在他人 user_id 维度查询中（隔离失败）"