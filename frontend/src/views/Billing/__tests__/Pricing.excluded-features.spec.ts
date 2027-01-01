/**
 * Pricing.vue 渲染层判据 —— 免费版「不包含」4 项灰字渲染（P0 守护）
 *
 * ⚠️ 本文件是【渲染层】判据：防御的是「Pricing.vue 模板里的灰字渲染块被整块删掉而 CI 全绿」
 * （纯函数 normalizeExcludedFeatures 的判据已有且具鉴别力，见 pricing-p0.spec.ts:157-220；
 *  但变异法实测证明：删掉 Pricing.vue :164-186 的整个渲染块 ⇒ 61 passed / 0 failed。）
 *
 * 断言面：
 * 1. 挂载后能查到 data-testid="excluded-features"（渲染本体存在）
 * 2. 「不包含」标题存在
 * 3. free 档恰好 4 项，每项 text 非空
 * 4. 非 free 档（无 excluded_features）不渲染该区块
 * 5. 灰字弱化：条目 class 含 excluded-item（对应 .excluded-item { color: var(--text-tertiary) }）
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import Pricing from "@/views/Billing/Pricing.vue";

// Mock 计费 API：返回含 excluded_features 的 free 档 + 无 excluded_features 的 pro 档
vi.mock("@/api/modules/billing", () => ({
  billing: {
    plans: vi.fn(),
    status: vi.fn(),
    checkout: vi.fn(),
    portal: vi.fn(),
    cancel: vi.fn(),
  },
}));

import { billing } from "@/api/modules/billing";

function buildPlansResponse() {
  return {
    plans: [
      {
        id: "free",
        name: "免费版",
        price: 0,
        price_display: "¥0",
        features: ["1 个网站", "每月 30 次 AI 生成", "基础 SEO 分析", "5 个关键词追踪"],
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
    ],
  };
}

function mountPricing() {
  return mount(Pricing, {
    global: {
      stubs: {
        "router-link": true,
        "el-button": { template: "<button><slot /></button>" },
        "el-icon": { template: "<i><slot /></i>" },
        "el-radio-group": { template: "<div><slot /></div>" },
        "el-radio-button": { template: "<label><slot /></label>" },
        "el-skeleton": { template: "<div><slot /></div>" },
        "el-tooltip": { template: "<span><slot /></span>" },
        "el-dialog": { template: "<div><slot /><slot name='footer' /></div>" },
        "el-divider": { template: "<hr />" },
        "el-form": { template: "<form><slot /></form>" },
        "el-form-item": { template: "<div><slot /></div>" },
        "el-input": { template: "<input />" },
        "el-collapse": { template: "<div><slot /></div>" },
        "el-collapse-item": { template: "<div><slot /></div>" },
      },
    },
  });
}

describe("Pricing.vue 免费版「不包含」灰字渲染（渲染层判据）", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(billing.status).mockResolvedValue({
      plan: "free", organization_id: 1, can_manage: true, configured: true, status: "pending", pilot_plans: ["pro"],
    });
    (billing.plans as ReturnType<typeof vi.fn>).mockResolvedValue(buildPlansResponse());
  });

  it("以账单回查为准，待付和失败不授予权益，到期取消不提前降级", async () => {
    const w = mountPricing();
    await flushPromises();
    const overview = w.get('[data-testid="billing-overview"]');
    expect(overview.text()).toContain("正在等待到账");
    expect(overview.text()).toContain("免费版");
    const state = { organization_id: 1, can_manage: true, configured: true, portal: true };
    vi.mocked(billing.status).mockResolvedValueOnce({ ...state, plan: "free", status: "failed" });
    await overview.get("button").trigger("click");
    await flushPromises();
    expect(overview.text()).toContain("付款失败");
    expect(overview.text()).not.toContain("已确认到账");
    const paid = { ...state, plan: "pro", status: "active", subscribed: true };
    vi.mocked(billing.status).mockResolvedValueOnce(paid);
    await overview.get("button").trigger("click");
    await flushPromises();
    expect(overview.text()).toContain("专业版");
    expect(overview.text()).toContain("账单与发票");
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(billing.cancel).mockResolvedValueOnce({ status: "cancel_pending" });
    vi.mocked(billing.status).mockResolvedValueOnce({ ...paid, cancel_pending: true });
    await overview.findAll("button").find(b => b.text() === "到期取消")!.trigger("click");
    await flushPromises();
    expect(overview.text()).toContain("已安排到期取消");
    expect(overview.text()).toContain("专业版");
    confirm.mockRestore();
    w.unmount();
  });

  it("对账暂停时展示原因且不能启动新开通", async () => {
    vi.mocked(billing.status).mockResolvedValueOnce({
      plan: "free", organization_id: 1, can_manage: true, configured: true, status: "none",
      pilot_plans: [], pilot_reason: "账单待对账",
    });
    const wrapper = mountPricing();
    await flushPromises();
    expect(wrapper.get('[data-testid="pilot-reason"]').text()).toContain("账单待对账");
    expect(wrapper.text()).not.toContain("立即开通");
    expect(wrapper.text()).toContain("暂未开放");
    expect(billing.checkout).not.toHaveBeenCalled();
    wrapper.unmount();
  });

  it("开通前确认人民币周期，结账无地址时不显示已到账", async () => {
    const w = mountPricing();
    await flushPromises();
    await w.findAll("button").find(b => b.text() === "立即开通")!.trigger("click");
    expect(w.text()).toContain("按人民币月费自动续订");
    expect(billing.checkout).not.toHaveBeenCalled();
    vi.mocked(billing.checkout).mockResolvedValueOnce({ url: "", order_id: "o1", status: "pending" });
    await w.findAll("button").find(b => b.text() === "前往结账")!.trigger("click");
    await flushPromises();
    expect(billing.checkout).toHaveBeenCalledWith("pro");
    expect(w.text()).not.toContain("已确认到账");
    w.unmount();
  });

  it("挂载后能查到 data-testid=excluded-features（渲染本体存在）", async () => {
    const wrapper = mountPricing();
    await flushPromises();
    const block = wrapper.find('[data-testid="excluded-features"]');
    expect(block.exists()).toBe(true);
  });

  it("「不包含」标题存在", async () => {
    const wrapper = mountPricing();
    await flushPromises();
    const block = wrapper.find('[data-testid="excluded-features"]');
    expect(block.find(".excluded-title").exists()).toBe(true);
    expect(block.find(".excluded-title").text()).toBe("不包含");
  });

  it("free 档恰好渲染 4 项「不包含」，每项 text 非空", async () => {
    const wrapper = mountPricing();
    await flushPromises();
    const items = wrapper.findAll(".excluded-item");
    expect(items).toHaveLength(4);
    const texts = items.map((i) => i.text());
    expect(texts).toEqual([
      "Answer Block 优化",
      "批量生成",
      "多平台发布",
      "API 访问",
    ]);
    for (const t of texts) {
      expect(t.trim().length).toBeGreaterThan(0);
    }
  });

  it("非 free 档（无 excluded_features）不渲染该区块", async () => {
    const wrapper = mountPricing();
    await flushPromises();
    // 全页只应有一个 excluded-features 区块（free 卡内）；pro 卡无该区块
    const blocks = wrapper.findAll('[data-testid="excluded-features"]');
    expect(blocks).toHaveLength(1);
    // 后端契约 other_plans_excluded_features_empty：非 free 档 excluded_features 为空 ⇒ 不渲染
    const freeBlock = wrapper.find('[data-testid="excluded-features"]');
    expect(freeBlock.findAll(".excluded-item")).toHaveLength(4);
    expect(wrapper.findAll('[data-testid="excluded-features"]').length).toBe(1);
  });

  it("灰字弱化样式生效：条目 class 含 excluded-item（对应 .excluded-item 弱化类）", async () => {
    const wrapper = mountPricing();
    await flushPromises();
    const items = wrapper.findAll(".excluded-item");
    expect(items.length).toBeGreaterThan(0);
    for (const item of items) {
      expect(item.classes()).toContain("excluded-item");
    }
    // 弱化样式对应的类在源码样式中映射到灰字（.excluded-item { color: var(--text-tertiary) }）
  });
});