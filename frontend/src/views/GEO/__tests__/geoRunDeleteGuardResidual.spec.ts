import { ElMessageBox } from "element-plus";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { tableStub } from "./scopedRows";
import { scopedColumn } from "./scopedColumn";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const { storeMock, apiMock } = vi.hoisted(() => ({
  storeMock: {
    currentCampaignId: 1,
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
  const actual =
    await importOriginal<typeof import("@/api/modules/geo_trusted")>();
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

const columnStub = scopedColumn([TERMINAL_RUN_ROW]);
const stubs = {
  "el-card": {
    name: "ElCard",
    template: `<section class="el-card"><slot name="header" /><slot /></section>`,
  },
  "el-table": tableStub,
  "el-table-column": columnStub,
  "el-button": {
    name: "ElButton",
    props: {
      disabled: { type: Boolean, default: false },
      type: { type: String, default: "" },
    },
    template: `<button class="el-button" :disabled="disabled"><slot /></button>`,
  },
  "el-tag": { name: "ElTag", template: `<span class="el-tag"><slot /></span>` },
  "el-icon": {
    name: "ElIcon",
    template: `<span class="el-icon"><slot /></span>`,
  },
  "el-empty": {
    name: "ElEmpty",
    props: { description: { type: String, default: "" } },
    template: `<div class="el-empty">{{ description }}<slot /></div>`,
  },
  "el-tooltip": {
    name: "ElTooltip",
    props: {
      content: { type: String, default: "" },
      disabled: { type: Boolean, default: true },
    },
    template: `<span class="el-tooltip"><slot /></span>`,
  },
  "el-dialog": {
    name: "ElDialog",
    template: `<div class="el-dialog"><slot /></div>`,
  },
  "el-select": {
    name: "ElSelect",
    template: `<div class="el-select"><slot /></div>`,
  },
  "el-option": {
    name: "ElOption",
    props: { label: String },
    template: `<div class="el-option">{{ label }}</div>`,
  },
  "el-input": { name: "ElInput", template: `<input class="el-input" />` },
  "el-input-number": {
    name: "ElInputNumber",
    template: `<input class="el-input-number" />`,
  },
  "el-checkbox": {
    name: "ElCheckbox",
    template: `<label class="el-checkbox"><slot /></label>`,
  },
  "el-checkbox-group": {
    name: "ElCheckboxGroup",
    template: `<div class="el-checkbox-group"><slot /></div>`,
  },
  "el-form": {
    name: "ElForm",
    template: `<form class="el-form"><slot /></form>`,
  },
  "el-form-item": {
    name: "ElFormItem",
    template: `<div class="el-form-item"><slot /></div>`,
  },
  "el-progress": {
    name: "ElProgress",
    template: `<div class="el-progress" />`,
  },
};

beforeEach(() => {
  vi.clearAllMocks();
  storeMock.questionSets = [];
  // 必须给一条终态运行：表格行来自 store.samplingRuns，空数组则行级按钮根本不渲染
  storeMock.samplingRuns = [{ ...TERMINAL_RUN_ROW }];
  storeMock.currentSet = null;
});

describe("采样运行删除边界", () => {
  it("排队中、运行中都没有删除入口", async () => {
    storeMock.samplingRuns = ["queued", "running"].map((status) => ({
      ...TERMINAL_RUN_ROW,
      status,
    }));
    const wrapper = mount(DiagnosisWorkspace, {
      props: { campaignId: 1 },
      global: { stubs },
    });
    await flushPromises();
    expect(wrapper.find('[data-testid="delete-run"]').exists()).toBe(false);
  });

  it("终态删除必须二次确认，确认后仅删除目标并刷新", async () => {
    const confirm = vi
      .spyOn(ElMessageBox, "confirm")
      .mockRejectedValueOnce("cancel")
      .mockResolvedValueOnce("confirm");
    const wrapper = mount(DiagnosisWorkspace, {
      props: { campaignId: 1 },
      global: { stubs },
    });
    await flushPromises();

    const btn = wrapper.find('[data-testid="delete-run"]');
    expect(btn.exists()).toBe(true);
    expect(btn.attributes("disabled")).toBeUndefined();
    await btn.trigger("click");
    await flushPromises();
    expect(apiMock.deleteSamplingRun).not.toHaveBeenCalled();
    await btn.trigger("click");
    await flushPromises();
    expect(apiMock.deleteSamplingRun).toHaveBeenCalledWith(TERMINAL_RUN_ROW.id);
    expect(storeMock.fetchSamplingRuns).toHaveBeenCalledWith(1);
    confirm.mockRestore();
  });

  it("按钮旁提示报告依赖保护", async () => {
    const wrapper = mount(DiagnosisWorkspace, {
      props: { campaignId: 1 },
      global: { stubs },
    });
    await flushPromises();

    const hint = wrapper.find('[data-testid="delete-run-hint"]');
    expect(hint.exists()).toBe(true);
    expect(hint.text()).toContain("报告");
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
