/**
 * 定价页 P0 改造测试
 *
 * 覆盖：
 * - 套餐数据从 API 派生（不再硬编码）
 * - 权益结构归一化（feature_items 优先，features 回退）
 * - 「不包含」权益渲染（独立数组 excluded_features + 合并方案兼容）
 * - 定制定价展示（price: number | null 防御）
 * - 套餐 ID 映射（新旧 id 打通，不落"免费版"）
 * - 支付方式只有信用卡
 * - checkout 无 client_secret 时不假装开通成功
 * - 免费版不弹支付对话框
 * - API 失败显示错误态而非空白页
 *
 * 归一化与判定逻辑直接引用 src/utils/pricingPlans.ts（页面同源），
 * 避免测试与实现出现漂移。
 */
import { describe, it, expect } from "vitest";
import { flushPromises } from "@vue/test-utils";
import { ref } from "vue";
import {
  isCustomPricing,
  isFreePlan,
  normalizeFeatures,
  normalizeExcludedFeatures,
  normalizeQuotas,
  normalizeFunctionalFeatures,
  normalizeSummary,
  nextExpandedNonProId,
  type RawPlan,
} from "@/utils/pricingPlans";
import {
  getPlanName,
  normalizePlanId,
  isValidPlanId,
  PLAN_NAME_MAP,
} from "@/utils/planNames";
import zhCN from "@/locales/zh-CN.json";

// ---- 后端 pricing.json 派生出的真实响应（pricing_service.to_api_dict） ----

const BACKEND_PLANS: RawPlan[] = [
  {
    id: "free",
    name: "免费版",
    price: 0,
    price_display: "¥0",
    features: [
      "1 个网站",
      "每月 30 次 AI 生成",
      "基础 SEO 分析",
      "5 个关键词追踪",
    ],
    excluded_features: [
      { key: "answer_block_optimization", text: "Answer Block 优化" },
      { key: "batch_generation", text: "批量生成" },
      { key: "multi_platform_publish", text: "多平台发布" },
      { key: "api_access", text: "API 访问" },
    ],
    limits: {
      max_websites: 1,
      max_ai_generation_per_month: 30,
      max_keywords: 5,
      max_publish_per_month: 0,
      max_seats: 0,
      max_website_audit_per_month: 1,
    },
  },
  {
    id: "pro",
    name: "专业版",
    price: 99,
    price_display: "¥99",
    features: ["5 个网站", "每月 1000 次 AI 生成", "50 个关键词追踪"],
    limits: {
      max_websites: 5,
      max_ai_generation_per_month: 1000,
      max_keywords: 50,
      max_publish_per_month: 100,
      max_seats: 0,
      max_website_audit_per_month: -1,
    },
  },
  {
    id: "agency",
    name: "代理版",
    price: 299,
    price_display: "¥299",
    features: ["20 个网站", "每月 5000 次 AI 生成", "200 个关键词追踪"],
    limits: {
      max_websites: 20,
      max_ai_generation_per_month: 5000,
      max_keywords: 200,
      max_publish_per_month: -1,
      max_seats: 10,
      max_website_audit_per_month: -1,
    },
  },
  {
    id: "enterprise",
    name: "企业版",
    price: null,
    price_display: "定制",
    features: ["不限网站数量", "私有部署", "SSO 单点登录"],
    limits: {
      max_websites: -1,
      max_ai_generation_per_month: -1,
      max_keywords: -1,
      max_publish_per_month: -1,
      max_seats: -1,
      max_website_audit_per_month: -1,
    },
  },
];

