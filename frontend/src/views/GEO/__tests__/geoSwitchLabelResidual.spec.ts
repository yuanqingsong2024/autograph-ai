/**
 * FE-R2b · C-G7 操作列开关必须有可见文字标签（组件级）
 *
 * 缺陷现象：追踪器列表操作列「编辑」右侧是一个蓝色开关，**没有任何文字标签**，
 * 用户既看不出它是「启用」还是「暂停」，也看不出当前处于哪种状态。
 * 已有 `aria-label` 只服务屏幕阅读器，对视觉用户不可见。
 *
 * 修复判据（每条都能被对应变异打红）：
 * - 删掉 `[data-testid="toggle-enabled-label"]` 节点 ⇒ 用例转红
 * - 标签内容不随 enabled 变化 ⇒ 「暂停时显示已暂停」转红
 * - 标签只靠颜色区分（无文字）⇒ 文本断言转红
 * - 删掉 nowrap/不收缩样式 ⇒ 源级样式断言转红
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { computed, defineComponent, h, inject, provide, type ComputedRef, type PropType } from "vue";

const { apiMock, trustedMock } = vi.hoisted(() => ({
  apiMock: {
    listTrackers: vi.fn(),
    patchTracker: vi.fn(),
    listRuns: vi.fn(),
    getTrackerDetail: vi.fn(),
    createRun: vi.fn(),
    createTracker: vi.fn(),
  },
  trustedMock: {
    listBrands: vi.fn(),
    listQuestionSets: vi.fn(),
  },
}));

vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("vue-router")>();
  return {
    ...actual,
    useRouter: () => ({ push: vi.fn() }),
    useRoute: () => ({ params: { trackerId: "1" } }),
  };
});

vi.mock("@/stores/app", () => ({
  useAppStore: () => ({ isMobile: false, sidebar: { opened: true } }),
}));

vi.mock("@/api/modules/aiVisibility", async () => {
  const actual = await vi.importActual<typeof import("@/api/modules/aiVisibility")>(
    "@/api/modules/aiVisibility",
  );
  return {
    ...actual,
    listTrackers: apiMock.listTrackers,
    patchTracker: apiMock.patchTracker,
    listRuns: apiMock.listRuns,
    getTrackerDetail: apiMock.getTrackerDetail,
    createRun: apiMock.createRun,
    createTracker: apiMock.createTracker,
  };
});

vi.mock("@/api/modules/geo_trusted", () => ({
  listBrands: trustedMock.listBrands,
  listQuestionSets: trustedMock.listQuestionSets,
}));

import AIVisibilityTracker from "../AIVisibilityTracker.vue";

/**
 * 会渲染 el-table-column 作用域插槽的表格 stub —— 行级内容才可能被文本断言命中。
 * （共享 `pageStubs` 里的 tableColumnStub 不渲染 scoped slot，行内标签断言会漏测）
 */
const TABLE_ROWS = Symbol("tableRows");

const tableStub = defineComponent({
  name: "ElTable",
  props: { data: { type: Array as PropType<Record<string, unknown>[]>, default: () => [] } },
  setup(props, { slots }) {
    provide(TABLE_ROWS, computed(() => props.data));
    return () => h("div", { class: "el-table" }, slots.default?.());
  },
});

const columnStub = defineComponent({
  name: "ElTableColumn",
  props: {
    label: { type: String, default: "" },
    prop: { type: String, default: "" },
    width: { type: [String, Number], default: "" },
  },
  setup(props, { slots }) {
    const rows = inject<ComputedRef<Record<string, unknown>[]>>(
      TABLE_ROWS,
      computed(() => []),
    );
    return () =>
      h(
        "div",
        { class: "el-table-column", "data-label": props.label },
        rows.value.map((row, i) =>
          h("div", { class: "el-table-row", key: i }, slots.default?.({ row })),
        ),
      );
  },
});

