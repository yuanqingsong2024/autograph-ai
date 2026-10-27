#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
定价口径期望表 —— **唯一可编辑的期望值来源**

PM 裁决落地后，**只需修改本文件**即可让校验脚本收紧为严格断言，
不需要改动 `test_pricing_consistency.py` 的任何断言逻辑。

## 语义标签

| 标签 | 含义 | 数值表示 |
|---|---|---|
| `SEMANTIC_UNLIMITED` | 不限 | `-1` |
| `SEMANTIC_DISABLED` | 该维度不提供/禁用（能力关闭） | `0` |
| `SEMANTIC_LIMITED` | 有限额上限 | 正整数 |
| `SEMANTIC_SELF_ONLY` | 仅使用者本人，不开放团队席位扩展 | `0`（仅 seats 维度） |

## 待 PM 裁决项（已裁决：PM 决策 5 于 2026-10-27 落地，全部闭合 ✅）

| 项 | 最终取值 | 状态 |
|---|---|---|
| `free.max_publish_per_month` | `0`（禁用） | ✅ PM 决策 5 |
| `agency.max_publish_per_month` | `-1`（不限） | ✅ PM 决策 5 |
| `free.max_seats` / `pro.max_seats` | `0`（仅本人） | ✅ PM 决策 5 |
| `enterprise.price` | `null`（`Optional[int]`），price_display='定制' | ✅ 架构 §10 + PM 决策 3 |

## 收紧方式（已执行）

PM 决策 5 裁决后：`STRICT_SEMANTICS = True`，`EXPECTED_LIMITS` 已填准，
`ENTERPRISE_PRICE_ACCEPTED` 收紧为 `{None}`。脚本现为**严格断言**：
口径表每个字段精确匹配，不再走 `DASH_ACCEPTED` 容忍集合。

**严格模式下的失败信息**仍会输出「期望值 + 语义标签」——如
`0（禁用/不提供）` vs `0（仅使用者本人）` 语义不同，一眼可辨。
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

# =============================================================================
# 语义标签
# =============================================================================

SEMANTIC_UNLIMITED = "unlimited"
SEMANTIC_DISABLED = "disabled"
SEMANTIC_LIMITED = "limited"
SEMANTIC_SELF_ONLY = "self_only"

SEMANTIC_LABELS = {
    SEMANTIC_UNLIMITED: "不限",
    SEMANTIC_DISABLED: "禁用/不提供",
    SEMANTIC_LIMITED: "有限额",
    SEMANTIC_SELF_ONLY: "仅使用者本人",
}

#: 语义 → 合法数值集合（None 表示任意正整数）
SEMANTIC_VALUES = {
    SEMANTIC_UNLIMITED: {-1, -1.0, None},
    SEMANTIC_DISABLED: {0},
    SEMANTIC_LIMITED: None,   # 任意正整数
    SEMANTIC_SELF_ONLY: {0, 1},
}

#: 严格模式开关。PM 裁决落地后置 True。（已由 PM 决策 5 裁决：2026-10-27 收紧为严格断言）
STRICT_SEMANTICS = True

# =============================================================================
# 唯一口径：5 项资源上限（P1 拦截维度）+ 第 6 维透出
# =============================================================================

#: 口径表明确的 6 项资源上限（顺序即报告展示顺序）
#:
#: 注：第 6 维 `max_website_audit_per_month` 是 orchestrator T1 拆单（2026-10-27 第 4 轮）
#: 定稿维度（free=1 / pro=-1 / agency=-1 / enterprise=-1），QA 期望表已同步；
#: 若 PM 裁决后口径回退为 5 键，只改这里 + REQUIRED_API_LIMIT_KEYS 一处。
#:
#: **P1 拦截 vs 六维透出的区分**：Daniel 定稿表格列的「网站/生成/关键词/发布/席位」
#: **5 项**是 P1 阶段要做配额拦截的维度；`max_website_audit_per_month` 是定稿正文
#: 提到的**第 6 项额度**（免费版「审计每月 1 次」），P0/P1 阶段只要求**正确透出**，
#: 不需要像前 5 项那样做硬拦截。本表把 6 项都作为 limits 期望值校验（保持四/六处
#: 口径一致），但**不要**把它当成第 6 个拦截维度去改前端/后端的拦截逻辑。
LIMIT_FIELDS: List[str] = [
    "max_websites",
    "max_ai_generation_per_month",
    "max_keywords",
    "max_publish_per_month",
    "max_seats",
    "max_website_audit_per_month",
]

LIMIT_LABELS: Dict[str, str] = {
    "max_websites": "网站数",
    "max_ai_generation_per_month": "AI生成/月",
    "max_keywords": "关键词",
    "max_publish_per_month": "发布/月",
    "max_seats": "席位",
    "max_website_audit_per_month": "网站审计/月",
}

