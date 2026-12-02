/**
 * W2 回归：仪表盘概览底部不得渲染 `[object Promise]` 原文。
 *
 * 根因：OverviewTab 用 `defineLazyView`（返回异步 loader 函数，路由专用）
 * 当成组件放进模板 `<CostMonitor />`，Vue 把该函数当函数组件调用后拿到
 * 一个 Promise，序列化成字符串 `[object Promise]`。
 * 修复：改用 `defineLazyComponent`（返回真正的异步组件）。
 *
 * 本用例直接挂载真实 OverviewTab，断言：
 * (a) 任何位置都不出现 `[object Promise]` / `[object Object]`；
 * (b) 概览底部的成本监控区块渲染出真实标题，而非 Promise 原文。
 * 变异测试打红：把 OverviewTab 退回 defineLazyView 即 (a)(b) 全部失败。
 */
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { describe, expect, it, vi, beforeEach } from "vitest";

// ---- 仅 mock 不可避免的缝：路由 / API / NextActions 组合式 ----
vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<Record<string, unknown>>();
  return { ...actual, useRouter: () => ({ push: vi.fn() }) };
});

vi.mock("@/api", () => ({
  default: {
    cost: {
      getSummary: vi.fn().mockResolvedValue({
        data: { summary: {}, by_service: {} },
      }),
      getTrend: vi.fn().mockResolvedValue({ data: { trend: [] } }),
      getAlerts: vi.fn().mockResolvedValue({ data: { alerts: [] } }),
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

// DashboardStatsService 内部会打接口，直接返回稳定快照
vi.mock("@/services/dashboard-stats-service", () => ({
  DashboardStatsService: {
    getSnapshot: vi.fn().mockResolvedValue({
      stats: {},
      activities: [],
      degraded: false,
    }),
  },
}));

import OverviewTab from "../components/OverviewTab.vue";

const OBJECT_ORIGINAL_TEXT = ["[object Promise]", "[object Object]"];

describe("W2 · 概览底部不得渲染 [object Promise]", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setActivePinia(createPinia());
  });

  it("挂载真实 OverviewTab，全文不出现 Promise / Object 对象原文", async () => {
    const wrapper = mount(OverviewTab, {
      global: { stubs: { "v-chart": true, "el-skeleton": true } },
    });
    // 让异步组件（CostMonitor）与 onMounted 异步数据全部 settle
    await flushPromises();
    await new Promise((r) => setTimeout(r, 50));
    await flushPromises();

    const text = wrapper.text();
    for (const bad of OBJECT_ORIGINAL_TEXT) {
      expect(text, `页面不应出现对象原文 ${bad}`).not.toContain(bad);
    }
  });

  it("概览底部成本监控区块渲染出真实标题（而非 Promise 原文）", async () => {
    const wrapper = mount(OverviewTab, {
      global: { stubs: { "v-chart": true, "el-skeleton": true } },
    });
    await flushPromises();
    await new Promise((r) => setTimeout(r, 50));
    await flushPromises();

    const text = wrapper.text();
    // 成本监控卡片的真实标题（若被渲染成 Promise 原文则此断言失败）
    expect(text).toContain("成本监控");
    expect(text).not.toContain("[object Promise]");
  });
});
