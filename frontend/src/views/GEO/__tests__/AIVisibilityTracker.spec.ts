/**
 * AI 可见度追踪 · 配置页（F-08）测试
 *
 * 覆盖验收：
 * - 列表加载（V-02）+ Campaign 列映射（listBrands 补名）
 * - 启用/暂停开关：PATCH 落库 → GET 回读一致（刷新不漂移）
 * - 409 同名 → 名称字段内联错误（抽屉）
 * - 空态 / 加载 / 错误态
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
  };
});

vi.mock("@/api/modules/geo_trusted", () => ({
  listBrands: trustedMock.listBrands,
  listQuestionSets: trustedMock.listQuestionSets,
}));

import AIVisibilityTracker from "@/views/GEO/AIVisibilityTracker.vue";
import AITrackerDrawer from "@/views/GEO/components/AITrackerDrawer.vue";
import { pageStubs } from "./aiVisibilityTestUtils";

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

const brandItems = [
  {
    campaign: { id: 1, name: "品牌出海 2026" },
    brand: { id: 1, canonical_name: "Autograph" },
  },
];

beforeEach(() => {
  vi.clearAllMocks();
  trustedMock.listBrands.mockResolvedValue({
    items: brandItems,
    total: 1,
    limit: 100,
    offset: 0,
  });
  trustedMock.listQuestionSets.mockResolvedValue({
    items: [],
    total: 0,
    limit: 100,
    offset: 0,
  });
  apiMock.listRuns.mockResolvedValue({
    runs: [],
    total: 0,
    limit: 20,
    offset: 0,
  });
});

describe("AIVisibilityTracker · 列表与资产加载", () => {
  it("加载列表并把 campaign 名映射到行（V-02 + listBrands 补名）", async () => {
    apiMock.listTrackers.mockResolvedValue({
      trackers: [makeTracker()],
      total: 1,
      limit: 100,
      offset: 0,
    });
    const wrapper = shallowMount(AIVisibilityTracker, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    expect(apiMock.listTrackers).toHaveBeenCalledTimes(1);
    expect(wrapper.vm.trackers).toHaveLength(1);
    expect(wrapper.vm.campaignName(1)).toBe("品牌出海 2026");
    expect(wrapper.vm.campaignName(999)).toBe("—");
  });

  it("空态展示「还没有追踪器」", async () => {
    apiMock.listTrackers.mockResolvedValue({
      trackers: [],
      total: 0,
      limit: 100,
      offset: 0,
    });
    const wrapper = shallowMount(AIVisibilityTracker, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    expect(wrapper.find('[data-testid="list-empty"]').exists()).toBe(true);
    expect(wrapper.text()).toContain("还没有追踪器");
  });

  it("列表加载失败展示错误卡与重试", async () => {
    apiMock.listTrackers.mockRejectedValue({
      response: { status: 500, data: { message: "列表加载失败" } },
    });
    const wrapper = shallowMount(AIVisibilityTracker, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    expect(wrapper.find('[data-testid="list-error"]').exists()).toBe(true);
    expect(wrapper.vm.listError).toBeTruthy();
  });
});

describe("AIVisibilityTracker · 启用/暂停读写一致性（验收 P0-9）", () => {
  it("切换开关 → PATCH 落库 → GET 回读一致（刷新不漂移）", async () => {
    const tracker = makeTracker();
    apiMock.listTrackers.mockResolvedValue({
      trackers: [tracker],
      total: 1,
      limit: 100,
      offset: 0,
    });
    const wrapper = shallowMount(AIVisibilityTracker, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    expect(wrapper.vm.trackers[0].enabled).toBe(true);

    // PATCH enabled=false
    apiMock.patchTracker.mockResolvedValue({
      tracker: { ...tracker, enabled: false },
      updated: 1,
      skipped: 0,
    });
    // 回读列表返回已暂停状态
    apiMock.listTrackers.mockResolvedValueOnce({
      trackers: [{ ...tracker, enabled: false }],
      total: 1,
      limit: 100,
      offset: 0,
    });

    await wrapper.vm.toggleEnabled(tracker, false);
    await flushPromises();

    expect(apiMock.patchTracker).toHaveBeenCalledWith(7, { enabled: false });
    // patch 后重新 GET 回读
    expect(apiMock.listTrackers).toHaveBeenCalledTimes(2);
    expect(wrapper.vm.trackers[0].enabled).toBe(false);
  });

  it("PATCH 失败 → toast 且状态回滚", async () => {
    const tracker = makeTracker();
    apiMock.listTrackers.mockResolvedValue({
      trackers: [tracker],
      total: 1,
      limit: 100,
      offset: 0,
    });
    apiMock.patchTracker.mockRejectedValue({
      response: { status: 500, data: { message: "操作失败" } },
    });
    const wrapper = shallowMount(AIVisibilityTracker, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    await wrapper.vm.toggleEnabled(tracker, false);
    await flushPromises();
    // 原状态回滚
    expect(wrapper.vm.trackers[0].enabled).toBe(true);
  });
});

describe("AITrackerDrawer · 新建与 409 冲突处理（验收 P0-2）", () => {
  const mountDrawer = () =>
    shallowMount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: [{ id: 1, name: "品牌出海 2026" }],
        brands: [{ id: 1, label: "Autograph", campaignId: 1 }],
        questionSets: [{ id: 9, label: "主推问题集", frozen: true }],
        providerConfigured: true,
      },
      global: { stubs: pageStubs },
    });

  it("创建提交调用 V-01（含 ASCII 幂等键）", async () => {
    apiMock.createTracker.mockResolvedValue({
      tracker: makeTracker(),
      created: 3,
    });
    const wrapper = mountDrawer();
    // 表单赋值（通过 vm 直接驱动内部状态）
    wrapper.vm.form.campaign_id = 1;
    wrapper.vm.form.brand_profile_id = 1;
    wrapper.vm.form.name = "主推问题集";
    wrapper.vm.form.question_set_id = 9;
    wrapper.vm.form.schedule_interval = "weekly";
    await wrapper.vm.submit();
    await flushPromises();
    expect(apiMock.createTracker).toHaveBeenCalledTimes(1);
    const [payload, idempotencyKey] = apiMock.createTracker.mock.calls[0];
    expect(payload).toMatchObject({
      campaign_id: 1,
      brand_profile_id: 1,
      name: "主推问题集",
      question_set_id: 9,
      engines: ["own_model_api"],
      schedule_interval: "weekly",
    });
    // 幂等键必须 ASCII（不能含中文；用码点遍历，避免 no-control-regex）
    const isAscii = String(idempotencyKey)
      .split("")
      .every((ch) => ch.charCodeAt(0) <= 127);
    expect(isAscii).toBe(true);
  });

  it("409 同名 → 名称字段内联错误，不做通用弹窗", async () => {
    apiMock.createTracker.mockRejectedValue({
      response: {
        status: 409,
        data: {
          success: false,
          message: "同活动下已存在同名追踪器",
          data: null,
          error_code: "GEO_AI_TRACKER_CONFLICT",
        },
      },
    });
    const wrapper = mountDrawer();
    wrapper.vm.form.campaign_id = 1;
    wrapper.vm.form.brand_profile_id = 1;
    wrapper.vm.form.name = "重名追踪器";
    wrapper.vm.form.question_set_id = 9;
    await wrapper.vm.submit();
    await flushPromises();
    expect(wrapper.vm.nameConflict).toBe(true);
    expect(wrapper.find('[data-testid="name-conflict"]').exists()).toBe(true);
  });

  it("422 引擎不支持 → 解析 FastAPI 默认体或标准 error_code（编排方兜底要求）", async () => {
    // 标准体 422
    apiMock.createTracker.mockRejectedValueOnce({
      response: {
        status: 422,
        data: {
          success: false,
          message: "P0 仅支持 own_model_api 引擎",
          data: null,
          error_code: "GEO_AI_VISIBILITY_UNSUPPORTED",
        },
      },
    });
    const wrapper = mountDrawer();
    wrapper.vm.form.campaign_id = 1;
    wrapper.vm.form.brand_profile_id = 1;
    wrapper.vm.form.name = "A";
    wrapper.vm.form.question_set_id = 9;
    await wrapper.vm.submit();
    await flushPromises();
    // 标准体：不显示 name 冲突，走通用错误提示（此处仅断言不抛异常且未命中 409 分支）
    expect(wrapper.vm.nameConflict).toBe(false);
  });
});

describe("AITrackerDrawer · 单 Campaign 自动选中补发 campaign-change（BUG-AIVIS-02）", () => {
  it("单 campaign 打开新建抽屉 → 自动选中 + emit campaign-change(该id)", async () => {
    const wrapper = shallowMount(AITrackerDrawer, {
      props: {
        open: false,
        detail: null,
        campaigns: [{ id: 1, name: "品牌出海 2026" }],
        brands: [{ id: 1, label: "Autograph", campaignId: 1 }],
        questionSets: [],
        providerConfigured: true,
      },
      global: { stubs: pageStubs },
    });
    // 未打开前不自动选中
    expect(wrapper.vm.form.campaign_id).toBeNull();
    // 打开 → watch 自动选中唯一 campaign 并补发 campaign-change
    await wrapper.setProps({ open: true });
    expect(wrapper.vm.form.campaign_id).toBe(1);
    expect(wrapper.vm.form.brand_profile_id).toBe(1);
    const emitted = wrapper.emitted("campaign-change");
    expect(emitted).toBeTruthy();
    expect(emitted![0]).toEqual([1]);
  });

  it("多 campaign 手动重选 → onCampaignChange 补发 campaign-change（回归）", async () => {
    const wrapper = shallowMount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: [
          { id: 1, name: "品牌出海 2026" },
          { id: 2, name: "北美新品 2026" },
        ],
        brands: [
          { id: 1, label: "Autograph", campaignId: 1 },
          { id: 2, label: "NorthStar", campaignId: 2 },
        ],
        questionSets: [],
        providerConfigured: true,
      },
      global: { stubs: pageStubs },
    });
    // 多 campaign 不自动选中、不自动 emit
    expect(wrapper.emitted("campaign-change")).toBeUndefined();
    // 模拟用户手动重选 campaign 2
    wrapper.vm.form.campaign_id = 2;
    wrapper.vm.onCampaignChange(2);
    expect(wrapper.emitted("campaign-change")![0]).toEqual([2]);
  });

  it("编辑模式打开不自动选中、不 emit campaign-change", async () => {
    const wrapper = shallowMount(AITrackerDrawer, {
      props: {
        open: false,
        detail: {
          tracker: {
            id: 7,
            campaign_id: 1,
            brand_profile_id: 1,
            name: "主推问题集",
            engines: ["own_model_api"],
            schedule_interval: "weekly",
            enabled: true,
          },
          prompts: [],
        },
        campaigns: [{ id: 1, name: "品牌出海 2026" }],
        brands: [{ id: 1, label: "Autograph", campaignId: 1 }],
        questionSets: [],
        providerConfigured: true,
      },
      global: { stubs: pageStubs },
    });
    await wrapper.setProps({ open: true });
    expect(wrapper.emitted("campaign-change")).toBeUndefined();
  });
});

describe("AIVisibilityTracker · campaign-change → loadQuestionSets 链路（BUG-AIVIS-02）", () => {
  it("抽屉 emit campaign-change → 父组件加载该 campaign 的冻结问题集", async () => {
    apiMock.listTrackers.mockResolvedValue({
      trackers: [],
      total: 0,
      limit: 100,
      offset: 0,
    });
    trustedMock.listQuestionSets.mockResolvedValue({
      items: [{ id: 9, name: "QA端到端问题集", status: "frozen" }],
      total: 1,
      limit: 100,
      offset: 0,
    });
    const wrapper = shallowMount(AIVisibilityTracker, {
      global: { stubs: pageStubs },
    });
    await flushPromises();
    // onMounted 已加载 brands/campaigns（单 campaign）
    expect(wrapper.vm.campaigns).toHaveLength(1);
    // 模拟抽屉补发 campaign-change（BUG-AIVIS-02 修复点）
    wrapper.findComponent(AITrackerDrawer).vm.$emit("campaign-change", 1);
    await flushPromises();
    expect(trustedMock.listQuestionSets).toHaveBeenCalledTimes(1);
    expect(trustedMock.listQuestionSets).toHaveBeenCalledWith(1, {
      limit: 100,
      offset: 0,
    });
    expect(wrapper.vm.questionSets).toEqual([
      { id: 9, label: "QA端到端问题集", frozen: true },
    ]);
  });
});
