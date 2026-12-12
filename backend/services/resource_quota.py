#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
P1a 资源总量型配额服务（网站 / 发布 / 席位）—— 契约版

契约来源：workspace/pricing/P1a-实现契约.md（第一、二节，QA 测试已定契约）
模块路径：backend/services/resource_quota.py（QA import 以此为准）

三个 checker 统一签名：
    check_xxx_quota(db, org_id, plan_id, delta=1, ...) -> (allowed, usage, limit, reason)
- allowed: bool —— 本次新增是否被允许
- usage:   int  —— 排除 OWNER 后的当前占用（席位）/ 当前计数（其余）
- limit:   int  —— 该 plan 的 max_* 值（-1=不限 / 0=禁用）
- reason:  str  —— 拒绝原因枚举码（'LIMIT_EXCEEDED' / 'BATCH_TOO_LARGE' / 'PLAN_DISABLED'）；
                   允许时 None；中文可读文案由调用层生成（不得含英文 feature 名）

设计约束（QA 确定性测法）：
- checker 必须是可独立 import 调用的纯逻辑单元（构造 count=limit-1 状态测，
  不依赖 SQLite 锁时序 / 路由层）。
- 月度窗口时区与 quota_engine._monthly_key 同源（可配置，默认沿用服务器本地日期，
  不硬编码 UTC）—— P1a 与频次型必须共用同一时区来源。