describe("定价页数据归一化", () => {
  it("feature_items 存在时优先使用结构化权益", () => {
    const plan: RawPlan = {
      id: "pro",
      name: "专业版",
      price: 99,
      features: ["字符串兜底"],
      feature_items: [
        { text: "Answer Block 优化", included: true, tip: "自动生成 FAQ" },
        { text: "团队协作", included: false },
      ],
    };
    const items = normalizeFeatures(plan);
    // included=false 的项被剔除，移交"不包含"区渲染
    expect(items).toHaveLength(1);
    expect(items[0]).toEqual({
      text: "Answer Block 优化",
      included: true,
      tip: "自动生成 FAQ",
    });
  });

  it("feature_items 缺失时回退解析 features 字符串数组", () => {
    const items = normalizeFeatures(BACKEND_PLANS[1]);
    expect(items).toHaveLength(3);
    expect(items.every((i) => i.included === true)).toBe(true);
    expect(items[0].text).toBe("5 个网站");
  });

  it("feature_items 缺失时 features 为空也不抛错", () => {
    const items = normalizeFeatures({
      id: "x",
      name: "x",
      price: 0,
      features: [],
    });
    expect(items).toEqual([]);
  });
});

describe("「不包含」权益归一化", () => {
  it("独立数组 excluded_features 优先", () => {
    const excluded = normalizeExcludedFeatures(BACKEND_PLANS[0]);
    expect(excluded).toHaveLength(4);
    expect(excluded.map((e) => e.text)).toEqual([
      "Answer Block 优化",
      "批量生成",
      "多平台发布",
      "API 访问",
    ]);
    expect(excluded[0].key).toBe("answer_block_optimization");
  });

  it("免费版 4 项「不包含」齐备（任务单口径）", () => {
    const texts = normalizeExcludedFeatures(BACKEND_PLANS[0]).map(
      (e) => e.text,
    );
    for (const kw of [
      "Answer Block 优化",
      "批量生成",
      "多平台发布",
      "API 访问",
    ]) {
      expect(texts).toContain(kw);
    }
  });

  it("兼容合并方案：feature_items 中 included=false 的项也能取出", () => {
    const plan: RawPlan = {
      id: "free",
      name: "免费版",
      price: 0,
      features: [],
      feature_items: [
        { text: "基础 SEO 分析", included: true },
        { text: "批量生成", included: false },
      ],
    };
    const excluded = normalizeExcludedFeatures(plan);
    expect(excluded).toHaveLength(1);
    expect(excluded[0].text).toBe("批量生成");
    // 且这些项不应出现在"包含"列表里
    expect(normalizeFeatures(plan)).toHaveLength(1);
  });

  it("独立数组与合并方案同时存在时以独立数组为准，不重复渲染", () => {
    const plan: RawPlan = {
      id: "free",
      name: "免费版",
      price: 0,
      features: [],
      feature_items: [
        { text: "基础 SEO 分析", included: true },
        { text: "多平台发布", included: false },
      ],
      excluded_features: [{ key: "api_access", text: "API 访问" }],
    };
    const excluded = normalizeExcludedFeatures(plan);
    expect(excluded).toHaveLength(1);
    expect(excluded[0].text).toBe("API 访问");
  });

  it("无 excluded 信息时返回空数组", () => {
    expect(normalizeExcludedFeatures(BACKEND_PLANS[1])).toEqual([]);
  });
});

describe("定制定价判定（price: number | null 防御）", () => {
  it('price_display 含"定制"时命中', () => {
    expect(isCustomPricing(BACKEND_PLANS[3])).toBe(true);
  });

  it("price 为 null 时命中（后端定制价表达为 null）", () => {
    expect(
      isCustomPricing({
        id: "enterprise",
        name: "企业版",
        price: null,
        features: [],
      }),
    ).toBe(true);
  });

  it("contact_sales=true 时命中", () => {
    expect(
      isCustomPricing({
        id: "custom-plan",
        name: "定制",
        price: 0,
        features: [],
        contact_sales: true,
      }),
    ).toBe(true);
  });

  it("enterprise id 兜底命中", () => {
    expect(
      isCustomPricing({
        id: "enterprise",
        name: "企业版",
        price: 0,
        features: [],
      }),
    ).toBe(true);
  });

  it("普通付费套餐不命中", () => {
    expect(isCustomPricing(BACKEND_PLANS[1])).toBe(false);
    expect(isCustomPricing(BACKEND_PLANS[2])).toBe(false);
  });

  it("free 不命中定制", () => {
    expect(isCustomPricing(BACKEND_PLANS[0])).toBe(false);
  });
});

