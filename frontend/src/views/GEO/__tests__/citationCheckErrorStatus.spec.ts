/**
 * CitationTracker.vue 引用检测「错误」与「已完成」不得并存（走查 C-S5）
 *
 * 缺陷现象：单平台检测返回带 error_message 的结果时，行状态被判为 'error'，
 *   但成功 toast「已完成 X 单平台检测」仍无条件发出 ⇒「错误」与「已完成」并存；
 *   且结果表无错误原因列，用户只看到「错误」却不知原因。
 *
 * 修复判据（每条都能被「改回无条件成功 toast / 去掉错误原因列」的变异打红）：
 * 1. 结果含 error 行 ⇒ ElMessage.success 不被调用，改 ElMessage.error 且带后端原因
 * 2. 结果全为正常行（无 error）⇒ 正常发 ElMessage.success（不误伤成功路径）
 * 3. error 行的错误原因渲染进结果表（「错误原因」列）
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises, type VueWrapper } from "@vue/test-utils";
import { createPinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";

// ---------------------------------------------------------------------------
// Mock：档位数据源（seo store 通过 api.seo.getQuota 取 plan）
// ---------------------------------------------------------------------------
const quotaState = vi.hoisted(() => ({ plan: "free" }));

vi.mock("@/api", () => ({
  default: {
    seo: {
      getQuota: vi.fn(async () => ({
        success: true,
        message: "ok",
        data: {
          seo_quota: {
            plan: quotaState.plan,
            daily: { used: 0, limit: 3, remaining: 3 },
            monthly: { used: 0, limit: 30, remaining: 30 },
          },
        },
      })),
    },
  },
}));

// element-plus：保留真实组件导出（unplugin-vue-components 解析依赖），
// 仅替换 ElMessage 以捕获 toast 分支
vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<Record<string, unknown>>();
  const ElMessage = {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
  };
  return { ...actual, ElMessage };
});

import { ElMessage } from "element-plus";

// ---------------------------------------------------------------------------
// Mock：citationTracker API 模块
// ---------------------------------------------------------------------------
const citationApi = vi.hoisted(() => ({
  checkCitation: vi.fn(),
  getCitationPlatforms: vi.fn(),
  getCitationTracks: vi.fn(),
  getCitationTrackDetail: vi.fn(),
  rescanCitationTrack: vi.fn(),
  deleteCitationTrack: vi.fn(),
  getCitationStats: vi.fn(),
  createCitationTrack: vi.fn(),
  verifyCitation: vi.fn(),
}));

vi.mock("@/api/modules/citationTracker", () => citationApi);

import CitationTracker from "@/views/GEO/CitationTracker.vue";

// ---------------------------------------------------------------------------
// 夹具
// ---------------------------------------------------------------------------

/** 单平台·检测失败（带 error_message）响应 —— C-S5 目标场景 */
function singlePlatformErrorResponse() {
  return {
    success: true,
    message: "检测完成",
    data: {
      platform: "perplexity",
      platform_name: "Perplexity",
      was_cited: false,
      error_message: "检索服务暂时不可用，请稍后重试",
      methodology: undefined,
      scanned_at: "2026-12-09T12:00:00Z",
      total_platforms_checked: 1,
      tier_applied: "free",
    },
  };
}

/** 单平台·检测成功（无 error）响应 —— 回归场景 */
function singlePlatformOkResponse() {
  return {
    success: true,
    message: "在 Perplexity 的检测完成",
    data: {
      platform: "perplexity",
      platform_name: "Perplexity",
      was_cited: false,
      error_message: undefined,
      methodology: {
        method: "jina_web_search",
        source: "s.jina.ai",
        confidence: "low",
      },
      scanned_at: "2026-12-09T12:00:00Z",
      total_platforms_checked: 1,
      tier_applied: "free",
    },
  };
}

const passthrough = { template: "<div><slot /></div>" };

