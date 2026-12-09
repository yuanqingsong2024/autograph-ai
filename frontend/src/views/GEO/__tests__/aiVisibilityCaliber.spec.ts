/**
 * AI 可见度追踪 · 口径说明卡 + 趋势「采集模型变化」标注（P1-5-FE）测试
 *
 * 覆盖验收：
 * - 口径说明卡：结果页可见（wrapper.text() 含三点关键句）+ 每题样本数用真实 coverage.expected
 * - 趋势模型变化标注：相邻 run 换模型 → 出现；模型相同 / 缺 model → 不出现
 * - 文案常量：说明卡文案与模型变化提示均来自 aiVisibilityConstants
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { shallowMount, flushPromises } from "@vue/test-utils";

const { apiMock, trustedMock } = vi.hoisted(() => ({
  apiMock: {
    listTrackers: vi.fn(),
    patchTracker: vi.fn(),
    listRuns: vi.fn(),
    getTrackerDetail: vi.fn(),
    createRun: vi.fn(),
    createTracker: vi.fn(),
    getResults: vi.fn(),
    getSources: vi.fn(),
    getTrend: vi.fn(),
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
  const actual = await vi.importActual<
    typeof import("@/api/modules/aiVisibility")
  >("@/api/modules/aiVisibility");
  return {
    ...actual,
    listTrackers: apiMock.listTrackers,
    patchTracker: apiMock.patchTracker,
    listRuns: apiMock.listRuns,
    getTrackerDetail: apiMock.getTrackerDetail,
    createRun: apiMock.createRun,
    createTracker: apiMock.createTracker,
    getResults: apiMock.getResults,
    getSources: apiMock.getSources,
    getTrend: apiMock.getTrend,
  };
});

vi.mock("@/api/modules/geo_trusted", () => ({
  listBrands: trustedMock.listBrands,
  listQuestionSets: trustedMock.listQuestionSets,
}));

import AIVisibilityResults from "@/views/GEO/AIVisibilityResults.vue";
import AITrendChart from "@/views/GEO/components/AITrendChart.vue";
import type { TrendData } from "@/api/modules/aiVisibility";
import {
  CALIBER_CARD_TITLE,
  CALIBER_CARD_POINTS,
  TREND_MODEL_CHANGE_NOTE,
  TREND_MODEL_CHANGE_TESTID,
  hasTrendModelChange,
} from "@/views/GEO/aiVisibilityConstants";
import { pageStubs } from "./aiVisibilityTestUtils";

// ---- 结果页 fixtures（口径说明卡） ----
const baseDetail = {
  configured: true,
  tracker: {
    id: 1,
    campaign_id: 1,
    brand_profile_id: 1,
    name: "主推问题集",
    engines: ["own_model_api"],
    location_code: null,
    language_code: null,
    schedule_interval: "weekly",
    enabled: true,
    next_run_at: null,
    last_run_id: 2,
    last_skip_reason: null,
    created_at: "2026-11-13T10:00:00Z",
    updated_at: "2026-11-13T10:00:00Z",
  },
  topics: [],
  prompts: [],
  brands: [],
  engines: ["own_model_api"],
  recent_runs: [],
};

const runRows = [
  {
    id: 101,
    status: "succeeded",
    trigger: "manual",
    expected: 2,
    completed: 2,
    failed: 0,
    pending: 0,
    created_at: "2026-11-13T22:10:00Z",
  },
];

const resultsData = {
  rows: [],
  coverage: { expected: 7, completed: 6, no_answer: 1, failed: 0, pending: 0 },
  summaries: [],
};

beforeEach(() => {
  vi.clearAllMocks();
  trustedMock.listBrands.mockResolvedValue({
    items: [],
    total: 0,
    limit: 100,
    offset: 0,
  });
  trustedMock.listQuestionSets.mockResolvedValue({
    items: [],
    total: 0,
    limit: 100,
    offset: 0,
  });
  apiMock.getTrackerDetail.mockResolvedValue(baseDetail);
  apiMock.getSources.mockResolvedValue({ rows: [], total: 0 });
  apiMock.getResults.mockResolvedValue(resultsData);
  apiMock.listRuns.mockResolvedValue({
    runs: runRows,
    total: 1,
    limit: 20,
    offset: 0,
  });
  apiMock.getTrend.mockResolvedValue({
    days: 7,
    comparison: "no_previous",
    current: null,
    previous: null,
    mentions: {
      current: null,
      previous: null,
      change: null,
      matched_cells: 0,
      current_cells: 0,
      previous_cells: 0,
    },
    citations: {
      current: null,
      previous: null,
      change: null,
      matched_cells: 0,
      current_cells: 0,
      previous_cells: 0,
    },
    engines: [],
    runs: [],
  });
});

describe("口径说明卡 · 结果页固定呈现", () => {
  it("结果页可见：含标题 + 三点关键句", async () => {
    const wrapper = shallowMount(AIVisibilityResults, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    const text = wrapper.text();
    expect(text).toContain(CALIBER_CARD_TITLE);
    // 三点口径：API 采样≠消费端界面 / 方向参考非排名 / 每题样本数
    for (const point of CALIBER_CARD_POINTS) {
      expect(text).toContain(point);
    }
  });

  it("每题样本数用真实 coverage.expected 呈现（expected=7）", async () => {
    const wrapper = shallowMount(AIVisibilityResults, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    const sample = wrapper.find('[data-testid="caliber-sample-size"]');
    expect(sample.exists()).toBe(true);
    expect(sample.text()).toBe("7");
  });

  it("coverage 未加载时不编造样本数（占位「暂无」）", async () => {
    // 让 detail 加载完成但 coverage 保持 null：用一个无 run 的场景
    apiMock.listRuns.mockResolvedValue({
      runs: [],
      total: 0,
      limit: 20,
      offset: 0,
    });
    const wrapper = shallowMount(AIVisibilityResults, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    const sample = wrapper.find('[data-testid="caliber-sample-size"]');
    if (sample.exists()) {
      expect(sample.text()).not.toMatch(/^\d+$/);
    }
  });
});

// ---- 趋势 fixtures（模型变化标注） ----
const makeRun = (
  runId: number,
  createdAt: string,
  model: string | null | undefined,
) => ({
  run_id: runId,
  created_at: createdAt,
  model,
  provider: model ? "test-provider" : null,
  mention_rate: 50,
  citation_rate: 30,
  coverage: { runs: 1, expected: 10, answered: 10, no_answer: 0, failed: 0 },
});

const makeTrend = (runs: TrendData["runs"]): TrendData => ({
  days: 7,
  comparison: "comparable",
  current: null,
  previous: null,
  mentions: {
    current: 60,
    previous: 50,
    change: 10,
    matched_cells: 3,
    current_cells: 3,
    previous_cells: 3,
  },
  citations: {
    current: 30,
    previous: 20,
    change: 10,
    matched_cells: 3,
    current_cells: 3,
    previous_cells: 3,
  },
  engines: [],
  runs,
});

describe("趋势 · 采集模型变化标注", () => {
  it("相邻 run 换模型 → 显示标注条（不污染 comparison 状态）", () => {
    // 故意乱序给出，验证按时间升序判定
    const trend = makeTrend([
      makeRun(2, "2026-11-13T09:00:00Z", "model-b"),
      makeRun(1, "2026-11-12T09:00:00Z", "model-a"),
    ]);
    const wrapper = shallowMount(AITrendChart, {
      props: { trend, days: 7 },
      global: { stubs: pageStubs },
    });
    const note = wrapper.find(`[data-testid="${TREND_MODEL_CHANGE_TESTID}"]`);
    expect(note.exists()).toBe(true);
    expect(note.text()).toContain(TREND_MODEL_CHANGE_NOTE);
    // 不改 5 态语义：comparison 仍为 comparable
    expect(
      wrapper.find('[data-testid="trend-comparison-comparable"]').exists(),
    ).toBe(true);
  });

  it("相邻 run 模型相同 → 不显示标注", () => {
    const trend = makeTrend([
      makeRun(1, "2026-11-12T09:00:00Z", "model-a"),
      makeRun(2, "2026-11-13T09:00:00Z", "model-a"),
    ]);
    const wrapper = shallowMount(AITrendChart, {
      props: { trend, days: 7 },
      global: { stubs: pageStubs },
    });
    expect(
      wrapper.find(`[data-testid="${TREND_MODEL_CHANGE_TESTID}"]`).exists(),
    ).toBe(false);
  });

  it("相邻 run 缺 model（null/undefined）→ 不显示标注", () => {
    const trend = makeTrend([
      makeRun(1, "2026-11-12T09:00:00Z", "model-a"),
      makeRun(2, "2026-11-13T09:00:00Z", null),
      makeRun(3, "2026-11-14T09:00:00Z", undefined),
    ]);
    const wrapper = shallowMount(AITrendChart, {
      props: { trend, days: 7 },
      global: { stubs: pageStubs },
    });
    expect(
      wrapper.find(`[data-testid="${TREND_MODEL_CHANGE_TESTID}"]`).exists(),
    ).toBe(false);
  });

  it("单 run 无相邻对 → 不显示标注", () => {
    const trend = makeTrend([makeRun(1, "2026-11-12T09:00:00Z", "model-a")]);
    const wrapper = shallowMount(AITrendChart, {
      props: { trend, days: 7 },
      global: { stubs: pageStubs },
    });
    expect(
      wrapper.find(`[data-testid="${TREND_MODEL_CHANGE_TESTID}"]`).exists(),
    ).toBe(false);
  });

  it("hasTrendModelChange 纯函数：换模型 true / 相同或缺省 false", () => {
    expect(
      hasTrendModelChange([
        { model: "a" },
        { model: "b" },
      ]),
    ).toBe(true);
    expect(
      hasTrendModelChange([
        { model: "a" },
        { model: "a" },
      ]),
    ).toBe(false);
    expect(hasTrendModelChange([{ model: "a" }, {}])).toBe(false);
    expect(hasTrendModelChange([{ model: null }, { model: "b" }])).toBe(false);
  });
});