"""

from __future__ import annotations

import logging
import os
import sys
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)
for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.core.exceptions import QuotaExceededError, AppException  # noqa: E402


# =============================================================================
# 错误契约（PM 决策 14d，基于现有 AppException，不新造机制）
# =============================================================================

# 套餐中文名 / 维度中文名（错误文案用，不得含英文 feature 名）
# PLAN_NAMES_CN / FEATURE_NAMES_CN 唯一来源均在 resource_quota_service；本模块
# 经延迟引用避免循环 import，确保 handler 与 checker 使用同一份映射。


def _cn_plan_name(plan_id: str) -> str:
    """套餐中文名（唯一来源：resource_quota_service.PLAN_NAMES_CN）。"""
    from backend.services.resource_quota_service import PLAN_NAMES_CN
    return PLAN_NAMES_CN.get(plan_id, plan_id)


def _cn_feature_name(feature) -> str:
    """维度中文名（唯一来源：resource_quota_service.FEATURE_NAMES_CN）。"""
    from backend.services.resource_quota_service import FEATURE_NAMES_CN
    return FEATURE_NAMES_CN.get(str(feature), "额度")


def _next_month_first() -> str:
    """下个 UTC 自然月 1 日重置时间（g201 修复：与 quota_engine._get_reset_date 同语义但 UTC 基准）。

    历史缺陷：原用 date.today()（本地）——跨月窗口（本地已是新月、UTC 仍旧月）
    时计算出的「下月」提前一整个月。统一 UTC 后与写入侧同基准。
    单一事实源：backend/core/month_window.py（now 可注入）。
    """
    from backend.core.month_window import utc_next_month_first
    return utc_next_month_first().date().isoformat()


def _build_error_details(
    quota_type: str,
    limit: int,
    current: int,
    plan: str,
    plan_id: str,
) -> Dict[str, Any]:
    """
    统一构建错误响应 details（PM 决策 B3）：
    - upgrade_url：free/pro/agency → /pricing?upgrade={plan_id}；enterprise → None
    - contact_sales：enterprise → contact_email（未配置 SALES_CONTACT_EMAIL 时为 None，不输出假地址）
    """
    from backend.services.billing.pricing_service import get_pricing_service
    contact_email = None
    if plan_id == "enterprise":
        try:
            pricing = get_pricing_service()
            plans = pricing.get_plans() if hasattr(pricing, "get_plans") else []
            for p in plans:
                if p.get("id") == "enterprise":
                    contact_email = p.get("contact_email")
                    break
        except Exception:
            contact_email = None

    return {
        "quota_type": quota_type,
        "limit": limit,
        "current": current,
        "plan": plan,
        "plan_id": plan_id,
        "upgrade_url": "/pricing",
        "contact_sales": contact_email,
        "reset_at": _next_month_first(),
    }


def _rebuild_contract_exception(cls, state):
    """契约异常 deepcopy 重建辅助（绕开 keyword-only __init__）。

    copy.deepcopy 默认 __reduce__ 会位置调用 cls(*state_attrs) —— 契约类
    __init__ 是 keyword-only（* 分隔），deepcopy 报
    'takes 1 positional argument but 2 were given'（生产 app 端到端链触发）。
    用 __new__ + __dict__.update 绕过构造器。
    """
    obj = cls.__new__(cls)
    obj.__dict__.update(state)
    return obj


def _contract_exception_reduce(self):
    return (_rebuild_contract_exception, (self.__class__, self.__dict__))


class PlanLimitExceededError(AppException):
    """资源总量超限（403 PLAN_LIMIT_EXCEEDED）—— 网站 / 席位已达上限

    ⚠️ 保持继承 AppException（P1a 契约）：rfc7807 handler 的 from_error
    AppException 分支**按契约原样透出**（error_code=PLAN_LIMIT_EXCEEDED、
    status=403、data 七字段 upgrade_url/plan/plan_id 等）——前端 error-handler
    统一读 data.*。不要继承 QuotaExceededError（429 handler）——P1a 契约测试
    test_resource_limit_does_not_reuse_429_handler 明确要求资源限制**不复用**
    429 handler（响应形态不同：RFC7807 detail 标题 vs 429 data 形态）。
    """

    def __init__(
        self,
        *,
        quota_type: str,
        limit: int,
        current: int,
        plan: str = "",
        plan_id: str = "",
        message: Optional[str] = None,
    ):
        # 默认 message 用中文维度名（PM 决策 14d：不得含英文 feature 名；
        # 契约 §4.1「{套餐名}后不得再跟『套餐』」）
        cn_feature = _cn_feature_name(quota_type)
        # §24 两层语义：details.plan 保持**机器码**（调用方传 free/pro/...），
        # message 层必须过 PLAN_NAMES_CN 转中文名（对已验证的中文名幂等）
        cn_plan = _cn_plan_name(plan) or "当前"
        if message is None:
            if limit == 0:
                message = f"您的{cn_plan}不包含{cn_feature}，升级到更高套餐即可使用。"
            elif limit == -1:
                message = f"您的{cn_plan}对{cn_feature}不设上限。"
            else:
                message = (
                    f"您的{cn_plan}最多支持 {limit} 个{cn_feature}，"
                    f"当前已有 {current} 个。升级套餐可解锁更多。"
                )
        super().__init__(
            message,
            "PLAN_LIMIT_EXCEEDED",
            403,
            _build_error_details(quota_type, limit, current, plan, plan_id),
        )
    __reduce__ = _contract_exception_reduce


class PlanQuotaExceededError(QuotaExceededError):
    """频次配额超限（429 PLAN_QUOTA_EXCEEDED）—— 本月额度用完（兼容既有语义）

    P1b 第 9 道门禁 [1]/[2]：message 模板**唯一来源收敛到基类 QuotaExceededError**
    （exceptions.py，PLAN_NAMES_CN 转换中文名）——本类不自拼含机器码的模板，
    仅覆盖 code / details（_build_error_details 7 字段）。
    """

    def __init__(
        self,
        *,
        quota_type: str,
        limit: int,
        current: int,
        plan: str = "",
        plan_id: str = "",
        message: Optional[str] = None,
    ):
        # 委托基类生成 message（唯一来源；plan 经 PLAN_NAMES_CN 转中文名）
        super().__init__(
            quota_type=quota_type,
            limit=limit,
            current=current,
            plan=plan,
            plan_id=plan_id,
        )
        self.code = "PLAN_QUOTA_EXCEEDED"
        if message:
            self.message = message
        self.details = _build_error_details(quota_type, limit, current, plan, plan_id)
    __reduce__ = _contract_exception_reduce


class PlanFrozenError(AppException):
    """套餐被冻结（403 PLAN_FREEZED）—— 降级后存量超限，冻结新增"""

    def __init__(
        self,
        *,
        quota_type: str,
        limit: int,
        current: int,
        plan: str = "",
        plan_id: str = "",
        message: Optional[str] = None,
    ):
        cn_feature = _cn_feature_name(quota_type)
        # §24 两层语义：details.plan 保持机器码；message 层过 PLAN_NAMES_CN 转中文
        cn_plan = _cn_plan_name(plan) or "当前"
        if message is None:
            message = (
                f"您已降级至{cn_plan}，当前{cn_feature}超出上限（{current}/{limit}）。"
                f"超限部分已冻结：可查看/编辑，但无法新增。升级即可恢复。"
            )
        super().__init__(
            message,
            "PLAN_FREEZED",
            403,
            _build_error_details(quota_type, limit, current, plan, plan_id),
        )
    __reduce__ = _contract_exception_reduce


class PlanNoOrgError(AppException):
    """账号未归属任何组织（403 PLAN_NO_ORG）—— 组织主体缺失，直接拒

    与策略性超限（PLAN_LIMIT_EXCEEDED / PLAN_QUOTA_EXCEEDED）不同的维度：
    用户没加入组织 = 账号问题（该去加入组织），不是额度/配额问题（该等下月/升级）。
    前端据此显示「请加入组织」，不得误显示「额度已用完」。
    """

    def __init__(
        self,
        *,
        quota_type: str,
        action: str = "发布",
        message: Optional[str] = None,
    ):
        if message is None:
            message = (
                f"当前账号未归属任何组织，无法按组织额度{action}；"
                f"请联系管理员加入组织后重试。"
            )
        super().__init__(
            message,
            "PLAN_NO_ORG",
            403,
            _build_error_details(quota_type, 0, 0, "", ""),
        )
    __reduce__ = _contract_exception_reduce


class PlanIdentityMissingError(AppException):
    """身份缺失（401 PLAN_IDENTITY_MISSING）—— 请求未带用户身份，无法进行额度校验

    契约第 8 档（PM 决策 19 结论）：认证问题（没带身份）→ 401，非 403。
    不得复用 PLAN_QUOTA_EXCEEDED（429 让用户白等计费周期）/ PLAN_NO_ORG（403 引导加入组织）。
    引导「重新登录」，尾部不追加升级引导。
    """

    def __init__(
        self,
        *,
        message: Optional[str] = None,
    ):
        super().__init__(
            message or "当前请求缺少用户身份，无法进行额度校验；请重新登录后重试。",
            "PLAN_IDENTITY_MISSING",
            401,
            _build_error_details("", 0, 0, "", ""),
        )
    __reduce__ = _contract_exception_reduce

# =============================================================================
# 月度窗口时区（架构 §10 方案 B：可配置 + 默认 UTC；g201 修复 + g202 兑现注释）
# =============================================================================
# g201（第三十二节）：跨月边界缺陷——写入侧 publish_time=CURRENT_TIMESTAMP（UTC）
# 与读取侧 date.today()（本地）错位 ⇒ 统一到 UTC（单一事实源 backend/core/month_window.py）。
# g202（兑现注释）：QUOTA_MONTH_TZ 已真正生效——month_window 在启动时读取本环境变量：
#   - 空（默认）= UTC 月界（g201 基准，与写侧同基准）
#   - 设置如 "Asia/Shanghai" = 月度窗口按该时区的自然月计算（月界仍以 UTC 表示，
#     与 publish_time 可比），月度 key 按该时区的自然月生成
# ⛔ 运维设置该变量即生效（不再是假口子）；PM 裁决具体时区后只需改部署配置。
# 注意：仅影响配额月度窗口，不影响写入侧时间戳本身。
QUOTA_MONTH_TZ = os.getenv("QUOTA_MONTH_TZ", "")


def _normalize_month_start_str(s: str) -> str:
    """把任意时间字符串归一成写入侧存储格式 'YYYY-MM-DD HH:MM:SS'（空格分隔）。

    g203 根因：写入侧存 `datetime('now')`/`CURRENT_TIMESTAMP`（空格 0x20 分隔），
    读取侧月界是 ISO 'T'（0x54 分隔）。SQLite TEXT 字典序下 ' '(0x20) < 'T'(0x54)
    ⇒ 与月界同一天写入的记录恒被判为早于月界 ⇒ 月度配额漏计（PG 列是 timestamp
    不受影响）。归一化后两侧同格式，字典序 == 时间序。
    """
    v = (s or "").strip()
    if not v:
        return v
    # T → 空格（'YYYY-MM-DDTHH:MM:SS' → 'YYYY-MM-DD HH:MM:SS'）
    if len(v) >= 11 and v[10] == "T":
        v = v[:10] + " " + v[11:]
    # 剥离时区后缀（+08:00 / Z），与 naive 存储口径一致
    if len(v) >= 20 and (v[19] == "+" or v[19] == "Z"):
        v = v[:19]
    return v


def _normalize_month_start(dt: datetime) -> str:
    """datetime ⇒ 写入侧存储格式的归一串（走字符串归一函数）。"""
    return _normalize_month_start_str(dt.isoformat())


def _month_start_str() -> str:
    """本 UTC 自然月起点的存储格式字符串（g203 修复：过归一函数，与写侧同格式）。

    历史缺陷（第三十二节实证）：原用 date.today()（服务器本地）——跨月边界
    （本地 00:00–08:00 = UTC 前一日 16:00–24:00）时本地已是 11-01、UTC 仍是
    10-31 ⇒ 前一自然月最后一天的记录与被比较的 '2026-11-01T00:00:00' 判 False
    ⇒ 漏计月度用量。统一切到 UTC 后与写入侧同基准，跨月窗口归上一月（正确）。
    单一事实源：backend/core/month_window.py（now 可注入，测试不打真实时钟）。
    g203：返回前过 _normalize_month_start_str（'T'→空格），否则 SQLite 字典序
    ' '(0x20) < 'T'(0x54) 使与月界同天写入的记录漏计。
    """
    from backend.core.month_window import utc_month_start_str
    return _normalize_month_start_str(utc_month_start_str())


# =============================================================================
# 维度映射（pricing.json limits 的 max_* 键 ↔ feature 名）
# =============================================================================

LIMIT_KEY_TO_FEATURE: Dict[str, str] = {
    "max_websites": "website",
    "max_publish_per_month": "publish",
    "max_seats": "seat",
    # P1b T2：频次型/关键词限额映射（pricing_service.LIMIT_KEYS 有 6 维，
    # 未映射的 feature 在 get_limit_for_feature 走「未知 → 0 禁用」= 接线即全拒）
    "max_ai_generation_per_month": "ai_generation",
    "max_website_audit_per_month": "website_audit",
    "max_keywords": "keyword",
}

FEATURE_TO_LIMIT_KEY: Dict[str, str] = {v: k for k, v in LIMIT_KEY_TO_FEATURE.items()}

# 额度类别（PM 决策 B1/B2；架构 §6.5）—— 按类别选文案模板与异常类型
# 频次型（自然月重置 → 429 PLAN_QUOTA_EXCEEDED）：发布月度（P1a）+ AI 生成/网站审计（P1b）
# 资源总量型（存量累积 → 403 PLAN_LIMIT_EXCEEDED）：网站/席位/关键词（P1b §12 更正）
FREQUENCY_FEATURES = {"publish", "publishes", "ai_generation", "website_audit"}
RESOURCE_FEATURES = {"website", "websites", "seat", "seats", "keyword"}

# 拒绝原因枚举码（reason 返回值；QA 断言 reason == 'BATCH_TOO_LARGE'）
REASON_LIMIT_EXCEEDED = "LIMIT_REACHED"
REASON_BATCH_TOO_LARGE = "BATCH_TOO_LARGE"
REASON_PLAN_DISABLED = "FEATURE_DISABLED"
REASON_UNKNOWN_PLAN = "UNKNOWN_PLAN"
REASON_NO_ORG = "NO_ORG"

# 单批上限（PM 决策 8/14b：套餐无关的硬上限）
MAX_BATCH_SIZE = 50


def get_limit_for_feature(plan_limits: Dict[str, Any], feature: str) -> int:
    """
    从套餐 limits 取某 feature 的额度上限。
    -1=不限 / 0=禁用 / 正整数=上限。未配置 key → 告警并按 0 禁用（避免静默分裂）。
    """
    limit_key = FEATURE_TO_LIMIT_KEY.get(feature)
    if limit_key is None:
        logger.warning("未知 feature %r，无对应 limits 键（按 0 禁用处理）", feature)
        return 0
    if limit_key not in plan_limits:
        logger.warning(
            "limits 缺失 %s（feature=%s）→ 按 0 禁用处理；请确认套餐补齐该维度键",
            limit_key, feature,
        )
        return 0
    return int(plan_limits[limit_key])


def get_limits_for_plan(db, org_id: int, plan_id: str) -> Dict[str, Any]:
    """取套餐 limits（pricing.json 派生）；plan 未知时按 free 降级。"""
    from backend.services.billing.pricing_service import get_pricing_service
    normalized = plan_id or "free"
    try:
        return get_pricing_service().get_plan_limits(normalized) or {}
    except Exception as exc:
        logger.warning("获取套餐限额失败 plan=%s: %s", normalized, exc)
        return {}


# =============================================================================
# 计数函数（DB COUNT，不依赖路由层）
# =============================================================================

def count_active_websites(db, org_id: int) -> int:
    rows = db.execute_query(
        "SELECT COUNT(*) AS c FROM brand_profiles "
        "WHERE organization_id = ? AND status = 'active'",
        [org_id],
    )
    return int(rows[0]["c"]) if rows else 0


def count_saved_keywords(db, org_id: int) -> int:
    """关键词存量计数（P1b §3.3/§12）：按 organization_id 过滤（组织级口径）。

    ⚠️ 只加列不改查询 = 额度绕过口（「组织级 5 个」退化成「每人各 5 个」）——
    统计必须按组织，与列表两侧口径一致。
    """
    rows = db.execute_query(
        "SELECT COUNT(*) AS c FROM saved_keywords "
        "WHERE organization_id = ?",
        [org_id],
    )
    return int(rows[0]["c"]) if rows else 0


def count_members(db, org_id: int) -> int:
    rows = db.execute_query(
        "SELECT COUNT(*) AS c FROM organization_members WHERE organization_id = ?",
        [org_id],
    )
    return int(rows[0]["c"]) if rows else 0


def count_owner_members(db, org_id: int) -> int:
    rows = db.execute_query(
        "SELECT COUNT(*) AS c FROM organization_members "
        "WHERE organization_id = ? AND LOWER(role) = 'owner'",
        [org_id],
    )
    return int(rows[0]["c"]) if rows else 0


def count_published_contents(
    db,
    org_id: int,
    month_start=None,
) -> int:
    """COUNT(DISTINCT content_id) 按月窗口。month_start 兼容 datetime 或 ISO 字符串。

    NULL 安全口径（PM 决策 13 + PM 拍板升级）：
    `COUNT(DISTINCT x)` 忽略 NULL（标准 SQL 行为）—— batch 入口 content_id 可选
    （BatchPublishRequest.content_id: Optional[int]），不兜底会导致批量发布完全免费。

    计数键 = `COALESCE(content_id, -COALESCE(batch_id, id))`：
    - content_id 有值 → 按内容去重（决策 13，一篇发多平台记 1 次）
    - content_id NULL + batch_id 有值（batch 入口，INTEGER 批次号）→ 按批次去重
      （同一批次发 3 平台只计 1 次，消除旧 -id 口径「批量更费额度」的副作用）
    - 双保险：batch_id 也 NULL（存量行/无批次）→ 退回按行计 1 次（不漏计）

    注意：batch_id 必须是 INTEGER（TEXT hex 取负会塌成 0，灾难性少计）。
    """
    if month_start is None:
        start = _month_start_str()  # g203：_month_start_str 已过归一（空格分隔）
    elif isinstance(month_start, datetime):
        start = _normalize_month_start(month_start)  # g203：datetime → 归一串
    else:
        start = _normalize_month_start_str(str(month_start))  # g203：str → 归一串
    rows = db.execute_query(
        "SELECT COUNT(DISTINCT COALESCE(content_id, -COALESCE(batch_id, id))) AS c FROM publish_records "
        "WHERE organization_id = ? AND COALESCE(publish_time, created_at) >= ?",
        [org_id, start],
    )
    return int(rows[0]["c"]) if rows else 0


# =============================================================================
# 三个 checker（契约签名）
# =============================================================================

def check_keyword_quota(
    db,
    org_id: int,
    plan_id: str,
    delta: int = 1,
) -> Tuple[bool, int, int, Optional[str]]:
    """
    关键词存量额度 checker（P1b §12：资源总量型，非频次型）。

    count = saved_keywords WHERE organization_id=:org（组织级口径，决策 18）
    超限  = count + delta > max_keywords（新增前判断）
    删除立即释放（物理删，DB COUNT 实时）。
    边界：max_keywords==0 → 拒绝（禁用）；==-1 → 永不拒绝。
    限额唯一权威源 = pricing.json limits.max_keywords（禁止 keyword_expand ——
    keyword_expand 是「关键词扩展」功能限额，pro/agency 档 -1，误用会静默不限）。
    """
    limits = get_limits_for_plan(db, org_id, plan_id)
    limit = get_limit_for_feature(limits, "keyword")
    if limit == -1:
        return True, 0, -1, None
    if limit == 0:
        return False, 0, 0, REASON_PLAN_DISABLED
    usage = count_saved_keywords(db, org_id)
    allowed = usage + delta <= limit
    return allowed, usage, limit, REASON_LIMIT_EXCEEDED if not allowed else None


def check_website_quota(
    db,
    org_id: int,
    plan_id: str,
    delta: int = 1,
) -> Tuple[bool, int, int, Optional[str]]:
    """
    网站额度 checker（PM 决策 6/14c）。

    count = brand_profiles WHERE organization_id=:org AND status='active'
    超限  = count + delta > max_websites（新增前判断）
    归档释放：archived 不占额度。
    边界：max_websites==0 → 拒绝（禁用）；==-1 → 永不拒绝。
    """
    limits = get_limits_for_plan(db, org_id, plan_id)
    limit = get_limit_for_feature(limits, "website")
    if limit == -1:
        return True, 0, -1, None
    if limit == 0:
        return False, 0, 0, REASON_PLAN_DISABLED
    usage = count_active_websites(db, org_id)
    if usage + delta > limit:
        return False, usage, limit, REASON_LIMIT_EXCEEDED
    return True, usage, limit, None


def check_seat_quota(
    db,
    org_id: int,
    plan_id: str,
    delta: int = 1,
    exclude_owner: bool = True,
) -> Tuple[bool, int, int, Optional[str]]:
    """
    席位额度 checker（PM 决策 1/15）。

    成员行数 = organization_members 该 org 行数（邀请即建行，无 status）
    OWNER数  = 其中 role == 'owner'（小写）的行数
    usage    = 成员行数 - OWNER数（exclude_owner=True 时）
    超限     = usage + delta > max_seats

    PM 三个验证样例（max_seats=0 / agency 10）见契约文件第二节。
    """
    limits = get_limits_for_plan(db, org_id, plan_id)
    limit = get_limit_for_feature(limits, "seat")
    if limit == -1:
        return True, 0, -1, None
    if limit == 0:
        # max_seats=0 = 仅本人特例：排除 OWNER 后 usage 应为 0；新增任何人 → 拒绝
        total = count_members(db, org_id)
        excluded = count_owner_members(db, org_id) if exclude_owner else 0
        usage = max(total - excluded, 0)
        if delta > 0 and usage + delta > 0:
            return False, usage, 0, REASON_LIMIT_EXCEEDED
        return True, usage, 0, None
    total = count_members(db, org_id)
    excluded = count_owner_members(db, org_id) if exclude_owner else 0
    usage = max(total - excluded, 0)
    if usage + delta > limit:
        return False, usage, limit, REASON_LIMIT_EXCEEDED
    return True, usage, limit, None


def check_publish_quota(
    db,
    org_id: int,
    plan_id: str,
    month_start=None,
    delta: int = 1,
) -> Tuple[bool, int, int, Optional[str]]:
    """
    发布额度 checker（PM 决策 9/13/14/14b/12）。

    count = COUNT(DISTINCT COALESCE(content_id, -COALESCE(batch_id, id))) FROM publish_records
            WHERE organization_id=:org AND COALESCE(publish_time, created_at) >= month_start
    超限  = count + delta > max_publish_per_month
    边界：max==0 → 拒绝所有（free 定稿意图）；==-1 → 不限月度总量，但单批 ≤50 仍生效
          （delta > MAX_BATCH_SIZE → BATCH_TOO_LARGE，套餐无关）。
    month_start: datetime.datetime 或 ISO 字符串；None 时用 when 当前月 1 日。
    """
    limits = get_limits_for_plan(db, org_id, plan_id)
    limit = get_limit_for_feature(limits, "publish")
    if limit == -1:
        # 不限月度总量；单批 ≤50 硬上限仍生效（PM 决策 14b）
        if delta > MAX_BATCH_SIZE:
            return False, 0, -1, REASON_BATCH_TOO_LARGE
        return True, 0, -1, None
    if limit == 0:
        return False, 0, 0, REASON_PLAN_DISABLED
    if delta > MAX_BATCH_SIZE:
        return False, 0, limit, REASON_BATCH_TOO_LARGE
    usage = count_published_contents(db, org_id, month_start)
    if usage + delta > limit:
        return False, usage, limit, REASON_LIMIT_EXCEEDED
    return True, usage, limit, None


# =============================================================================
# 统一入口（路由层使用）：org/plan 解析 + checker 调度 + 抛错
# =============================================================================

def get_user_org_id(db, user_id: int) -> Optional[int]:
    """组织解析（PM 决策 23：薄委托唯一权威入口 org_context，保留签名仅兼容）。

    优先 organization_members（邀请即建行）→ 回落 users.organization_id，
    与 org_context.get_user_org / get_user_org_by_db 完全同源。
    两者都无 → None（无组织，走 REASON_NO_ORG 语义）。
    """
    from backend.services.org_context import get_user_org_by_db

    org = get_user_org_by_db(db, user_id)
    return int(org["id"]) if org and org.get("id") else None


def get_org_plan(db, org_id: int) -> str:
    rows = db.execute_query(
        "SELECT plan FROM organizations WHERE id = ?", [org_id]
    )
    if not rows:
        return "free"
    from backend.services.org_context import _normalize_plan
    return _normalize_plan(rows[0].get("plan"))


def check_resource_quota(
    db,
    feature: str,
    user_id: int,
    org_id: Optional[int] = None,
    delta: int = 1,
    exclude_owner: bool = True,
) -> Tuple[bool, int, int, Optional[str]]:
    """
    统一资源总量型配额检查（供路由调用；也便于 QA import 测）。

    返回 (allowed, usage, limit, reason_code)。超限由调用方用 raise_limit_error 抛出。
    """
    if org_id is None:
        org_id = get_user_org_id(db, user_id)
    if feature == "publish" and org_id is None:
        # PM 决策 14 方案 A：发布额度只允许按组织计数（user_id 兜底 = 额度绕过漏洞）。
        # org_id 解析失败/未加入组织 → 显式拒绝，不做按用户计数降级，也不静默放行。
        logger.warning("发布配额检查缺少 org_id（user_id=%s）：按组织计数是唯一口径，拒绝", user_id)
        return False, 0, 0, REASON_NO_ORG
    plan_id = get_org_plan(db, org_id) if org_id else "free"

    if feature == "website":
        allowed, usage, limit, reason = check_website_quota(db, org_id, plan_id, delta)
    elif feature == "seat":
        allowed, usage, limit, reason = check_seat_quota(
            db, org_id, plan_id, delta, exclude_owner
        )
    elif feature == "publish":
        allowed, usage, limit, reason = check_publish_quota(
            db, org_id, plan_id, delta=delta
        )
    elif feature in ("keyword", "keywords"):
        allowed, usage, limit, reason = check_keyword_quota(
            db, org_id, plan_id, delta
        )
    else:
        # 架构 §3.3：未知 feature = 配置错误，抛错而非静默放行。
        # 静默放行会让拼错的 feature 名绕过所有配额检查（额度漏洞）。
        raise ValueError(f"未知资源总量 feature 名: {feature!r}（合法: website/seat/publish/keyword）")

    return allowed, usage, limit, reason


def check_and_raise(
    db,
    feature: str,
    user_id: int,
    org_id: Optional[int] = None,
    delta: int = 1,
) -> None:
    """
    统一入口：检查超标则抛对应错误（路由直接调用）。

    - publish（月度频次型，PM 决策 9/13/14/14b）→ 429 PLAN_QUOTA_EXCEEDED
    - website / seat（资源总量型）→ 403 PLAN_LIMIT_EXCEEDED
    """
    if org_id is None:
        org_id = get_user_org_id(db, user_id)
    org_id_missing = (feature == "publish" and org_id is None)
    if org_id_missing:
        # PM 决策 14 方案 A：发布额度必须按组织计数；org_id None 时不做 user_id
        # 兜底（会静默绕过配额），显式拒绝。
        logger.warning("配额检查缺少 org_id（user_id=%s）：按组织计数是唯一口径，拒绝", user_id)
    plan_id = get_org_plan(db, org_id) if org_id else "free"

    allowed, usage, limit, reason = check_resource_quota(
        db, feature, user_id, org_id, delta
    )
    if org_id_missing:
        allowed = False
        reason = REASON_NO_ORG
    if allowed:
        return

    cn_plan = _cn_plan_name(plan_id)
    cn_feature = _cn_feature_name(feature)

    if reason == REASON_NO_ORG:
        # 账号未归属组织 = 组织主体缺失（403 PLAN_NO_ORG），不是额度/配额超限。
        # 前端据此显示「请加入组织」，不得误显示「额度已用完」（429 语义）。
        action_map = {"publish": "发布", "website": "创建网站", "seat": "添加成员"}
        raise PlanNoOrgError(
            quota_type=feature,
            action=action_map.get(feature, "执行此操作"),
        )
    elif reason == REASON_BATCH_TOO_LARGE:
        message = (
            f"单批发布最多 {MAX_BATCH_SIZE} 篇，当前批次 {delta} 篇。请分批发布。"
        )
    elif limit == 0:
        message = (
            f"您的{cn_plan}不包含{cn_feature}，升级到更高套餐即可使用。"
        )
    elif limit == -1:
        message = f"您的{cn_plan}对{cn_feature}不设上限。"
    elif usage > limit:
        # 降级后存量已超限 → 冻结态（403 PLAN_FREEZED，PM 决策 B1/B2）
        raise PlanFrozenError(
            quota_type=feature,
            limit=limit,
            current=usage,
            # §24 订正版：异常层 details.plan = 机器码（plan_id）；message 由
            # PlanFrozenError 内部 _cn_plan_name 转中文
            plan=plan_id,
            plan_id=plan_id,
        )
    elif feature in FREQUENCY_FEATURES:
        # BE-R2b / B-S5：与 QuotaExceededError 同口径 —— 文案写明具体重置日期
        # （此前写死「下月1日」，与 data.reset_at 不一致；走查「额度用尽未明示重置时间」）。
        from backend.core.month_window import utc_next_month_first

        _reset_at = utc_next_month_first().strftime("%Y-%m-%d")
        message = (
            f"您的{cn_plan}本月 {limit} 次{cn_feature}额度已用完（已用 {usage}/{limit}）。"
            f"额度将于 {_reset_at} 重置，或升级套餐立即提升。"
        )
    else:
        message = (
            f"您的{cn_plan}最多支持 {limit} 个{cn_feature}，"
            f"当前已有 {usage} 个。升级套餐可解锁更多。"
        )

    if feature in FREQUENCY_FEATURES:
        # 频次型（发布月度等）→ 429 PLAN_QUOTA_EXCEEDED
        raise PlanQuotaExceededError(
            quota_type=feature,
            limit=limit,
            current=usage,
            # §24 订正版：异常层 details.plan = 机器码（plan_id）；中文名只进 message
            # （handler 层 PLAN_NAMES_CN 转换响应体 data.plan，前端靠 plan_id 映射）
            plan=plan_id,
            plan_id=plan_id,
            message=message,
        )

    raise PlanLimitExceededError(
        quota_type=feature,
        limit=limit,
        current=usage,
        # §24 订正版：异常层 details.plan = 机器码（plan_id）；中文名只进 message
        plan=plan_id,
        plan_id=plan_id,
        message=message,
    )
