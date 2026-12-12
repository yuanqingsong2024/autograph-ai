/**
 * FE-R1e · B-G7「竞品页补统计卡与空态说明」
 *
 * 缺陷现场（走查 2026-12-12 第 47 行）：竞品页无统计卡 / 空态说明。
 *
 * 数据来源：`/api/v1/seo/dashboard/competitor-overview`（真实接口，与 SEO 仪表盘
 * 「竞品分析」卡同源）。⛔ 接口失败时不得显示 0（会被误读成「一个竞品都没有」），
 * 必须如实标记不可用。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M11 删掉 competitor-stats-row ⇒ 「有统计卡」打红。
 *   M12 接口失败时不置 statsAvailable=false（默认显示 0）⇒ 「读取失败显示 —」打红。
 *   M13 删掉 stats-unavailable 说明块 ⇒ 「失败时有可见说明」打红。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";

const apiMocks = vi.hoisted(() => ({
  list: vi.fn(),
  add: vi.fn(),
  delete: vi.fn(),
  analyze: vi.fn(),
  getCompetitorOverview: vi.fn(),
}));

vi.mock("@/api/modules/seo", () => ({
  seoCompetitors: {
    list: apiMocks.list,
    add: apiMocks.add,
    delete: apiMocks.delete,
    analyze: apiMocks.analyze,
  },
  seoDashboard: { getCompetitorOverview: apiMocks.getCompetitorOverview },
}));

vi.mock("@/components/PageHeader.vue", () => ({
  default: defineComponent({
    name: "PageHeader",
    props: ["title", "subtitle", "icon", "stats", "compact"],
    setup: (props) => () =>
      h("div", { class: "app-page-header" }, [
        h("h1", { class: "header-title" }, props.title),
      ]),
  }),
}));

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
  "el-table": {
    props: ["data", "emptyText"],
    template: "<div class='table-stub'>{{ emptyText }}</div>",
  },
  "el-table-column": { template: "<div />" },
  "el-icon": { template: "<span><slot /></span>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-dialog": { template: "<div><slot /><slot name='footer' /></div>" },
  "el-form": { template: "<div><slot /></div>" },
  "el-form-item": { template: "<div><slot /></div>" },
  "el-input": { template: "<input />" },
};

import Competitors from "@/views/SEO/Competitors.vue";

beforeEach(() => {
  vi.clearAllMocks();
  apiMocks.list.mockResolvedValue({ success: true, data: { competitors: [] } });
  apiMocks.getCompetitorOverview.mockResolvedValue({
    success: true,
    data: {
      total_competitors: 3,
      analyzed_this_week: 2,
      avg_domain_authority: 45.5,
      top_competitor: { name: "example.com", url: "https://example.com", domain_authority: 62.0 },
    },
  });
});

describe("B-G7 竞品页统计卡与空态说明", () => {
  it("渲染统计卡且数值来自真实竞品统计接口", async () => {
    const wrapper = mount(Competitors, { global: { stubs } });
    await flushPromises();

    expect(apiMocks.getCompetitorOverview).toHaveBeenCalledTimes(1);

    const row = wrapper.find('[data-testid="competitor-stats-row"]');
    expect(row.exists()).toBe(true);
    expect(row.text()).toContain("竞品总数");
    expect(row.text()).toContain("本周分析");
    expect(row.text()).toContain("平均域名权重");
    expect(row.text()).toContain("最强竞品");

    // 真实值渲染（不是写死的 0）
    expect(row.text()).toContain("3");
    expect(row.text()).toContain("2");
    expect(row.text()).toContain("45.5");
    expect(row.text()).toContain("example.com");
  });

  it("竞品统计接口失败时显示「—」与可见说明，而不是 0", async () => {
    apiMocks.getCompetitorOverview.mockRejectedValue(new Error("500 Internal Server Error"));

    const wrapper = mount(Competitors, { global: { stubs } });
    await flushPromises();

    const row = wrapper.find('[data-testid="competitor-stats-row"]');
    expect(row.exists()).toBe(true);
    // 4 张卡全部为占位符，绝不显示 0
    expect(row.text()).toContain("—");
    expect(row.text()).not.toMatch(/竞品总数[^]*0/);

    const note = wrapper.find('[data-testid="competitor-stats-unavailable"]');
    expect(note.exists()).toBe(true);
    expect(note.text()).toContain("竞品统计数据读取失败");
  });

  it("竞品列表为空时给出中文空态说明与引导", async () => {
    const wrapper = mount(Competitors, { global: { stubs } });
    await flushPromises();

    const text = wrapper.text();
    expect(text).toContain("暂无竞品");
    expect(text).toContain("添加竞品");
  });

  it("竞品统计接口返回 success=false 时同样按不可用处理", async () => {
    apiMocks.getCompetitorOverview.mockResolvedValue({
      success: false,
      message: "获取失败",
      data: { total_competitors: 9 },
    });

    const wrapper = mount(Competitors, { global: { stubs } });
    await flushPromises();

    const row = wrapper.find('[data-testid="competitor-stats-row"]');
    expect(row.text()).toContain("—");
    expect(wrapper.find('[data-testid="competitor-stats-unavailable"]').exists()).toBe(true);
  });

  it("页头「竞品数」与统计卡同源：统计可用时取 total_competitors，不出现两个数", async () => {
    // 列表只返回 1 条（分页/搜索场景），但统计接口说总数是 3
    apiMocks.list.mockResolvedValue({
      success: true,
      data: { competitors: [{ id: 1, name: "a.com", url: "https://a.com" }] },
    });
    apiMocks.getCompetitorOverview.mockResolvedValue({
      success: true,
      data: {
        total_competitors: 3,
        analyzed_this_week: 0,
        avg_domain_authority: 40.0,
        top_competitor: null,
      },
    });

    const wrapper = mount(Competitors, { global: { stubs } });
    await flushPromises();

    // PageHeader 收到的 stats 必须与统计卡一致（3），而不是列表长度（1）
    const header = wrapper.findComponent({ name: "PageHeader" });
    expect(header.exists()).toBe(true);
    expect(header.props("stats")).toEqual([
      { value: 3, label: "竞品数", type: "primary" },
    ]);
  });

  it("统计接口不可用时，页头竞品数退回列表长度（仍是真实数据，不是写死 0）", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: {
        competitors: [
          { id: 1, name: "a.com", url: "https://a.com" },
          { id: 2, name: "b.com", url: "https://b.com" },
        ],
      },
    });
    apiMocks.getCompetitorOverview.mockRejectedValue(new Error("500"));

    const wrapper = mount(Competitors, { global: { stubs } });
    await flushPromises();

    const header = wrapper.findComponent({ name: "PageHeader" });
    expect(header.props("stats")[0].value).toBe(2);
  });
});
