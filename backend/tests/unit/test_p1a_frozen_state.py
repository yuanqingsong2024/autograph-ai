#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a 冻结态（PLAN_FREEZED）集成测试（PM 决策 17 §落点）

决策 17 要求：
>「P1a 收口门禁增加：冻结态可达性（存在真实 raise 路径 + 集成用例断言 PLAN_FREEZED 403）；
>  禁止 `PLAN_FROZEN` 拼写残留」

冻结态语义（PM 决策 B1/B2 + 架构文档）：
- 降级后存量超限（usage > limit）→ 403 PLAN_FREEZED，冻结**新增**
- usage == limit → 普通资源超限（PLAN_LIMIT_EXCEEDED 403），**不是**冻结
- 「可缩不可扩」：缩到限额内解冻；扩（新增）在冻结态下被拒

被测接口（backend/services/resource_quota.py）：
    check_and_raise(db, feature, user_id, org_id=None, delta=1) -> None（超限抛错）
    冻结分支：check_and_raise 内 `elif usage > limit: raise PlanFrozenError(...)`

种子数据 id 段声明（测试卫生门禁 [3] 要求）：
- 本文件使用独占 id 段 **998_300_001 起**（模块级计数器生成，进程内单调递增），
  全仓 grep 确认无其他文件占用 998 段（800/900/999 已被他文件使用，故避开）。
- ⚠️ 独占前提：id 来自本文件 _ORG_SEQ（独占段），不得复用共享 id（如 1/2）；
  独占性是 _insert_organization 的 upsert 不会改写他人行、以及种子不互相碰撞的硬前提。