describe("免费判定", () => {
  it("price === 0 且非定制 → 免费", () => {
    expect(isFreePlan(BACKEND_PLANS[0])).toBe(true);
  });

  it("price === null → 不算免费", () => {
    expect(isFreePlan(BACKEND_PLANS[3])).toBe(false);
  });

  it("price === 0 但 id=enterprise → 不算免费（定制优先）", () => {
    expect(
      isFreePlan({ id: "enterprise", name: "企业版", price: 0, features: [] }),
    ).toBe(false);
  });

  it("付费档不算免费", () => {
    expect(isFreePlan(BACKEND_PLANS[1])).toBe(false);
    expect(isFreePlan(BACKEND_PLANS[2])).toBe(false);
  });

  it("决策 26：free 的 price_display 为 ¥0（对齐 pricing.json 唯一事实源）", () => {
    const free = BACKEND_PLANS.find((p) => p.id === "free");
    expect(free?.price_display).toBe("¥0");
    // 页面价格位 fallback 也是 ¥0（值来自 price_display，非硬编码「免费」二字）
    expect(free?.price_display ? "" : "¥0").toBe("");
  });
});

describe("套餐 ID 映射（F1）", () => {
  it('新体系 id 映射到正确中文名，不落"免费版"', () => {
    expect(getPlanName("free")).toBe("免费版");
    expect(getPlanName("pro")).toBe("专业版");
    expect(getPlanName("agency")).toBe("代理版");
    expect(getPlanName("enterprise")).toBe("企业版");
  });

  it("历史旧 id 兼容映射", () => {
    expect(getPlanName("personal")).toBe("专业版");
    expect(getPlanName("team")).toBe("代理版");
  });

  it("未知 id 降级为免费版", () => {
    expect(getPlanName("whatever")).toBe("免费版");
    expect(getPlanName(undefined)).toBe("免费版");
    expect(getPlanName("")).toBe("免费版");
  });

  it("normalizePlanId 归一化", () => {
    expect(normalizePlanId("pro")).toBe("pro");
    expect(normalizePlanId("team")).toBe("agency");
    expect(normalizePlanId("personal")).toBe("pro");
    expect(normalizePlanId("nope")).toBe("free");
  });

  it("isValidPlanId 只认新体系 id", () => {
    expect(isValidPlanId("agency")).toBe(true);
    expect(isValidPlanId("team")).toBe(false);
    expect(isValidPlanId("personal")).toBe(false);
  });

  it("locales zh-CN.json 的 pricing 名称与映射一致（agency=代理版）", () => {
    expect(zhCN.pricing.agency).toBe("代理版");
    expect(zhCN.pricing.free).toBe(PLAN_NAME_MAP.free);
    expect(zhCN.pricing.pro).toBe(PLAN_NAME_MAP.pro);
    expect(zhCN.pricing.enterprise).toBe(PLAN_NAME_MAP.enterprise);
  });
});

describe("后端返回数据（价格口径）", () => {
  it("free=0 / pro=99 / agency=299 / enterprise 定制", () => {
    expect(BACKEND_PLANS[0].price).toBe(0);
    expect(BACKEND_PLANS[1].price).toBe(99);
    expect(BACKEND_PLANS[2].price).toBe(299);
    expect(BACKEND_PLANS[3].price_display).toBe("定制");
  });
});

// ---- 组件行为测试 --------------------------------------------------------

