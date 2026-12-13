/**
 * FE-R1e · B-G2「评分分布 / 热门关键词在有数据时正确展示」
 *
 * 缺陷现场（走查 2026-12-12 第 43 行）：
 *   卡片已建且有中文空态，但**有数据时不展示**。
 *
 * 根因：`loadData()` 用 `Promise.all` 并发取四个接口。只要其中一个失败
 * （例如 competitor-overview 500 / alerts 超时），整个 try 直接进 catch，
 * 于是 `distribution` 与 `topKeywords` 明明拿到了数据也不会被赋值 ——
 * 表现为「有数据却永远停在中文空态」。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M8 把 Promise.allSettled 改回 Promise.all ⇒ 「竞品概览失败不影响评分分布」打红。
 *   M9 把 topKeywords 的赋值删掉 ⇒ 「热门关键词有数据时渲染」打红。
 *   M10 把 distribution 赋值改回读 distributionRes.data.distribution（不判 success）
 *       ⇒ 接口返回 success=false 时用例打红。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";

const apiMocks = vi.hoisted(() => ({
  getOverview: vi.fn(),
  getAlerts: vi.fn(),
  getCompetitorOverview: vi.fn(),
  getScoreDistribution: vi.fn(),
}));

vi.mock("@/api/modules/seo", () => ({ seoDashboard: apiMocks }));

vi.mock("@/components/SystemMonitor.vue", () => ({
  default: defineComponent({
    name: "SystemMonitor",
    setup: () => () => h("div", { class: "system-monitor-stub" }),
  }),
}));

vi.mock("@/components/PageHeader.vue", () => ({
  default: defineComponent({
    name: "PageHeader",
    props: ["title", "subtitle"],
    setup: (props) => () =>
      h("div", { class: "app-page-header" }, [
        h("h1", { class: "header-title" }, props.title),
        h("p", { class: "header-subtitle header-subtitle-compact" }, props.subtitle),
      ]),
  }),
}));

vi.mock("vue-router", () => ({ useRouter: () => ({ push: vi.fn() }) }));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return {
    ...actual,
    ElMessage: { success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn() },
  };
});

const stubs = {
  "el-card": { template: "<section class='card-stub'><slot name='header' /><slot /></section>" },
  "el-button": { template: "<button><slot /></button>" },
  "el-radio-group": { template: "<div><slot /></div>" },
  "el-radio-button": { template: "<div><slot /></div>" },
  "el-progress": {
    props: ["percentage"],
    template: "<div class='dist-bar' :data-pct='percentage' />",
  },
  "el-badge": { template: "<div><slot /></div>" },
  "el-icon": { template: "<span><slot /></span>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-empty": {
    props: ["description"],
    template: "<div class='ov-empty'>{{ description }}</div>",
  },
};

vi.mock("vue-echarts", () => ({
  default: defineComponent({
    name: "VChart",
    props: ["option"],
    setup: () => () => h("div", { class: "v-chart-stub" }),
  }),
}));

import Dashboard from "@/views/SEO/Dashboard/index.vue";

/** 真实后端契约（BE-R2b B-S7 交付形态）的评分分布 */
const DISTRIBUTION = [
  { range: "90-100", count: 2, percentage: 25.0 },
  { range: "80-89", count: 3, percentage: 37.5 },
  { range: "0-49", count: 3, percentage: 37.5 },
];

/** 真实后端契约的热门关键词 */
const TOP_KEYWORDS = [
  { keyword: "人工智能", count: 5, avg_score: 82.4 },
  { keyword: "SEO优化", count: 3, avg_score: 76.0 },
];

beforeEach(() => {
  vi.clearAllMocks();
  apiMocks.getOverview.mockResolvedValue({
    success: true,
    data: {
      overview: { total_content: 8, avg_seo_score: 78.0 },
      trend: [],
      top_keywords: TOP_KEYWORDS,
    },
  });
  apiMocks.getAlerts.mockResolvedValue({ success: true, data: { alerts: [] } });
  apiMocks.getCompetitorOverview.mockResolvedValue({
    success: true,
    data: { total_competitors: 0, analyzed_this_week: 0, avg_domain_authority: 0 },
  });
  apiMocks.getScoreDistribution.mockResolvedValue({
    success: true,
    data: { distribution: DISTRIBUTION },
  });
});

describe("B-G2 评分分布 / 热门关键词在有数据时展示", () => {
  it("有评分数据时渲染分布条（不再是中文空态）", async () => {
    const wrapper = mount(Dashboard, { global: { stubs } });
    await flushPromises();

    expect(wrapper.text()).not.toContain("暂无评分分布数据");
    expect(wrapper.text()).toContain("90-100");
    expect(wrapper.text()).toContain("2篇");
    const bars = wrapper.findAll(".dist-bar");
    expect(bars.length).toBe(3);
    expect(bars[0].attributes("data-pct")).toBe("25");
  });

  it("有热门关键词数据时渲染关键词行（不再是中文空态）", async () => {
    const wrapper = mount(Dashboard, { global: { stubs } });
    await flushPromises();

    expect(wrapper.text()).not.toContain("暂无热门关键词");
    expect(wrapper.text()).toContain("人工智能");
    expect(wrapper.text()).toContain("5 篇");
    expect(wrapper.text()).toContain("82.4");
  });

  it("竞品概览接口失败时，评分分布与热门关键词仍然正常展示（不再被连带清空）", async () => {
    apiMocks.getCompetitorOverview.mockRejectedValue(new Error("500 Internal Server Error"));

    const wrapper = mount(Dashboard, { global: { stubs } });
    await flushPromises();

    // 关键鉴别：一张卡的接口挂掉，不能拖垮另外两张卡
    expect(wrapper.text()).toContain("90-100");
    expect(wrapper.text()).toContain("人工智能");
    expect(wrapper.text()).not.toContain("暂无评分分布数据");
    expect(wrapper.text()).not.toContain("暂无热门关键词");
  });

  it("评分分布接口返回 success=false 时保持空态（不把错误响应当数据渲染）", async () => {
    apiMocks.getScoreDistribution.mockResolvedValue({
      success: false,
      message: "获取失败",
      data: { distribution: DISTRIBUTION },
    });

    const wrapper = mount(Dashboard, { global: { stubs } });
    await flushPromises();

    expect(wrapper.text()).toContain("暂无评分分布数据");
  });
});
