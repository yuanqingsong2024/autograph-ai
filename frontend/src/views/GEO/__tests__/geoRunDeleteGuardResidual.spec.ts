/**
 * FE-R2b · C-G2 采样运行删除按钮不得「点了报 405」（组件级，真渲染）
 *
 * 缺陷现象：终态采样运行行有「删除」按钮，但后端 `geo_promotion_sampling.py`
 * 只有 GET/POST，**没有 DELETE** ⇒ 用户一点就落 405 Method Not Allowed。
 *
 * 归属边界：该端点归 BE-R2d（其卡体已认领「后端须存在与前端按钮对应的删除端点」），
 * 本卡不重复实现后端。前端职责是**不把必然失败的按钮伪装成可用**：
 * - 按钮禁用（disabled）
 * - 原因写成按钮**旁边**的可见文字（⛔ 不能只靠 tooltip / 点了再弹窗）
 *
 * 鉴别力：
 * - 去掉 disabled ⇒ 第 1 条转红
 * - 去掉旁边可见原因文字 ⇒ 第 2 条转红
 * - 原因只在 tooltip 里（不可见文字）⇒ 第 2 条转红
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import {
  computed,
  defineComponent,
  h,
  inject,
  provide,
  type ComputedRef,
  type PropType,
} from "vue";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const { storeMock, apiMock } = vi.hoisted(() => ({
  storeMock: {
    questionSets: [] as unknown[],
    samplingRuns: [] as unknown[],
    currentSet: null as unknown,
    fetchQuestionSets: vi.fn(),
    fetchSamplingRuns: vi.fn(),
    fetchRunResults: vi.fn(),
  },
  apiMock: {
    deleteQuestionSet: vi.fn(),
    archiveQuestionSet: vi.fn(),
    deleteSamplingRun: vi.fn(),
    createSamplingRun: vi.fn(),
    cancelSamplingRun: vi.fn(),
  },
}));

vi.mock("@/stores/geo_trusted", () => ({
  useGeoTrustedStore: () => storeMock,
}));

vi.mock("@/api/modules/geo_trusted", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/api/modules/geo_trusted")>();
  return { ...actual, geoTrustedApi: apiMock };
});

vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("vue-router")>();
  return {
    ...actual,
    useRouter: () => ({ push: vi.fn() }),
    useRoute: () => ({ params: {}, query: {} }),
  };
});

import DiagnosisWorkspace from "../components/DiagnosisWorkspace.vue";

/** 列桩取行数据用的注入键 */
const TABLE_ROWS = Symbol("tableRows");

/** 终态运行行样本：命中「删除按钮」分支（status 属于 deletable 集合） */
const TERMINAL_RUN_ROW = {
  id: 9,
  campaign_id: 1,
  question_set_id: 1,
  status: "succeeded",
  created_at: "2026-12-01T10:00:00Z",
  total_questions: 3,
  completed_questions: 3,
};

const tableStub = defineComponent({
  name: "ElTable",
  props: { data: { type: Array as PropType<Record<string, unknown>[]>, default: () => [] } },
  setup(props, { slots }) {
    provide(TABLE_ROWS, computed(() => props.data));
    return () => h("div", { class: "el-table" }, slots.default?.());
  },
});

/** 渲染 scoped slot 的列桩：行内容才会出现在 DOM 里，文本断言才有效 */
const columnStub = defineComponent({
  name: "ElTableColumn",
  props: {
    label: { type: String, default: "" },
    prop: { type: String, default: "" },
    width: { type: [String, Number], default: "" },
  },
  setup(props, { slots }) {
    const rows = inject<ComputedRef<Record<string, unknown>[]>>(TABLE_ROWS, computed(() => []));
    // 无 scoped slot 的列（纯 prop 列）直接跳过渲染
    if (!slots.default) return () => h("div", { class: "el-table-column" });
    const sampleRows = rows.value.length ? rows.value : [TERMINAL_RUN_ROW];
    return () =>
      h(
        "div",
        { class: "el-table-column", "data-label": props.label },
        sampleRows.map((row, i) => h("div", { class: "el-table-row", key: i }, slots.default!({ row }))),
      );
  },
});