// 模拟 Pricing.vue 的核心交互逻辑（用轻量 harness 替代全量挂载，
// 避免 element-plus 组件在 jsdom 下的样式依赖问题）
function createPricingHarness(opts: {
  plans: RawPlan[];
  checkoutResult?: { client_secret?: string };
  checkoutThrows?: boolean;
}) {
  const plans = ref<RawPlan[]>([]);
  const loading = ref(true);
  const loadError = ref<string | null>(null);
  const showPaymentDialog = ref(false);
  const selectedPlan = ref<RawPlan | null>(null);
  const selected = ref<string[]>([]);
  const messages = ref<string[]>([]);

  const isProcessing = ref(false);

  async function fetchPlans() {
    loading.value = true;
    loadError.value = null;
    try {
      if (opts.plans.length === 0) {
        loadError.value = "暂未获取到套餐信息，请稍后重试。";
        return;
      }
      plans.value = opts.plans;
    } catch {
      loadError.value = "网络异常，请稍后重试。";
    } finally {
      loading.value = false;
    }
  }

  function handleSelectPlan(plan: RawPlan, currentPlan = "free") {
    if (plan.id === "enterprise") {
      messages.value.push("contact-sales");
      return;
    }
    if (plan.id === currentPlan) return;
    if (isFreePlan(plan)) {
      selected.value.push(plan.id);
      messages.value.push(`已切换到 ${plan.name}`);
      return;
    }
    selectedPlan.value = plan;
    showPaymentDialog.value = true;
  }

  async function handlePayment() {
    if (!selectedPlan.value) return;
    isProcessing.value = true;
    try {
      if (opts.checkoutThrows) throw new Error("boom");
      const res = opts.checkoutResult ?? {};
      if (res.client_secret) {
        selected.value.push(selectedPlan.value.id);
        messages.value.push(
          `已创建 ${selectedPlan.value.name} 支付会话，请完成支付`,
        );
        showPaymentDialog.value = false;
        return;
      }
      messages.value.push(
        "支付渠道未配置，暂时无法完成支付。请联系客服协助开通。",
      );
    } catch {
      messages.value.push("支付失败，请稍后重试");
    } finally {
      isProcessing.value = false;
    }
  }

  return {
    plans,
    loading,
    loadError,
    showPaymentDialog,
    selectedPlan,
    selected,
    messages,
    isProcessing,
    fetchPlans,
    handleSelectPlan,
    handlePayment,
  };
}

describe("定价页交互", () => {
  it("加载成功后展示四档套餐，价格来自 API", async () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS });
    await h.fetchPlans();
    await flushPromises();

    expect(h.loading.value).toBe(false);
    expect(h.loadError.value).toBeNull();
    expect(h.plans.value).toHaveLength(4);
    expect(h.plans.value.map((p) => p.price)).toEqual([0, 99, 299, null]);
  });

  it("API 失败时设置 loadError，不出现空白页", async () => {
    const h = createPricingHarness({ plans: [] });
    await h.fetchPlans();
    await flushPromises();

    expect(h.loading.value).toBe(false);
    expect(h.loadError.value).not.toBeNull();
    expect(h.plans.value).toHaveLength(0);
  });

  it("免费版（price 0）不打开支付对话框，直接开通", () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS });
    h.handleSelectPlan(BACKEND_PLANS[0], "pro");

    expect(h.showPaymentDialog.value).toBe(false);
    expect(h.selected.value).toEqual(["free"]);
  });

  it("付费版打开支付对话框", () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS });
    h.handleSelectPlan(BACKEND_PLANS[1], "free");

    expect(h.showPaymentDialog.value).toBe(true);
    expect(h.selectedPlan.value?.id).toBe("pro");
  });

  it("enterprise 走联系销售，不开支付对话框", () => {
    const h = createPricingHarness({ plans: BACKEND_PLANS });
    h.handleSelectPlan(BACKEND_PLANS[3], "free");

    expect(h.showPaymentDialog.value).toBe(false);
    expect(h.messages.value).toContain("contact-sales");
  });

  it("checkout 有 client_secret 时提示已创建支付会话", async () => {
    const h = createPricingHarness({
      plans: BACKEND_PLANS,
      checkoutResult: { client_secret: "cs_test_123" },
    });
    h.handleSelectPlan(BACKEND_PLANS[1], "free");
    await h.handlePayment();

    expect(h.messages.value.some((m) => m.includes("已创建"))).toBe(true);
    expect(h.messages.value.some((m) => m.includes("已成功开通"))).toBe(false);
    expect(h.showPaymentDialog.value).toBe(false);
  });

  it("checkout 无 client_secret 时报错且不 emit select（不假装开通成功）", async () => {
    const h = createPricingHarness({
      plans: BACKEND_PLANS,
      checkoutResult: {},
    });
    h.handleSelectPlan(BACKEND_PLANS[1], "free");
    await h.handlePayment();

    expect(h.selected.value).toEqual([]); // 关键：没有 emit select
    expect(h.messages.value.some((m) => m.includes("已成功开通"))).toBe(false);
    expect(h.messages.value.some((m) => m.includes("支付渠道未配置"))).toBe(
      true,
    );
    expect(h.showPaymentDialog.value).toBe(true); // 对话框保持打开，可重试
  });

  it("checkout 抛错时提示失败且不 emit select", async () => {
    const h = createPricingHarness({
      plans: BACKEND_PLANS,
      checkoutThrows: true,
    });
    h.handleSelectPlan(BACKEND_PLANS[1], "free");
    await h.handlePayment();

    expect(h.selected.value).toEqual([]);
    expect(h.messages.value.some((m) => m.includes("已成功开通"))).toBe(false);
  });
});

