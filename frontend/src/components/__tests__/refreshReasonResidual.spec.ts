/**
 * A-G3 回归（二）：刷新按钮置灰时，按钮**旁边**必须有可见原因。
 *
 * 走查复验点：「快捷操作 / 成本监控 / 最近活动 的刷新按钮置灰且无原因」。
 *
 * 两类根因（都已修，本用例分别锁住）：
 *   1) **假置灰**：按钮底色是半透明白 `rgba(255,255,255,.5~.6)`，压在深色渐变卡头上
 *      被染成灰调，看起来就是禁用态 ⇒ 用户以为坏了。修法：实心白底 + 深色字。
 *   2) **真置灰但没解释**：`loading` / `refreshing` 会同时 disabled，但当时只有
 *      tooltip（而且刷新中连 tooltip 都被 `:disabled` 关掉），没有任何可见文字。
 *      修法：旁边给 `role="status"` 的可见文案。
 *
 * 断言的是真实 DOM（挂载组件后读文本），不是 grep 模板：
 *   置灰（loading/refreshing）⇒ 旁边出现可见原因文字；
 *   不置灰 ⇒ 该文字消失（否则就是常驻文案，等于没解释）。
 *
 * 变异打红：把 `v-if="loading"` 的原因 span 删掉 ⇒ 用例 1/3 失败；
 * 把 `:disabled="refreshing"` 删掉（按钮不再置灰）⇒ 用例 2 的"确实置灰"前置断言失败。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const { getCostSummary, getCostTrend, getCostAlerts } = vi.hoisted(() => ({
  getCostSummary: vi.fn(),
  getCostTrend: vi.fn(),
  getCostAlerts: vi.fn(),
}));

vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<Record<string, unknown>>();
  return { ...actual, useRouter: () => ({ push: vi.fn() }) };
});

vi.mock("@/api", () => ({
  default: {
    cost: {
      getSummary: getCostSummary,
      getTrend: getCostTrend,
      getAlerts: getCostAlerts,
    },
  },
}));

vi.mock("@/composables/useNextActions", () => ({
  useNextActions: () => ({
    loading: { value: false },
    actions: { value: [] },
    loadSignals: vi.fn(),
    navigateToAction: vi.fn(),
  }),
}));

vi.mock("@/services/dashboard-stats-service", () => ({
  DashboardStatsService: {
    getSnapshot: vi.fn().mockResolvedValue({
      stats: {},
      activities: [],
      trend: { dates: [], collection: [], generation: [], publishing: [] },
      platformDistribution: [],
      qualityDistribution: { high: 0, medium: 0, low: 0, average: 0 },
      systemHealth: { available: false, status: "unknown", label: "未知" },
      degraded: false,
    }),
  },
}));

import CostMonitor from "@/components/CostMonitor.vue";
import RecentActivity from "@/views/Dashboard/components/RecentActivity.vue";
import { DashboardStatsService } from "@/services/dashboard-stats-service";
import { __resetDashboardDataForTests } from "@/views/Dashboard/composables/useDashboardData";
import Dashboard from "@/views/Dashboard/index.vue";

/** 取挂起的 promise 的 resolve，用来控制"仍在加载"这一刻 */
function pending<T>() {
  let resolve!: (_v: T) => void;
  const promise = new Promise<T>((r) => {
    resolve = r;
  });
  return { promise, resolve };
}

beforeEach(() => {
  vi.clearAllMocks();
  setActivePinia(createPinia());
  getCostTrend.mockResolvedValue({ data: { trend: [] } });
  getCostAlerts.mockResolvedValue({ data: { alerts: [], config: {} } });
});

