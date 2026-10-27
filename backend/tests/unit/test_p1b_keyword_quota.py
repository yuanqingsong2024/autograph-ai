#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1b T3 —— 关键词维度（最容易被绕过的一处，速查表 §6 + §11）

被测契约（P1b-权威口径速查表.md §6 关键词维度 + §11 静默失败陷阱）：
- SavedKeyword 补 organization_id 列 + 索引（p1b_saved_keywords_org_v1 迁移）
- 统计口径按 organization_id（组织级，决策 18 口径）；user_id 仅审计字段
- free 组织限额 5（max_keywords）；pro=50；agency=200（⚠️ 不是 keyword_expand 的 -1）
- 第 6 个被拦截：403 + PLAN_LIMIT_EXCEEDED + 中文文案「最多支持 5 个关键词，当前已有 5 个」
  （⚠️ 速查表 §12 更正：关键词 = 存量追踪个数 = **资源总量型**，非频次型 429）
- 删除立即释放额度（物理删除）
- 归属链：写 org_context.get_user_org_by_db 同源 SQL 逻辑的 Session 兼容解析；
  有组织用户解析结果**不得为 None**（§11：Session 调 get_user_org_by_db 恒 None = 静默失败）
- 解析失败必须抛错或 ERROR 级日志（禁 except→None 静默降级）
- 跨组织隔离：组织 B 用户看不到组织 A 的关键词
- 存量数据回填：无法归属的留 NULL，不瞎猜

