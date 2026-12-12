#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a 资源总量型配额服务（旧路径兼容层，2026-10-27）

契约版实现在 `backend/services/resource_quota.py`（QA import 以此为准，
链路见 workspace/pricing/P1a-实现契约.md 第一节）。

本模块保留旧文件名（resource_quota_service）供既有 import 兼容：
- main.py 错误契约 handler 引用 PLAN_NAMES_CN / FEATURE_NAMES_CN
- quota_engine validate_plan_limits 引用 FEATURE_TO_LIMIT_KEY
- 早期 QA 测试（test_p1a_error_contract / test_p1a_resource_quota 旧版）

新代码请 import `backend.services.resource_quota`（契约模块）。
"""

from backend.services.resource_quota import (  # noqa: F401
    LIMIT_KEY_TO_FEATURE,
    FEATURE_TO_LIMIT_KEY,
    REASON_LIMIT_EXCEEDED,
    REASON_BATCH_TOO_LARGE,
    REASON_PLAN_DISABLED,
    REASON_NO_ORG,
    MAX_BATCH_SIZE,
    PlanLimitExceededError,
    PlanQuotaExceededError,
    PlanFrozenError,
    PlanNoOrgError,
    PlanIdentityMissingError,
    get_limit_for_feature,
    get_limits_for_plan,
    count_active_websites,
    count_members,
    count_owner_members,
    count_published_contents,
    check_website_quota,
    check_seat_quota,
    check_publish_quota,
    get_user_org_id,
    get_org_plan,
    check_resource_quota,
    check_and_raise,
)

# 常量（main.py 错误契约 handler 引用；与契约模块同源）
PLAN_NAMES_CN = {
    "free": "免费版",
    "pro": "专业版",
    "agency": "代理版",
    "enterprise": "企业版",
}

FEATURE_NAMES_CN = {
    "website": "网站",
    "websites": "网站",
    "publish": "发布",
    "publishes": "发布",
    "publishing": "发布",
    "seat": "席位",
    "seats": "席位",
    "ai_generation": "AI 生成",
    "geo_score": "GEO 评分",
    "website_audit": "网站审计",
    "keyword": "关键词",
    "keyword_expand": "关键词扩展",
    "content_optimize": "SEO 优化",
    "citation_check": "引用检查",
    "geo_chat": "GEO 对话",
    "technical_seo": "技术 SEO",
    "eeat_analyze": "E-E-A-T 分析",
    "core_eeat_audit": "CORE-EEAT 审计",
    "agent_chat": "智能助手对话",
    # BE-R1-4：追踪器「运行一次」的配额文案。缺这一项时 429 message 会退化成
    # 「本月 N 次额度已用完」，用户看不出是哪个能力受限（C-S4「配额规则明示」）。
    "ai_visibility_sample": "AI 可见度追踪采样",
}