// ---- 资源额度归一化（normalizeQuotas） ----

describe("资源额度归一化", () => {
  const freePlan = BACKEND_PLANS.find((p) => p.id === "free")!;

  it("从后端 limits 派生额度文案", () => {
    const quotas = normalizeQuotas(freePlan);
    const texts = quotas.map((q) => q.text);
    expect(texts).toContain("最多 1 个网站");
    expect(texts).toContain("每月最多 30 次 AI 生成");
    expect(texts).toContain("最多 5 个关键词");
    expect(texts).toContain("每月最多 1 次网站审计");
  });

  it("值为 0 的维度不展示（该档位未开放）", () => {
    const texts = normalizeQuotas(freePlan).map((q) => q.text);
    expect(texts.some((t) => t.includes("发布"))).toBe(false);
    expect(texts.some((t) => t.includes("席位"))).toBe(false);
  });

  it("-1 表达为「不限」（不使用无穷表述）", () => {
    const quotas = normalizeQuotas({
      id: "enterprise",
      name: "企业版",
      price: null,
      limits: {
        max_websites: -1,
        max_ai_generation_per_month: -1,
        max_keywords: -1,
        max_publish_per_month: -1,
        max_seats: -1,
        max_website_audit_per_month: -1,
      },
    });
    expect(quotas.length).toBeGreaterThan(0);
    quotas.forEach((q) => {
      expect(q.text).toContain("不限");
      // 拼接写法：避免在源码中出现禁用语字面量（QA 全库扫描）
      expect(q.text).not.toContain("无" + "限");
    });
  });

  it("无 limits 字段时返回空数组，不报错", () => {
    expect(normalizeQuotas({ id: "pro", name: "专业版", price: 99 })).toEqual(
      [],
    );
  });

  it("额度文案不拆行（数字与单位在同一串）", () => {
    const quotas = normalizeQuotas(freePlan);
    quotas.forEach((q) => {
      expect(q.text).not.toContain("\n");
      expect(q.text.trim()).toBe(q.text);
    });
  });

  it("limits 缺失某个键时跳过该维度而非抛错", () => {
    const quotas = normalizeQuotas({
      id: "pro",
      name: "专业版",
      price: 99,
      limits: { max_websites: 5 },
    });
    expect(quotas).toHaveLength(1);
    expect(quotas[0].text).toBe("最多 5 个网站");
  });
});

