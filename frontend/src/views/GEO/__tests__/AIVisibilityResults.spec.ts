/**
 * AI 可见度追踪 · 结果/趋势页（F-09）测试
 *
 * 覆盖验收：
 * - 无 run → 整页空态「还没有运行记录」
 * - 行级结果：V-07 rows 渲染（prompt/topic/品牌状态）、coverage 摘要
 * - 覆盖率 < 90% → 警示条（趋势不显示变化数字的说明）
 * - 行级卡片：品牌提及状态呈现（被提及/提及待核实/本期未提及）
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { shallowMount, flushPromises, mount } from "@vue/test-utils";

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
import AIResultsCard from "@/views/GEO/components/AIResultsCard.vue";
import {
  pageStubs,
  elTooltipStub,
  elTagStub,
  elButtonStub,
  elIconStub,
} from "./aiVisibilityTestUtils";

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
  topics: ["工具类", "默认"],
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
  rows: [
    {
      id: 1001,
      run_id: 101,
      prompt_id: 10,
      prompt: "为中小品牌推荐数据分析工具，专注 SEO 与内容增长",
      topic: "工具类",
      branded: false,
      engine: "own_model_api",
      status: "completed",
      answer_status: "answered",
      brands: [
        {
          name: "Autograph",
          domain: "autograph.ai",
          own: true,
          mentioned: true,
          cited: true,
          first_mention_offset: 12,
          verification: "unverified",
        },
      ],
      citation_count: 1,
      collected_at: "2026-11-13T22:11:00Z",
      error: null,
    },
    {
      id: 1002,
      run_id: 101,
      prompt_id: 11,
      prompt: "Autograph 相比竞品有哪些优势？",
      topic: "默认",
      branded: true,
      engine: "own_model_api",
      status: "completed",
      answer_status: "no_answer",
      brands: [
        {
          name: "Autograph",
          domain: "autograph.ai",
          own: true,
          mentioned: false,
          cited: false,
          first_mention_offset: null,
          verification: "unverified",
        },
      ],
      citation_count: 0,
      collected_at: "2026-11-13T22:11:30Z",
      error: null,
    },
  ],
  coverage: { expected: 2, completed: 2, no_answer: 1, failed: 0, pending: 0 },
  summaries: [
    {
      name: "Autograph",
      domain: "autograph.ai",
      own: true,
      answers: 1,
      mentions: 1,
      citations: 1,
      position_total: 5,
      position_count: 2,
    },
  ],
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
    runs: [
      {
        run_id: 101,
        created_at: "2026-11-13T22:10:00Z",
        mention_rate: 50,
        citation_rate: 50,
        coverage: {
          runs: 1,
          expected: 2,
          answered: 1,
          no_answer: 1,
          failed: 0,
        },
      },
    ],
  });
});

describe("AIVisibilityResults · 无 run 空态", () => {
  it("没有运行记录时展示整页空态 + 立即运行", async () => {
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
    expect(wrapper.find('[data-testid="no-run"]').exists()).toBe(true);
    expect(wrapper.text()).toContain("还没有运行记录");
  });
});

describe("AIVisibilityResults · C-S9 引擎名文案映射", () => {
  it("头部引擎名走文案映射：显示「自有模型 API」，不显示技术码 own_model_api", async () => {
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
    const meta = wrapper.find('[data-testid="tracker-meta"]');
    expect(meta.exists()).toBe(true);
    const metaText = meta.text();
    expect(metaText).toContain("自有模型 API");
    expect(metaText).not.toContain("own_model_api");
  });
});

describe("AIVisibilityResults · 行级结果 + 覆盖率", () => {
  it("加载最近一次 run 的行级结果与覆盖率摘要", async () => {
    apiMock.listRuns.mockResolvedValue({
      runs: runRows,
      total: 1,
      limit: 20,
      offset: 0,
    });
    apiMock.getResults.mockResolvedValue(resultsData);
    const wrapper = shallowMount(AIVisibilityResults, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    expect(apiMock.listRuns).toHaveBeenCalledWith(1, { limit: 20, offset: 0 });
    expect(wrapper.vm.selectedRunId).toBe(101);
    expect(wrapper.vm.rows).toHaveLength(2);
    expect(wrapper.vm.coverage.expected).toBe(2);
    expect(wrapper.vm.summaries).toHaveLength(1);
  });

  it("覆盖率 < 90% 时展示警示条（less than 90%）", async () => {
    apiMock.listRuns.mockResolvedValue({
      runs: runRows,
      total: 1,
      limit: 20,
      offset: 0,
    });
    apiMock.getResults.mockResolvedValue({
      ...resultsData,
      coverage: {
        expected: 10,
        completed: 8,
        no_answer: 0,
        failed: 2,
        pending: 0,
      },
    });
    const wrapper = shallowMount(AIVisibilityResults, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    expect(wrapper.find('[data-testid="coverage-warn"]').exists()).toBe(true);
    expect(wrapper.text()).toContain(
      "完成率不足时无法与上一期对比，趋势页将不显示变化数字",
    );
  });

  it("coverage expected=0 时不渲染百分比（无期望样本）", async () => {
    apiMock.listRuns.mockResolvedValue({
      runs: runRows,
      total: 1,
      limit: 20,
      offset: 0,
    });
    apiMock.getResults.mockResolvedValue({
      ...resultsData,
      coverage: {
        expected: 0,
        completed: 0,
        no_answer: 0,
        failed: 0,
        pending: 0,
      },
    });
    const wrapper = shallowMount(AIVisibilityResults, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    expect(wrapper.find('[data-testid="coverage"]').text()).toContain(
      "无期望样本",
    );
  });
});

describe("AIResultsCard · 行级品牌状态渲染", () => {
  const cardStubs = {
    "el-tooltip": elTooltipStub,
    "el-tag": elTagStub,
    "el-button": elButtonStub,
    "el-icon": elIconStub,
  };

  const row = (
    brands: Array<Record<string, unknown>>,
    overrides: Record<string, unknown> = {},
  ) => ({
    id: 1,
    run_id: 101,
    prompt_id: 10,
    prompt: "为中小品牌推荐数据分析工具",
    topic: "工具类",
    branded: false,
    engine: "own_model_api",
    status: "completed",
    answer_status: "answered",
    brands,
    citation_count: 0,
    collected_at: "2026-11-13T22:11:00Z",
    error: null,
    ...overrides,
  });

  it("mentioned=true 且有来源（citation_count>0）→ 被提及 + 被引用", () => {
    const wrapper = mount(AIResultsCard, {
      props: {
        row: row(
          [
            {
              name: "Autograph",
              domain: "autograph.ai",
              own: true,
              mentioned: true,
              cited: true,
              first_mention_offset: 0,
              verification: "unverified",
            },
          ],
          { citation_count: 1 },
        ),
      },
      global: { stubs: cardStubs },
    });
    const text = wrapper.text();
    expect(text).toContain("Autograph");
    expect(text).toContain("被提及");
    expect(text).toContain("被引用(1)");
  });

  it("mentioned=true 但无来源 → 提及待核实（不呈现绝对化结论）", () => {
    const wrapper = mount(AIResultsCard, {
      props: {
        row: row([
          {
            name: "Autograph",
            domain: "autograph.ai",
            own: true,
            mentioned: true,
            cited: false,
            first_mention_offset: null,
            verification: "unverified",
          },
        ]),
      },
      global: { stubs: cardStubs },
    });
    expect(wrapper.text()).toContain("提及待核实");
  });

  it("mentioned=false → 本期未提及", () => {
    const wrapper = mount(AIResultsCard, {
      props: {
        row: row([
          {
            name: "Autograph",
            domain: "autograph.ai",
            own: true,
            mentioned: false,
            cited: false,
            first_mention_offset: null,
            verification: "unverified",
          },
        ]),
      },
      global: { stubs: cardStubs },
    });
    expect(wrapper.text()).toContain("本期未提及");
  });

  it("failed 行不渲染品牌状态，显示错误码与失败入口", () => {
    const wrapper = mount(AIResultsCard, {
      props: {
        row: row([], {
          status: "failed",
          answer_status: null,
          error: "RATE_LIMITED",
        }),
      },
      global: { stubs: cardStubs },
    });
    expect(wrapper.text()).toContain("RATE_LIMITED");
    expect(wrapper.text()).toContain("查看失败原因");
  });
});
