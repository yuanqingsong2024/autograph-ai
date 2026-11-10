#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
定价服务单元测试

覆盖：
- 4 档价格正确（free 0 / pro 99 / agency 299 / enterprise 定制）
- limits 完整性（5 个维度，enterprise 为 -1）
- 加载失败抛错（文件缺失 / 解析失败 / 结构非法 / 价格不一致）
- API 响应结构兼容前端 BillingPlan
"""

import sys
import os
import json
import tempfile

# ⚠️ BUG-040 合入修复：去掉把「兄弟 worktree（autograph-pricing/backend）」硬编码
# insert 到 sys.path 最前的行为 —— backend 是无 __init__.py 的 namespace 包，该路径
# 一旦置顶，backend.services.* 全部解析到 autograph-pricing 副本（其内容停留在旧链，
# 例如 save_draft 仍是单数表），与本 worktree 的复数表实现产生分歧导致假红/假绿。
# 本测试被测对象是本 worktree 的 pricing_service（与 autograph-pricing 副本同源一致），
# 直接走 conftest 注入的常规 sys.path 即可。
import pytest

from backend.services.billing.pricing_service import (
    PricingService,
    PricingConfigError,
    LIMIT_KEYS,
    EXPECTED_PLAN_IDS,
    CANONICAL_PRICES,
)


# =============================================================================
# 测试数据
# =============================================================================

VALID_PRICING = {
    "schema_version": "1.0.0",
    "currency": "CNY",
    "plans": [
        {
            "id": "free",
            "name": "免费版",
            "tagline": "适合个人体验与单站点试用",
            "featured": False,
            "contact_sales": False,
            "price": 0,
            "price_display": "¥0",
            "period": "永久",
            "period_display": "免费永久",
            "limits": {
                "max_websites": 1,
                "max_ai_generation_per_month": 30,
                "max_keywords": 5,
                "max_publish_per_month": 0,
                "max_seats": 0,
                "max_website_audit_per_month": 1,
            },
            "capabilities": {"basic_seo": True, "geo_score": True, "api_access": False},
            "features": [
                {"key": "websites", "text": "1 个网站", "included": True},
                {"key": "ai_generation", "text": "每月 30 次 AI 生成", "included": True},
            ],
            "excluded_features": [
                {"key": "answer_block_optimization", "text": "Answer Block 优化"},
                {"key": "batch_generation", "text": "批量生成"},
                {"key": "multi_platform_publish", "text": "多平台发布"},
                {"key": "api_access", "text": "API 访问"},
            ],
        },
        {
            "id": "pro",
            "name": "专业版",
            "tagline": "适合专业内容创作者与多站点运营",
            "featured": True,
            "contact_sales": False,
            "price": 99,
            "price_display": "¥99",
            "period": "month",
            "period_display": "/月",
            "limits": {
                "max_websites": 5,
                "max_ai_generation_per_month": 1000,
                "max_keywords": 50,
                "max_publish_per_month": 100,
                "max_seats": 0,
                "max_website_audit_per_month": -1,
            },
            "capabilities": {"advanced_seo": True, "api_access": False},
            "features": [
                {"key": "websites", "text": "5 个网站", "included": True},
                {"key": "ai_generation", "text": "每月 1000 次 AI 生成", "included": True},
            ],
        },
        {
            "id": "agency",
            "name": "代理版",
            "tagline": "适合代理机构和交付团队",
            "featured": False,
            "contact_sales": False,
            "price": 299,
            "price_display": "¥299",
            "period": "month",
            "period_display": "/月",
            "limits": {
                "max_websites": 20,
                "max_ai_generation_per_month": 5000,
                "max_keywords": 200,
                "max_publish_per_month": -1,
                "max_seats": 10,
                "max_website_audit_per_month": -1,
            },
            "capabilities": {"api_access": True, "white_label": True},
            "features": [
                {"key": "websites", "text": "20 个网站", "included": True},
                {"key": "seats", "text": "10 个团队席位", "included": True},
            ],
        },
        {
            "id": "enterprise",
            "name": "企业版",
            "tagline": "适合大型企业私有部署与合规要求",
            "featured": False,
            "contact_sales": True,
            "price": None,
            "price_display": "定制",
            "period": "定制",
            "period_display": "定制",
            "limits": {
                "max_websites": -1,
                "max_ai_generation_per_month": -1,
                "max_keywords": -1,
                "max_publish_per_month": -1,
                "max_seats": -1,
                "max_website_audit_per_month": -1,
            },
            "capabilities": {"sso": True, "sla": True},
            "features": [
                {"key": "websites", "text": "不限网站数量", "included": True},
                {"key": "sso", "text": "SSO 单点登录", "included": True},
            ],
        },
    ],
}


def write_pricing(data, tmp_path):
    """写入临时 pricing.json 并返回路径"""
    p = os.path.join(str(tmp_path), "pricing.json")
    with open(p, "w", encoding="utf-8") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, ensure_ascii=False)
    return p


# =============================================================================
# 加载测试
# =============================================================================

class TestPricingLoad:
    """测试定价加载"""

    def test_load_valid_file(self, tmp_path):
        """测试正常加载"""
        path = write_pricing(VALID_PRICING, tmp_path)
        svc = PricingService(pricing_file=path)
        assert svc._loaded is True
        assert len(svc._plans) == 4

    def test_load_missing_file_raises(self, tmp_path):
        """测试文件缺失时抛错（fail-fast）"""
        missing = os.path.join(str(tmp_path), "does_not_exist.json")
        with pytest.raises(PricingConfigError) as exc:
            PricingService(pricing_file=missing)
        assert "不存在" in str(exc.value)

    def test_load_invalid_json_raises(self, tmp_path):
        """测试 JSON 解析失败时抛错"""
        path = write_pricing("{ this is not valid json ", tmp_path)
        with pytest.raises(PricingConfigError) as exc:
            PricingService(pricing_file=path)
        assert "解析失败" in str(exc.value)

    def test_missing_plans_key_raises(self, tmp_path):
        """测试缺少 plans 字段时抛错"""
        path = write_pricing({"version": "1.0"}, tmp_path)
        with pytest.raises(PricingConfigError) as exc:
            PricingService(pricing_file=path)
        assert "plans" in str(exc.value)

    def test_missing_required_plan_raises(self, tmp_path):
        """测试缺少必需套餐时抛错"""
        data = json.loads(json.dumps(VALID_PRICING))
        data["plans"] = [p for p in data["plans"] if p["id"] != "agency"]
        path = write_pricing(data, tmp_path)
        with pytest.raises(PricingConfigError) as exc:
            PricingService(pricing_file=path)
        assert "agency" in str(exc.value)

    def test_wrong_price_raises(self, tmp_path):
        """测试价格与定稿不一致时抛错"""
        data = json.loads(json.dumps(VALID_PRICING))
        for p in data["plans"]:
            if p["id"] == "pro":
                p["price"] = 111  # 与定稿不一致的错误价格
        path = write_pricing(data, tmp_path)
        with pytest.raises(PricingConfigError) as exc:
            PricingService(pricing_file=path)
        assert "pro" in str(exc.value)

    def test_plans_as_object_mapping(self, tmp_path):
        """测试 plans 为对象映射形态"""
        data = {
            "plans": {
                "free": {"name": "免费版", "price": 0, "features": ["a"],
                         "limits": {k: 1 for k in LIMIT_KEYS}},
                "pro": {"name": "专业版", "price": 99, "features": ["b"],
                        "limits": {k: 2 for k in LIMIT_KEYS}},
                "agency": {"name": "代理版", "price": 299, "features": ["c"],
                           "limits": {k: 3 for k in LIMIT_KEYS}},
                "enterprise": {"name": "企业版", "price": None, "features": ["d"],
                               "limits": {k: -1 for k in LIMIT_KEYS}},
            }
        }
        path = write_pricing(data, tmp_path)
        svc = PricingService(pricing_file=path)
        assert len(svc.get_plans()) == 4

    def test_limits_flat_on_plan_toplevel(self, tmp_path):
        """测试 limits 平铺在 plan 顶层时也能解析"""
        data = json.loads(json.dumps(VALID_PRICING))
        for p in data["plans"]:
            p["limits"] = None
            del p["limits"]
            for k in LIMIT_KEYS:
                p[k] = -1 if p["id"] == "enterprise" else 7
        path = write_pricing(data, tmp_path)
        svc = PricingService(pricing_file=path)
        limits = svc.get_plan_limits("pro")
        assert limits["max_websites"] == 7


# =============================================================================
# 价格测试
# =============================================================================

class TestPricingPrices:
    """测试 4 档价格"""

    def setup_method(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = write_pricing(VALID_PRICING, self.tmp.name)
        self.svc = PricingService(pricing_file=self.path)

    def teardown_method(self):
        self.tmp.cleanup()

    def test_four_plans_present(self):
        """测试四档套餐齐全且顺序正确"""
        plans = self.svc.get_plans()
        assert len(plans) == 4
        assert [p["id"] for p in plans] == list(EXPECTED_PLAN_IDS)

    def test_free_price_zero(self):
        """测试 free 价格为 0，price_display 为「¥0」（终局裁决口径 2916631b）"""
        plan = self.svc.get_plan("free")
        assert plan["price"] == 0
        assert plan["price_display"] == "¥0"

    def test_pro_price_99(self):
        """测试 pro 价格为 99"""
        plan = self.svc.get_plan("pro")
        assert plan["price"] == 99
        assert plan["price_display"] == "¥99"

    def test_agency_price_299(self):
        """测试 agency 价格为 299"""
        plan = self.svc.get_plan("agency")
        assert plan["price"] == 299
        assert plan["price_display"] == "¥299"

    def test_enterprise_custom_price(self):
        """测试 enterprise 为定制价（price 为 null）"""
        plan = self.svc.get_plan("enterprise")
        assert plan["price"] is None
        assert plan["price_display"] == "定制"

    def test_period_normalization(self):
        """测试周期归一化（month → 月）"""
        assert self.svc.get_plan("pro")["period"] == "月"
        assert self.svc.get_plan("agency")["period"] == "月"
        assert self.svc.get_plan("free")["period"] == "永久"
        assert self.svc.get_plan("enterprise")["period"] == "定制"

    def test_price_display_from_json(self):
        """测试 price_display 取自 pricing.json（唯一事实源）"""
        for plan in self.svc.get_plans():
            assert plan["price_display"]

    def test_limits_keyset_exact(self):
        """测试 limits 键集合恰好是 6 个 max_* 键（含 max_website_audit_per_month）"""
        expected = set(LIMIT_KEYS)
        assert "max_website_audit_per_month" in expected, "定稿第 6 维度应存在"
        for plan in self.svc.get_plans():
            assert set(plan["limits"].keys()) == expected, \
                f"plan {plan['id']} limits 键集合不精确: {sorted(plan['limits'].keys())}"

    def test_limits_no_legacy_aliases(self):
        """测试 limits 不含旧短名"""
        legacy = {"sites", "ai_generations_per_month", "articles_per_month", "seats"}
        for plan in self.svc.get_plans():
            assert not (legacy & set(plan["limits"].keys()))

    def test_excluded_features_field(self):
        """测试 excluded_features 字段存在"""
        for plan in self.svc.get_plans():
            assert "excluded_features" in plan
            assert isinstance(plan["excluded_features"], list)

    def test_free_excluded_features_exact(self):
        """F5：free 的 excluded_features 恰好 4 项且 key 正确"""
        plan = self.svc.get_plan("free")
        excluded = plan["excluded_features"]
        assert len(excluded) == 4, f"free excluded_features 应为 4 项，实际 {len(excluded)}"
        keys = sorted(e["key"] for e in excluded)
        assert keys == sorted([
            "answer_block_optimization",
            "batch_generation",
            "multi_platform_publish",
            "api_access",
        ]), f"free excluded_features key 集不正确: {keys}"
        for item in excluded:
            assert isinstance(item.get("text"), str) and item["text"], \
                f"excluded_features 项必须有 text: {item}"

    def test_other_plans_excluded_features_empty(self):
        """F5：pro/agency/enterprise 的 excluded_features 为空数组"""
        for pid in ["pro", "agency", "enterprise"]:
            plan = self.svc.get_plan(pid)
            assert plan["excluded_features"] == [], \
                f"{pid} excluded_features 应为空数组，实际 {plan['excluded_features']}"

    def test_free_excluded_not_in_included_features(self):
        """严格独立数组契约：free 的 4 项不含能力不得出现在 included 权益（features + feature_items 纯净）"""
        plan = self.svc.get_plan("free")
        excluded_texts = {e["text"] for e in plan["excluded_features"]}
        # features string[] 必须纯净：绝不含 excluded 项
        assert not (excluded_texts & set(plan["features"])), \
            f"features 混入了不含项: {excluded_texts & set(plan['features'])}"
        # feature_items 只含包含项：全部文本不得含 excluded
        all_texts = {item["text"] for item in plan["feature_items"]}
        assert not (excluded_texts & all_texts), \
            f"feature_items 混入了不含项: {excluded_texts & all_texts}"

    def test_excluded_features_independent_array(self):
        """架构师 §10.1 终版定案：严格独立数组 — features/feature_items 只含包含项，excluded_features 独立"""
        plan = self.svc.get_plan("free")
        feature_items = plan["feature_items"]
        excluded_keys = {e["key"] for e in plan["excluded_features"]}
        # 主契约：独立 excluded_features 透出 4 项
        assert len(plan["excluded_features"]) == 4
        for item in plan["excluded_features"]:
            assert item["key"] and item["text"]
        # feature_items 中不得出现 excluded 的 key（同一权益不得同时出现在两个数组）
        merged = [
            item for item in feature_items
            if item.get("key") in excluded_keys
        ]
        assert not merged, f"feature_items 混入了不含项: {[i.get('text') for i in merged]}"

    def test_all_prices_match_canonical(self):
        """测试所有价格与定稿一致"""
        for plan_id, expected in CANONICAL_PRICES.items():
            actual = self.svc.get_plan_price(plan_id)
            assert actual == expected, f"{plan_id} 价格应为 {expected}，实际 {actual}"

    def test_get_plan_unknown_returns_none(self):
        """测试未知套餐返回 None"""
        assert self.svc.get_plan("nonexistent") is None
        assert self.svc.get_plan_limits("nonexistent") is None


# =============================================================================
# limits 测试
# =============================================================================

class TestPricingLimits:
    """测试 limits 完整性"""

    def setup_method(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = write_pricing(VALID_PRICING, self.tmp.name)
        self.svc = PricingService(pricing_file=self.path)

    def teardown_method(self):
        self.tmp.cleanup()

    def test_all_plans_have_all_limits(self):
        """测试每个 plan 都有全部额度维度（6 个 max_*）"""
        for plan in self.svc.get_plans():
            limits = plan["limits"]
            assert set(limits.keys()) == set(LIMIT_KEYS), \
                f"plan {plan['id']} 额度维度不完整: {list(limits.keys())}"

    def test_enterprise_all_unlimited(self):
        """测试 enterprise 所有维度为 -1"""
        limits = self.svc.get_plan_limits("enterprise")
        for key in LIMIT_KEYS:
            assert limits[key] == -1, f"enterprise.{key} 应为 -1，实际 {limits[key]}"

    def test_free_plan_limits(self):
        """测试 free 套餐额度"""
        limits = self.svc.get_plan_limits("free")
        assert limits["max_websites"] == 1
        assert limits["max_ai_generation_per_month"] == 30
        assert limits["max_keywords"] == 5
        assert limits["max_publish_per_month"] == 0
        assert limits["max_seats"] == 0

    def test_is_unlimited_helper(self):
        """测试 is_unlimited 辅助方法"""
        assert self.svc.is_unlimited("enterprise", "max_websites") is True
        assert self.svc.is_unlimited("free", "max_websites") is False

    def test_missing_limit_defaults_to_zero(self):
        """测试缺失的额度维度默认为 0"""
        data = json.loads(json.dumps(VALID_PRICING))
        for p in data["plans"]:
            if p["id"] == "pro":
                del p["limits"]["max_seats"]
        path = write_pricing(data, self.tmp.name)
        svc = PricingService(pricing_file=path)
        assert svc.get_plan_limits("pro")["max_seats"] == 0


# =============================================================================
# API 响应结构兼容性测试
# =============================================================================

class TestApiContract:
    """测试 API 响应结构与前端兼容"""

    def setup_method(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = write_pricing(VALID_PRICING, self.tmp.name)
        self.svc = PricingService(pricing_file=self.path)

    def teardown_method(self):
        self.tmp.cleanup()

    def test_response_top_level_shape(self):
        """测试 /plans 响应结构 { "plans": [...] }"""
        result = {"plans": self.svc.get_plans()}
        assert isinstance(result, dict)
        assert "plans" in result
        assert isinstance(result["plans"], list)

    def test_billingplan_required_fields(self):
        """测试前端 BillingPlan 必需字段齐全且类型正确"""
        for plan in self.svc.get_plans():
            assert isinstance(plan["id"], str)
            assert isinstance(plan["name"], str)
            # enterprise 为定制价，price 为 null；其余为 int
            if plan["id"] == "enterprise":
                assert plan["price"] is None
            else:
                assert isinstance(plan["price"], int)
            assert isinstance(plan["features"], list)
            assert all(isinstance(f, str) for f in plan["features"]), \
                f"plan {plan['id']} features 必须是字符串数组"

    def test_new_optional_fields_present(self):
        """测试新增可选字段存在"""
        for plan in self.svc.get_plans():
            assert "limits" in plan
            assert "price_display" in plan
            assert isinstance(plan["limits"], dict)
            assert isinstance(plan["price_display"], str)

    def test_contact_email_field_present(self, monkeypatch):
        """
        测试 contact_email 顶层字段存在且来自环境变量 SALES_CONTACT_EMAIL。

        - 未配置时返回 None（不硬编码假邮箱，前端自行降级）
        - 配置后返回环境变量值
        """
        from backend.services.billing import pricing_service as ps_mod

        # 未配置 → None
        monkeypatch.delenv("SALES_CONTACT_EMAIL", raising=False)
        ps_mod.PricingService.reset_instance()
        try:
            plans = PricingService(pricing_file=self.path).get_plans()
        finally:
            ps_mod.PricingService.reset_instance()
        for plan in plans:
            assert "contact_email" in plan, f"plan {plan['id']} 缺 contact_email 字段"
            assert plan["contact_email"] is None

        # 配置 → 环境变量值
        monkeypatch.setenv("SALES_CONTACT_EMAIL", "sales@test.example")
        ps_mod.PricingService.reset_instance()
        try:
            plans = PricingService(pricing_file=self.path).get_plans()
        finally:
            ps_mod.PricingService.reset_instance()
        for plan in plans:
            assert plan["contact_email"] == "sales@test.example"

    def test_contact_email_not_in_features_arrays(self):
        """contact_email 不在 features/feature_items/excluded_features（部署配置与权益文案分离）"""
        for plan in self.svc.get_plans():
            text_fields = set(plan.get("features", []))
            text_fields |= {i["text"] for i in plan.get("feature_items", [])}
            text_fields |= {i.get("text", "") for i in plan.get("excluded_features", [])}
            assert "sales@test.example" not in text_fields

    def test_price_display_fallback_uses_currency_symbol(self):
        """
        兜底口径：pricing.json 缺 price_display 时，用「¥ + 数字」而非旧口径「免费」。

        终局裁决：四档统一「¥+数字」语言（free=¥0 / pro=¥99 / agency=¥299），
        enterprise=定制。此测试防止将来某档缺显式 price_display 时回落旧口径造成分裂。
        """
        data = json.loads(json.dumps(VALID_PRICING))
        for p in data["plans"]:
            p.pop("price_display", None)  # 模拟缺显式字段
        path = write_pricing(data, self.tmp.name)
        svc = PricingService(pricing_file=path)
        for plan in svc.get_plans():
            if plan["id"] == "enterprise":
                assert plan["price_display"] == "定制"
            else:
                assert plan["price_display"] == f"¥{plan['price']}", \
                    f"{plan['id']} 兜底 price_display 应为 ¥{plan['price']}，实际 {plan['price_display']!r}"
                assert plan["price_display"] != "免费"

    def test_features_non_empty(self):
        """测试每个 plan 都有 features"""
        for plan in self.svc.get_plans():
            assert len(plan["features"]) > 0, f"plan {plan['id']} features 不应为空"

    def test_plan_name_agency(self):
        """测试 agency 套餐名（口径为「代理版」）"""
        plan = self.svc.get_plan("agency")
        assert plan["name"] == "代理版"

    def test_limits_include_frontend_aliases(self):
        """
        测试 limits 使用 max_* 命名且不含旧短名。

        旧短名（sites / ai_generations_per_month / articles_per_month / keywords / seats）
        已按定稿移除，此处显式断言"旧短名不存在"，防止回退。
        """
        limits = self.svc.get_plan_limits("pro")
        # 6 个 max_* 键齐全
        assert limits["max_websites"] == 5
        assert limits["max_ai_generation_per_month"] == 1000
        assert limits["max_keywords"] == 50
        assert limits["max_publish_per_month"] == 100
        assert limits["max_seats"] == 0
        assert limits["max_website_audit_per_month"] == -1
        # 旧短名不得出现
        legacy = {"sites", "ai_generations_per_month", "articles_per_month", "keywords", "seats"}
        assert not (legacy & set(limits.keys())), \
            f"limits 不应包含旧短名: {legacy & set(limits.keys())}"

    def test_feature_items_structure(self):
        """测试 feature_items 为结构化权益列表"""
        plan = self.svc.get_plan("pro")
        assert isinstance(plan["feature_items"], list)
        assert len(plan["feature_items"]) > 0
        for item in plan["feature_items"]:
            assert isinstance(item["text"], str)
            assert isinstance(item["included"], bool)

    def test_features_excludes_not_included(self):
        """测试 features 纯净（只含 included=true）；feature_items 只含包含项（严格独立数组）"""
        data = json.loads(json.dumps(VALID_PRICING))
        for p in data["plans"]:
            p["features"].append({"key": "extra", "text": "不包含项", "included": False})
        path = write_pricing(data, self.tmp.name)
        svc = PricingService(pricing_file=path)
        plan = svc.get_plan("free")
        assert "不包含项" not in plan["features"]
        # feature_items = 2 个 included + 1 个 included=false（仅数据源自身标记；excluded 不并入）
        assert len(plan["feature_items"]) == 3
        false_items = [i for i in plan["feature_items"] if i.get("included") is False]
        assert len(false_items) == 1
        # excluded_features 独立透出
        assert len(plan["excluded_features"]) == 4

    def test_singleton_behavior(self):
        """测试单例模式"""
        PricingService.reset_instance()
        s1 = PricingService.get_instance(pricing_file=self.path)
        s2 = PricingService.get_instance()
        assert s1 is s2
        PricingService.reset_instance()

    def test_startup_fail_fast_missing_file(self, tmp_path, monkeypatch):
        """
        启动级 fail-fast：定价文件缺失时 get_pricing_service() 必须抛错。

        对应 main.py lifespan 的启动加载路径：pricing.json 缺失 → 启动即失败，
        不允许 skip 或静默回退默认值。
        """
        from backend.services.billing import pricing_service as ps_mod

        missing = os.path.join(str(tmp_path), "missing_pricing.json")
        monkeypatch.setattr(ps_mod.PricingService, "_default_pricing_file",
                            staticmethod(lambda: missing))
        ps_mod.PricingService.reset_instance()
        with pytest.raises(PricingConfigError) as exc:
            ps_mod.get_pricing_service()
        assert "不存在" in str(exc.value)
        ps_mod.PricingService.reset_instance()

    def test_startup_fail_fast_bad_json(self, tmp_path, monkeypatch):
        """启动级 fail-fast：定价文件损坏时 get_pricing_service() 必须抛错"""
        from backend.services.billing import pricing_service as ps_mod

        bad = os.path.join(str(tmp_path), "bad_pricing.json")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("{ this is not valid json ")
        monkeypatch.setattr(ps_mod.PricingService, "_default_pricing_file",
                            staticmethod(lambda: bad))
        ps_mod.PricingService.reset_instance()
        with pytest.raises(PricingConfigError) as exc:
            ps_mod.get_pricing_service()
        assert "解析失败" in str(exc.value)
        ps_mod.PricingService.reset_instance()

    def test_dict_features_supported(self):
        """测试 features 为 [{text, included}] 结构时也能归一化"""
        data = json.loads(json.dumps(VALID_PRICING))
        for p in data["plans"]:
            p["features"] = [
                {"text": f"特性 {i}", "included": i % 2 == 0}
                for i in range(4)
            ]
        path = write_pricing(data, self.tmp.name)
        svc = PricingService(pricing_file=path)
        plan = svc.get_plan("free")
        assert all(isinstance(f, str) for f in plan["features"])
        assert len(plan["features"]) == 2  # included=False 被过滤