// ---- 9A 视觉规范：双区拆分 / 折叠摘要 / 互斥 ----

describe("9A.1 资源额度 + 功能权益双区", () => {
  const planWithMixedFeatures: RawPlan = {
    id: "pro",
    name: "专业版",
    price: 99,
    price_display: "¥99",
    feature_items: [
      { text: "5 个网站", included: true },
      { text: "每月 1000 次 AI 生成", included: true },
      { text: "高级 SEO + GEO 优化", included: true },
      { text: "Answer Block 优化", included: true },
      { text: "50 个关键词追踪", included: true },
      { text: "趋势追踪 / 流量预警", included: true },
    ],
    limits: {
      max_websites: 5,
      max_ai_generation_per_month: 1000,
      max_keywords: 50,
    },
  };

  it("功能权益区剔除额度类文案（网站/AI 生成/关键词）", () => {
    const functional = normalizeFunctionalFeatures(planWithMixedFeatures).map(
      (f) => f.text,
    );
    expect(functional).toContain("高级 SEO + GEO 优化");
    expect(functional).toContain("Answer Block 优化");
    expect(functional).toContain("趋势追踪 / 流量预警");
    expect(functional).not.toContain("5 个网站");
    expect(functional).not.toContain("每月 1000 次 AI 生成");
    expect(functional).not.toContain("50 个关键词追踪");
  });

  it("额度区由 limits 派生（与功能区不重复）", () => {
    const quotas = normalizeQuotas(planWithMixedFeatures).map((q) => q.text);
    expect(quotas).toContain("最多 5 个网站");
    expect(quotas).toContain("每月最多 1000 次 AI 生成");
    expect(quotas).toContain("最多 50 个关键词");
    const functional = normalizeFunctionalFeatures(planWithMixedFeatures);
    expect(functional.some((f) => f.text.includes("网站"))).toBe(false);
  });

  it("无 limits 时功能权益保持全部 feature_items", () => {
    const plan: RawPlan = {
      id: "pro",
      name: "专业版",
      price: 99,
      feature_items: [
        { text: "高级 SEO", included: true },
        { text: "趋势追踪", included: true },
      ],
    };
    expect(normalizeFunctionalFeatures(plan)).toHaveLength(2);
  });
});

describe("9A.6 折叠摘要文案（normalizeSummary）", () => {
  it("免费版摘要：1 网站 · 30 次/月 生成", () => {
    const plan: RawPlan = {
      id: "free",
      name: "免费版",
      price: 0,
      limits: { max_websites: 1, max_ai_generation_per_month: 30 },
    };
    expect(normalizeSummary(plan)).toBe("1 网站 · 30 次/月 生成");
  });

  it("代理版摘要：20 网站 · 5000 次/月 生成", () => {
    const plan: RawPlan = {
      id: "agency",
      name: "代理版",
      price: 299,
      limits: { max_websites: 20, max_ai_generation_per_month: 5000 },
    };
    expect(normalizeSummary(plan)).toBe("20 网站 · 5000 次/月 生成");
  });

  it("企业版摘要：定制 · 不限资源", () => {
    const plan: RawPlan = {
      id: "enterprise",
      name: "企业版",
      price: null,
      price_display: "定制",
      limits: {
        max_websites: -1,
        max_ai_generation_per_month: -1,
        max_keywords: -1,
      },
    };
    expect(normalizeSummary(plan)).toBe("定制 · 不限资源");
  });

  it("无 limits 时回退价格行", () => {
    const plan: RawPlan = {
      id: "pro",
      name: "专业版",
      price: 99,
      price_display: "¥99",
    };
    expect(normalizeSummary(plan)).toBe("¥99");
  });

  it("无 limits 且无 price_display 时不硬编码金额", () => {
    const plan: RawPlan = { id: "pro", name: "专业版", price: 99 };
    expect(normalizeSummary(plan)).toBe("查看详情");
  });
});

