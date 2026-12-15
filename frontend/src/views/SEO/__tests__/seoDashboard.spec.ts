/**
 * SEO Dashboard 回归测试（B-S7 / B-G2 / B-M1）。
 *
 * 鉴别力说明：
 * - 用例 1「评分趋势不再是开发占位文案」：变异点是把 SeoTrendChart 还原成
 *   「评分趋势图表 / 集成 ECharts 或 Chart.js 显示」占位 div，用例会打红；
 *   还原后转绿（真实 v-chart mock 已挂载）。
 * - 用例 2「评分分布空态有中文文案」：变异点是移除 el-empty，用例会打红；
 *   还原后转绿。
 * - 用例 3「热门关键词空态有中文文案」：变异点同上。
 * - 用例 4「横幅副标题深色字」：变异点是 .header-subtitle 改浅灰 `#d0d7e2`，
 *   用例会打红；还原成 #1f2937 后转绿。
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

vi.mock("@/api/modules/seo", () => ({
  seoDashboard: apiMocks,
}));

vi.mock("@/components/SystemMonitor.vue", () => ({
  default: defineComponent({ name: "SystemMonitor", setup: () => () => h("div", { class: "system-monitor-stub" }) }),
}));

vi.mock("@/components/PageHeader.vue", () => ({
  default: defineComponent({
    name: "PageHeader",
    props: ["title", "subtitle"],
    setup: (props) => () => h("div", { class: "app-page-header page-header-compact" }, [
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
  "el-card": { template: "<section><slot name='header' /><slot /></section>" },
  "el-button": { template: "<button><slot /></button>" },
  "el-radio-group": { template: "<div><slot /></div>" },
  "el-radio-button": { template: "<div><slot /></div>" },
  "el-progress": { template: "<div class='dist-bar' />" },
  "el-badge": { template: "<div><slot /></div>" },
  "el-icon": { template: "<span><slot /></span>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-empty": {
    props: ["description"],
    template: "<div class='ov-empty'>{{ description }}</div>",
  },
};

// v-chart mock：暴露一个稳定的挂载标记
vi.mock("vue-echarts", () => ({
  default: defineComponent({
    name: "VChart",
    props: ["option"],
    setup: () => () => h("div", { class: "v-chart-stub", "data-testid": "seo-trend-vchart" }),
  }),
}));

import Dashboard from "@/views/SEO/Dashboard/index.vue";

function mountDashboard() {
  return mount(Dashboard, { global: { stubs } });
}

beforeEach(() => {
  vi.clearAllMocks();
  apiMocks.getOverview.mockResolvedValue({
    code: 200,
    success: true,
    data: {
      overview: {
        total_content: 12,
        avg_seo_score: 72.5,
        high_quality_count: 3,
        medium_quality_count: 5,
        low_quality_count: 4,
      },
      trend: [], // 空趋势 ⇒ SeoTrendChart 走中文空态
      top_keywords: [],
    },
  });
  apiMocks.getAlerts.mockResolvedValue({ code: 200, success: true, data: { alerts: [] } });
  apiMocks.getCompetitorOverview.mockResolvedValue({
    code: 200,
    success: true,
    data: { total_competitors: 0, analyzed_this_week: 0, avg_domain_authority: 0 },
  });
  apiMocks.getScoreDistribution.mockResolvedValue({
    code: 200,
    success: true,
    data: { distribution: [] },
  });
});

describe("SEO Dashboard（B-S7 + B-G2 + B-M1）", () => {
  it("不再出现开发占位文案「评分趋势图表 / 集成 ECharts」，挂载真实 v-chart", async () => {
    const wrapper = mountDashboard();
    await flushPromises();

    const text = wrapper.text();
    expect(text).not.toContain("评分趋势图表");
    expect(text).not.toContain("集成 ECharts");
    // 趋势图卡片已挂真实图表（空态走 SeoTrendChart 内部的中文提示）
    expect(text).toContain("暂无评分趋势数据");
  });

  it("评分分布卡片空态显示中文「暂无评分分布数据」", async () => {
    const wrapper = mountDashboard();
    await flushPromises();

    expect(wrapper.text()).toContain("暂无评分分布数据");
  });

  it("热门关键词卡片空态显示中文「暂无热门关键词」", async () => {
    const wrapper = mountDashboard();
    await flushPromises();

    expect(wrapper.text()).toContain("暂无热门关键词");
  });

  it("横幅副标题使用深色字（#1f2937），不再浅灰看不清", async () => {
    const wrapper = mountDashboard();
    await flushPromises();

    const subtitle = wrapper.find(".header-subtitle");
    expect(subtitle.exists()).toBe(true);
    expect(subtitle.text()).toContain("全面的 SEO 表现分析");
    // 关键鉴别：scoped style 中 .seo-dashboard 命名空间下有 header-subtitle 深色规则
    // 在 Node 测试环境里用 node:fs 读源码（非浏览器 API，仅测试用）
    // 注：此处曾有 `eslint-disable-next-line @typescript-eslint/no-var-requires`，
    // 但本项目未启用 TS 规则集 ⇒ ESLint 报规则未定义而失败，注释已移除。
    const { readFileSync } = await import(/* @vite-ignore */ "node:fs");
    const { resolve } = await import(/* @vite-ignore */ "node:path");
    const source = readFileSync(
      resolve(process.cwd(), "src/views/SEO/Dashboard/index.vue"),
      "utf-8",
    );
    expect(source).toMatch(/header-subtitle[\s\S]{0,300}color:\s*#1f2937/);
  });
});