#: 口径表中写 `-` 的占位符（不提供额度承诺）
DASH = "-"

#: `-` 在未裁决前的容忍集合。裁决后按语义标签收紧。
DASH_ACCEPTED: set = {0, None, -1, -1.0, 1}

#: plan × limit 字段 → (期望值, 语义标签)
#:
#: 这是 **PM 裁决后唯一需要改动的表**。
EXPECTED_LIMITS: Dict[str, Dict[str, Tuple[Any, str]]] = {
    "free": {
        "max_websites": (1, SEMANTIC_LIMITED),
        "max_ai_generation_per_month": (30, SEMANTIC_LIMITED),
        "max_keywords": (5, SEMANTIC_LIMITED),
        "max_publish_per_month": (0, SEMANTIC_DISABLED),      # PM 决策 5：免费版不提供发布能力
        "max_seats": (0, SEMANTIC_SELF_ONLY),                  # PM 决策 5：仅使用者本人
        "max_website_audit_per_month": (1, SEMANTIC_LIMITED),  # T1 定稿
    },
    "pro": {
        "max_websites": (5, SEMANTIC_LIMITED),
        "max_ai_generation_per_month": (1000, SEMANTIC_LIMITED),
        "max_keywords": (50, SEMANTIC_LIMITED),
        "max_publish_per_month": (100, SEMANTIC_LIMITED),
        "max_seats": (0, SEMANTIC_SELF_ONLY),                  # PM 决策 5：仅使用者本人
        "max_website_audit_per_month": (-1, SEMANTIC_UNLIMITED),  # T1 定稿
    },
    "agency": {
        "max_websites": (20, SEMANTIC_LIMITED),
        "max_ai_generation_per_month": (5000, SEMANTIC_LIMITED),
        "max_keywords": (200, SEMANTIC_LIMITED),
        "max_publish_per_month": (-1, SEMANTIC_UNLIMITED),     # PM 决策 5：不限
        "max_seats": (10, SEMANTIC_LIMITED),
        "max_website_audit_per_month": (-1, SEMANTIC_UNLIMITED),  # T1 定稿
    },
    "enterprise": {
        "max_websites": (-1, SEMANTIC_UNLIMITED),
        "max_ai_generation_per_month": (-1, SEMANTIC_UNLIMITED),
        "max_keywords": (-1, SEMANTIC_UNLIMITED),
        "max_publish_per_month": (-1, SEMANTIC_UNLIMITED),
        "max_seats": (-1, SEMANTIC_UNLIMITED),
        "max_website_audit_per_month": (-1, SEMANTIC_UNLIMITED),  # T1 定稿
    },
}

# =============================================================================
# 唯一口径：4 档套餐基础字段
# =============================================================================

EXPECTED_PLAN_IDS: List[str] = ["free", "pro", "agency", "enterprise"]

EXPECTED_PLAN_NAMES: Dict[str, str] = {
    "free": "免费版",
    "pro": "专业版",
    "agency": "代理版",
    "enterprise": "企业版",
}

#: 价格期望值。enterprise 接受 null / 0 两种合规表达，但 price_display 必须含"定制"。
EXPECTED_PRICES: Dict[str, Any] = {
    "free": 0,
    "pro": 99,
    "agency": 299,
    "enterprise": "定制",
}

#: enterprise 的 price 允许的数值表达（PM 决策 3 + 架构 §10：收紧为仅 null）
#:
#: `Optional[int]` 保持 `None` 是正确实现：回落成 0 会被前端当免费档渲染。
ENTERPRISE_PRICE_ACCEPTED: set = {None}

#: enterprise 的 price 在跨源比对时的归一目标（null / 0 / "定制" 视为同一语义）
ENTERPRISE_PRICE_NORMALIZED = "定制"

#: price_display 必须包含的文案（按 plan）
EXPECTED_PRICE_DISPLAY: Dict[str, str] = {
    "free": "¥0",
    "pro": "99",
    "agency": "299",
    "enterprise": "定制",
}

#: 周期期望值
EXPECTED_PERIODS: Dict[str, str] = {
    "free": "永久",
    "pro": "月",
    "agency": "月",
    "enterprise": "定制",
}

# =============================================================================
# excluded_features 期望
# =============================================================================

#: 免费版 excluded_features 必须恰好包含这 4 个 key（key → 文案）
EXPECTED_FREE_EXCLUDED_KEYS: Dict[str, str] = {
    "answer_block_optimization": "Answer Block 优化",
    "batch_generation": "批量生成",
    "multi_platform_publish": "多平台发布",
    "api_access": "API 访问",
}

