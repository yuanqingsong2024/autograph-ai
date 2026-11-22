#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a 资源总量型 3 维 —— checker 纯逻辑单元测试（适配 @backend 真实接口）

被测接口（backend/services/resource_quota.py，已实现；resource_quota_service.py 为 re-export 兼容层）：
    check_resource_quota(db, feature, user_id, org_id=None, delta=1, exclude_owner=True)
        -> (allowed: bool, usage: int, limit: int, reason: Optional[str])
    check_website_quota(db, org_id, plan_id, delta=1)
    check_seat_quota(db, org_id, plan_id, delta=1, exclude_owner=True)
    check_publish_quota(db, org_id, plan_id, month_start=None, delta=1)
reason 为英文机器码（"LIMIT_REACHED" / "BATCH_TOO_LARGE" / "FEATURE_DISABLED" / None），中文文案走 message。
统一入口 feature ∈ {"website", "seat", "publish"}（架构 cee153e2：发布维度规范名 = publish）。

覆盖：
- 网站（max_websites）：brand_profiles 按 org + status='active' 计数；archived 释放
- 席位（max_seats）：`(成员行数 - 排除OWNER数) > max_seats`；max_seats=0 仅本人特例
- 发布（max_publish_per_month）：COUNT(DISTINCT content_id) 按月窗口；content_id 去重

