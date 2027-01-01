/**
 * FE-R2b · C-G3 空态空白收敛（/geo/brands、/geo/site-audit、/geo/eeat）
 *
 * 缺陷现象（走查原始记录）：
 * - /geo/brands 只有一句「暂无追踪的品牌」，下半部大片空白；
 * - /geo/site-audit、/geo/eeat 结果区空态约半屏留白，无任何引导。
 *
 * 修复判据（每条都能被对应变异打红）：
 * - 删掉引导块 ⇒ 「有引导文案」断言转红
 * - 引导只有一句泛泛的话（无「下一步做什么」）⇒ 文案长度/关键词断言转红
 * - 加载态与空态不分离（首帧先闪「暂无」）⇒ 「加载中不渲染空态」转红
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";

const { dashboardMock } = vi.hoisted(() => ({
  dashboardMock: {
    getTracked: vi.fn(),
    getTrend: vi.fn(),
    addTracked: vi.fn(),
    removeTracked: vi.fn(),
  },
}));

vi.mock("@/api/modules/geoDashboard", () => ({
  brandTracking: {
    getTracked: dashboardMock.getTracked,
    getTrend: dashboardMock.getTrend,
    addTracked: dashboardMock.addTracked,
    removeTracked: dashboardMock.removeTracked,
  },
}));

import BrandTracking from "../BrandTracking.vue";

const stubs = {
  "el-card": {
    name: "ElCard",
    template: `<section class="el-card"><slot name="header" /><slot /></section>`,
  },
  "el-button": {
    name: "ElButton",
    props: { disabled: { type: Boolean, default: false } },
    template: `<button class="el-button"><slot /></button>`,
  },
  "el-icon": {
    name: "ElIcon",
    template: `<span class="el-icon"><slot /></span>`,
  },
  "el-empty": {
    name: "ElEmpty",
    props: { description: { type: String, default: "" } },
    template: `<div class="el-empty">{{ description }}<slot /></div>`,
  },
  "el-tag": { name: "ElTag", template: `<span class="el-tag"><slot /></span>` },
  "el-select": {
    name: "ElSelect",
    props: { modelValue: { type: [String, Number], default: "" } },
    template: `<div class="el-select"><slot /></div>`,
  },
  "el-option": {
    name: "ElOption",
    props: { label: { type: String, default: "" } },
    template: `<div class="el-option">{{ label }}</div>`,
  },
  "el-dialog": {
    name: "ElDialog",
    props: { modelValue: { type: Boolean, default: false } },
    template: `<div class="el-dialog" v-if="modelValue"><slot /></div>`,
  },
  "el-form": {
    name: "ElForm",
    template: `<form class="el-form"><slot /></form>`,
  },
  "el-form-item": {
    name: "ElFormItem",
    props: { label: { type: String, default: "" } },
    template: `<div class="el-form-item">{{ label }}<slot /></div>`,
  },
  "el-input": {
    name: "ElInput",
    props: { modelValue: { type: [String, Number], default: "" } },
    template: `<input class="el-input" />`,
  },
  PageHeader: {
    name: "PageHeader",
    props: {
      title: { type: String, default: "" },
      subtitle: { type: String, default: "" },
    },
    template: `<header class="page-header"><h1>{{ title }}</h1></header>`,
  },
};

beforeEach(() => {
  vi.clearAllMocks();
  dashboardMock.getTracked.mockResolvedValue({ data: { brands: [] } });
  dashboardMock.getTrend.mockResolvedValue({ data: { trend: [] } });
});

describe("C-G3 · /geo/brands 空态收敛", () => {
  it("空品牌时渲染引导块（不是只剩一句「暂无追踪的品牌」）", async () => {
    const wrapper = mount(BrandTracking, { global: { stubs } });
    await flushPromises();

    const guide = wrapper.find('[data-testid="brands-empty-guide"]');
    expect(guide.exists()).toBe(true);
    // 变异：把 v-else 改回 <el-empty description="暂无追踪的品牌" /> ⇒ 用例转红
  });

  it("引导含「这是什么 / 下一步做什么」，不是单句占位文案", async () => {
    const wrapper = mount(BrandTracking, { global: { stubs } });
    await flushPromises();

    const guide = wrapper.find('[data-testid="brands-empty-guide"]').text();
    expect(guide.length).toBeGreaterThan(40);
    // 必须讲清用途（按天统计/引用次数/趋势）
    expect(guide).toMatch(/引用|趋势/);
    // 必须给下一步（添加品牌入口在块内，而不是要用户自己找页眉按钮）
    expect(guide).toContain("添加");
  });

  it("空态块内含可点击的添加入口（引导可执行）", async () => {
    const wrapper = mount(BrandTracking, { global: { stubs } });
    await flushPromises();

    const guide = wrapper.find('[data-testid="brands-empty-guide"]');
    const buttons = guide.findAll(".el-button");
    expect(buttons.length).toBeGreaterThan(0);
    expect(buttons.map((b) => b.text()).join()).toContain("添加");
  });

  it("加载中不渲染空态（首帧不闪「暂无品牌」）", async () => {
    let release: (_v: unknown) => void = () => {};
    dashboardMock.getTracked.mockReturnValue(
      new Promise((res) => {
        release = res;
      }),
    );
    const wrapper = mount(BrandTracking, { global: { stubs } });
    await wrapper.vm.$nextTick();

    // 请求挂起期间：不得出现空态引导，必须有可见加载提示
    expect(wrapper.find('[data-testid="brands-empty-guide"]').exists()).toBe(
      false,
    );
    expect(wrapper.find(".loading-placeholder").exists()).toBe(true);
    expect(wrapper.text()).toContain("加载中");

    release({ data: { brands: [] } });
    await flushPromises();
    expect(wrapper.find('[data-testid="brands-empty-guide"]').exists()).toBe(
      true,
    );
    // 变异：去掉 loading 分支 ⇒ 首帧就渲染空态，转红
  });

  it("有品牌时不渲染空态引导", async () => {
    dashboardMock.getTracked.mockResolvedValue({
      data: { brands: [{ id: 1, name: "Autograph", mentions: 10 }] },
    });
    const wrapper = mount(BrandTracking, { global: { stubs } });
    await flushPromises();
    expect(wrapper.find('[data-testid="brands-empty-guide"]').exists()).toBe(
      false,
    );
  });
});

describe("C-G3 · /geo/site-audit 与 /geo/eeat 空态引导（源级断言）", () => {
  it("site-audit 初始空态带引导文案", () => {
    const source = readFileSync(
      resolve(process.cwd(), "src/views/GEOSiteAudit/GEOSiteAudit.vue"),
      "utf8",
    );
    expect(source).toContain('data-testid="site-audit-empty-guide"');
    // 引导必须讲清「审计做什么 + 得到什么」，不是一句「输入 URL 开始」
    expect(source).toMatch(/E-E-A-T|维度/);
    expect(source).toMatch(/修复|清单|排名/);
    // 变异：删掉 empty-guide 块 ⇒ 用例转红
  });

  it("eeat 初始空态带引导文案", () => {
    const source = readFileSync(
      resolve(process.cwd(), "src/views/GEO/EEATChecklist.vue"),
      "utf8",
    );
    expect(source).toContain('data-testid="eeat-empty-guide"');
    expect(source).toMatch(/经验|Experience/);
    expect(source).toMatch(/专业|Expertise/);
    // 变异：删掉 empty-guide 块 ⇒ 用例转红
  });

  it("两处结果区不再靠固定 min-height 撑出空白", () => {
    for (const rel of [
      "src/views/GEOSiteAudit/GEOSiteAudit.vue",
      "src/views/GEO/EEATChecklist.vue",
    ]) {
      const source = readFileSync(resolve(process.cwd(), rel), "utf8");
      // 收敛口径：结果区 min-height 归零，高度由内容决定
      expect(source).toContain("min-height: 0");
      // 变异：改回 min-height: 320px 之类 ⇒ 用例转红
    }
  });
});
