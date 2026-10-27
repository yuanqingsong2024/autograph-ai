#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a Stripe webhook 安全默认测试（派单依据 §八 / §六-3）

背景漏洞：stripe_service._handle_subscription_created 曾用
`subscription.get("metadata", {}).get("plan", "pro")` —— metadata 缺 plan 时默认 pro，
免费用户可能被当成专业版（1000 次生成 + 5 网站额度）。

三场景必测（created 分支已由 @backend 修安全默认，updated 分支需同样覆盖）：
1. metadata 无 plan      → 不得变成 pro
2. metadata.plan = ""    → 不得变成 pro
3. metadata.plan = 未知值 → 按 free 处理 + 告警（PM 决策 8b）

正常路径不能被改坏：create_subscription 总是带 plan → 必须仍能正确设成 pro/agency。

新增（本轮）：_handle_subscription_updated 分支三态覆盖（指挥官要求）——
- 空串 → 跳过（保持原套餐）
- 未知值 → 按 free + 告警（当前实现 `if new_plan: org.plan = new_plan` 会直接写入未知值 → 真红灯等后端）
- 正常值 pro/agency → 仍生效
"""
import asyncio
from unittest.mock import MagicMock, patch

import pytest


def _make_subscription(plan=None, org_id="10"):
    metadata = {"org_id": org_id}
    if plan is not None:
        metadata["plan"] = plan
    return {"id": "sub_123", "metadata": metadata}


def _make_org(plan="free"):
    org = MagicMock()
    org.id = 10
    org.plan = plan
    org.stripe_subscription_id = None
    return org


def _run_handler(handler_name, subscription):
    """同步执行 async handler，返回 (org, mock_logger)。

    用 with 上下文管理 patch（避免 patch.stopall 干扰外层 logger patch）。
    """
    from backend.services.billing.stripe_service import BillingService, get_billing_service

    service = get_billing_service()
    mock_db = MagicMock()
    org = _make_org()
    mock_db.query.return_value.filter.return_value.first.return_value = org
    with patch.object(service, "_get_db", return_value=mock_db), patch(
        "backend.services.billing.stripe_service.logger"
    ) as mock_logger:
        asyncio.run(getattr(service, handler_name)(subscription))
        return org, mock_logger


# ---------------------------------------------------------------------------
# created 分支（已修安全默认）
# ---------------------------------------------------------------------------

def test_metadata_missing_plan_does_not_default_to_pro():
    """场景1：metadata 无 plan → 安全默认（不得变成 pro）"""
    org, mock_logger = _run_handler(
        "_handle_subscription_created", _make_subscription(plan=None)
    )
    assert org.plan != "pro", "metadata 缺 plan 时不能默认 pro（商业漏洞）"
    assert org.plan == "free", f"缺 plan 应保持原套餐（free），实际 {org.plan!r}"
    assert mock_logger.warning.called, "缺 plan 应产生告警日志"


def test_metadata_plan_empty_string_does_not_default_to_pro():
    """场景2：metadata.plan = '' → 不得变成 pro"""
    org, mock_logger = _run_handler(
        "_handle_subscription_created", _make_subscription(plan="")
    )
    assert org.plan != "pro", "plan 空串不能当成 pro"
    assert org.plan == "free", f"空 plan 应安全回落 free，实际 {org.plan!r}"
    assert mock_logger.warning.called, "空 plan 应产生告警日志"


def test_metadata_plan_unknown_value_falls_back_free_with_warning():
    """场景3：metadata.plan = 未知值 → 按 free 处理 + 告警（PM 决策 8b）

    当前实现 `else: org.plan = new_plan` 会把未知值直接写入 —— **真红灯**，
    等 @backend 按决策 8b 归一（未知 → free + 告警）。
    """
    org, mock_logger = _run_handler(
        "_handle_subscription_created", _make_subscription(plan="totally_unknown_plan")
    )
    assert org.plan == "free", (
        f"未知 plan 应按 free 处理（PM 决策 8b），实际 {org.plan!r}"
    )
    assert mock_logger.warning.called, "未知 plan 应产生告警日志"


def test_normal_created_subscription_pro_still_works():
    """正常路径不能被改坏：metadata.plan='pro' → 仍正确设为 pro"""
    org, _ = _run_handler("_handle_subscription_created", _make_subscription(plan="pro"))
    assert org.plan == "pro", "正常 pro 订阅应仍生效"


def test_normal_created_subscription_agency_still_works():
    """正常路径不能被改坏：metadata.plan='agency' → 仍正确设为 agency"""
    org, _ = _run_handler(
        "_handle_subscription_created", _make_subscription(plan="agency")
    )
    assert org.plan == "agency", "正常 agency 订阅应仍生效"


# ---------------------------------------------------------------------------
# updated 分支（指挥官 §四：不能只修 created，updated 同样要覆盖）
# ---------------------------------------------------------------------------

def test_updated_empty_string_skips_plan_change():
    """updated：plan='' → falsy 跳过，保持原套餐（不得清空/改坏）"""
    org, _ = _run_handler("_handle_subscription_updated", _make_subscription(plan=""))
    assert org.plan == "free", f"updated 空串应保持不变，实际 {org.plan!r}"


def test_updated_unknown_plan_falls_back_free_with_warning():
    """updated：plan=未知值 → 按 free + 告警（PM 决策 8b）

    当前实现 `if new_plan: org.plan = new_plan` 会把未知值直接写入 —— **真红灯**，
    等 @backend 在 updated 分支同样归一。
    """
    org, mock_logger = _run_handler(
        "_handle_subscription_updated", _make_subscription(plan="vip")
    )
    assert org.plan == "free", (
        f"updated 未知 plan 应按 free 处理（PM 决策 8b），实际 {org.plan!r}"
    )
    assert mock_logger.warning.called, "updated 未知 plan 应产生告警日志"


def test_updated_normal_pro_still_works():
    """updated 正常路径：plan='pro' → 仍正确生效"""
    org, _ = _run_handler("_handle_subscription_updated", _make_subscription(plan="pro"))
    assert org.plan == "pro", "updated 正常 pro 订阅应仍生效"


def test_updated_normal_agency_still_works():
    """updated 正常路径：plan='agency' → 仍正确生效"""
    org, _ = _run_handler(
        "_handle_subscription_updated", _make_subscription(plan="agency")
    )
    assert org.plan == "agency", "updated 正常 agency 订阅应仍生效"