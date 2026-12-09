#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1-8 · ai_visibility_sample 免费档配额 = 3 次/自然月

验收标准（本卡）：
1. 生效值 = 3：走 quota_engine 的限额解析路径（_load_pricing_derived_limits →
   PLAN_LIMITS），断言 free plan 的 ai_visibility_sample 限额是 3（不是 -1、
   不是 null）。
2. 超额被拦：free plan 第 3 次通过、第 4 次抛 QuotaExceededError（QUOTA_EXCEEDED）。

关键实现点：
- _DERIVED_PLAN_LIMITS 在 quota_engine 模块加载时读一次 pricing.json → 本测试
  必须 importlib.reload(quota_engine) 让改动生效，避免与执行顺序强相关的 flaky。
- 独占 subject_id 段：P1_8 专用 997_800_000 起（不与他文件冲突）。
- teardown 自证清理 quota_usage。
"""
import asyncio
import importlib
import itertools
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# 仓库根定位：本文件 parents[3] = 仓库根
# backend/tests/unit/test_p1_8_ai_vis_quota.py → parents[0]=unit,1=tests,2=backend,3=root
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parents[3]
_PRICING_JSON = _REPO_ROOT / "pricing.json"

#: P1-8 专用 subject_id 段（全仓唯一，不与其它配额测试段冲突）
_SUBJ_SEQ = itertools.count(1)
_SUBJ_BASE = 997_800_000


def _next_subject_id():
    return _SUBJ_BASE + next(_SUBJ_SEQ)


@pytest.fixture(autouse=True)
def _reload_quota_engine():
    """每个用例前后 reload quota_engine，确保读到磁盘最新 pricing.json。

    背景：_DERIVED_PLAN_LIMITS 是模块级常量，进程内首次 import 时读一次 pricing.json；
    变异测试（改 pricing.json 后不重启进程）必须靠 reload 让改动生效。
    """
    import backend.services.quota_engine as qe
    importlib.reload(qe)
    yield
    from backend.services.quota_engine import reset_quota_engine_for_tests
    reset_quota_engine_for_tests()


@pytest.fixture(autouse=True)
def _cleanup_quota_usage():
    """teardown 清理本文件独占段 quota_usage 行（自证清干净）。"""
    from backend.core.database_config import db_manager

    yield
    db_manager.execute_update(
        "DELETE FROM quota_usage WHERE subject_id >= ? AND subject_id < ?",
        [_SUBJ_BASE + 1, _SUBJ_BASE + 10_000],
    )
    rows = db_manager.execute_query(
        "SELECT COUNT(*) c FROM quota_usage WHERE subject_id >= ? AND subject_id < ?",
        [_SUBJ_BASE + 1, _SUBJ_BASE + 10_000],
    )
    assert rows[0]["c"] == 0, "teardown 未清干净 quota_usage，会污染后续用例"


# ---------------------------------------------------------------------------
# ① pricing.json 事实源：free = 3，付费档保持 null
# ---------------------------------------------------------------------------

def test_pricing_json_free_is_3_and_paid_tiers_stay_null():
    """pricing.json 事实源：free.ai_visibility_sample = 3；pro/agency/enterprise = null。"""
    import json

    assert _PRICING_JSON.exists(), f"pricing.json 不存在: {_PRICING_JSON}"
    with open(_PRICING_JSON, encoding="utf-8") as f:
        data = json.load(f)

    by_plan = (data.get("quota_features") or {}).get("by_plan") or {}
    assert by_plan["free"]["ai_visibility_sample"] == 3, (
        f"free.ai_visibility_sample 应为 3，实际 {by_plan['free']['ai_visibility_sample']!r}"
    )
    for tier in ("pro", "agency", "enterprise"):
        assert by_plan[tier]["ai_visibility_sample"] is None, (
            f"{tier}.ai_visibility_sample 应保持 null（本卡不落付费档），"
            f"实际 {by_plan[tier]['ai_visibility_sample']!r}"
        )


def test_default_plan_limits_untouched():
    """_DEFAULT_PLAN_LIMITS（兜底值）未被本卡改动：free 仍为 -1（定稿未规定时的兜底）。

    这是「唯一事实源」原则的回归防线：pricing.json 是权威，_DEFAULT_PLAN_LIMITS
    只是 pricing.json 缺失/解析失败时的兜底，两者并存会破坏「单一口径」。
    """
    import backend.services.quota_engine as qe

    assert qe._DEFAULT_PLAN_LIMITS["free"]["ai_visibility_sample"] == -1, (
        "_DEFAULT_PLAN_LIMITS.free.ai_visibility_sample 应保持 -1（兜底值，勿改）"
    )


# ---------------------------------------------------------------------------
# ② 生效值 = 3：走 quota_engine 限额解析路径实测
# ---------------------------------------------------------------------------

def test_effective_limit_for_free_is_3():
    """生效值实测：reload 后 QuotaEngine.PLAN_LIMITS['free']['ai_visibility_sample'] == 3。"""
    import backend.services.quota_engine as qe

    effective = qe.QuotaEngine.PLAN_LIMITS["free"]["ai_visibility_sample"]
    assert effective == 3, (
        f"free.ai_visibility_sample 生效值应为 3（pricing.json 覆盖 _DEFAULT_PLAN_LIMITS），"
        f"实际 {effective!r}"
    )


def test_get_quota_limit_returns_3_not_sentinel():
    """走 _get_quota_limit 路径：返回 3（不是 -1 不限的哨兵 999999999，也不是 0 禁用）。"""
    from backend.services.quota_engine import QuotaEngine

    engine = QuotaEngine(redis_enabled=False, environment="development")
    limit = asyncio.run(engine._get_quota_limit("org:0", "free", "ai_visibility_sample"))
    assert limit == 3, f"_get_quota_limit 应返回 3，实际 {limit!r}"
    assert limit not in (0, 999999999), (
        "不应是 0（禁用）或 999999999（-1 不限的哨兵）——免费档是「上限 3 次」"
    )


# ---------------------------------------------------------------------------
# ③ 超额拦截：第 3 次通过、第 4 次拒绝
# ---------------------------------------------------------------------------

def test_free_plan_4th_sample_rejected_3rd_passes():
    """free plan 第 3 次 consume_or_raise 通过，第 4 次抛 QuotaExceededError（QUOTA_EXCEEDED）。"""
    from backend.core.database_config import db_manager
    from backend.core.exceptions import QuotaExceededError
    from backend.services.quota_engine import QuotaEngine

    engine = QuotaEngine(redis_enabled=False, environment="development")
    assert engine._usage_table_available(), (
        "quota_usage 表不可用（测试库未建表）→ B 形态不生效，本测试前提失效"
    )

    sid = _next_subject_id()
    subject = f"org:{sid}"

    passed = []
    for i in range(1, 4):
        # consume_or_raise 成功返回配额 info dict（含 remaining）；超额会抛错
        info = asyncio.run(
            engine.consume_or_raise(subject, "free", "ai_visibility_sample", 1)
        )
        assert isinstance(info, dict), f"第 {i} 次应通过（limit=3），实际返回 {info!r}"
        passed.append(i)

    assert passed == [1, 2, 3], "第 1–3 次应全部通过"

    # 第 4 次：必须拒绝
    with pytest.raises(QuotaExceededError) as exc_info:
        asyncio.run(
            engine.consume_or_raise(subject, "free", "ai_visibility_sample", 1)
        )
    assert exc_info.value.code == "QUOTA_EXCEEDED", (
        f"超额错误码应为 QUOTA_EXCEEDED，实际 {exc_info.value.code!r}"
    )

    # DB 权威值 = 3（失败的消耗不得计数）
    rows = db_manager.execute_query(
        "SELECT usage_count FROM quota_usage WHERE subject_id = ? AND "
        "feature = 'ai_visibility_sample'",
        [sid],
    )
    assert rows and rows[0]["usage_count"] == 3, (
        f"DB usage_count 应为 3（第 4 次失败不计数），实际 {rows}"
    )


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