确定性测法（指挥官采纳）：
> 构造「DB 里 count = limit-1」的状态 + 连续调两次 checker，断言第二次 False。
不依赖 SQLite 锁的脆弱行为。造数即真实插库（SQLite），符合被测代码真实路径。
"""
import datetime

import pytest

from backend.core.database_config import db_manager
from backend.services import resource_quota_service as rq


# ---------------------------------------------------------------------------
# 真实插库 fixtures（SQLite；测试后不回滚依赖清理，这里用唯一 org_id 隔离）
# ---------------------------------------------------------------------------
import itertools as _itertools

#: 全局唯一、单调、绝不碰撞的测试 org_id 生成器。
#: 为什么不用时间戳取模（原实现为「当前毫秒数 % 1000000」）：
#:   1) 同一毫秒内多次取值会拿到同一个 id（fixture 并发/同批构造碰撞）；
#:   2) `% 1000000` 约每 1000 秒回绕 → 跨测试文件也碰撞。
#: 改用模块级计数器 + 进程内独占前缀段（800_000_001 起，见下方 _ORG_BASE 注释）；
#:   前提：org id 必须**本用例独占**，才允许 `_insert_organization` 做 upsert（见该函数注释）。
_ORG_SEQ = _itertools.count(1)
#: 独占段：800_000_001 起。全仓 grep 确认无人使用 800 段（2026-10-27），
#: 与 r2 的独立临时用户段、org_user_id 的 900 9 段、seed_members 的 900 1 段均区隔。
#: ⚠️ 此段为本文件独占，是 _insert_organization 的 upsert 不会改写他人行的**硬前提**。
_ORG_BASE = 800_000_000


def _next_org_id():
    return _ORG_BASE + next(_ORG_SEQ)


@pytest.fixture
def org_id():
    return _next_org_id()


@pytest.fixture
def org_user_id(org_id):
    return org_id + 900000


def _insert_organization(org_id, plan):
    # 真幂等 upsert（不是 INSERT OR IGNORE）：id 由 _ORG_SEQ 独占、本用例私有，
    # 因此 DO UPDATE SET plan/name 改写的一定是自己刚建/已建的行，不会污染他人数据。
    # 前提（务必保持）：org_id 必须来自 _next_org_id（独占段），不得复用共享 id（如 1/2）。
    db_manager.execute_update(
        "INSERT INTO organizations (id, name, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET plan=excluded.plan, name=excluded.name",
        [org_id, f"test-org-{org_id}", plan],
    )


def _cleanup_org(org_id):
    for table in ("publish_records", "organization_members", "brand_profiles"):
        db_manager.execute_update(f"DELETE FROM {table} WHERE organization_id = ?", [org_id])
    db_manager.execute_update("DELETE FROM organizations WHERE id = ?", [org_id])
    # teardown 自证已清干净：残留即刻暴露，而不是拖到别的文件炸
    for table in ("publish_records", "organization_members", "brand_profiles"):
        rows = db_manager.execute_query(
            f"SELECT COUNT(*) AS c FROM {table} WHERE organization_id = ?", [org_id]
        )
        if rows and int(rows[0]["c"]) > 0:
            pytest.fail(f"teardown 未清干净：{table} 仍残留 organization_id={org_id} 的 {rows[0]['c']} 行")


# ---------------------------------------------------------------------------
# FK 兼容层（BUG-TESTDIALECT-01）
#
# SQLite 默认**不强制**外键（PRAGMA foreign_keys 默认 OFF），PG 强制：
#   brand_profiles.user_id        → users.id
#   organization_members.user_id  → users.id
#   publish_records.user_id       → users.id
#   publish_records.content_id    → generated_contents.id
# ⇒ 原夹具直接写 user_id=1 / 随机 uid / 不存在的 content_id，在 PG 下直接
# ForeignKeyViolation（用例根本没跑到被测逻辑）。这里统一补齐被引用行。
# ---------------------------------------------------------------------------

def _ensure_user(uid, org_id):
    """确保 users 表存在该 id 的行（幂等）。"""
    from backend.tests.unit._dialect_compat import ensure_user

    return ensure_user(uid, org_id)


def _ensure_generated_content(cid, uid, org_id):
    """确保 generated_contents 表存在该 id 的行（publish_records.content_id 的 FK 目标）。"""
    from backend.tests.unit._dialect_compat import ensure_generated_content

    return ensure_generated_content(cid, uid, org_id)


def _fixture_user_id(org_id):
    """本文件夹具统一使用的 user_id（随 org 唯一，落在 users 表内）。

    原夹具硬编码 user_id=1 —— SQLite 下 users 表里恰好有 id=1 的残留行就永不报错，
    PG 下若 id=1 不存在则 ForeignKeyViolation（不可靠 + 假绿）。
    """
    uid = org_id + 900000
    return _ensure_user(uid, org_id)


@pytest.fixture(autouse=True)
def _setup_cleanup(org_id):
    yield
    _cleanup_org(org_id)


def _seed_websites(org_id, count):
    for i in range(count):
        db_manager.execute_update(
            "INSERT INTO brand_profiles (user_id, organization_id, name, status) "
            "VALUES (?, ?, ?, 'active')",
            [_fixture_user_id(org_id), org_id, f"wp-{org_id}-{i}"],
        )


def _archive_one_website(org_id):
    rows = db_manager.execute_query(
        "SELECT id FROM brand_profiles WHERE organization_id = ? AND status='active' LIMIT 1",
        [org_id],
    )
    if rows:
        db_manager.execute_update(
            "UPDATE brand_profiles SET status='archived' WHERE id = ?", [rows[0]["id"]]
        )


def _seed_members(org_id, owners, members):
    # ⚠️ PG 强制 organization_members.user_id → users.id（SQLite 默认不强制）。
    #    原夹具用随机 uid 直接插成员行 ⇒ PG 下 ForeignKeyViolation。
    #    改为先确保 user 行存在再插成员行（BUG-TESTDIALECT-01 夹具适配）。
    uid = org_id + 100000 + (int(datetime.datetime.now().microsecond) % 50000)
    for _ in range(owners):
        _ensure_user(uid, org_id)
        db_manager.execute_update(
            "INSERT INTO organization_members (organization_id, user_id, role) VALUES (?, ?, 'owner')",
            [org_id, uid],
        )
        uid += 1
    for _ in range(members):
        _ensure_user(uid, org_id)
        db_manager.execute_update(
            "INSERT INTO organization_members (organization_id, user_id, role) VALUES (?, ?, 'member')",
            [org_id, uid],
        )
        uid += 1


def _seed_publish(org_id, contents, with_publish_time=True):
    now = datetime.datetime.utcnow().isoformat()
    month_start = datetime.datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()
    uid = _fixture_user_id(org_id)
    for cid, platform in contents:
        # ⚠️ PG 强制 publish_records.content_id → generated_contents.id（SQLite 不强制）
        #    与 publish_records.user_id → users.id ⇒ 先补齐被引用行（BUG-TESTDIALECT-01）。
        _ensure_generated_content(cid, uid, org_id)
        if with_publish_time:
            db_manager.execute_update(
                "INSERT INTO publish_records (user_id, organization_id, content_id, platform, "
                "status, publish_time, created_at) VALUES (?, ?, ?, ?, 'success', ?, ?)",
                [uid, org_id, cid, platform, now, now],
            )
        else:
            # 失败发布：publish_time=NULL，created_at 在当月初（确保计入月度窗口）
            db_manager.execute_update(
                "INSERT INTO publish_records (user_id, organization_id, content_id, platform, "
                "status, publish_time, created_at) VALUES (?, ?, ?, ?, 'failed', NULL, ?)",
                [uid, org_id, cid, platform, month_start],
            )


# ---------------------------------------------------------------------------
# 网站维度（PM 决策 6 + 14c）
# ---------------------------------------------------------------------------

class TestWebsiteQuota:
    def test_website_first_allowed(self, org_id):
        _insert_organization(org_id, "free")
        allowed, current, limit, reason = rq.check_resource_quota(
            db_manager, "website", 1, org_id, 1
        )
        assert allowed is True
        assert limit == 1
        assert current == 0

    def test_website_at_limit_rejects_next(self, org_id):
        """确定性并发：count=limit-1 → 第 limit 个允许 → 第 limit+1 个拒绝"""
        _insert_organization(org_id, "free")
        ok1, _, _, _ = rq.check_resource_quota(db_manager, "website", 1, org_id, 1)
        assert ok1 is True
        _seed_websites(org_id, 1)  # 模拟已创建 1 个（count=limit）
        ok2, _, _, _ = rq.check_resource_quota(db_manager, "website", 1, org_id, 1)
        assert ok2 is False, "count=limit 时下一次创建应拒绝"

    def test_website_archived_releases_quota(self, org_id):
        """PM 决策 14c：archived 不占 max_websites"""
        _insert_organization(org_id, "free")
        _seed_websites(org_id, 1)
        ok1, _, _, _ = rq.check_resource_quota(db_manager, "website", 1, org_id, 1)
        assert ok1 is False  # 1 active 已到 free 上限
        _archive_one_website(org_id)
        ok2, current, _, _ = rq.check_resource_quota(db_manager, "website", 1, org_id, 1)
        assert ok2 is True and current == 0, "归档后应释放额度"

    def test_website_enterprise_unlimited(self, org_id):
        _insert_organization(org_id, "enterprise")
        _seed_websites(org_id, 10)
        allowed, _, limit, _ = rq.check_resource_quota(db_manager, "website", 1, org_id, 1)
        assert allowed is True
        assert limit == -1


# ---------------------------------------------------------------------------
# 席位维度（PM 决策 1 + 14 派生；排除 OWNER）
# ---------------------------------------------------------------------------

class TestSeatQuota:
    def test_seat_agency_eleventh_allowed(self, org_id):
        """agency(10) 排除 OWNER：第 11 人允许"""
        _insert_organization(org_id, "agency")
        _seed_members(org_id, owners=1, members=9)   # 排除 OWNER 后 9=limit-1
        allowed, current, limit, _ = rq.check_resource_quota(db_manager, "seat", 1, org_id, 1)
        assert allowed is True
        assert limit == 10
        assert current == 9

    def test_seat_agency_twelfth_rejected(self, org_id):
        """排除 OWNER 后 count=10=limit → 第 11 个新增拒绝（含等号）"""
        _insert_organization(org_id, "agency")
        _seed_members(org_id, owners=1, members=10)
        allowed, current, _, _ = rq.check_resource_quota(db_manager, "seat", 1, org_id, 1)
        assert allowed is False, "count=limit 时新增应拒绝"
        assert current == 10

    def test_seat_free_max_zero_owner_only_allowed(self, org_id):
        """free.max_seats=0（仅本人）：delta=0（不加人，状态检查）→ 允许；delta=1（加 1 人）→ 拒绝

        直接调 check_seat_quota 验证 PM 判定式（(成员-OWNER) > max_seats）。
        注：@backend 已修复统一入口（check_resource_quota 的 seat 分支不再对 limit==0 短路为
        「0=禁用」），本用例按 4 元组解包契约形态（allowed, usage, limit, reason）直调 checker。
        """
        _insert_organization(org_id, "free")
        _seed_members(org_id, owners=1, members=0)
        allowed0, current0, limit, reason0 = rq.check_seat_quota(
            db_manager, org_id, "free", 0, True
        )
        assert allowed0 is True, "仅本人（OWNER）状态应允许"
        assert limit == 0
        assert current0 == 0
        allowed1, _, _, _ = rq.check_seat_quota(
            db_manager, org_id, "free", 1, True
        )
        assert allowed1 is False, "max_seats=0 时试图新增 1 人应拒绝"

    def test_seat_free_two_members_rejected(self, org_id):
        """free.max_seats=0：OWNER+1 成员 → 拒绝"""
        _insert_organization(org_id, "free")
        _seed_members(org_id, owners=1, members=1)
        allowed, _, _, _ = rq.check_resource_quota(db_manager, "seat", 1, org_id, 1)
        assert allowed is False, "max_seats=0 时新增 1 席位应拒绝"

    def test_seat_concurrency_second_rejected(self, org_id):
        """确定性并发：count=limit-1（排除 OWNER 后 9=9）→ 第二次新增拒绝"""
        _insert_organization(org_id, "agency")
        _seed_members(org_id, owners=1, members=9)
        ok1, _, _, _ = rq.check_resource_quota(db_manager, "seat", 1, org_id, 1)
        assert ok1 is True
        _seed_members(org_id, owners=1, members=10)  # 模拟并发已插入 1 行（重置后 10 个成员）
        ok2, _, _, _ = rq.check_resource_quota(db_manager, "seat", 1, org_id, 1)
        assert ok2 is False, "并发第二个应拒绝（资源总量型特有）"


# ---------------------------------------------------------------------------
# 发布维度（PM 决策 9/13/14/14b）
# ---------------------------------------------------------------------------

class TestPublishQuota:
    def test_publish_distinct_content_dedupe(self, org_id):
        """决策 9/13：content_id 去重——一篇发 3 平台记 1 次"""
        _insert_organization(org_id, "pro")
        _seed_publish(org_id, [(1, "weibo"), (1, "wechat"), (2, "x"), (2, "weibo")])
        allowed, current, limit, _ = rq.check_resource_quota(db_manager, "publish", 1, org_id, 1)
        assert limit == 100
        assert current == 2, "content_id 去重后 current 应为 2"

    def test_publish_free_zero_rejected(self, org_id):
        """决策 14b：free.max_publish=0 → 一律拒绝"""
        _insert_organization(org_id, "free")
        allowed, current, limit, _ = rq.check_resource_quota(db_manager, "publish", 1, org_id, 1)
        assert allowed is False
        assert limit == 0

    def test_publish_at_limit_rejects_next(self, org_id):
        """确定性并发：count=99（=limit-1）→ 第 100 允许 → 第 101 拒绝"""
        _insert_organization(org_id, "pro")
        _seed_publish(org_id, [(i, "weibo") for i in range(99)])
        ok1, _, limit, _ = rq.check_resource_quota(db_manager, "publish", 1, org_id, 1)
        assert ok1 is True
        assert limit == 100
        _seed_publish(org_id, [(999, "weibo")])  # 模拟第 100 篇已写入
        ok2, _, _, _ = rq.check_resource_quota(db_manager, "publish", 1, org_id, 1)
        assert ok2 is False, "count=limit 时下一批应拒绝"

    def test_publish_batch_over_50_rejected(self, org_id):
        """PM 决策 14b：单批 ≤50（套餐无关硬上限）——agency 月度 -1（不限总量）仍须拒绝单批 51

        契约形态（scripts/p1a_contract_check.py [01][03][06][08]）：
          check_publish_quota(db, org_id, plan_id, month_start, delta) -> (allowed, usage, limit, reason)
          —— 单批篇数 = delta（第 5 参，@backend 参数名在途 delta↔amount，测试用位置参数传值）
        直接调 checker（不绕统一入口），确保测到真实路径。
        PM 决策记录 :44 / :192：不限的是**月度总量**，单批上限依然生效——发 200 篇需 4 批。
        """
        from backend.services.resource_quota import check_publish_quota

        _insert_organization(org_id, "agency")
        # 位置参数传值（第 5 参 = delta/amount，@backend 参数名在途漂移——不依赖关键字名）
        allowed, usage, limit, reason = check_publish_quota(
            db_manager, org_id, "agency", None, 51
        )
        assert allowed is False, "单批 51 篇应拒绝（BATCH_TOO_LARGE，套餐无关）"
        assert limit == -1, "agency 月度总量不限（max_publish_per_month=-1）"
        assert usage == 0
        assert reason == "BATCH_TOO_LARGE", (
            f"reason 应为 BATCH_TOO_LARGE（契约 [08]），实际 {reason!r}"
        )

    def test_publish_time_preferred_over_created_at(self, org_id):
        """决策 12：publish_time 优先，为空回退 created_at（失败也计入）"""
        _insert_organization(org_id, "pro")
        _seed_publish(org_id, [(1, "weibo")], with_publish_time=False)
        allowed, current, _, _ = rq.check_resource_quota(db_manager, "publish", 1, org_id, 1)
        assert current == 1, "created_at 回退应计入月度窗口"