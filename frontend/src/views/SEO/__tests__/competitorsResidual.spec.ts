/**
 * 竞品页残留回归用例（B-G7：统计卡 + 空态说明）
 *
 * 覆盖的缺陷：竞品页无统计卡、空表下无空态说明（下半屏大面积空白）。
 *
 * ⚠️ 合并裁决（2026-12-14）：B-G7 由 FE-R1e 与 FE-R2c 各实现一遍，
 *    最终保留 FE-R1e 版 —— 统计卡数据来自独立接口
 *    `/seo/dashboard/competitor-overview`（后端 seo_dashboard.py:464，BE-R2b 交付），
 *    与后端 count_competitors 同源，比「从已加载列表前端派生」更权威。
 *    因此本文件的统计断言改为 mock `seoDashboard.getCompetitorOverview`。
 *
 * 原防回归意图全部保留：
 *   ① 统计卡必须存在
 *   ② 数值随接口数据变化（写死常量会被打红）
 *   ③ 接口读不到时显示「—」+ 可见说明，而不是谎报 0
 *   ④ 空列表给空态说明与下一步操作
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";

const apiMocks = vi.hoisted(() => ({
  list: vi.fn(),
  add: vi.fn(),
  delete: vi.fn(),
  analyze: vi.fn(),
  getMetrics: vi.fn(),
  compare: vi.fn(),
}));

const dashboardMocks = vi.hoisted(() => ({
  getCompetitorOverview: vi.fn(),
}));

vi.mock("@/api/modules/seo", () => ({
  seoCompetitors: apiMocks,
  seoDashboard: dashboardMocks,
}));

vi.mock("@/components/PageHeader.vue", () => ({
  default: defineComponent({ name: "PageHeader", setup: () => () => h("div") }),
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      error: vi.fn(),
      warning: vi.fn(),
      info: vi.fn(),
    },
  };
});

const stubs = {
  "el-card": { template: "<section><slot name='header' /><slot /></section>" },
  "el-icon": { template: "<span><slot /></span>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-button": { template: "<button><slot /></button>" },
  "el-input": { template: "<input />" },
  "el-dialog": { template: "<div><slot /><slot name='footer' /></div>" },
  "el-form": { template: "<form><slot /></form>" },
  "el-form-item": { template: "<div><slot /></div>" },
  "el-table": {
    props: { data: { type: Array, default: () => [] } },
    template: "<div class='el-table'><slot /></div>",
  },
  "el-table-column": { template: "<div />" },
};

import Competitors from "@/views/SEO/Competitors.vue";

/** 近 3 天（落在「本周」窗口内） */
const recentIso = new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString();
/** 30 天前（不在「本周」窗口内） */
const oldIso = new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString();

const rowA = {
  id: 1,
  name: "竞品A",
  url: "https://a.example.com",
  domain_authority: 60,
  backlinks: 1200,
  last_analyzed: recentIso,
  status: "active",
};
const rowB = {
  id: 2,
  name: "竞品B",
  url: "https://b.example.com",
  domain_authority: 40,
  backlinks: 300,
  last_analyzed: oldIso,
  status: "active",
};

function mountPage() {
  return mount(Competitors, { global: { stubs } });
}

/** 接口成功响应（字段名与后端 competitor-overview 契约一致） */
function overviewOk(data: Record<string, unknown>) {
  return { success: true, data };
}

beforeEach(() => {
  vi.clearAllMocks();
  // 默认：列表为空、统计接口成功返回零值，避免未显式设置时抛错
  apiMocks.list.mockResolvedValue({ success: true, data: { competitors: [] } });
  dashboardMocks.getCompetitorOverview.mockResolvedValue(
    overviewOk({
      total_competitors: 0,
      analyzed_this_week: 0,
      avg_domain_authority: 0,
      top_competitor: null,
    }),
  );
});

