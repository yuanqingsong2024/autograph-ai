/**
 * A-G3 回归（一）：页眉时间口径必须与下方数据的默认口径一致。
 *
 * 走查复验点：页眉选择器显示「近 30 天」，而下面趋势/深入分析写「近 7 天」，
 * 同一屏两套口径。
 *
 * 根因：`Dashboard/index.vue` 的 `timeRange` 是独立的 `ref('30d')`，
 * 而 `useDashboardData().trendPeriod` 默认 `'7d'` —— 两份状态，各写各的。
 *
 * 修法：页眉选择器不再自持状态，改成读写**同一个** `trendPeriod`
 * （computed get/set 直连单例）。结构上不可能再出现两套口径。
 *
 * 本文件用真实挂载验证（不是 grep 源码）：
 *   1) 默认渲染时页眉选择器的值是 7d，且选中文案是「近 7 天」；
 *   2) 页眉三档选项仍在（7/30/90，没把功能删掉了事）；
 *   3) 页眉与「数据趋势」的周期选择器共用同一份状态 —— 改页眉，
 *      趋势卡的周期跟着变（证明是同一个 ref，不是两份状态靠 watch 同步）。
 *
 * 变异打红：把 `timeRange` 改回 `ref('30d')` ⇒ 用例 1 失败；
 * 改成「另起 ref + watch 同步」⇒ 用例 3 在趋势卡上失败（时序/初始值对不上）。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { ElSelect } from "element-plus";

vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<Record<string, unknown>>();
  return { ...actual, useRouter: () => ({ push: vi.fn() }) };
});

vi.mock("@/api", () => ({
  default: {
    cost: {
      getSummary: vi.fn().mockResolvedValue({ data: { summary: {}, by_service: {} } }),
      getTrend: vi.fn().mockResolvedValue({ data: { trend: [] } }),
      getAlerts: vi.fn().mockResolvedValue({ data: { alerts: [] } }),
    },
    dashboard: {
      getSummary: vi.fn().mockResolvedValue({ data: {} }),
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

import Dashboard from "@/views/Dashboard/index.vue";
import ChartsSection from "@/views/Dashboard/components/ChartsSection.vue";
import {
  useDashboardData,
  __resetDashboardDataForTests,
} from "@/views/Dashboard/composables/useDashboardData";

type Wrapper = ReturnType<typeof mount>;

function mountDashboard() {
  return mount(Dashboard, {
    global: {
      stubs: { AnalyticsTab: true, RecommendationPanel: true },
    },
  });
}

/** 页眉那个时间选择器（toolbar 里唯一一个 el-select） */
function headerSelect(wrapper: Wrapper) {
  const toolbar = wrapper.find(".dashboard-toolbar-actions");
  expect(toolbar.exists(), "未找到页眉操作区 .dashboard-toolbar-actions").toBe(true);
  const select = toolbar.findComponent(ElSelect);
  expect(select.exists(), "页眉操作区里没有 el-select").toBe(true);
  return select;
}

beforeEach(() => {
  vi.clearAllMocks();
  setActivePinia(createPinia());
  __resetDashboardDataForTests();
});

describe("A-G3 · 页眉时间口径与默认一致（近 7 天）", () => {
  it("默认渲染：页眉选择器是 7d，选中文案是「近 7 天」", async () => {
    const wrapper = mountDashboard();
    await flushPromises();

    const select = headerSelect(wrapper);
    expect(select.props("modelValue"), "页眉默认口径必须是 7d（原来写死 30d）").toBe("7d");
    expect(select.text(), "页眉应显示「近 7 天」而不是「近 30 天」").toContain("近 7 天");
    expect(select.text()).not.toContain("近 30 天");
  });

  it("页眉三档选项仍在（7/30/90，功能没被删掉）", async () => {
    const wrapper = mountDashboard();
    await flushPromises();

    const labels = headerSelect(wrapper)
      .findAllComponents({ name: "ElOption" })
      .map((o) => o.props("label"));
    expect(labels).toEqual(["近 7 天", "近 30 天", "近 90 天"]);
  });

  it("页眉与数据趋势共用同一份周期状态：改页眉，趋势卡跟着变", async () => {
    const wrapper = mountDashboard();
    await flushPromises();

    // 概览里的趋势卡（不 stub —— 要验证的就是它跟页眉同一个口径）
    const charts = wrapper.findComponent(ChartsSection);
    expect(charts.exists(), "未找到 ChartsSection（数据趋势卡）").toBe(true);
    expect(charts.props("trendPeriod"), "趋势卡默认周期应是 7d").toBe("7d");

    await headerSelect(wrapper).setValue("30d");
    await flushPromises();

    // 单例 trendPeriod 被写进去 ⇒ 趋势卡读到的同一个 ref 也变了
    expect(
      useDashboardData().trendPeriod.value,
      "页眉改口径后 trendPeriod 必须同步为 30d",
    ).toBe("30d");
    expect(
      charts.props("trendPeriod"),
      "趋势卡周期没有跟着页眉变 ⇒ 说明是两份独立状态（口径不一致会复发）",
    ).toBe("30d");
  });
});
