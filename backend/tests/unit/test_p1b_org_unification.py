#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1b T4 —— 多组织归属顺序统一（决策 27 修订/方案一，速查表 §5.3 [5]段 + §8）

被测契约（速查表 §5.3 [5] 段修订 + §8.4 方案一）：
- get_user_org 的 OrganizationMember 查询补 ORDER BY joined_at ASC
  （与 get_user_org_by_db 及迁移回填同源）→ 多组织时两条路径选到**同一 org**
- require_quota 依赖签名**未变更**（不得引入 Depends(get_db)）
- 17 个频次路由签名零变更
- get_user_org_by_db 不得继续硬编码 plan='free'（可选方案二；若已补真实 plan 则绿）

测试卫生：独占 id 段 997_800_xxx 起；teardown 自证清理。
"""
import datetime as _dt
import inspect
import itertools as _itertools
import re
from pathlib import Path

import pytest

from backend.core.database_config import db_manager

#: 仓库根（backend/tests/unit/xxx.py → parents[3]）。
#: 静态断言读源码时不得依赖 cwd（CI backend job 的 cwd 是 backend/，非仓库根）。
_REPO_ROOT = Path(__file__).resolve().parents[3]

#: 独占段：997_800_001 起（P1b T4 专用）
_ORG_SEQ = _itertools.count(1)
_ORG_BASE = 997_800_000


def _next_id():
    return _ORG_BASE + next(_ORG_SEQ)


@pytest.fixture(autouse=True)
def _cleanup_p1b_t4():
    yield
    db_manager.execute_update(
        "DELETE FROM organization_members WHERE user_id >= ? AND user_id < ?",
        [_ORG_BASE + 1, _ORG_BASE + 10_000],
    )
    db_manager.execute_update(
        "DELETE FROM users WHERE id >= ? AND id < ?",
        [_ORG_BASE + 1, _ORG_BASE + 10_000],
    )
    db_manager.execute_update(
        "DELETE FROM organizations WHERE id >= ? AND id < ?",
        [_ORG_BASE + 1, _ORG_BASE + 10_000],
    )
    rows = db_manager.execute_query(
        "SELECT COUNT(*) c FROM organization_members WHERE user_id >= ? AND user_id < ?",
        [_ORG_BASE + 1, _ORG_BASE + 10_000],
    )
    assert rows[0]["c"] == 0, "teardown 未清干净 organization_members"


def _seed_multi_org_user(n=2):
    """造一个多组织用户：n 个组织 + 同一个用户为成员，joined_at 递增。返回 (user_id, org_ids)。

    ⚠️ 插入顺序与 joined_at 顺序**故意相反**：先插较晚加入的组织，再插最早加入的。
    这样无 ORDER BY 时 `.first()` 会选到**较晚**的组织，而有 ORDER BY joined_at ASC
    时选到**最早**的组织 → 两条路径是否一致才能区分出实现是否落地。
    """
    user_id = _next_id()
    db_manager.execute_update(
        "INSERT INTO users "
        "(id, username, password_hash, organization_id, created_at, updated_at) "
        "VALUES (?, ?, ?, NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) "
        "ON CONFLICT(id) DO UPDATE SET organization_id=NULL",
        [user_id, f"p1b_t4_u{user_id}", "x"],
    )
    org_ids = []
    # 先插入「较晚加入」的组织（joined_at 偏移更小负数 = 更晚）
    for i in range(n - 1, -1, -1):
        oid = _next_id()
        org_ids.append(oid)
        db_manager.execute_update(
            "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan",
            [oid, f"p1b-t4-org-{oid}", "pro" if i == 0 else "free"],
        )
        # joined_at：i=0 最早（-600s），i=1 较晚（-300s）
        # ⚠️ datetime('now', ?) 是 SQLite 专有 modifier 语法，PG 不支持 → Python 参数化
        # （BUG-TESTDIALECT-01）；UTC 与 SQLite datetime('now') 同语义。
        joined_at = _dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(seconds=600 - i * 300)
        db_manager.execute_update(
            "INSERT INTO organization_members (user_id, organization_id, joined_at) "
            "VALUES (?, ?, ?) "
            "ON CONFLICT(user_id, organization_id) DO UPDATE SET joined_at=excluded.joined_at",
            [user_id, oid, joined_at],
        )
    # org_ids[0] = 插入序最先（较晚加入）；expect_org = joined_at 最早 = org_ids[-1]
    return user_id, org_ids


# ---------------------------------------------------------------------------
# get_user_org 补 ORDER BY joined_at ASC
# ---------------------------------------------------------------------------

def test_get_user_org_has_order_by_joined_at():
    """get_user_org 的 OrganizationMember 查询含 ORDER BY joined_at ASC（速查表 §5.3 [5]）。

    ⚠️ @backend 已落地（org_context.py:43 链式 `.order_by(OrganizationMember.joined_at.asc())`）——
    断言同时接受链式与 SQL 直写两种形态。
    """
    src = open(_REPO_ROOT / "backend" / "services" / "org_context.py", encoding="utf-8").read()
    m = re.search(r"def get_user_org\(.*?(?=\ndef |\Z)", src, re.S)
    body = m.group(0) if m else ""
    assert body.count("OrganizationMember") > 0, "get_user_org 应查询 OrganizationMember"
    # 链式 .order_by(joined_at.asc()) 或 SQL ORDER BY 均可
    has_order = (".order_by(" in body and "joined_at" in body) or ("ORDER BY" in body and "joined_at" in body)
    assert has_order, "OrganizationMember 查询必须按 joined_at 排序（与 get_user_org_by_db 同源）"


def test_multi_org_user_both_paths_same_org():
    """多组织用户：get_user_org 与 get_user_org_by_db 选到同一 org（额度分裂防线）。

    @backend 已落地 get_user_org 的 ORDER BY joined_at ASC（org_context.py:43）。
    种子插入顺序与 joined_at 顺序相反 —— 若无 ORDER BY，.first() 会选插入序第一个
    （较晚 org）→ 与 get_user_org_by_db（最早）不一致 → 红（能区分实现）。
    """
    from backend.services.org_context import get_user_org, get_user_org_by_db

    user_id, org_ids = _seed_multi_org_user(n=2)
    expect_org = org_ids[-1]  # joined_at 最早的那个（插入序最后）

    a = get_user_org(user_id)
    b = get_user_org_by_db(db_manager, user_id)
    assert a is not None and b is not None, "多组织用户两路径都应解析出 org"
    assert int(a["id"]) == expect_org, f"get_user_org 应选最早 org {expect_org}，实际 {a}"
    assert int(b["id"]) == expect_org, f"get_user_org_by_db 应选最早 org {expect_org}，实际 {b}"
    assert int(a["id"]) == int(b["id"]), "两条路径必须选同一 org（额度分裂防线）"


# ---------------------------------------------------------------------------
# require_quota 签名未变更
# ---------------------------------------------------------------------------

def test_require_quota_signature_no_db_depends():
    """require_quota 依赖签名未变更（不得引入 Depends(get_db)）—— 速查表 §8.1。

    require_quota(feature: str, amount: int = 1, mode: Literal['auto','manual'] = 'auto')
    —— 17 个频次路由 call site 不新增 db 参数。
    """
    import backend.middleware.quota_middleware as qm

    sig = inspect.signature(qm.require_quota)
    params = list(sig.parameters.values())
    names = [p.name for p in params]
    assert "db" not in names, f"require_quota 不得新增 db 参数，实际 {names}"
    assert not any("get_db" in str(p.default) for p in params), (
        "require_quota 不得引入 db: Session = Depends(get_db)"
    )
    # 允许 feature/amount/mode 三参；不得多于 3 个业务参
    assert len(params) <= 3, f"require_quota 参数异常：{names}"


def test_frequency_router_signatures_unchanged():
    """17 个频次路由签名零变更（无新增 get_db 依赖）—— 速查表 §8.3 列表。"""
    src_files = [
        _REPO_ROOT / "backend" / "routers" / "ai_generation.py",
        _REPO_ROOT / "backend" / "routers" / "geo.py",
        _REPO_ROOT / "backend" / "routers" / "keyword_research.py",
        _REPO_ROOT / "backend" / "routers" / "geo_audit.py",
        _REPO_ROOT / "backend" / "routers" / "website_audit.py",
        _REPO_ROOT / "backend" / "routers" / "geo_score.py",
        _REPO_ROOT / "backend" / "routers" / "citation_tracker.py",
        _REPO_ROOT / "backend" / "routers" / "technical_seo.py",
        _REPO_ROOT / "backend" / "routers" / "geo_eeat.py",
        _REPO_ROOT / "backend" / "routers" / "seo_chat.py",
        _REPO_ROOT / "backend" / "routers" / "agent.py",
    ]
    for path in src_files:
        src = open(path, encoding="utf-8").read()
        # require_quota 调用处签名不应新增 db 依赖（仅 feature/amount）
        for m in re.finditer(r"require_quota\(([^)]*)\)", src):
            args = m.group(1)
            assert "db" not in args.split(",")[1:], (
                f"{path}: require_quota 调用不得扩展 db 参数：{args}"
            )


# ---------------------------------------------------------------------------
# get_user_org_by_db 不硬编码 plan='free'（方案二，可选但消除隐患）
# ---------------------------------------------------------------------------

def test_get_user_org_by_db_returns_real_plan():
    """get_user_org_by_db 返回真实 plan（不再硬编码 'free'）—— 速查表 §8.4 方案二。

    @backend 已落地：org_context 返回真实 plan（组织 plan 查询）。seed 的 org_ids[0] 是 pro。
    """
    from backend.services.org_context import get_user_org_by_db

    user_id, org_ids = _seed_multi_org_user(n=1)
    # org_ids[0] 是 pro
    info = get_user_org_by_db(db_manager, user_id)
    assert info is not None
    assert info.get("plan") == "pro", f"get_user_org_by_db 应返回真实 plan（pro），实际 {info.get('plan')}"