/**
 * 竞品页残留回归用例（FE-R2c：B-G7）
 *
 * 覆盖的缺陷：竞品页无统计卡、空表下无空态说明（下半屏大面积空白）。
 *
 * ⚠️ 统计卡必须由**真实列表数据**派生：用例用两组不同数据断言数值随之变化，
 *    如果实现里写死 0 / 0.0，第二组用例会打红。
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

vi.mock("@/api/modules/seo", () => ({
  seoCompetitors: apiMocks,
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
  // 表格 stub 直接渲染数据行，便于断言「统计随数据变化」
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

beforeEach(() => {
  vi.clearAllMocks();
});

describe("B-G7 竞品页统计卡", () => {
  it("有数据时统计卡按真实列表计算（总数 / 本周分析 / 平均 DA）", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: { competitors: [rowA, rowB] },
    });

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find("[data-test='competitors-stats']").exists()).toBe(true);
    expect(wrapper.find("[data-test='stat-total']").text()).toBe("2");
    // 只有 rowA 的 last_analyzed 在近 7 天内
    expect(wrapper.find("[data-test='stat-weekly']").text()).toBe("1");
    // (60 + 40) / 2 = 50.0
    expect(wrapper.find("[data-test='stat-da']").text()).toBe("50.0");
  });

  it("换一组数据后统计随之变化（防止写死常量）", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: {
        competitors: [
          { ...rowA, id: 1, domain_authority: 90, last_analyzed: recentIso },
          { ...rowB, id: 2, domain_authority: 70, last_analyzed: recentIso },
          { ...rowB, id: 3, domain_authority: 80, last_analyzed: recentIso },
        ],
      },
    });

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find("[data-test='stat-total']").text()).toBe("3");
    expect(wrapper.find("[data-test='stat-weekly']").text()).toBe("3");
    // (90 + 70 + 80) / 3 = 80.0
    expect(wrapper.find("[data-test='stat-da']").text()).toBe("80.0");
  });

  it("无域名权重数据时显示「—」而不是 0.0（区分「没有数据」与「权重为 0」）", async () => {
    apiMocks.list.mockResolvedValue({
      success: true,
      data: {
        competitors: [
          { ...rowA, domain_authority: 0, last_analyzed: null },
        ],
      },
    });

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find("[data-test='stat-da']").text()).toBe("—");
    expect(wrapper.find("[data-test='stat-weekly']").text()).toBe("0");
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
    // 统计卡此时显示真实零值
    expect(wrapper.find("[data-test='stat-total']").text()).toBe("0");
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