describe("B-G7 竞品页统计卡", () => {
  it("统计卡存在且按接口真实值渲染（总数 / 本周分析 / 平均 DA）", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: { competitors: [rowA, rowB] },
    });
    dashboardMocks.getCompetitorOverview.mockResolvedValue(
      overviewOk({
        total_competitors: 2,
        analyzed_this_week: 1,
        avg_domain_authority: 50,
        top_competitor: { name: "竞品A" },
      }),
    );

    const wrapper = mountPage();
    await flushPromises();

    // ① 统计卡必须存在
    const row = wrapper.find('[data-testid="competitor-stats-row"]');
    expect(row.exists()).toBe(true);

    // ② 数值来自接口
    expect(row.text()).toContain("2");
    expect(row.text()).toContain("1");
    expect(row.text()).toContain("50.0");
    expect(row.text()).toContain("竞品A");
  });

  it("换一组接口数据后统计随之变化（防止写死常量）", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: { competitors: [rowA, rowB] },
    });
    dashboardMocks.getCompetitorOverview.mockResolvedValue(
      overviewOk({
        total_competitors: 7,
        analyzed_this_week: 4,
        avg_domain_authority: 88.5,
        top_competitor: { name: "竞品Z" },
      }),
    );

    const wrapper = mountPage();
    await flushPromises();

    const row = wrapper.find('[data-testid="competitor-stats-row"]');
    expect(row.text()).toContain("7");
    expect(row.text()).toContain("4");
    expect(row.text()).toContain("88.5");
    expect(row.text()).toContain("竞品Z");
    // 上一组的数值不得残留
    expect(row.text()).not.toContain("50.0");
  });

  it("接口读不到时显示「—」和可见说明，而不是谎报 0", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: { competitors: [rowA] },
    });
    dashboardMocks.getCompetitorOverview.mockRejectedValue(
      new Error("500 Internal Server Error"),
    );

    const wrapper = mountPage();
    await flushPromises();

    const row = wrapper.find('[data-testid="competitor-stats-row"]');
    expect(row.exists()).toBe(true);
    // 三项指标均为「—」，不得出现 0 / 0.0
    expect(row.text()).toContain("—");
    expect(row.text()).not.toContain("0.0");

    // ③ 必须有可见失败说明，且讲明列表不受影响
    const note = wrapper.find('[data-testid="competitor-stats-unavailable"]');
    expect(note.exists()).toBe(true);
    expect(note.text()).toContain("竞品列表不受影响");
  });

  it("空列表时统计卡显示接口零值（不写死、不隐藏卡片）", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: { competitors: [] },
    });
    dashboardMocks.getCompetitorOverview.mockResolvedValue(
      overviewOk({
        total_competitors: 0,
        analyzed_this_week: 0,
        avg_domain_authority: 0,
        top_competitor: null,
      }),
    );

    const wrapper = mountPage();
    await flushPromises();

    const row = wrapper.find('[data-testid="competitor-stats-row"]');
    expect(row.exists()).toBe(true);
    expect(row.text()).toContain("0");
    // 无最强竞品时显示「暂无」而不是空白
    expect(row.text()).toContain("暂无");
  });
});

describe("B-G7 竞品页空态说明", () => {
  it("空列表时给出空态说明与下一步操作（不留半屏空白）", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: { competitors: [] },
    });

    const wrapper = mountPage();
    await flushPromises();

    const empty = wrapper.find("[data-test='competitors-empty']");
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("还没有添加任何竞品");
    expect(empty.text()).toContain("添加竞品");
    // 说明里要讲清下一步能做什么，而不是只有一句「暂无数据」
    expect(empty.text()).toContain("分析");
  });

  it("有数据时不显示空态说明", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: { competitors: [rowA] },
    });

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find("[data-test='competitors-empty']").exists()).toBe(false);
  });

  it("加载中不显示空态说明（避免先闪空态再出数据）", async () => {
    let resolveList: (value: unknown) => void = () => {};
    apiMocks.list.mockImplementation(
      () => new Promise((resolve) => (resolveList = resolve)),
    );

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find("[data-test='competitors-empty']").exists()).toBe(false);

    resolveList({ success: true, data: { competitors: [] } });
    await flushPromises();
    expect(wrapper.find("[data-test='competitors-empty']").exists()).toBe(true);
  });
});