const stubs = {
  "el-card": { name: "ElCard", template: `<section class="el-card"><slot name="header" /><slot /></section>` },
  "el-table": tableStub,
  "el-table-column": columnStub,
  "el-button": {
    name: "ElButton",
    props: { disabled: { type: Boolean, default: false }, type: { type: String, default: "" } },
    template: `<button class="el-button" :disabled="disabled"><slot /></button>`,
  },
  "el-tag": { name: "ElTag", template: `<span class="el-tag"><slot /></span>` },
  "el-icon": { name: "ElIcon", template: `<span class="el-icon"><slot /></span>` },
  "el-empty": {
    name: "ElEmpty",
    props: { description: { type: String, default: "" } },
    template: `<div class="el-empty">{{ description }}<slot /></div>`,
  },
  "el-tooltip": {
    name: "ElTooltip",
    props: { content: { type: String, default: "" }, disabled: { type: Boolean, default: true } },
    template: `<span class="el-tooltip"><slot /></span>`,
  },
  "el-dialog": { name: "ElDialog", template: `<div class="el-dialog"><slot /></div>` },
  "el-select": { name: "ElSelect", template: `<div class="el-select"><slot /></div>` },
  "el-option": { name: "ElOption", props: { label: String }, template: `<div class="el-option">{{ label }}</div>` },
  "el-input": { name: "ElInput", template: `<input class="el-input" />` },
  "el-input-number": { name: "ElInputNumber", template: `<input class="el-input-number" />` },
  "el-checkbox": { name: "ElCheckbox", template: `<label class="el-checkbox"><slot /></label>` },
  "el-checkbox-group": { name: "ElCheckboxGroup", template: `<div class="el-checkbox-group"><slot /></div>` },
  "el-form": { name: "ElForm", template: `<form class="el-form"><slot /></form>` },
  "el-form-item": { name: "ElFormItem", template: `<div class="el-form-item"><slot /></div>` },
  "el-progress": { name: "ElProgress", template: `<div class="el-progress" />` },
};

beforeEach(() => {
  vi.clearAllMocks();
  storeMock.questionSets = [];
  // 必须给一条终态运行：表格行来自 store.samplingRuns，空数组则行级按钮根本不渲染
  storeMock.samplingRuns = [{ ...TERMINAL_RUN_ROW }];
  storeMock.currentSet = null;
});

describe("C-G2 · 采样运行删除按钮不得伪装可用", () => {
  it("删除按钮为禁用态（后端无 DELETE 端点，可点必然 405）", async () => {
    const wrapper = mount(DiagnosisWorkspace, {
      props: { campaignId: 1 },
      global: { stubs },
    });
    await flushPromises();

    const btn = wrapper.find('[data-testid="delete-run"]');
    expect(btn.exists()).toBe(true);
    expect(btn.attributes("disabled")).toBeDefined();
    // 变异：去掉 disabled ⇒ 按钮可点，用例转红
  });

  it("禁用原因写在按钮旁边的可见文字里（不是只靠 tooltip）", async () => {
    const wrapper = mount(DiagnosisWorkspace, {
      props: { campaignId: 1 },
      global: { stubs },
    });
    await flushPromises();

    const hint = wrapper.find('[data-testid="delete-run-hint"]');
    expect(hint.exists()).toBe(true);
    expect(hint.text().trim().length).toBeGreaterThan(0);
    // 原因必须与按钮同处一个容器（按钮「旁边」）
    const slot = wrapper.find(".run-delete-slot");
    expect(slot.exists()).toBe(true);
    expect(slot.find('[data-testid="delete-run"]').exists()).toBe(true);
    expect(slot.find('[data-testid="delete-run-hint"]').exists()).toBe(true);
    // 变异：删掉 hint 或把它挪出 .run-delete-slot ⇒ 用例转红
  });

  it("删除接口失败分支区分 405（不把接口不一致当普通失败糊过去）", () => {
    const source = readFileSync(
      resolve(process.cwd(), "src/views/GEO/components/DiagnosisWorkspace.vue"),
      "utf8",
    );
    // 变异：删掉 405 分支 ⇒ 用例转红
    expect(source).toMatch(/status === 405/);
    expect(source).toMatch(/405/);
  });
});