function mountTracker() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/geo/citation-tracker", component: CitationTracker },
      { path: "/", component: { template: "<div/>" } },
    ],
  });
  return mount(CitationTracker, {
    global: {
      plugins: [createPinia(), router],
      stubs: {
        "el-radio-group": {
          props: ["modelValue"],
          template: `<div class="stub-radio-group" :data-selected="modelValue"><slot /></div>`,
        },
        "el-radio": {
          props: ["value", "label"],
          template: `<label class="stub-radio" :data-value="value ?? label"><slot /></label>`,
        },
        "el-select": {
          props: ["modelValue", "multiple", "clearable", "placeholder"],
          template: `<div class="stub-select"><slot /></div>`,
        },
        "el-option": { template: "<div class='stub-option'><slot /></div>" },
        "el-button": {
          props: ["type", "loading", "link"],
          emits: ["click"],
          template: `<button class="stub-btn" @click="$emit('click')"><slot /></button>`,
        },
        "el-input": { template: "<input class='stub-input' />" },
        "el-form": passthrough,
        "el-form-item": passthrough,
        "el-card": passthrough,
        "el-tabs": passthrough,
        "el-tab-pane": passthrough,
        "el-collapse": passthrough,
        "el-collapse-item": passthrough,
        "el-icon": passthrough,
        "el-tooltip": passthrough,
        "el-row": passthrough,
        "el-col": passthrough,
        // 结果表格保留渲染，用于断言「错误原因」列；el-table 通过 provide 把行交给列，
        // 列按 row 渲染默认插槽（否则 slot 里 row 为 undefined 会崩）
        "el-table": {
          props: ["data"],
          provide() {
            return { __rows: this.data || [] };
          },
          template: `<table class="stub-table"><slot /></table>`,
        },
        "el-table-column": {
          inject: { rows: { from: "__rows", default: () => [] } },
          props: ["prop", "label"],
          template: `<tr class="stub-col" :data-label="label"><template v-for="(row, i) in rows" :key="i"><td><slot :row="row" :$index="i" /></td></template></tr>`,
        },
        "el-dialog": { template: "<div />" },
        "el-descriptions": { template: "<div />" },
        "el-descriptions-item": { template: "<div />" },
        "el-timeline": { template: "<div />" },
        "el-timeline-item": { template: "<div />" },
        "el-empty": { template: "<div />" },
        "el-pagination": { template: "<div />" },
        "el-tag": {
          props: ["type", "size"],
          template: '<span class="stub-tag"><slot /></span>',
        },
        "el-progress": { template: "<div />" },
        "el-checkbox": { template: "<label><slot /></label>" },
        DataAnalysis: true,
        CircleCheck: true,
        TrendCharts: true,
        Monitor: true,
        InfoFilled: true,
      },
    },
  });
}

type TrackerVm = {
  checkForm: {
    content: string;
    platform: string;
    platforms: string[];
    keywords: string[];
  };
};

function vmOf(wrapper: VueWrapper) {
  return wrapper.vm as unknown as TrackerVm;
}

function findButton(wrapper: VueWrapper, text: string) {
  const btn = wrapper.findAll(".stub-btn").find((b) => b.text().includes(text));
  expect(btn, `按钮「${text}」应存在`).toBeTruthy();
  return btn!;
}

async function clickCheck(wrapper: VueWrapper) {
  vmOf(wrapper).checkForm.content = "这是一段用于引用检测的测试正文";
  await findButton(wrapper, "开始检测").trigger("click");
  await flushPromises();
}

describe("CitationTracker 引用检测 错误与完成不得并存（C-S5）", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    quotaState.plan = "free";
    citationApi.getCitationPlatforms.mockResolvedValue({
      success: true,
      data: { platforms: [] },
    });
    citationApi.getCitationStats.mockResolvedValue({
      success: true,
      data: null,
    });
    citationApi.getCitationTracks.mockResolvedValue({
      success: true,
      data: { tracks: [], total: 0 },
    });
  });

  it("检测返回 error 行 ⇒ 不发成功 toast，改发带原因的错误提示", async () => {
    citationApi.checkCitation.mockResolvedValue(singlePlatformErrorResponse());
    const wrapper = mountTracker();
    await flushPromises();

    await clickCheck(wrapper);

    expect(ElMessage.success).not.toHaveBeenCalled();
    expect(ElMessage.error).toHaveBeenCalledTimes(1);
    const errText = vi.mocked(ElMessage.error).mock.calls[0][0] as string;
    expect(errText).toContain("检测未成功");
    expect(errText).toContain("检索服务暂时不可用，请稍后重试");
  });

  it("检测全为正常行 ⇒ 正常发成功 toast（不误伤成功路径）", async () => {
    citationApi.checkCitation.mockResolvedValue(singlePlatformOkResponse());
    const wrapper = mountTracker();
    await flushPromises();

    await clickCheck(wrapper);

    expect(ElMessage.error).not.toHaveBeenCalled();
    expect(ElMessage.success).toHaveBeenCalledTimes(1);
    const okText = vi.mocked(ElMessage.success).mock.calls[0][0] as string;
    expect(okText).toContain("已完成");
    expect(okText).toContain("单平台检测");
  });

  it("error 行的错误原因渲染进结果表「错误原因」列", async () => {
    citationApi.checkCitation.mockResolvedValue(singlePlatformErrorResponse());
    const wrapper = mountTracker();
    await flushPromises();

    await clickCheck(wrapper);

    const text = wrapper.text();
    expect(text).toContain("检索服务暂时不可用，请稍后重试");
  });
});