const stubs = {
  "el-table": tableStub,
  "el-table-column": columnStub,
  "el-button": {
    name: "ElButton",
    props: { disabled: { type: Boolean, default: false } },
    template: `<button class="el-button"><slot /></button>`,
  },
  "el-switch": {
    name: "ElSwitch",
    props: { modelValue: { type: Boolean, default: false } },
    emits: ["update:model-value"],
    template: `<button class="el-switch" :data-on="String(modelValue)" :aria-label="$attrs['aria-label']" />`,
  },
  "el-tag": { name: "ElTag", template: `<span class="el-tag"><slot /></span>` },
  "el-empty": {
    name: "ElEmpty",
    props: { description: { type: String, default: "" } },
    template: `<div class="el-empty">{{ description }}</div>`,
  },
  "el-icon": { name: "ElIcon", template: `<span class="el-icon"><slot /></span>` },
  "el-pagination": { name: "ElPagination", template: `<div class="el-pagination" />` },
  "el-card": {
    name: "ElCard",
    template: `<section class="el-card"><slot name="header" /><slot /></section>`,
  },
  "el-drawer": {
    name: "ElDrawer",
    props: { modelValue: { type: Boolean, default: false } },
    template: `<div class="el-drawer" v-if="modelValue"><slot /></div>`,
  },
  "el-form": { name: "ElForm", template: `<form class="el-form"><slot /></form>` },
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
  "el-tooltip": {
    name: "ElTooltip",
    props: { content: { type: String, default: "" } },
    template: `<span class="el-tooltip"><slot /></span>`,
  },
  PageHeader: {
    name: "PageHeader",
    props: { title: String },
    template: `<header class="page-header">{{ title }}</header>`,
  },
};

const makeTracker = (overrides: Record<string, unknown> = {}) => ({
  id: 7,
  campaign_id: 1,
  brand_profile_id: 1,
  name: "主推问题集",
  engines: ["own_model_api"],
  location_code: null,
  language_code: null,
  schedule_interval: "weekly",
  enabled: true,
  next_run_at: null,
  last_run_id: null,
  last_skip_reason: null,
  created_at: "2026-11-13T10:00:00Z",
  updated_at: "2026-11-13T10:00:00Z",
  ...overrides,
});

beforeEach(() => {
  vi.clearAllMocks();
  trustedMock.listBrands.mockResolvedValue({ items: [], total: 0, limit: 100, offset: 0 });
  trustedMock.listQuestionSets.mockResolvedValue({ items: [], total: 0, limit: 100, offset: 0 });
  apiMock.listRuns.mockResolvedValue({ runs: [], total: 0, limit: 20, offset: 0 });
});

describe("C-G7 · 操作列开关标签", () => {
  it("启用态渲染「启用中」可见文字标签", async () => {
    apiMock.listTrackers.mockResolvedValue({
      trackers: [makeTracker({ enabled: true })],
      total: 1,
      limit: 100,
      offset: 0,
    });
    const wrapper = mount(AIVisibilityTracker, { global: { stubs } });
    await flushPromises();

    const label = wrapper.find('[data-testid="toggle-enabled-label"]');
    expect(label.exists()).toBe(true);
    expect(label.text()).toContain("启用中");
    // 标签必须是可见文本，不能是空节点（仅靠 CSS 伪元素/颜色不算）
    expect(label.text().trim().length).toBeGreaterThan(0);
  });

  it("暂停态渲染「已暂停」可见文字标签", async () => {
    apiMock.listTrackers.mockResolvedValue({
      trackers: [makeTracker({ enabled: false })],
      total: 1,
      limit: 100,
      offset: 0,
    });
    const wrapper = mount(AIVisibilityTracker, { global: { stubs } });
    await flushPromises();

    const label = wrapper.find('[data-testid="toggle-enabled-label"]');
    expect(label.exists()).toBe(true);
    expect(label.text()).toContain("已暂停");
  });

  it("开关与标签在同一操作容器内相邻（不是把标签塞到别处）", async () => {
    apiMock.listTrackers.mockResolvedValue({
      trackers: [makeTracker({ enabled: true })],
      total: 1,
      limit: 100,
      offset: 0,
    });
    const wrapper = mount(AIVisibilityTracker, { global: { stubs } });
    await flushPromises();

    const actions = wrapper.findAll(".ai-visibility-tracker__actions");
    expect(actions.length).toBeGreaterThan(0);
    const row = actions[0];
    expect(row.find('[data-testid="toggle-enabled"]').exists()).toBe(true);
    expect(row.find('[data-testid="toggle-enabled-label"]').exists()).toBe(true);
    // 变异：把 label 挪出 __actions 容器 ⇒ 用例转红
  });

  it("标签样式不被裁切：white-space:nowrap + flex-shrink:0（源级断言）", () => {
    // 组件样式作用域化，jsdom 拿不到 computed style ⇒ 直接读 .vue 源断言
    const source = readFileSync(
      resolve(process.cwd(), "src/views/GEO/AIVisibilityTracker.vue"),
      "utf8",
    );
    const block = source.slice(source.indexOf(".ai-visibility-tracker__switch-label"));
    const rule = block.slice(0, block.indexOf("}"));
    expect(rule).toContain("white-space: nowrap");
    expect(rule).toContain("flex-shrink: 0");
    // 变异：删掉这两行 ⇒ 列宽不足时标签被挤没，用例转红
  });
});
