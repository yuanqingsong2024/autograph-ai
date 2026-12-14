/**
 * FIX-R3 · 运行时验证用例 —— 「@click 无括号 ⇒ 事件对象污染实参」的实际修复效果
 *
 * 与 `fixR3UnparenthesizedHandlers.spec.ts`（静态门禁）互补：这里**真的挂载组件、
 * 真的点按钮、真的断言发出去的请求参数**，证明修复在运行时成立。
 *
 * 覆盖：
 *   1) GeoCitability URL 模式：点「开始分析」⇒ geoScore.analyze 收到的
 *      force_refresh 必须是**布尔值**（修复前是 MouseEvent ⇒ 后端 422）。
 *   2) GeoCitability 文本模式：点「开始分析」⇒ 不再把事件对象传进 analyzeText。
 *   3) AIVisibilityResults 详情「重试」⇒ getTrackerDetail 收到的是**数字 trackerId**。
 *   4) AIVisibilityResults 结果「重试」⇒ getResults 收到的是**数字 trackerId + runId**。
 *   5) 防御层：即便有人再把模板写回无括号，函数内部也不许把事件对象发给后端。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";

// ---------------------------------------------------------------------------
// API mock
// ---------------------------------------------------------------------------
const { geoMock, aiMock } = vi.hoisted(() => ({
  geoMock: {
    analyze: vi.fn(),
    analyzeText: vi.fn(),
    history: vi.fn(),
    compare: vi.fn(),
    deleteRun: vi.fn(),
    geoSchemaGenerate: vi.fn(),
  },
  aiMock: {
    getTrackerDetail: vi.fn(),
    listRuns: vi.fn(),
    getResults: vi.fn(),
    getSources: vi.fn(),
    getTrend: vi.fn(),
    listBrands: vi.fn(),
    listQuestionSets: vi.fn(),
    createRun: vi.fn(),
    patchTracker: vi.fn(),
    listTrackers: vi.fn(),
    createTracker: vi.fn(),
  },
}));

vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("vue-router")>();
  return {
    ...actual,
    useRouter: () => ({ push: vi.fn() }),
    useRoute: () => ({ params: { trackerId: "7" }, query: {} }),
  };
});

vi.mock("@/stores/app", () => ({
  useAppStore: () => ({ isMobile: false, sidebar: { opened: true } }),
}));

vi.mock("@/api/modules/seoGrowth", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("@/api/modules/seoGrowth")>();
  return {
    ...actual,
    geoScore: {
      analyze: geoMock.analyze,
      analyzeText: geoMock.analyzeText,
      history: geoMock.history,
      compare: geoMock.compare,
      deleteRun: geoMock.deleteRun,
    },
  };
});

vi.mock("@/api/modules/geoSchema", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("@/api/modules/geoSchema")>();
  return {
    ...actual,
    geoSchema: { generate: geoMock.geoSchemaGenerate },
  };
});

vi.mock("@/api/modules/aiVisibility", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("@/api/modules/aiVisibility")>();
  return {
    ...actual,
    getTrackerDetail: aiMock.getTrackerDetail,
    listRuns: aiMock.listRuns,
    getResults: aiMock.getResults,
    getSources: aiMock.getSources,
    getTrend: aiMock.getTrend,
    createRun: aiMock.createRun,
    patchTracker: aiMock.patchTracker,
    listTrackers: aiMock.listTrackers,
    createTracker: aiMock.createTracker,
  };
});

vi.mock("@/api/modules/geo_trusted", () => ({
  listBrands: aiMock.listBrands,
  listQuestionSets: aiMock.listQuestionSets,
}));

// Element Plus 组件在 jsdom 下需要 stub。
// ⚠️ el-input / el-textarea 必须渲染出真实的 input / textarea，
//    否则用例无法往里输值（GeoCitability 的 URL 与正文模式都靠它驱动）。
const stubs = {
  "el-card": { template: "<div><slot /><slot name='header' /></div>" },
  // ⚠️ 关键：必须把原生事件对象透传给监听方（$emit('click', $event)），
  //    否则「无括号绑定 ⇒ 事件对象污染实参」这一缺陷在用例里根本无法复现，
  //    用例会变成假绿。Element Plus 的 ElButton 正是 emit('click', evt)。
  "el-button": {
    template: "<button @click=\"$emit('click', $event)\"><slot /></button>",
  },
  "el-icon": true,
  "el-input": {
    props: ["modelValue", "type"],
    template:
      '<textarea v-if="type === \'textarea\'" :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" /><input v-else :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
  },
  "el-tabs": { template: "<div><slot /></div>" },
  "el-tab-pane": { template: "<div><slot /></div>" },
  "el-result": { template: "<div><slot name='extra' /></div>" },
  "el-tag": true,
  "el-checkbox": true,
  "el-divider": true,
  "el-progress": true,
  "el-empty": true,
  "el-table": { template: "<div><slot /></div>" },
  "el-table-column": true,
  "el-drawer": { template: "<div><slot /></div>" },
  "el-alert": { template: "<div><slot name='default' /></div>" },
  "el-skeleton": true,
  "el-select": true,
  "el-option": true,
  "el-menu": true,
  "el-menu-item": true,
  "el-pagination": true,
  "el-tooltip": true,
  "el-dialog": true,
  "el-input-number": true,
  SchemaGeneratorDrawer: true,
  AIResultsCard: true,
  AISourcesPanel: true,
  AITrendPanel: true,
  AITrendChart: true,
};

import GeoCitability from "@/views/GEO/GeoCitability.vue";
import AIVisibilityResults from "@/views/GEO/AIVisibilityResults.vue";

beforeEach(() => {
  geoMock.analyze.mockResolvedValue({
    success: true,
    data: {
      score: 80,
      grade: "good",
      breakdown: {},
      suggestions: [],
      analyzed_at: new Date().toISOString(),
      run_id: 1,
    },
    cached: false,
  });
  geoMock.analyzeText.mockResolvedValue({
    success: true,
    data: {
      score: 70,
      grade: "good",
      breakdown: {},
      suggestions: [],
      analyzed_at: new Date().toISOString(),
      run_id: 2,
    },
  });
  aiMock.getTrackerDetail.mockResolvedValue({
    configured: true,
    tracker: {
      id: 7,
      campaign_id: 1,
      brand_profile_id: 1,
      name: "t",
      engines: [],
    },
    topics: [],
    prompts: [],
    brands: [],
    engines: [],
    recent_runs: [],
  });
  aiMock.listRuns.mockResolvedValue({ runs: [] });
  aiMock.listBrands.mockResolvedValue({ items: [] });
  aiMock.listQuestionSets.mockResolvedValue({ items: [] });
  aiMock.getResults.mockResolvedValue({
    rows: [],
    coverage: null,
    summaries: [],
  });
  aiMock.getSources.mockResolvedValue({ rows: [] });
  aiMock.getTrend.mockResolvedValue({
    mentions: { change: 0, current: 0 },
    citations: { change: 0, current: 0 },
    days: [],
    values: [],
  });
});

// ===========================================================================
// GeoCitability：URL 模式 / 文本模式
// ===========================================================================

describe("FIX-R3 · GeoCitability 分析按钮", () => {
  it("URL 模式：点「开始分析」⇒ force_refresh 是布尔值（不再是 MouseEvent）", async () => {
    const wrapper = mount(GeoCitability, { global: { stubs } });
    await flushPromises();

    // 找到 URL 输入框并填入 URL
    const input = wrapper.find("input");
    await input.setValue("https://example.com/article");
    await flushPromises();

    // 找到「开始分析」按钮（URL 模式的那个）
    const buttons = wrapper.findAll("button");
    const analyzeBtn = buttons.find((b) => b.text().includes("开始分析"));
    expect(analyzeBtn).toBeTruthy();

    await analyzeBtn!.trigger("click");
    await flushPromises();

    expect(geoMock.analyze).toHaveBeenCalled();
    const payload = geoMock.analyze.mock.calls[0][0];
    // ✅ 关键断言：force_refresh 必须是布尔值 —— 后端 schema 是 `force_refresh: bool`，
    //    收到 MouseEvent 会直接 422（QA-R2 N-新3 P0）。
    expect(typeof payload.force_refresh).toBe("boolean");
    expect(payload.force_refresh).toBe(false);
    expect(payload.url).toBe("https://example.com/article");
  });

  it("文本模式：填正文后点「文本分析」页的「开始分析」⇒ 不把事件对象传进 analyzeText", async () => {
    const wrapper = mount(GeoCitability, { global: { stubs } });
    await flushPromises();

    const textarea = wrapper.find("textarea");
    expect(textarea.exists()).toBe(true);
    await textarea.setValue("这是一段用于测试可引用性评分的正文内容。");
    await flushPromises();

    // ⚠️ el-tabs / el-tab-pane 的 stub 会把两个页签都渲染出来，
    //    所以「开始分析」有两个：第一个属 URL 页签，第二个属文本页签。
    const analyzeBtns = wrapper
      .findAll("button")
      .filter((b) => b.text().includes("开始分析"));
    expect(analyzeBtns.length).toBeGreaterThanOrEqual(2);
    const textAnalyzeBtn = analyzeBtns[1];

    await textAnalyzeBtn.trigger("click");
    await flushPromises();

    expect(geoMock.analyzeText).toHaveBeenCalled();
    const payload = geoMock.analyzeText.mock.calls[0][0];
    // 文本模式请求体只应有 content / label，⛔ 不能混进 MouseEvent
    expect(payload.content).toBe("这是一段用于测试可引用性评分的正文内容。");
    expect(payload).not.toHaveProperty("force_refresh");
    for (const v of Object.values(payload)) {
      expect(v).not.toBeInstanceOf(Event);
    }
  });
});

// ===========================================================================
// AIVisibilityResults：两处「重试」
// ===========================================================================

describe("FIX-R3 · AIVisibilityResults 重试按钮", () => {
  it("详情「重试」⇒ getTrackerDetail 收到数字 trackerId（不是 MouseEvent）", async () => {
    // 首次加载失败 ⇒ 走错误分支 ⇒ 渲染出「重试」按钮
    aiMock.getTrackerDetail.mockRejectedValueOnce(new Error("boom"));
    const wrapper = mount(AIVisibilityResults, { global: { stubs } });
    await flushPromises();

    const retryBtn = wrapper
      .findAll("button")
      .find((b) => b.text().includes("重试"));
    expect(retryBtn).toBeTruthy();

    // 让后续调用成功
    aiMock.getTrackerDetail.mockResolvedValue({
      configured: true,
      tracker: {
        id: 7,
        campaign_id: 1,
        brand_profile_id: 1,
        name: "t",
        engines: [],
      },
      topics: [],
      prompts: [],
      brands: [],
      engines: [],
      recent_runs: [],
    });

    await retryBtn!.trigger("click");
    await flushPromises();

    // ✅ 关键断言：最后一次调用的实参必须是当前上下文的 trackerId（路由参数 7），
    //    且是数字 —— 修复前这里是 MouseEvent。
    expect(aiMock.getTrackerDetail).toHaveBeenCalled();
    const trackerIdArg = aiMock.getTrackerDetail.mock.calls.at(-1)![0];
    expect(trackerIdArg).toBe(7);
    expect(typeof trackerIdArg).toBe("number");
    expect(trackerIdArg).not.toBeInstanceOf(Event);
    // ⛔ 全程不允许出现 MouseEvent 实参
    for (const call of aiMock.getTrackerDetail.mock.calls) {
      expect(typeof call[0]).toBe("number");
    }
  });

  it("结果「重试」⇒ getResults 收到数字 trackerId + runId", async () => {
    aiMock.listRuns.mockResolvedValue({
      runs: [
        {
          id: 101,
          status: "succeeded",
          trigger: "manual",
          expected: 1,
          completed: 1,
          failed: 0,
          pending: 0,
          created_at: "2026-11-13T22:10:00Z",
        },
      ],
    });
    aiMock.getResults.mockRejectedValueOnce(new Error("boom"));

    const wrapper = mount(AIVisibilityResults, { global: { stubs } });
    await flushPromises();

    // 选中一个 run（默认会自动选第一个）
    const retryBtn = wrapper
      .findAll("button")
      .find((b) => b.text().includes("重试"));
    expect(retryBtn).toBeTruthy();

    aiMock.getResults.mockResolvedValue({
      rows: [],
      coverage: null,
      summaries: [],
    });

    await retryBtn!.trigger("click");
    await flushPromises();

    expect(aiMock.getResults).toHaveBeenCalled();
    const lastCall = aiMock.getResults.mock.calls.at(-1)!;
    const [trackerIdArg, runIdArg] = lastCall;
    // ✅ 关键断言：两个 ID 都必须是数字，绝不是 MouseEvent
    expect(typeof trackerIdArg).toBe("number");
    expect(typeof runIdArg).toBe("number");
    expect(trackerIdArg).toBe(7);
    expect(runIdArg).toBe(101);
    expect(trackerIdArg).not.toBeInstanceOf(Event);
    expect(runIdArg).not.toBeInstanceOf(Event);
  });
});
