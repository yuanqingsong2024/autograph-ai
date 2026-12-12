/**
 * FE-R1e · A-S1 采集「确认选择」后立即执行采集 —— 回归用例
 *
 * 缺陷现场（走查 2026-12-12 第 13 行）：
 *   选采集方式点「确认选择」仍只提示「已切换到爬虫采集」**不执行**；
 *   已采集 0、历史 0。
 *
 * 根因：`handleMethodConfirm` 只在「完整模式同时回带 platforms + keyword」时调
 * startCollection()；简化模式（mode="simple"）弹窗只回 { type } ⇒ 走 else 分支
 * 仅 `ElMessage.success('已切换到X采集')`，采集调用从未发生。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M1 把 `handleMethodConfirm` 尾部改回 `ElMessage.success('已切换...')`（不调采集）
 *      ⇒ 「确认选择后发起 collect」用例打红。
 *   M2 把历史刷新改回 `historyCount.value++`（本地假自增，不读接口）
 *      ⇒ 「采集历史计数来自接口」用例打红。
 *   M3 删掉按钮旁的 `collect-blocked-reason` ⇒ 「缺关键词时按钮旁有可见原因」打红。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";

const apiMocks = vi.hoisted(() => ({
  collect: vi.fn(),
  getList: vi.fn(),
  retain: vi.fn(),
  getTempResults: vi.fn(),
  discardTemp: vi.fn(),
  delete: vi.fn(),
  batchDelete: vi.fn(),
}));

vi.mock("@/api", () => ({
  default: { dataCollection: apiMocks },
}));

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      error: vi.fn(),
      warning: vi.fn(),
      info: vi.fn(),
    },
  };
});

// 采集方式弹窗：暴露一个按钮直接 emit confirm({ type: "crawler" })，复刻简化模式返回形态
vi.mock("@/views/DataCollection/components/CollectionMethodDialog.vue", () => ({
  default: defineComponent({
    name: "CollectionMethodDialog",
    props: ["visible", "mode", "serviceStatus", "selectedPlatforms", "collectionCount", "defaultMethod", "initialKeyword"],
    emits: ["confirm", "cancel", "update:visible"],
    setup(_props, { emit }) {
      return () =>
        h(
          "button",
          {
            class: "method-dialog-confirm",
            onClick: () => emit("confirm", { type: "crawler" }),
          },
          "确认选择",
        );
    },
  }),
}));

vi.mock("@/views/DataCollection/components/ContentDetailDialog.vue", () => ({
  default: defineComponent({
    name: "ContentDetailDialog",
    props: ["visible", "item"],
    setup: () => () => h("div", { class: "content-detail-stub" }),
  }),
}));

vi.mock("@/components/PlatformButtonGroup.vue", () => ({
  default: defineComponent({
    name: "PlatformButtonGroup",
    props: ["platforms", "modelValue", "disabled"],
    setup: () => () => h("div", { class: "platform-group-stub" }),
  }),
}));

vi.mock("@/composables/useCollectionMethod", () => ({
  useCollectionMethod: () => ({
    serviceStatus: { value: [] },
    selectedMethod: { value: null },
    loadServiceStatus: vi.fn().mockResolvedValue(undefined),
    loadPreference: vi.fn().mockResolvedValue(undefined),
    initialize: vi.fn().mockResolvedValue(undefined),
  }),
}));

vi.mock("@/stores/workflow", () => ({
  useWorkflowStore: () => ({
    collectionState: { isCollecting: false, form: {} },
    generationState: { form: {} },
    pipelineCounts: { collected: 0, generated: 0, published: 0 },
    selectedCollectionIds: [],
    updateCollectionState: vi.fn(),
    notifyCollectionComplete: vi.fn(),
    passDataToGeneration: vi.fn(),
    prepareNavigateToFullPage: vi.fn(),
    consumeTopicDraftSeed: vi.fn().mockReturnValue(null),
    registerPrimaryAction: vi.fn(),
    unregisterPrimaryAction: vi.fn(),
  }),
}));

import DataCollectionTab from "@/views/CreationCenter/components/DataCollectionTab.vue";

const stubs = {
  "el-button": { template: "<button v-bind='$attrs'><slot /></button>" },
  "el-input": {
    props: ["modelValue"],
    emits: ["update:modelValue"],
    template:
      "<input class='kw-input' :value='modelValue' @input=\"$emit('update:modelValue', $event.target.value)\" />",
  },
  "el-tag": { template: "<span><slot /></span>" },
  "el-icon": { template: "<span><slot /></span>" },
  "el-progress": { template: "<div class='progress-stub' />" },
  "el-divider": { template: "<span />" },
  "el-alert": { template: "<div><slot /><slot name='default' /></div>" },
  "el-tooltip": { template: "<span><slot /></span>" },
  "el-checkbox": { template: "<input type='checkbox' />" },
  "el-empty": { template: "<div class='empty-stub' />" },
  CollectionHistoryPanel: {
    name: "CollectionHistoryPanel",
    props: ["expanded", "historyLoading", "historyItems", "displayedHistoryItems", "historyCount", "maxHistoryDisplay", "getPlatformTagType", "getPlatformLabel"],
    template: "<div class='history-panel-stub' />",
  },
  SkeletonCard: { template: "<div class='skeleton-stub' />" },
};

function mountTab() {
  return mount(DataCollectionTab, { global: { stubs } });
}

beforeEach(() => {
  vi.clearAllMocks();
  // 采集成功：后端返回 1 条临时结果
  apiMocks.collect.mockResolvedValue({
    status: "success",
    message: "数据采集完成，共采集 1 条数据",
    data: {
      session_id: "s-1",
      is_temp: true,
      collected_count: 1,
      items: [{ id: 101, title: "微博热榜结果", source: "weibo", content: "正文" }],
      errors: [],
    },
  });
  // 采集历史列表：**真实接口**返回值（总数 7）
  apiMocks.getList.mockResolvedValue({
    status: "success",
    data: { items: [{ id: 1, title: "历史关键词", source: "weibo" }], total: 7 },
  });
});

describe("A-S1 采集「确认选择」后立即执行", () => {
  it("点「确认选择」会真正调用 collect 接口（不是只切状态弹 Toast）", async () => {
    const wrapper = mountTab();
    await flushPromises();

    // 填齐前置条件（平台默认已有 weibo，补关键词）
    await wrapper.find(".kw-input").setValue("人工智能");
    await flushPromises();

    expect(apiMocks.collect).not.toHaveBeenCalled();

    // 简化模式弹窗回 { type: 'crawler' } —— 走查里的「确认选择」
    await wrapper.find(".method-dialog-confirm").trigger("click");
    await flushPromises();

    // 关键断言：确认选择后必须真的发起采集
    expect(apiMocks.collect).toHaveBeenCalledTimes(1);
    const payload = apiMocks.collect.mock.calls[0][0];
    expect(payload.keywords).toEqual(["人工智能"]);
    expect(payload.platforms).toEqual(["weibo"]);
    // 采集方式来自弹窗选择，而不是被静默忽略
    expect(payload.source_type).toBe("crawler");
  });

  it("采集完成后「采集历史」计数来自后端接口，而不是前端自增", async () => {
    const wrapper = mountTab();
    await flushPromises();

    await wrapper.find(".kw-input").setValue("人工智能");
    await flushPromises();
    await wrapper.find(".method-dialog-confirm").trigger("click");
    await flushPromises();

    // 接口返回 total=7 ⇒ 面板必须显示 7（而非 0 或 1）
    expect(apiMocks.getList).toHaveBeenCalled();
    const panel = wrapper.findComponent({ name: "CollectionHistoryPanel" });
    expect(panel.exists()).toBe(true);
    expect(panel.props("historyCount")).toBe(7);
  });

  it("缺少关键词时不发起采集，且在按钮旁给出可见原因（不是只有 Toast）", async () => {
    const wrapper = mountTab();
    await flushPromises();

    // 关键词为空：collect 不应被调用
    await wrapper.find(".method-dialog-confirm").trigger("click");
    await flushPromises();
    expect(apiMocks.collect).not.toHaveBeenCalled();

    const reason = wrapper.find('[data-testid="collect-blocked-reason"]');
    expect(reason.exists()).toBe(true);
    expect(reason.text()).toContain("未输入关键词");
  });
});