测试卫生：独占 id 段 997_700_xxx 起；teardown 自证清理。
@backend 实现未落地 → xfail(strict=False)，落地后转绿。
"""
import itertools as _itertools

import pytest

from backend.core.database_config import db_manager
from backend.core.database import SessionLocal

#: 独占段：997_700_001 起（P1b T3 专用；与 T1 997_500、T2 997_600 均区隔）
_ORG_SEQ = _itertools.count(1)
_ORG_BASE = 997_700_000


def _next_org_id():
    return _ORG_BASE + next(_ORG_SEQ)


@pytest.fixture(autouse=True)
def _cleanup_p1b_t3():
    """teardown 自证已删：清理本文件独占段的全部种子行。"""
    yield
    db_manager.execute_update(
        "DELETE FROM saved_keywords WHERE user_id >= ? AND user_id < ?",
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
        "SELECT COUNT(*) c FROM saved_keywords WHERE user_id >= ? AND user_id < ?",
        [_ORG_BASE + 1, _ORG_BASE + 10_000],
    )
    assert rows[0]["c"] == 0, "teardown 未清干净 saved_keywords，会污染后续用例"


def _seed_org_and_users(org_plan="free", n_users=2):
    """种子：一个组织 + n 个用户（同组织），返回 (org_id, user_ids)。"""
    org_id = _next_org_id()
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan",
        [org_id, f"p1b-t3-org-{org_id}", org_plan],
    )
    user_ids = []
    for i in range(n_users):
        uid = _next_org_id()  # 独占段内递增，与 org 不冲突
        user_ids.append(uid)
        db_manager.execute_update(
            "INSERT INTO users "
            "(id, username, password_hash, organization_id, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, datetime('now'), datetime('now')) "
            "ON CONFLICT(id) DO UPDATE SET organization_id=excluded.organization_id",
            [uid, f"p1b_t3_u{uid}", "x", org_id],
        )
    return org_id, user_ids


# ---------------------------------------------------------------------------
# 模型 / 迁移
# ---------------------------------------------------------------------------

def test_saved_keyword_has_organization_id_column():
    """SavedKeyword 模型含 organization_id 列 + 索引。"""
    from backend.models.db_models import SavedKeyword

    cols = {c.name for c in SavedKeyword.__table__.columns}
    assert "organization_id" in cols, f"SavedKeyword 缺 organization_id 列，现有：{sorted(cols)}"
    idxs = {i.name for i in SavedKeyword.__table__.indexes}
    assert any("organization" in i for i in idxs), f"缺 organization_id 索引，现有：{sorted(idxs)}"


@pytest.mark.xfail(reason="P1b T3 未落地：saved_keywords 表无 organization_id 列", strict=False)
def test_saved_keywords_table_has_org_column():
    """隔离库中 saved_keywords 表含 organization_id 列（迁移 p1b_saved_keywords_org_v1）。"""
    rows = db_manager.execute_query("PRAGMA table_info(saved_keywords)")
    cols = {r["name"] for r in rows}
    assert "organization_id" in cols, f"表缺 organization_id，现有：{sorted(cols)}"


# ---------------------------------------------------------------------------
# 组织级计数（2 人各 3 个 → 组织总量 6，不是每人各算 3）
# ---------------------------------------------------------------------------

@pytest.mark.xfail(reason="P1b T3 未落地：_get_tracked_keywords 仍按 user_id 过滤", strict=False)
def test_org_level_count_two_members_three_each():
    """同一组织 2 成员各存 3 个关键词 → 组织总量 6（组织级口径，非每人 3）。"""
    from backend.routers.seo_keywords import _get_tracked_keywords

    org_id, user_ids = _seed_org_and_users(org_plan="free", n_users=2)
    session = SessionLocal()
    try:
        from backend.models.db_models import SavedKeyword
        for uid in user_ids:
            for k in range(3):
                session.add(SavedKeyword(user_id=uid, organization_id=org_id, keyword=f"kw-{uid}-{k}", tags="[]"))
        session.commit()

        # 组织级统计：任一成员查到的都是组织总量（6）
        data = None
        for uid in user_ids:
            d = __import__("asyncio").run(_get_tracked_keywords(uid, session))
            if data is None:
                data = d
            assert len(d["keywords"]) == 6, f"组织级统计应为 6（2人×3），实际 {len(d['keywords'])}"
    finally:
        session.close()


# ---------------------------------------------------------------------------
# 第 6 个被中文拦截（free=5）
# ---------------------------------------------------------------------------

@pytest.mark.xfail(reason="P1b T3 未落地：POST /seo/keywords/track 无额度校验", strict=False)
def test_free_sixth_keyword_rejected_403_limit_exceeded():
    """free 组织存满 5 个后第 6 个被拦截：403 + PLAN_LIMIT_EXCEEDED + 中文文案（资源总量型）。

    ⚠️ 指挥官自我更正（速查表 §12）：关键词限额 = 存量追踪个数 → **资源总量型**，
    与 website/seat 同类 → 403 PLAN_LIMIT_EXCEEDED（❌ 不是 429 QUOTA_EXCEEDED）。
    文案：您的{套餐名}最多支持{N}个{资源}，当前已有{M}个。升级套餐可解锁更多。
    """
    from backend.services.resource_quota import check_and_raise
    from backend.routers.seo_keywords import _add_tracked_keyword

    org_id, user_ids = _seed_org_and_users(org_plan="free", n_users=1)
    session = SessionLocal()
    try:
        import asyncio
        # 存满 5 个（每次先过额度校验再写入）
        for i in range(5):
            check_and_raise(db_manager, "keyword", user_ids[0], org_id=org_id)
            r = asyncio.run(_add_tracked_keyword(f"kw-{org_id}-{i}", user_ids[0], session))
            assert r["id"], "关键词应已写入"

        # 第 6 个 → 403 PLAN_LIMIT_EXCEEDED（非 429 / 非 500）
        from backend.services.resource_quota import PlanLimitExceededError
        with pytest.raises(PlanLimitExceededError) as ei:
            check_and_raise(db_manager, "keyword", user_ids[0], org_id=org_id)
        assert ei.value.code == "PLAN_LIMIT_EXCEEDED"
        assert ei.value.status_code == 403
        assert "最多支持 5 个关键词" in ei.value.message, f"文案应含限额：{ei.value.message}"
        assert "当前已有 5 个" in ei.value.message, f"文案应含当前值：{ei.value.message}"
        assert "升级套餐可解锁更多" in ei.value.message, f"文案应含升级引导：{ei.value.message}"
    finally:
        session.close()


@pytest.mark.xfail(reason="P1b T3 未落地：check_resource_quota 无 keyword 分支（调 keyword 会 ValueError→500）", strict=False)
def test_keyword_over_limit_not_500():
    """关键词超限不会硬崩 500：check_resource_quota 加 elif keyword 分支（速查表 §12.3.2）。

    ⚠️ 只改 RESOURCE_FEATURES 不够——else 分支 raise ValueError → 500 硬崩。
    断言：第 6 个关键词返回 403（不是 500），error_code=PLAN_LIMIT_EXCEEDED。
    """
    from backend.services.resource_quota import check_resource_quota

    org_id, user_ids = _seed_org_and_users(org_plan="free", n_users=1)
    session = SessionLocal()
    try:
        import asyncio
        from backend.routers.seo_keywords import _add_tracked_keyword
        for i in range(5):
            asyncio.run(_add_tracked_keyword(f"kw-{org_id}-{i}", user_ids[0], session))

        # 直接调 check_resource_quota 的 keyword 分支 → 不得 raise ValueError（500 硬崩）
        allowed, usage, limit, reason = check_resource_quota(
            db_manager, "keyword", user_ids[0], org_id=org_id
        )
        assert allowed is False, "第 6 个应被拒（allowed=False）"
        assert limit == 5 and usage == 5, f"limit/usage 应为 5/5，实际 {usage}/{limit}"
    finally:
        session.close()


@pytest.mark.xfail(reason="P1b T3 未落地：count_saved_keywords 未实现（按 organization_id 过滤）", strict=False)
def test_count_saved_keywords_by_org():
    """计数口径：count_saved_keywords 按 organization_id 过滤（COUNT(*) WHERE organization_id=?）。"""
    from backend.services.resource_quota import count_saved_keywords

    org_a, users_a = _seed_org_and_users(org_plan="free", n_users=2)
    org_b, users_b = _seed_org_and_users(org_plan="pro", n_users=1)
    session = SessionLocal()
    try:
        import asyncio
        from backend.routers.seo_keywords import _add_tracked_keyword
        # 组织 A 2 个成员各存 2 个 = 4；组织 B 存 1 个
        for uid in users_a:
            for k in range(2):
                asyncio.run(_add_tracked_keyword(f"a-{uid}-{k}", uid, session))
        asyncio.run(_add_tracked_keyword(f"b-{users_b[0]}", users_b[0], session))

        cnt_a = count_saved_keywords(db_manager, org_a)
        cnt_b = count_saved_keywords(db_manager, org_b)
        assert cnt_a == 4, f"组织 A 计数应为 4（2人×2），实际 {cnt_a}"
        assert cnt_b == 1, f"组织 B 计数应为 1，实际 {cnt_b}"
    finally:
        session.close()


@pytest.mark.xfail(reason="P1b T3 未落地：keyword 未入 resource_quota 限额源", strict=False)
def test_keyword_limit_pro_50_not_keyword_expand():
    """pro 组织限额 50（max_keywords，resource_quota 权威源）——不是 keyword_expand（-1 会静默不限）。

    ⚠️ 速查表 §12/需求 §3.2：关键词存量限额唯一权威源 = pricing.json limits.max_keywords
    （free=5/pro=50/agency=200/enterprise=-1）；quota_features.keyword_expand 是「关键词扩展」
    功能不是存量限额，禁止混用。
    """
    import json
    import pathlib

    repo_root = pathlib.Path(__file__).resolve().parents[3]
    with open(repo_root / "pricing.json", encoding="utf-8") as f:
        pricing = json.load(f)
    plans = {p["id"]: p for p in pricing["plans"]}
    assert plans["pro"]["limits"]["max_keywords"] == 50
    assert plans["agency"]["limits"]["max_keywords"] == 200
    assert plans["free"]["limits"]["max_keywords"] == 5
    assert plans["enterprise"]["limits"]["max_keywords"] == -1

    # LIMIT_KEY_TO_FEATURE 必须含 max_keywords -> keyword（决策 28）
    from backend.services.resource_quota import LIMIT_KEY_TO_FEATURE
    assert LIMIT_KEY_TO_FEATURE.get("max_keywords") == "keyword", (
        f"LIMIT_KEY_TO_FEATURE 缺 max_keywords->keyword，现有：{LIMIT_KEY_TO_FEATURE}"
    )
    # keyword 必须入 RESOURCE_FEATURES（否则 feature 合法性校验不通过）
    from backend.services.resource_quota import RESOURCE_FEATURES
    assert "keyword" in RESOURCE_FEATURES, f"RESOURCE_FEATURES 缺 keyword，现有：{RESOURCE_FEATURES}"


# ---------------------------------------------------------------------------
# 删除释放
# ---------------------------------------------------------------------------

@pytest.mark.xfail(reason="P1b T3 未落地：删除后额度释放未接线", strict=False)
def test_delete_keyword_releases_quota():
    """删除关键词后额度释放：存 5 个删 1 个 → 能再存 1 个。"""
    from backend.services.quota_engine import QuotaEngine, reset_quota_engine_for_tests
    from backend.routers.seo_keywords import _add_tracked_keyword, _remove_tracked_keyword

    org_id, user_ids = _seed_org_and_users(org_plan="free", n_users=1)
    reset_quota_engine_for_tests()
    try:
        engine = QuotaEngine(redis_enabled=False, environment="development")
        session = SessionLocal()
        try:
            import asyncio
            kw_ids = []
            for _ in range(5):
                asyncio.run(engine.consume_or_raise(f"org:{org_id}", "free", "keyword", 1))
                r = asyncio.run(_add_tracked_keyword(f"kw-{org_id}-d{_}", user_ids[0], session))
                kw_ids.append(r["id"])

            # 删 1 个 → 释放 1 额度 → 可再存 1
            assert asyncio.run(_remove_tracked_keyword(kw_ids[0], user_ids[0], session)) is True
            ok, _, _ = asyncio.run(engine.check_and_decrement(f"org:{org_id}", "free", "keyword", 1))
            assert ok is True, "删除后应释放额度"
        finally:
            session.close()
    finally:
        reset_quota_engine_for_tests()


# ---------------------------------------------------------------------------
# 归属链（§11 静默失败陷阱）
# ---------------------------------------------------------------------------

@pytest.mark.xfail(reason="P1b T3 未落地：Session 语境 get_user_org_by_db 静默返回 None（§11 陷阱）", strict=False)
def test_session_context_org_parsing_returns_real_org_id():
    """Session 语境下解析返回真实 org id（非 None）—— 防 §11 静默失败。

    现状：get_user_org_by_db 依赖 db.execute_query（db_manager 风格），Seession 无此接口
    → 有组织用户也恒返回 None（无 traceback，仅 WARNING）→ organization_id 恒 NULL →
    组织级额度彻底失效。本用例断言：有组织用户经 Session 兼容解析后 organization_id 非空。
    """
    from backend.services.org_context import get_user_org_by_db

    org_id, user_ids = _seed_org_and_users(org_plan="pro", n_users=1)
    session = SessionLocal()
    try:
        # 用 Session 调（seo_keywords 的 db 全是 Session）→ 必须返回真实 org
        info = get_user_org_by_db(session, user_ids[0])
        assert info is not None, "有组织用户经 Session 解析不得为 None（§11 静默失败）"
        assert int(info["id"]) == org_id, f"应返回真实 org {org_id}，实际 {info}"
    finally:
        session.close()


@pytest.mark.xfail(reason="P1b T3 未落地：org_context :104 except→None 静默降级", strict=False)
def test_org_parsing_failure_logs_error_not_silent():
    """归属解析失败必须抛错或记 ERROR 级日志——禁 except→None 静默降级（速查表 §11.6 新增 AC）。"""
    from backend.services import org_context

    # 无 execute_query 接口的对象（如 Session）调用 → 当前静默 None + WARNING
    # 正确行为：抛错或 ERROR 级日志（可定位），禁止无声判「无组织」
    src = open("backend/services/org_context.py", encoding="utf-8").read()
    # 断言 :104 附近不得是「except Exception → return None」静默（允许 raise / logger.error）
    import re
    # 找 get_user_org_by_db 内的 except
    m = re.search(r"def get_user_org_by_db.*?(?=\ndef |\Z)", src, re.S)
    body = m.group(0) if m else ""
    assert "logger.error" in body or "raise " in body, (
        "get_user_org_by_db 解析失败必须抛错或记 ERROR 级日志，禁止 except→None 静默降级"
    )


# ---------------------------------------------------------------------------
# 跨组织隔离
# ---------------------------------------------------------------------------

@pytest.mark.xfail(reason="P1b T3 未落地：跨组织隔离未接线", strict=False)
def test_cross_org_isolation():
    """组织 B 的用户看不到组织 A 的关键词（跨组织严格隔离）。"""
    from backend.routers.seo_keywords import _get_tracked_keywords

    org_a, users_a = _seed_org_and_users(org_plan="pro", n_users=1)
    org_b, users_b = _seed_org_and_users(org_plan="pro", n_users=1)
    session = SessionLocal()
    try:
        from backend.models.db_models import SavedKeyword
        import asyncio
        # 组织 A 存 2 个
        for k in range(2):
            session.add(SavedKeyword(user_id=users_a[0], organization_id=org_a, keyword=f"a-{k}", tags="[]"))
        session.commit()
        # 组织 B 用户查询 → 看不到组织 A 的
        data_b = asyncio.run(_get_tracked_keywords(users_b[0], session))
        assert len(data_b["keywords"]) == 0, f"组织 B 用户不应看到组织 A 的关键词：{data_b}"
    finally:
        session.close()


# ---------------------------------------------------------------------------
# 拦截点位置（三形态）
# ---------------------------------------------------------------------------

@pytest.mark.xfail(reason="P1b T3 未落地：POST /seo/keywords/track 无额度校验", strict=False)
def test_track_endpoint_quota_check_before_write():
    """POST /seo/keywords/track 的额度校验插在入参解析之后、写入之前。

    三种入参形态（Query / Body(dict) / 直传 str）都被拦截（速查表 §6.3）。
    """
    src = open("backend/routers/seo_keywords.py", encoding="utf-8").read()
    # 校验必须在 _add_tracked_keyword（写入）调用之前
    add_pos = src.find("_add_tracked_keyword")
    # 校验调用应在写入之前（require_quota / check_and_decrement / consume_or_raise）
    if add_pos < 0:
        pytest.fail("找不到 _add_tracked_keyword 调用")
    prefix = src[:add_pos]
    assert any(k in prefix for k in ("require_quota", "check_and_decrement", "consume_or_raise")), (
        "额度校验必须出现在写入 _add_tracked_keyword 之前（三形态入参共用一处校验）"
    )