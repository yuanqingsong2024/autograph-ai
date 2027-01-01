/**
 * FE-R2b · 监控页 N15 平台归属 + C-G6 品牌档案打通（组件级）
 *
 * 缺陷现象（走查原始记录）：
 * - N15：平台卡并列显示「Claude / 字节跳动 / 即将上线」与「Claude / Anthropic / 可用」。
 *   错标源是后端 `hailuoai` 条目（name=Claude, provider=字节跳动）。
 * - C-G6：品牌是自由文本输入框，与「品牌档案」零关联、零说明。
 *
 * 修复判据（每条都能被对应变异打红）：
 * - 去掉 `displayPlatforms` 的规范化 ⇒ 「Claude 只渲染一次」「归属 Anthropic」转红
 * - 去掉品牌下拉改用 el-input ⇒ 「有档案时渲染 brand-select」转红
 * - 去掉 brand-source-note ⇒ 「有可见关系说明」转红
 * - 档案为空时不留白 ⇒ 「空档案时给引导文案 + 回退输入框」转红
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";

const { dashboardMock, brandMock } = vi.hoisted(() => ({
  dashboardMock: {
    getPlatforms: vi.fn(),
    checkBrand: vi.fn(),
  },
  brandMock: {
    list: vi.fn(),
  },
}));

vi.mock("@/api/modules/geoDashboard", () => ({
  geoDashboard: {
    getPlatforms: dashboardMock.getPlatforms,
    checkBrand: dashboardMock.checkBrand,
  },
}));

vi.mock("@/api/modules/brandProfiles", () => ({
  brandProfiles: { list: brandMock.list },
}));

import Monitor from "../Monitor.vue";
import { normalizePlatformAttribution } from "../platformAttribution";

/** 后端真实错标形态：hailuoai 与 claude 同名并列 */
const BACKEND_PLATFORMS = [
  { id: "doubao", name: "豆包", provider: "字节跳动", status: "active" },
  { id: "claude", name: "Claude", provider: "Anthropic", status: "active" },
  {
    id: "hailuoai",
    name: "Claude",
    provider: "字节跳动",
    status: "coming_soon",
  },
  { id: "gemini", name: "Gemini", provider: "Google", status: "active" },
];

const brandStub = {
  name: "ElSelect",
  props: {
    modelValue: { type: [String, Number], default: "" },
    placeholder: { type: String, default: "" },
  },
  emits: ["update:model-value"],
  template: `<div class="el-select" :data-placeholder="placeholder"><slot /></div>`,
};

const optionStub = {
  name: "ElOption",
  props: {
    label: { type: String, default: "" },
    value: { type: [String, Number], default: "" },
  },
  template: `<div class="el-option">{{ label }}</div>`,
};

const inputStub = {
  name: "ElInput",
  props: {
    modelValue: { type: [String, Number], default: "" },
    placeholder: { type: String, default: "" },
  },
  emits: ["update:model-value"],
  template: `<input class="el-input" :placeholder="placeholder" />`,
};

const tagStub = {
  name: "ElTag",
  props: { type: { type: String, default: "" } },
  template: `<span class="el-tag"><slot /></span>`,
};

const formStub = {
  name: "ElForm",
  template: `<form class="el-form"><slot /></form>`,
};
const formItemStub = {
  name: "ElFormItem",
  props: { label: { type: String, default: "" } },
  template: `<div class="el-form-item"><span>{{ label }}</span><slot /></div>`,
};
const cardStub = {
  name: "ElCard",
  template: `<section class="el-card"><slot name="header" /><slot /></section>`,
};
const buttonStub = {
  name: "ElButton",
  props: { disabled: { type: Boolean, default: false } },
  template: `<button class="el-button" :disabled="disabled"><slot /></button>`,
};
const tooltipStub = {
  name: "ElTooltip",
  props: {
    content: { type: String, default: "" },
    disabled: { type: Boolean, default: true },
  },
  template: `<span class="el-tooltip"><slot /></span>`,
};
const emptyStub = {
  name: "ElEmpty",
  props: { description: { type: String, default: "" } },
  template: `<div class="el-empty">{{ description }}<slot /></div>`,
};
const iconStub = {
  name: "ElIcon",
  template: `<span class="el-icon"><slot /></span>`,
};
const pageHeaderStub = {
  name: "PageHeader",
  props: {
    title: { type: String, default: "" },
    subtitle: { type: String, default: "" },
    stats: { type: Array, default: () => [] },
  },
  template: `<header class="page-header"><h1>{{ title }}</h1></header>`,
};

const stubs = {
  "el-card": cardStub,
  "el-form": formStub,
  "el-form-item": formItemStub,
  "el-select": brandStub,
  "el-option": optionStub,
  "el-input": inputStub,
  "el-tag": tagStub,
  "el-button": buttonStub,
  "el-tooltip": tooltipStub,
  "el-empty": emptyStub,
  "el-icon": iconStub,
  PageHeader: pageHeaderStub,
};

function mountMonitor() {
  return mount(Monitor, { global: { stubs } });
}