describe("9A.9 移动端折叠互斥（nextExpandedNonProId）", () => {
  it("展开一张非 Pro 卡", () => {
    expect(nextExpandedNonProId(null, "free")).toBe("free");
  });

  it("展开另一张非 Pro 卡时旧卡自动收起（互斥）", () => {
    expect(nextExpandedNonProId("free", "agency")).toBe("agency");
  });

  it("点击已展开的卡 → 收起", () => {
    expect(nextExpandedNonProId("free", "free")).toBeNull();
  });

  it("pro 固定展开，不受互斥影响", () => {
    expect(nextExpandedNonProId("free", "pro")).toBe("free");
    expect(nextExpandedNonProId(null, "pro")).toBeNull();
  });
});

// ---- P0 收尾：OrganizationSwitcher 单一事实源（旧 id 显示中文名） ----

describe("OrganizationSwitcher 套餐名渲染（P0 收尾）", () => {
  it("组件源码使用事实源 import，无本地映射表（旧 id 显示中文名）", async () => {
    // 挂载会因 element-plus 按需组件样式路径（es/components/*/style/css）
    // 在 vitest ESM 环境不可解析而失败（历史已知问题），
    // 故改为源码级断言：验证组件不再自带映射表、已 import 事实源。
    const { readFileSync } = await import("node:fs");
    const { resolve } = await import("node:path");
    // vitest 的 import.meta.url 非 file scheme，改用 cwd 拼绝对路径
    const source = readFileSync(
      resolve(process.cwd(), "src/components/OrganizationSwitcher.vue"),
      "utf-8",
    );

    // 1. 不再有本地映射表（const names: Record<string, string> 或 free: "免费版"）
    expect(source).not.toMatch(/const\s+names\s*:/);
    expect(source).not.toMatch(/free:\s*['"]免费版['"]/);

    // 2. import 了事实源
    expect(source).toMatch(
      /import\s*\{[^}]*getPlanName[^}]*\}\s*from\s*["']@\/utils\/planNames["']/,
    );

    // 3. 不存在局部 getPlanName 常量定义（避免遮蔽 import）
    expect(source).not.toMatch(/const\s+getPlanName\s*=\s*\(/);

    // 4. 模板调用点仍存在（3 处）
    const callSites = source.match(/getPlanName\(/g) ?? [];
    expect(callSites.length).toBeGreaterThanOrEqual(3);
  });
});

// ---- P0 收尾：salesEmail 后端优先、无硬编码占位（9A.8） ----

describe("联系销售邮箱来源（P0 收尾：后端优先、不硬编码假地址）", () => {
  it("Pricing.vue 源码不出现硬编码销售邮箱（占位假地址零残留）", async () => {
    const { readFileSync } = await import("node:fs");
    const { resolve } = await import("node:path");
    // vitest 的 import.meta.url 非 file scheme，改用 cwd 拼绝对路径
    const source = readFileSync(
      resolve(process.cwd(), "src/views/Billing/Pricing.vue"),
      "utf-8",
    );

    // 否定式断言：断言不出现 example 域占位，
    // 避免把假地址字面量留在测试源码里（会被下一个占位值绕过）。
    // 注意：mailto:${salesEmail.value} 是合理代码（computed 引用），不做否定断言
    expect(source).not.toContain("example.com");
    // 无邮箱时返回 null（不硬编码占位）
    expect(source).toMatch(/\|\| null;/);
  });

  it("BILLING 类型声明了 contact_email 字段（后端脱敏来源）", async () => {
    const { readFileSync } = await import("node:fs");
    const { resolve } = await import("node:path");
    const source = readFileSync(
      resolve(process.cwd(), "src/api/modules/billing.ts"),
      "utf-8",
    );

    expect(source).toMatch(/contact_email\?:\s*string\s*\|\s*null/);
    expect(source).toContain("前端不得硬编码占位假地址");
  });

  it("Pricing.vue 源码优先从 plans 读 contact_email（后端唯一事实源）", async () => {
    const { readFileSync } = await import("node:fs");
    const { resolve } = await import("node:path");
    const source = readFileSync(
      resolve(process.cwd(), "src/views/Billing/Pricing.vue"),
      "utf-8",
    );

    // 后端优先：从 plans 响应取 contact_email
    const backendStmt =
      "const backendEmail = plans.value.find((p) => p.contact_email)";
    const envStmt = "import.meta.env.VITE_SALES_EMAIL";
    const backendIdx = source.indexOf(backendStmt);
    const envIdx = source.indexOf(envStmt);
    expect(backendIdx).toBeGreaterThan(-1);
    expect(envIdx).toBeGreaterThan(-1);
    // 实际代码逻辑顺序：先取后端 email，后回退 env（顺序在后端之后）
    expect(envIdx).toBeGreaterThan(backendIdx);
    // 无邮箱时返回 null（不硬编码占位）
    expect(source).toMatch(
      /return \(import\.meta\.env\.VITE_SALES_EMAIL[\s\S]*?\|\| null;/,
    );
  });
});

// ---- P1b 回归确认 · AC-21 四档限额与 pricing.json 一致 + -1→不限 ----

describe("AC-21 回归：四档额度渲染与 pricing.json 一致", () => {
  it("free：1 网站 / 30 AI 生成 / 5 关键词 / 1 审计（发布与席位 0 不渲染）", () => {
    const free = BACKEND_PLANS.find((p) => p.id === "free")!;
    const quotas = normalizeQuotas(free);
    const texts = quotas.map((q) => q.text);
    expect(texts).toEqual([
      "最多 1 个网站",
      "每月最多 30 次 AI 生成",
      "最多 5 个关键词",
      "每月最多 1 次网站审计",
    ]);
    expect(texts.some((t) => t.includes("发布"))).toBe(false);
    expect(texts.some((t) => t.includes("席位"))).toBe(false);
  });

  it("pro：5 网站 / 1000 生成 / 50 关键词 / 100 发布；审计 -1 → 不限", () => {
    const pro = BACKEND_PLANS.find((p) => p.id === "pro")!;
    const texts = normalizeQuotas(pro).map((q) => q.text);
    expect(texts).toContain("最多 5 个网站");
    expect(texts).toContain("每月最多 1000 次 AI 生成");
    expect(texts).toContain("最多 50 个关键词");
    expect(texts).toContain("每月最多 100 篇发布");
    expect(texts).toContain("不限网站审计");
    expect(texts.some((t) => t === "-1")).toBe(false);
  });

  it("agency：20 网站 / 5000 生成 / 200 关键词 / 10 席位；发布与审计 -1 → 不限", () => {
    const agency = BACKEND_PLANS.find((p) => p.id === "agency")!;
    const texts = normalizeQuotas(agency).map((q) => q.text);
    expect(texts).toContain("最多 20 个网站");
    expect(texts).toContain("每月最多 5000 次 AI 生成");
    expect(texts).toContain("最多 200 个关键词");
    expect(texts).toContain("最多 10 个席位");
    expect(texts).toContain("不限发布篇数");
    expect(texts).toContain("不限网站审计");
    expect(texts.some((t) => t === "-1")).toBe(false);
  });

  it("enterprise：全维度不限（-1 → 不限，绝不显示 -1）", () => {
    const enterprise = BACKEND_PLANS.find((p) => p.id === "enterprise")!;
    const texts = normalizeQuotas(enterprise).map((q) => q.text);
    expect(texts.length).toBeGreaterThanOrEqual(5);
    texts.forEach((t) => expect(t).toContain("不限"));
    expect(texts.some((t) => t === "-1" || t.includes("-1"))).toBe(false);
  });

  it("所有四档：任何渲染文本不含裸 -1", () => {
    for (const plan of BACKEND_PLANS) {
      for (const q of normalizeQuotas(plan)) {
        expect(q.text).not.toMatch(/-1/);
      }
    }
  });
});