- 不使用时间戳/随机数生成 id（门禁 [1] 项）。
- teardown 自证已删（门禁防残留）。
"""

import itertools as _itertools

import pytest

from backend.core.database_config import db_manager
from backend.services.resource_quota import (
    PlanFrozenError,
    PlanLimitExceededError,
    check_and_raise,
)

#: 冻结态测试独占 id 段（998_300_001 起）。全仓唯一，不与任何其他测试文件重叠。
_ORG_SEQ = _itertools.count(1)
_ORG_BASE = 998_300_000
_IMP_FEATURE_CN = "网站"


def _next_org_id():
    return _ORG_BASE + next(_ORG_SEQ)


@pytest.fixture
def org_id():
    return _next_org_id()


def _insert_organization(org_id, plan):
    """真幂等 upsert：id 由 _ORG_SEQ 独占、本用例私有，
    因此 DO UPDATE SET plan/name 改写的一定是自己建的行，不会污染他人数据。"""
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan, name=excluded.name",
        [org_id, f"frozen-org-{org_id}", plan],
    )


def _seed_websites(org_id, count):
    for i in range(count):
        db_manager.execute_update(
            "INSERT INTO brand_profiles (user_id, organization_id, name, status) "
            "VALUES (?, ?, ?, 'active')",
            [1, org_id, f"fz-{org_id}-{i}"],
        )


def _count_active_websites(org_id):
    rows = db_manager.execute_query(
        "SELECT COUNT(*) AS c FROM brand_profiles "
        "WHERE organization_id = ? AND status = 'active'",
        [org_id],
    )
    return int(rows[0]["c"]) if rows else 0


def _cleanup_org(org_id):
    db_manager.execute_update(
        "DELETE FROM brand_profiles WHERE organization_id = ?", [org_id]
    )
    db_manager.execute_update("DELETE FROM organizations WHERE id = ?", [org_id])
    # teardown 自证已清干净：残留即刻暴露
    rows = db_manager.execute_query(
        "SELECT COUNT(*) AS c FROM brand_profiles WHERE organization_id = ?", [org_id]
    )
    if rows and int(rows[0]["c"]) > 0:
        pytest.fail(f"teardown 未清干净：brand_profiles 残留 organization_id={org_id}")


@pytest.fixture(autouse=True)
def _setup_cleanup(org_id):
    yield
    _cleanup_org(org_id)


def _assert_frozen(exc_info):
    """冻结态断言（PM 决策 17）：PLAN_FREEZED + 403 + 中文文案 + details。"""
    exc = exc_info.value
    import re as _re

    # 错误码必须是 PLAN_FREEZED（不是 PLAN_FROZEN，也不是 PLAN_LIMIT_EXCEEDED）
    assert exc.code == "PLAN_FREEZED", f"code 应为 PLAN_FREEZED，实际 {exc.code!r}"
    assert exc.status_code == 403, f"冻结态应 403，实际 {exc.status_code}"
    # 中文文案层必须是中文套餐名；details 层则必须保留机器码（§24 两层语义）
    msg = str(exc.message)
    assert "免费版" in msg, f"message 层应含中文套餐名「免费版」，实际 {msg!r}"
    assert "free" not in msg, f"message 层不得泄漏机器码 free，实际 {msg!r}"
    assert _re.search(r"已降级至.+超出上限", msg), f"message 应含\"超出上限\"，实际 {msg!r}"
    assert _re.search(r"冻结", msg), f"message 应含\"冻结\"，实际 {msg!r}"
    # 结构化字段（§24：异常对象 details.plan/plan_id = 机器码；响应体 data.plan 才转中文）
    d = exc.details or {}
    assert d.get("quota_type") == "website", f"quota_type 应为 website（英文 machine code），实际 {d.get('quota_type')!r}"
    assert d.get("plan") == "free", f"异常层 details.plan 应为机器码 free（§24），实际 {d.get('plan')!r}"
    assert "免费版" not in str(d.get("plan")), f"details.plan 不得为中文名，实际 {d.get('plan')!r}"
    assert d.get("plan_id") == "free", f"plan_id 应为 free，实际 {d.get('plan_id')!r}"


def test_downgrade_over_limit_raises_frozen(org_id):
    """用例 1（核心）：降级后存量超限 → 冻结态。
    构造：pro（上限 5 个网站）+ 5 个 active → 降级 free（上限 1）→ usage=5 > limit=1 → 冻结。
    """
    _insert_organization(org_id, "pro")
    _seed_websites(org_id, 5)
    assert _count_active_websites(org_id) == 5

    # 降级：pro → free（upsert 改写 plan）
    _insert_organization(org_id, "free")

    with pytest.raises(PlanFrozenError) as ei:
        check_and_raise(db_manager, "website", 1, org_id, delta=1)
    _assert_frozen(ei)
    # 冻结分支应给出正确 usage/limit
    assert ei.value.details["limit"] == 1
    assert ei.value.details["current"] == 5


def test_usage_equal_limit_is_normal_exceed_not_frozen(org_id):
    """用例 2（边界钉死）：存量 == 上限 → 普通资源超限（PLAN_LIMIT_EXCEEDED），**不是**冻结。
    构造：free（上限 1）+ 1 个 active（usage=1 == limit=1）→ 新增 delta=1 → usage+1=2 > 1 → 普通超限。
    """
    _insert_organization(org_id, "free")
    _seed_websites(org_id, 1)
    assert _count_active_websites(org_id) == 1

    with pytest.raises(PlanLimitExceededError) as ei:
        check_and_raise(db_manager, "website", 1, org_id, delta=1)
    exc = ei.value
    assert exc.code == "PLAN_LIMIT_EXCEEDED", (
        f"usage==limit 时应为 PLAN_LIMIT_EXCEEDED（非冻结），实际 {exc.code!r}"
    )
    assert exc.status_code == 403
    assert exc.code != "PLAN_FREEZED"


def test_upgrade_releases_frozen(org_id):
    """用例 3：冻结态组织升级回高套餐 → 放行（不再抛冻结错）。
    构造：pro(5) + 5 active → 降级 free(1) = 冻结 → 升级 agency(20) → delta=1 放行。
    """
    _insert_organization(org_id, "pro")
    _seed_websites(org_id, 5)
    _insert_organization(org_id, "free")  # 触发冻结态

    with pytest.raises(PlanFrozenError):
        check_and_raise(db_manager, "website", 1, org_id, delta=1)

    # 升级回 agency（上限 20，足够）→ 新增放行，不抛错
    _insert_organization(org_id, "agency")
    check_and_raise(db_manager, "website", 1, org_id, delta=1)  # 不应抛异常


def test_shrink_allows_delete_but_add_frozen(org_id):
    """用例 4（可缩不可扩）：冻结态下删除存量 → 缩到限额内放行；新增 → 冻结。"""
    _insert_organization(org_id, "free")
    _seed_websites(org_id, 3)
    assert _count_active_websites(org_id) == 3

    # 冻结态：新增被拒（usage=3 > limit=1）
    with pytest.raises(PlanFrozenError) as ei:
        check_and_raise(db_manager, "website", 1, org_id, delta=1)
    _assert_frozen(ei)

    # 缩到限额内（删 2 个 → usage=1 == limit=1）→ 状态检查放行（不抛冻结错）
    for _ in range(2):
        db_manager.execute_update(
            "UPDATE brand_profiles SET status='archived' WHERE id IN ("
            "SELECT id FROM brand_profiles WHERE organization_id = ? AND status='active' LIMIT 1)",
            [org_id],
        )
    assert _count_active_websites(org_id) == 1
    check_and_raise(db_manager, "website", 1, org_id, delta=0)  # 状态检查放行

    # 缩到限额内后新增：普通超限或冻结取决于 usage 与 limit 关系——
    # usage=1 == limit=1 时新增 delta=1 → usage+1=2 > 1 → 普通超限（非冻结）
    with pytest.raises(PlanLimitExceededError):
        check_and_raise(db_manager, "website", 1, org_id, delta=1)


def test_frozen_message_machine_code_never_leaks():
    """锁测试（@orchestrator §71 派单）：@backend 9ec767f5 修复零防护 → 补三层断言。

    ⚠️ 必须直接传机器码 `plan="pro"`（生产路径当前传中文名，「线上不漏」但无测试守住；
    本用例是唯一能暴露脆弱点的入参——若 `_cn_plan_name("pro")` 转换被改回透传，
    `err.message` 会出现机器码 "pro" → 本用例转红）。

    §24 两层语义（异常对象层）：
    - message 层 = 中文套餐名（免费版/专业版/代理版/企业版）
    - details 层 = 机器码（free/pro/agency/enterprise）
    """
    from backend.services.resource_quota import PlanFrozenError

    # ① 机器码入参：message 层必须转中文名，机器码不得漏出
    err = PlanFrozenError(
        quota_type="website", limit=5, current=6, plan="pro", plan_id="pro"
    )
    msg = str(err.message)
    assert "专业版" in msg, f"message 应为中文套餐名「专业版」，实际 {msg!r}"
    assert "pro" not in msg, f"message 不得出现机器码 plan，实际 {msg!r}"
    # ② details 层 = 机器码（两层语义分离）
    d = err.details or {}
    assert d.get("plan") == "pro", f"details.plan 应为机器码 pro，实际 {d!r}"
    assert d.get("plan_id") == "pro", f"details.plan_id 应为机器码 pro，实际 {d!r}"
    # ③ 兜底：中文名幂等（传中文名时 message 正常，不出现双层嵌套/机器码重复）
    err2 = PlanFrozenError(
        quota_type="website", limit=5, current=6, plan="免费版", plan_id="free"
    )
    msg2 = str(err2.message)
    assert "免费版" in msg2, f"中文名入参 message 应含「免费版」，实际 {msg2!r}"
    assert "free" not in msg2, f"message 不得出现机器码 plan_id，实际 {msg2!r}"


def test_check_and_raise_frozen_passes_machine_code_plan(org_id):
    """锁测试 A（@orchestrator 派单）：check_and_raise 冻结分支真实路径传参 = 机器码。

    ⚠️ 防回归点：`backend/services/resource_quota.py:699` `raise PlanFrozenError(plan=plan_id)`
    —— 若被改回 `plan=cn_plan`（中文名），spy 捕获到 plan="免费版" → 本条转红。
    （message 层中文名由 PlanFrozenError 内部 _cn_plan_name 转换，details 层必须机器码）
    """
    import backend.services.resource_quota as _rq

    captured = {}

    class _SpyPlanFrozenError(PlanFrozenError):
        def __init__(self, **kwargs):
            captured.update(kwargs)
            super().__init__(**kwargs)

    _rq.PlanFrozenError = _SpyPlanFrozenError
    try:
        # 与 test_downgrade_over_limit_raises_frozen 同构：pro(5) → free(1) 降级冻结
        _insert_organization(org_id, "pro")
        _seed_websites(org_id, 5)
        _insert_organization(org_id, "free")
        with pytest.raises(PlanFrozenError):
            check_and_raise(db_manager, "website", 1, org_id, delta=1)
    finally:
        _rq.PlanFrozenError = PlanFrozenError
        _cleanup_org(org_id)

    # ⭐ 关键：check_and_raise 传给 PlanFrozenError 的 plan 必须是机器码（plan_id=free）
    assert captured.get("plan") == "free", (
        f"check_and_raise 冻结分支应传机器码 plan='free'（§24；改回 cn_plan=中文名会破坏两层语义），"
        f"实际 {captured.get('plan')!r}"
    )
    assert captured.get("plan_id") == "free", (
        f"plan_id 应传 free，实际 {captured.get('plan_id')!r}"
    )