beforeEach(() => {
  vi.clearAllMocks();
  dashboardMock.getPlatforms.mockResolvedValue({
    data: { platforms: BACKEND_PLATFORMS },
  });
  dashboardMock.checkBrand.mockResolvedValue({ data: { mentioned: false } });
  brandMock.list.mockResolvedValue({ data: [] });
});

describe("N15 · 平台归属（组件级，后端错标数据原样喂入）", () => {
  it("Claude 只渲染一次，不再与「字节跳动」并列", async () => {
    const wrapper = mountMonitor();
    await flushPromises();

    const names = wrapper
      .findAll("[data-platform-id]")
      .map((el) => el.find(".platform-name").text());
    const claudeCount = names.filter((n) => n === "Claude").length;
    expect(claudeCount).toBe(1);
    // 变异：模板直接 v-for="p in platforms"（不做规范化）⇒ 渲染 2 次，转红
  });

  it("页面不出现「Claude + 字节跳动」组合，字节跳动只挂在豆包", async () => {
    const wrapper = mountMonitor();
    await flushPromises();

    const cards = wrapper.findAll("[data-platform-id]");
    const claudeCard = cards.find(
      (c) => c.find(".platform-name").text() === "Claude",
    );
    expect(claudeCard).toBeTruthy();
    expect(claudeCard!.find(".platform-provider").text()).toContain(
      "Anthropic",
    );
    expect(claudeCard!.text()).not.toContain("字节跳动");

    const bytedanceCards = cards.filter((c) =>
      c.find(".platform-provider").text().includes("字节跳动"),
    );
    expect(bytedanceCards).toHaveLength(1);
    expect(bytedanceCards[0].find(".platform-name").text()).toBe("豆包");
  });

  it("组件内的 displayPlatforms 与纯函数口径一致（防两处真值漂移）", async () => {
    const wrapper = mountMonitor();
    await flushPromises();
    const ids = wrapper
      .findAll("[data-platform-id]")
      .map((el) => el.attributes("data-platform-id"));
    expect(ids).toEqual(
      normalizePlatformAttribution(BACKEND_PLATFORMS).map((p) => p.id),
    );
  });
});

describe("C-G6 · 品牌与品牌档案打通", () => {
  it("有品牌档案时渲染下拉（不是自由文本输入）", async () => {
    brandMock.list.mockResolvedValue({
      data: [
        { id: 1, name: "Autograph", status: "active" },
        { id: 2, name: "Soloforge", status: "active" },
      ],
    });
    const wrapper = mountMonitor();
    await flushPromises();

    expect(brandMock.list).toHaveBeenCalled();
    expect(wrapper.find('[data-testid="brand-select"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="brand-input-fallback"]').exists()).toBe(
      false,
    );

    const options = wrapper.findAll(".el-option").map((o) => o.text());
    expect(options).toContain("Autograph");
    expect(options).toContain("Soloforge");
    // 变异：改回 el-input ⇒ brand-select 不存在，转红
  });

  it("已归档的品牌档案不出现在下拉候选中", async () => {
    brandMock.list.mockResolvedValue({
      data: [
        { id: 1, name: "在用品牌", status: "active" },
        { id: 2, name: "旧品牌", status: "archived" },
      ],
    });
    const wrapper = mountMonitor();
    await flushPromises();
    const options = wrapper.findAll(".el-option").map((o) => o.text());
    expect(options).toContain("在用品牌");
    expect(options).not.toContain("旧品牌");
  });

  it("页面上有可见的「监控页品牌 ↔ 品牌档案」关系说明", async () => {
    brandMock.list.mockResolvedValue({
      data: [{ id: 1, name: "Autograph", status: "active" }],
    });
    const wrapper = mountMonitor();
    await flushPromises();

    const note = wrapper.find('[data-testid="brand-source-note"]');
    expect(note.exists()).toBe(true);
    const text = note.text();
    expect(text).toContain("品牌档案");
    // 说明必须讲清两处关系（不只是重复一句「请选择品牌」）
    expect(text.length).toBeGreaterThan(20);
    // 变异：删掉 brand-source-note ⇒ 用例转红
  });

  it("品牌档案为空时：回退到输入框 + 给「去品牌档案新建」引导（不留白）", async () => {
    brandMock.list.mockResolvedValue({ data: [] });
    const wrapper = mountMonitor();
    await flushPromises();

    expect(wrapper.find('[data-testid="brand-input-fallback"]').exists()).toBe(
      true,
    );
    expect(wrapper.find('[data-testid="brand-select"]').exists()).toBe(false);
    const note = wrapper.find('[data-testid="brand-source-note"]').text();
    expect(note).toContain("品牌档案");
    expect(note.length).toBeGreaterThan(20);
  });

  it("品牌档案接口失败时不崩、回退输入框并仍给说明", async () => {
    brandMock.list.mockRejectedValue(new Error("network down"));
    const wrapper = mountMonitor();
    await flushPromises();

    expect(wrapper.find('[data-testid="brand-input-fallback"]').exists()).toBe(
      true,
    );
    expect(wrapper.find('[data-testid="brand-source-note"]').exists()).toBe(
      true,
    );
  });
});