describe("A-G3 · 成本监控刷新置灰时有可见原因", () => {
  it("加载中：刷新按钮确实置灰，且旁边出现可见原因文字", async () => {
    const { promise } = pending<unknown>();
    getCostSummary.mockReturnValue(promise);

    const wrapper = mount(CostMonitor, { global: { stubs: { VChart: true } } });
    await flushPromises();

    const button = wrapper
      .findAll("button")
      .find((b) => b.text().includes("刷新"));
    expect(button, "未找到成本监控的刷新按钮").toBeTruthy();

    // 前置：这一刻按钮确实是禁用态（否则"给原因"这个需求不成立）
    expect(
      button!.attributes("disabled"),
      "加载中刷新按钮应是禁用态（否则本用例的前提不成立）",
    ).toBeDefined();

    // 关键断言：可见原因必须在 DOM 里（不是 tooltip / title）
    const reason = wrapper.find(".refresh-reason");
    expect(reason.exists(), "置灰时旁边缺少可见原因（不能只靠 tooltip）").toBe(
      true,
    );
    expect(reason.text()).toContain("正在加载成本数据");
    expect(reason.attributes("role"), "原因应是 role=status，读屏可感知").toBe(
      "status",
    );
  });

  it("加载完成后原因文字消失（不是常驻文案）", async () => {
    getCostSummary.mockResolvedValue({ data: { summary: {}, by_service: {} } });

    const wrapper = mount(CostMonitor, { global: { stubs: { VChart: true } } });
    await flushPromises();

    expect(wrapper.find(".refresh-reason").exists()).toBe(false);
  });

  it("刷新按钮是实心白底，不是半透明白（假置灰的根因）", async () => {
    getCostSummary.mockResolvedValue({ data: { summary: {}, by_service: {} } });
    const wrapper = mount(CostMonitor, { global: { stubs: { VChart: true } } });
    await flushPromises();

    // scoped 样式不会进 DOM，所以这里直接读 SFC 源码里的 .glass-button 声明
    const src = readFileSync(
      resolve(__dirname, "../../components/CostMonitor.vue"),
      "utf8",
    );
    const rule = src.match(/\.glass-button\s*\{([\s\S]*?)\n\}/);
    expect(rule, "未找到 .glass-button 规则").not.toBeNull();
    expect(
      rule![1],
      "刷新按钮仍是半透明白底 ⇒ 压在深色卡头上会被染成灰调，看起来像禁用态",
    ).not.toMatch(
      /background:\s*rgba\(\s*255\s*,\s*255\s*,\s*255\s*,\s*0\.\d+/,
    );
    expect(wrapper.findAll("button").length).toBeGreaterThan(0);
  });
});

describe("A-G3 · 最近活动刷新置灰时有可见原因", () => {
  const baseProps = {
    activities: [],
    systemHealth: { available: false, status: "unknown", label: "未知" },
  };

  it("刷新中：按钮置灰，且旁边出现可见原因", async () => {
    const wrapper = mount(RecentActivity, {
      props: { ...baseProps, refreshing: true },
    });
    await flushPromises();

    const button = wrapper
      .findAll("button")
      .find((b) => b.text().includes("刷新"));
    expect(button, "未找到最近活动的刷新按钮").toBeTruthy();
    expect(
      button!.attributes("disabled"),
      "刷新中按钮应是禁用态",
    ).toBeDefined();

    const reason = wrapper.find(".refresh-reason");
    expect(reason.exists(), "置灰时旁边缺少可见原因").toBe(true);
    expect(reason.text()).toContain("刷新中");
    expect(reason.attributes("role")).toBe("status");
  });

  it("非刷新中：按钮可点，且没有原因文案", async () => {
    const wrapper = mount(RecentActivity, {
      props: { ...baseProps, refreshing: false },
    });
    await flushPromises();

    const button = wrapper
      .findAll("button")
      .find((b) => b.text().includes("刷新"));
    expect(
      button!.attributes("disabled"),
      "非刷新中按钮不应置灰",
    ).toBeUndefined();
    expect(wrapper.find(".refresh-reason").exists()).toBe(false);
  });
});

describe("A-G3 · 快捷操作刷新置灰时有可见原因", () => {
  it("加载中：快捷操作刷新按钮置灰，旁边有可见原因", async () => {
    const { promise } = pending<unknown>();
    __resetDashboardDataForTests();
    vi.mocked(DashboardStatsService.getSnapshot).mockImplementationOnce(
      () => promise as ReturnType<typeof DashboardStatsService.getSnapshot>,
    );

    const wrapper = mount(Dashboard, {
      global: {
        stubs: {
          OverviewTab: true,
          AnalyticsTab: true,
          RecommendationPanel: true,
        },
      },
    });
    await flushPromises();

    const quickCard = wrapper.find(".quick-actions-card");
    expect(quickCard.exists(), "未找到快捷操作卡片").toBe(true);

    const button = quickCard
      .findAll("button")
      .find((b) => b.text().includes("刷新"));
    expect(button, "未找到快捷操作的刷新按钮").toBeTruthy();
    expect(
      button!.attributes("disabled"),
      "加载中刷新按钮应是禁用态",
    ).toBeDefined();

    const reason = quickCard.find(".refresh-reason");
    expect(reason.exists(), "置灰时旁边缺少可见原因").toBe(true);
    expect(reason.text()).toContain("正在刷新数据");
    expect(reason.attributes("role")).toBe("status");
  });
});