#: 这些 key 不得出现在 free 的 features（included 权益）里
FREE_EXCLUDED_FROM_FEATURES: List[str] = [
    "answer_block_optimization",
    "batch_generation",
    "multi_platform_publish",
    "api_access",
]

#: excluded_features 期望为空的 plan
EXPECTED_EMPTY_EXCLUDED_PLANS: List[str] = ["pro", "agency", "enterprise"]

# =============================================================================
# limits key set 严格性
# =============================================================================

#: /plans 返回的 limits 必须**恰好**是这 5 个键（不多不少）
REQUIRED_API_LIMIT_KEYS: set = set(LIMIT_FIELDS)

#: 历史上出现过的旧短名（后端兼容字段），出现即视为不一致
LEGACY_LIMIT_KEYS: set = {
    "sites",
    "ai_generations_per_month",
    "keywords",
    "articles_per_month",
    "seats",
}

# =============================================================================
# 措辞与支付方式红线
# =============================================================================

FORBIDDEN_FEATURE_WORDS: Tuple[str, ...] = ("规划中", "实验")

FORBIDDEN_PAYMENT_WORDS: Tuple[str, ...] = ("微信支付", "支付宝", "钱包", "银行转账")

# =============================================================================
# 旧标识扫描
# =============================================================================

#: 旧 plan id
LEGACY_PLAN_IDS: Tuple[str, ...] = ("personal", "team")

#: 旧套餐名
LEGACY_PLAN_NAMES: Tuple[str, ...] = ("个人版", "团队版")

#: 旧价格（上下文相关：仅在定价语境下匹配）
LEGACY_PRICE_VALUES: Tuple[int, ...] = (19, 499, 999)

#: 免费版旧口径价格 100 —— 必须按价格上下文判断，不能一刀切
LEGACY_FREE_PRICE_VALUES: Tuple[int, ...] = (100,)

#: 判定"该行处于定价语境"的关键词
PRICE_CONTEXT_KEYWORDS: Tuple[str, ...] = (
    "price", "价格", "定价", "¥", "￥", "元", "plan", "套餐", "订阅",
)

#: 模型 token 计费字段名 —— 出现即排除，避免把模型单价误判为套餐旧价
#:
#: 例：`"input_price": 0.14` / `"output_price": 2.19` 属 AI 供应商计费，
#: 与套餐定价无关，不能触发"旧价格残留"告警。
MODEL_PRICE_FIELD_NAMES: Tuple[str, ...] = (
    "input_price",
    "output_price",
    "unit_price",
    "token_price",
    "per_1k",
    "per_1m",
    "model_price",
    "input_cost",
    "output_cost",
)

#: 旧价格扫描的目录豁免（相对仓库根的路径片段）
#:
#: 说明：豁免是**显式登记**的，不是静默漏检。每条都给出原因，便于复核。
SCAN_EXEMPT_PATHS: Dict[str, str] = {
    "workspace": "QA 报告与 PM 核验记录，需引用旧名/旧价描述待修项",
    "docs/design": "P0 架构方案文档，内容是「旧值 → 新值」的改造清单",
    "autograph-content-sdk": "独立 SDK，不属本项目定价口径范围",
    "docs/qa": "QA 自身产出的校验文档",
    "backend/tests": "测试用例中的故意错误样本/历史断言，非产品残留",
    "frontend/src/test": "前端测试目录",
}

#: 旧 plan id 扫描的目录豁免（与 SCAN_EXEMPT_PATHS 分开，因为理由不同）
#:
#: 注意：`backend/tests` **不**在 plan id 豁免里 —— 测试代码引用旧 plan id
#: 同样是残留，需与生产代码一并整改。
#:
#: 注意：`frontend/src/test` **也不**在此目录豁免表 —— 前端测试故意用旧 plan id
#: 构造数据验证 normalizePlanId 兼容映射（personal→pro / team→agency，
#: PM 决策 4 读取侧兼容）属合法测试姿势，但为防「测试里真残留旧 id 不被发现」，
#: 采用**块级豁免**（仅在 it/describe 标题含兼容映射标记的块内放行），
#: 逻辑见 test_pricing_consistency.py 的 _FRONTEND_COMPAT_TEST_BLOCK_MARKERS。
#: 生产代码（frontend/src 非 test）不受任何豁免，旧 id 残留必红。
PLAN_ID_SCAN_EXEMPT_PATHS: Dict[str, str] = {
    "workspace": "QA 报告引用旧 id 描述待修项",
    "docs/design": "架构方案文档列出待清理的旧 id",
    "autograph-content-sdk": "独立 SDK，不属本项目定价口径范围",
    "docs/qa": "QA 自身产出的校验文档",
}
