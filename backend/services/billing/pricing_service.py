#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
定价服务（Pricing Service）

从仓库根目录的 `pricing.json` 加载套餐与额度配置，作为**唯一定价数据源**。

设计要点：
- 启动时加载，缺失或解析失败直接抛错（fail-fast），不回退到硬编码旧价
- 对外暴露三个能力：
  - get_plans()          -> List[Dict]（API 响应结构，兼容前端 BillingPlan）
  - get_plan(plan_id)    -> Optional[Dict]
  - get_plan_limits(plan_id) -> Optional[Dict]（额度维度）
- 归一化层把 pricing.json 的原始结构映射为统一的内部 PlanSpec，
  schema 变化时只需调整 `_normalize_plan` / `_normalize_limits`。

价格定稿（Daniel）：free 0 / pro 99 / agency 299 / enterprise 定制
"""

from __future__ import annotations

import json
import logging
import os
import sys
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_project_root = os.path.dirname(_backend_dir)

for _p in [_project_root, _backend_dir]:
    if _p not in sys.path:
        sys.path.insert(0, _p)


# =============================================================================
# 常量
# =============================================================================

# 定价文件位置：仓库根目录 pricing.json
PRICING_FILE_NAME = "pricing.json"

# 额度维度（6 个资源维度，enterprise 用 -1 表示不限）
# 注意：max_website_audit_per_month 是定稿第 6 维度（free=1/pro=-1/agency=-1/enterprise=-1），
# QA 的 REQUIRED_API_LIMIT_KEYS 已要求 API 键集与此一致。
LIMIT_KEYS = (
    "max_websites",
    "max_ai_generation_per_month",
    "max_keywords",
    "max_publish_per_month",
    "max_seats",
    "max_website_audit_per_month",
)

# 固定的四档套餐（顺序即展示顺序）
EXPECTED_PLAN_IDS = ("free", "pro", "agency", "enterprise")

# Daniel 定稿价格（元/月）；enterprise 为 None 表示定制价
CANONICAL_PRICES: Dict[str, Optional[int]] = {
    "free": 0,
    "pro": 99,
    "agency": 299,
    "enterprise": None,
}

# 定制价展示文案
CUSTOM_PRICE_DISPLAY = "定制"

# 人民币符号
CURRENCY_SYMBOL = "¥"

# 周期别名归一化（pricing.json → API 展示）
PERIOD_ALIASES: Dict[str, str] = {
    "month": "月",
    "monthly": "月",
    "monthly_subscription": "月",
    "per_month": "月",
    "月": "月",
    "月付": "月",
    "year": "年",
    "yearly": "年",
    "annual": "年",
    "permanent": "永久",
    "forever": "永久",
    "lifetime": "永久",
    "永久": "永久",
    "custom": "定制",
    "customized": "定制",
    "定制": "定制",
}


# =============================================================================
# 异常
# =============================================================================

class PricingConfigError(RuntimeError):
    """定价配置错误（文件缺失 / 解析失败 / 结构非法）"""


# =============================================================================
# 内部数据模型
# =============================================================================

@dataclass
class PlanSpec:
    """套餐规格（内部统一模型）"""
    id: str
    name: str
    price: Optional[int]                     # 元/月；enterprise 为 None（定制价）
    price_display: str                     # 展示文案，如 "免费" / "¥99" / "定制"
    period: Optional[str] = None          # "月" / "永久" / "定制"
    period_display: Optional[str] = None  # 原始展示文案 "/月"
    tagline: Optional[str] = None
    description: Optional[str] = None
    featured: bool = False
    contact_sales: bool = False
    contact_email: Optional[str] = None      # 销售联系邮箱（部署配置，见 _sales_contact_email）
    features: List[str] = field(default_factory=list)            # 简版字符串数组（向后兼容）
    feature_items: List[Dict[str, Any]] = field(default_factory=list)  # 结构化权益
    excluded_features: List[Dict[str, Any]] = field(default_factory=list)  # 不含能力
    capabilities: Dict[str, bool] = field(default_factory=dict)
    limits: Dict[str, int] = field(default_factory=dict)         # 恰好 5 个 max_* 键
    is_custom_price: bool = False

    def to_api_dict(self) -> Dict[str, Any]:
        """
        转成 API 响应结构。

        保持前端 BillingPlan 兼容：
          { id: string, name: string, price: number, features: string[] }
        新增字段：
          price_display / feature_items / excluded_features / limits / period /
          description / featured / capabilities

        注意：limits 恰好输出 5 个 max_* 键（不多不少），保证四处口径一致。
        """
        return {
            "id": self.id,
            "name": self.name,
            "price": self.price,
            "price_display": self.price_display,
            "period": self.period,
            "period_display": self.period_display,
            "description": self.description or self.tagline,
            "tagline": self.tagline,
            "featured": self.featured,
            "contact_sales": self.contact_sales,
            "contact_email": self.contact_email,
            "features": list(self.features),
            "feature_items": [dict(item) for item in self.feature_items],
            "excluded_features": [dict(item) for item in self.excluded_features],
            "capabilities": dict(self.capabilities),
            "limits": {k: self.limits[k] for k in LIMIT_KEYS if k in self.limits},
        }


# =============================================================================
# 定价服务
# =============================================================================

class PricingService:
    """定价服务（单例）"""

    _instance: Optional["PricingService"] = None
    _instance_lock = threading.Lock()

    def __init__(self, pricing_file: Optional[str] = None, autoload: bool = True):
        self.pricing_file = pricing_file or self._default_pricing_file()
        self._plans: Dict[str, PlanSpec] = {}
        self._loaded = False
        self._lock = threading.RLock()

        if autoload:
            self.load()

    # -- 单例 ------------------------------------------------------------
    @classmethod
    def get_instance(cls, pricing_file: Optional[str] = None) -> "PricingService":
        """获取单例（首次调用时加载）"""
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = cls(pricing_file=pricing_file)
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """重置单例（测试用）"""
        with cls._instance_lock:
            cls._instance = None

    # -- 路径 ------------------------------------------------------------
    @staticmethod
    def _default_pricing_file() -> str:
        """默认定价文件路径：仓库根目录 pricing.json"""
        return os.path.join(_project_root, PRICING_FILE_NAME)

    # -- 加载 ------------------------------------------------------------
    def load(self) -> Dict[str, PlanSpec]:
        """
        加载 pricing.json。

        失败时抛 PricingConfigError（fail-fast），不做静默回退。
        """
        with self._lock:
            if not os.path.exists(self.pricing_file):
                raise PricingConfigError(
                    f"定价配置文件不存在: {self.pricing_file}。"
                    "定价必须来自唯一数据源 pricing.json，不允许回退到硬编码价格。"
                )

            try:
                with open(self.pricing_file, "r", encoding="utf-8") as f:
                    raw = json.load(f)
            except json.JSONDecodeError as e:
                raise PricingConfigError(
                    f"定价配置文件解析失败: {self.pricing_file} - {e}"
                ) from e
            except OSError as e:
                raise PricingConfigError(
                    f"定价配置文件读取失败: {self.pricing_file} - {e}"
                ) from e

            plans = self._parse_plans(raw)
            self._validate(plans)

            self._plans = plans
            self._loaded = True
            logger.info(
                "✅ 定价配置加载成功: %s（%d 档套餐）",
                self.pricing_file, len(plans),
            )
            return self._plans

    def _parse_plans(self, raw: Any) -> Dict[str, PlanSpec]:
        """解析 pricing.json 原始结构为内部 PlanSpec 映射"""
        if not isinstance(raw, dict):
            raise PricingConfigError(
                f"定价配置根节点必须是对象，实际为 {type(raw).__name__}"
            )

        raw_plans = raw.get("plans")
        if raw_plans is None:
            raise PricingConfigError("定价配置缺少 'plans' 字段")

        # 支持两种形态：
        #   A) "plans": [ {id, ...}, ... ]        （数组）
        #   B) "plans": { "free": {...}, ... }    （对象映射）
        if isinstance(raw_plans, list):
            items = []
            for entry in raw_plans:
                if not isinstance(entry, dict):
                    raise PricingConfigError(
                        f"plans 数组元素必须是对象，实际为 {type(entry).__name__}"
                    )
                plan_id = entry.get("id")
                if not plan_id:
                    raise PricingConfigError("plans 数组元素缺少 'id' 字段")
                items.append((str(plan_id), entry))
        elif isinstance(raw_plans, dict):
            items = [(str(k), v) for k, v in raw_plans.items()]
        else:
            raise PricingConfigError(
                f"'plans' 必须是数组或对象，实际为 {type(raw_plans).__name__}"
            )

        if not items:
            raise PricingConfigError("定价配置中没有任何套餐")

        plans: Dict[str, PlanSpec] = {}
        for plan_id, entry in items:
            if not isinstance(entry, dict):
                raise PricingConfigError(f"套餐 '{plan_id}' 定义必须是对象")
            plans[plan_id] = self._normalize_plan(plan_id, entry)

        return plans

    @staticmethod
    def _sales_contact_email() -> Optional[str]:
        """
        读取销售联系邮箱（部署配置，非定价口径）。

        运营邮箱属于**部署配置**，因此不写入 pricing.json（唯一事实源只承载
        价格 / 权益 / 额度）。来源优先级：
          1. 环境变量 SALES_CONTACT_EMAIL
          2. 未配置 → None（前端自行降级，不返回假邮箱）
        """
        raw = os.environ.get("SALES_CONTACT_EMAIL")
        if not raw:
            return None
        email = str(raw).strip()
        return email or None

    def _normalize_plan(self, plan_id: str, entry: Dict[str, Any]) -> PlanSpec:
        """归一化单个套餐定义"""
        name = entry.get("name") or plan_id
        price = self._extract_price(plan_id, entry)
        is_custom = self._is_custom_price(plan_id, entry, price)
        features, feature_items = self._extract_features(entry)
        # 双通道契约（架构师 §10 修订定案）：
        # - features string[] 必须纯净（只含 included=true 项，_extract_features 已保证）
        # - feature_items 允许附带 included=false 项（excluded 合并进来，防御性冗余，
        #   消费方必须过滤；前端 normalizeFeatures 已做 included!==false 判定）
        # - excluded_features 独立数组保留（主契约，程序化消费方使用）
        excluded_features = self._extract_excluded_features(entry)
        feature_items = feature_items + [
            {"key": item.get("key"), "text": str(item["text"]), "included": False}
            for item in excluded_features
            if item.get("text")
        ]
        limits = self._extract_limits(entry)
        capabilities = self._extract_capabilities(entry)
        period = self._normalize_period(entry.get("period"))
        price_display = self._build_price_display(plan_id, entry, price, is_custom)

        return PlanSpec(
            id=plan_id,
            name=str(name),
            price=price,
            price_display=price_display,
            period=period,
            period_display=entry.get("period_display"),
            tagline=entry.get("tagline"),
            description=entry.get("description") or entry.get("tagline"),
            featured=bool(entry.get("featured", False)),
            contact_sales=bool(entry.get("contact_sales", False)),
            contact_email=self._sales_contact_email(),
            features=features,
            feature_items=feature_items,
            excluded_features=excluded_features,
            capabilities=capabilities,
            limits=limits,
            is_custom_price=is_custom,
        )

    def _extract_price(self, plan_id: str, entry: Dict[str, Any]) -> Optional[int]:
        """
        提取价格（统一为元/月整数）。

        定制价（enterprise）返回 None，API 响应中表现为 JSON null，
        由 price_display 展示"定制"。
        """
        raw_price = entry.get("price")
        if raw_price is None:
            raw_price = entry.get("price_cny", entry.get("amount"))

        if raw_price is None:
            # 定制价（enterprise）允许无价格
            if plan_id == "enterprise":
                return None
            raise PricingConfigError(f"套餐 '{plan_id}' 缺少价格字段")

        if isinstance(raw_price, bool):
            raise PricingConfigError(f"套餐 '{plan_id}' 价格类型非法: {raw_price!r}")

        if isinstance(raw_price, str):
            stripped = raw_price.strip()
            if stripped in ("定制", "custom", "Custom"):
                return None
            try:
                return int(float(stripped.rstrip("元").strip()))
            except ValueError as e:
                raise PricingConfigError(
                    f"套餐 '{plan_id}' 价格无法解析: {raw_price!r}"
                ) from e

        if isinstance(raw_price, (int, float)):
            # 价格单位统一为元（schema 定稿：price 单位为元，非分）
            return int(raw_price)

        raise PricingConfigError(f"套餐 '{plan_id}' 价格类型非法: {type(raw_price).__name__}")

    def _is_custom_price(self, plan_id: str, entry: Dict[str, Any], price: Optional[int]) -> bool:
        """判断是否为定制价"""
        raw_price = entry.get("price")
        if isinstance(raw_price, str) and raw_price.strip() in ("定制", "custom", "Custom"):
            return True
        if price is None:
            return True
        if plan_id == "enterprise":
            return True
        if entry.get("is_custom") is True:
            return True
        return False

    def _build_price_display(
        self, plan_id: str, entry: Dict[str, Any], price: Optional[int], is_custom: bool
    ) -> str:
        """
        构建展示文案。

        优先使用 pricing.json 的显式 price_display 字段（唯一事实源）；
        缺失时按规则兜底。
        """
        raw_display = entry.get("price_display")
        if raw_display:
            return str(raw_display)
        if is_custom:
            return CUSTOM_PRICE_DISPLAY
        if price == 0:
            return "免费"
        return f"{CURRENCY_SYMBOL}{price}"

    def _extract_excluded_features(self, entry: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        提取 excluded_features（不含能力清单）。

        统一为结构化列表 [{key, text}]；缺失时返回空数组。
        """
        raw = entry.get("excluded_features")
        if raw is None:
            return []
        if not isinstance(raw, list):
            raise PricingConfigError(
                f"excluded_features 必须是数组，实际为 {type(raw).__name__}"
            )

        out: List[Dict[str, Any]] = []
        for item in raw:
            if isinstance(item, str):
                out.append({"key": None, "text": item})
            elif isinstance(item, dict):
                text = item.get("text") or item.get("label") or item.get("name")
                if text is None:
                    raise PricingConfigError(
                        f"excluded_features 元素缺少文本字段: {item!r}"
                    )
                norm_item: Dict[str, Any] = {"key": item.get("key"), "text": str(text)}
                if item.get("tip"):
                    norm_item["tip"] = str(item["tip"])
                out.append(norm_item)
            else:
                raise PricingConfigError(
                    f"excluded_features 元素类型非法: {type(item).__name__}"
                )
        return out

    def _normalize_period(self, raw_period: Any) -> Optional[str]:
        """周期归一化（month → 月 等）"""
        if raw_period is None:
            return None
        key = str(raw_period).strip()
        if not key:
            return None
        return PERIOD_ALIASES.get(key.lower(), PERIOD_ALIASES.get(key, key))

    def _extract_features(
        self, entry: Dict[str, Any]
    ) -> tuple:
        """
        提取权益。

        Returns:
            (features: List[str], feature_items: List[Dict])
            - features 是字符串数组（向后兼容前端旧 BillingPlan）
            - feature_items 是结构化列表 [{text, included, tip?}]
        """
        raw_features = entry.get("features", entry.get("highlights", []))
        if raw_features is None:
            return [], []

        if isinstance(raw_features, str):
            return [raw_features], [{"text": raw_features, "included": True}]

        if not isinstance(raw_features, list):
            raise PricingConfigError(
                f"features 必须是数组或字符串，实际为 {type(raw_features).__name__}"
            )

        features: List[str] = []
        items: List[Dict[str, Any]] = []
        for item in raw_features:
            if isinstance(item, str):
                features.append(item)
                items.append({"text": item, "included": True})
            elif isinstance(item, dict):
                text = item.get("text") or item.get("label") or item.get("name")
                if text is None:
                    raise PricingConfigError(f"features 元素缺少文本字段: {item!r}")
                included = item.get("included")
                if included is None:
                    included = True
                included = bool(included)
                norm_item: Dict[str, Any] = {"text": str(text), "included": included}
                if item.get("tip"):
                    norm_item["tip"] = str(item["tip"])
                items.append(norm_item)
                if included:
                    features.append(str(text))
            else:
                raise PricingConfigError(
                    f"features 元素类型非法: {type(item).__name__}"
                )

        return features, items

    def _extract_capabilities(self, entry: Dict[str, Any]) -> Dict[str, bool]:
        """提取能力开关"""
        raw = entry.get("capabilities", {})
        if raw is None:
            return {}
        if not isinstance(raw, dict):
            raise PricingConfigError(
                f"capabilities 必须是对象，实际为 {type(raw).__name__}"
            )
        return {str(k): bool(v) for k, v in raw.items()}

    def _extract_limits(self, entry: Dict[str, Any]) -> Dict[str, int]:
        """
        提取 limits。

        API 响应输出 LIMIT_KEYS 定义的 6 个口径键（max_* ），值与唯一事实源
        pricing.json 一致（0=不提供 / -1=不限）；不输出非口径键，避免口径分裂。
        注意：max_website_audit_per_month 是定稿第 6 维度（free=1/pro=-1/agency=-1/enterprise=-1），
        **只透出、不拦截**（P1 拦截五项：网站/生成/关键词/发布/席位）。
        """
        raw_limits = entry.get("limits")
        if raw_limits is None:
            # 兼容 limits 平铺在 plan 顶层
            raw_limits = {k: entry[k] for k in entry if k.startswith("max_")} or None

        if raw_limits is None:
            raw_limits = {}

        if not isinstance(raw_limits, dict):
            raise PricingConfigError(
                f"limits 必须是对象，实际为 {type(raw_limits).__name__}"
            )

        limits: Dict[str, int] = {}
        for key in LIMIT_KEYS:
            raw_value = raw_limits.get(key)
            if raw_value is None:
                # null 表示"定稿未规定"，沿用 quota_engine 取值 → 0
                limits[key] = 0
                continue
            if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
                raise PricingConfigError(
                    f"limits.{key} 必须是数字，实际为 {type(raw_value).__name__}"
                )
            limits[key] = int(raw_value)

        return limits

    def _validate(self, plans: Dict[str, PlanSpec]) -> None:
        """校验套餐集合的完整性与价格一致性"""
        missing = [pid for pid in EXPECTED_PLAN_IDS if pid not in plans]
        if missing:
            raise PricingConfigError(
                f"定价配置缺少必需套餐: {', '.join(missing)}（期望 {', '.join(EXPECTED_PLAN_IDS)}）"
            )

        for plan_id, expected_price in CANONICAL_PRICES.items():
            plan = plans.get(plan_id)
            if plan is None:
                continue
            if expected_price is None:
                # 定制价：price 应为 None（JSON null）
                if plan.price is not None:
                    raise PricingConfigError(
                        f"套餐 '{plan_id}' 定制价应为 null，配置为 {plan.price}"
                    )
                continue
            if plan.price != expected_price:
                raise PricingConfigError(
                    f"套餐 '{plan_id}' 价格与定稿不一致: "
                    f"配置 {plan.price}，定稿 {expected_price}"
                )

        for plan_id, plan in plans.items():
            missing_limits = [k for k in LIMIT_KEYS if k not in plan.limits]
            if missing_limits:
                raise PricingConfigError(
                    f"套餐 '{plan_id}' 缺少额度维度: {', '.join(missing_limits)}"
                )

    # -- 对外 API --------------------------------------------------------
    def get_plans(self) -> List[Dict[str, Any]]:
        """
        获取所有套餐（API 响应结构）

        Returns:
            [{"id", "name", "price", "price_display", "features", "limits", ...}, ...]
        """
        self._ensure_loaded()
        with self._lock:
            return [
                self._plans[pid].to_api_dict()
                for pid in EXPECTED_PLAN_IDS
                if pid in self._plans
            ]

    def get_plan(self, plan_id: str) -> Optional[Dict[str, Any]]:
        """
        获取单个套餐

        Args:
            plan_id: 套餐 ID

        Returns:
            套餐字典，未找到返回 None
        """
        self._ensure_loaded()
        with self._lock:
            plan = self._plans.get(plan_id)
            return plan.to_api_dict() if plan else None

    def get_plan_limits(self, plan_id: str) -> Optional[Dict[str, int]]:
        """
        获取单个套餐的额度限制

        Args:
            plan_id: 套餐 ID

        Returns:
            {"max_websites", "max_ai_generation_per_month", "max_keywords",
             "max_publish_per_month", "max_seats", ...}
            未找到返回 None
        """
        self._ensure_loaded()
        with self._lock:
            plan = self._plans.get(plan_id)
            return dict(plan.limits) if plan else None

    def get_plan_price(self, plan_id: str) -> Optional[int]:
        """
        获取单个套餐价格（元/月）。

        定制价套餐（enterprise）返回 None。
        """
        self._ensure_loaded()
        with self._lock:
            plan = self._plans.get(plan_id)
            return plan.price if plan else None

    def is_unlimited(self, plan_id: str, limit_key: str) -> bool:
        """判断某额度维度是否不限（-1）"""
        limits = self.get_plan_limits(plan_id)
        if not limits:
            return False
        return limits.get(limit_key, 0) == -1

    def _ensure_loaded(self) -> None:
        """确保已加载（未加载则加载）"""
        if not self._loaded:
            self.load()


# =============================================================================
# 模块级便捷函数
# =============================================================================

def get_pricing_service() -> PricingService:
    """获取定价服务单例"""
    return PricingService.get_instance()


def load_pricing(pricing_file: Optional[str] = None) -> Dict[str, PlanSpec]:
    """便捷函数：加载并返回套餐映射"""
    svc = PricingService(pricing_file=pricing_file)
    return svc._plans
