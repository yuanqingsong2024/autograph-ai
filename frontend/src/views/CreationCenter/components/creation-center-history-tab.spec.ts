/**
 * W4 集成回归：真实 AIGenerationTab / PublishingTab → 列表区的端到端契约
 *
 * 单测列表组件本身只能证明「渲染函数正确」，本文件证明**标签页真正把它接上了**：
 * 挂载真实 Tab（只 mock 不可避免的缝：API / 路由 / 通知），
 * 在「新账号 = 0 条」与「接口失败」两种最真实的口径下断言：
 *   1. 表单下方存在空状态文案（原缺陷：大面积空白、无任何文案）；
 *   2. 绝不出现硬编码的「共 12 条 / 共 8 条」（原缺陷：与顶部「已生成 0」矛盾）；
 *   3. 反复挂载/卸载（等价于多次刷新、切换页签）后文案依然稳定存在。
 */
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

const { messageMock, getListMock, publishListMock } = vi.hoisted(() => ({
  messageMock: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
  },
  getListMock: vi.fn(),
  publishListMock: vi.fn(),
}));

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: vi.fn() }),
  useRoute: () => ({ query: {} }),
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return { ...actual, ElMessage: messageMock };
});

// API 唯一的缝：只覆盖本组件用到的端点
vi.mock("@/api", () => ({
  default: {
    aiGeneration: { getList: getListMock, generateContent: vi.fn() },
    publishing: {
      getList: publishListMock,
      publish: vi.fn(),
      getPlatforms: vi.fn(),
    },
    dataCollection: {
      getList: vi.fn().mockResolvedValue({ items: [], total: 0 }),
    },
    aiModels: {
      getModels: vi.fn().mockResolvedValue({ success: true, data: {} }),
    },
    config: { get: vi.fn().mockResolvedValue({ success: true, data: {} }) },
  },
}));

// 与列表无关的重型子组件 / 动效 composable 全部 stub 掉
vi.mock("@/composables/useRipple", () => ({
  useRipple: () => ({ addRipple: vi.fn() }),
}));
vi.mock("@/composables/useStaggerAnimation", () => ({
  applyStaggerAnimation: vi.fn(),
}));
vi.mock("@/components/RichTextEditor.vue", () => ({
  default: { template: "<div />" },
}));
vi.mock("@/components/PostGenerateChecklist.vue", () => ({
  default: { template: "<div />" },
}));
vi.mock(
  "@/views/CreationCenter/components/MarketingGenerationPanel.vue",
  () => ({
    default: { template: "<div />" },
  }),
);

import AIGenerationTab from "@/views/CreationCenter/components/AIGenerationTab.vue";
import PublishingTab from "@/views/CreationCenter/components/PublishingTab.vue";

const stubs = {
  "el-icon": { template: "<i><slot /></i>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-button": { template: "<button><slot /></button>" },
  "el-tooltip": { template: "<span><slot /></span>" },
  "el-divider": { template: "<span />" },
  "el-select": { template: "<span><slot /></span>" },
  "el-option": { template: "<span />" },
  "el-input": { template: "<input />" },
  "el-switch": { template: "<span />" },
  "el-progress": { template: "<span />" },
  "el-checkbox-group": { template: "<span><slot /></span>" },
  "el-checkbox": { template: "<span><slot /></span>" },
  "el-link": { template: "<span><slot /></span>" },
  SkeletonCard: { template: "<div data-testid='skeleton' />" },
};

const mountTab = (Component: unknown) =>
  mount(Component as never, { global: { plugins: [createPinia()], stubs } });

beforeEach(() => {
  setActivePinia(createPinia());
  getListMock.mockReset();
  publishListMock.mockReset();
});

describe("W4 · 生成阶段（真实 AIGenerationTab）", () => {
  it("新账号（接口返回 0 条）时表单下方渲染空状态文案，不出现「共 12 条」", async () => {
    getListMock.mockResolvedValue({ items: [], total: 0 });

    const wrapper = mountTab(AIGenerationTab);
    await flushPromises();

    const empty = wrapper.find('[data-testid="history-empty"]');
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("暂无生成记录");
    // 原缺陷：硬编码 12 条，与顶部「已生成 0」自相矛盾
    expect(wrapper.text()).not.toContain("共 12 条");
  });

  it("接口失败时不伪造记录，仍渲染空状态文案（原缺陷：注入 mock 假列表）", async () => {
    getListMock.mockRejectedValue(new Error("backend down"));

    const wrapper = mountTab(AIGenerationTab);
    await flushPromises();

    expect(wrapper.find('[data-testid="history-empty"]').exists()).toBe(true);
    expect(wrapper.findAll(".history-item-compact")).toHaveLength(0);
    expect(wrapper.text()).not.toContain("人工智能发展趋势分析");
    expect(wrapper.text()).not.toContain("共 12 条");
  });

  it("列表计数与顶部统计同源：接口 total=3 时列表 3 条，无硬编码", async () => {
    getListMock.mockResolvedValue({
      items: [
        { id: 1, title: "标题一", content_type: "article", word_count: 10 },
        { id: 2, title: "标题二", content_type: "video", word_count: 20 },
        { id: 3, title: "标题三", content_type: "social", word_count: 30 },
      ],
      total: 3,
    });

    const wrapper = mountTab(AIGenerationTab);
    await flushPromises();

    expect(wrapper.findAll(".history-item-compact")).toHaveLength(3);
    expect(wrapper.find('[data-testid="history-empty"]').exists()).toBe(false);
  });

  it("「共 N 条」取自接口 total（此处 7），不是硬编码的 12", async () => {
    getListMock.mockResolvedValue({
      items: Array.from({ length: 7 }, (_, i) => ({
        id: i + 1,
        title: `标题${i + 1}`,
        content_type: "article",
        word_count: 10,
      })),
      total: 7,
    });

    const wrapper = mountTab(AIGenerationTab);
    await flushPromises();

    // 压缩列表只展示 maxDisplay 条，但计数来自接口 total
    expect(wrapper.findAll(".history-item-compact")).toHaveLength(5);
    expect(wrapper.text()).toContain("共 7 条");
    expect(wrapper.text()).not.toContain("共 12 条");
  });

  it("多次刷新/切换页签（反复挂载卸载）后空状态文案稳定存在", async () => {
    getListMock.mockResolvedValue({ items: [], total: 0 });

    for (let round = 1; round <= 4; round += 1) {
      const wrapper = mountTab(AIGenerationTab);
      await flushPromises();

      const empty = wrapper.find('[data-testid="history-empty"]');
      expect(empty.exists(), `第 ${round} 次挂载应显示空状态文案`).toBe(true);
      expect(empty.text()).toContain("暂无生成记录");

      wrapper.unmount();
    }
  });
});

describe("R4 · 生成阶段加载中间态（真实 AIGenerationTab）", () => {
  // R4 根因回归：onMounted 里 loadHistory() 在首次渲染之后才同步执行，
  // 若 loading 初始为 false，首渲染帧会先闪一帧空态文案「暂无生成记录」再跳骨架，
  // 表现为加载完成前短暂「只有标题 + 错误空态」的空白期。必须首帧即加载态。
  it("挂载瞬间（load pending）渲染骨架，不渲染空态文案；resolve 后才有空态", async () => {
    let resolveList: (_v: unknown) => void = () => {};
    getListMock.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveList = resolve;
        }),
    );

    const wrapper = mountTab(AIGenerationTab);

    // 加载中（不 flush）：首渲染帧必须是骨架，绝不能是空态文案
    expect(
      wrapper.find(".generation-history-section").exists(),
      "加载中列表区块必须存在",
    ).toBe(true);
    expect(
      wrapper.findAll('[data-testid="skeleton"]').length,
      "加载中必须渲染骨架占位",
    ).toBeGreaterThan(0);
    expect(
      wrapper.find('[data-testid="history-empty"]').exists(),
      "加载中不得提前渲染空态文案（否则闪现空白/错误空态）",
    ).toBe(false);

    // 加载完成（0 条）→ 空态文案
    resolveList({ items: [], total: 0 });
    await flushPromises();
    const empty = wrapper.find('[data-testid="history-empty"]');
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("暂无生成记录");
  });

  it("挂载瞬间不出现「共 N 条」计数闪现", () => {
    let resolveList: (_v: unknown) => void = () => {};
    getListMock.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveList = resolve;
        }),
    );

    const wrapper = mountTab(AIGenerationTab);
    expect(wrapper.text()).not.toContain("共 12 条");

    resolveList({ items: [], total: 0 });
    return flushPromises();
  });
});

describe("R4 · 发布阶段加载中间态（真实 PublishingTab）", () => {
  it("挂载瞬间（load pending）渲染骨架，不渲染空态文案；resolve 后才有空态", async () => {
    let resolvePublish: (_v: unknown) => void = () => {};
    publishListMock.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolvePublish = resolve;
        }),
    );
    getListMock.mockResolvedValue({ items: [], total: 0 });

    const wrapper = mountTab(PublishingTab);

    expect(
      wrapper.find(".publishing-history-section").exists(),
      "加载中列表区块必须存在",
    ).toBe(true);
    expect(
      wrapper.findAll('[data-testid="skeleton"]').length,
      "加载中必须渲染骨架占位",
    ).toBeGreaterThan(0);
    expect(
      wrapper.find('[data-testid="history-empty"]').exists(),
      "加载中不得提前渲染空态文案",
    ).toBe(false);

    resolvePublish({ items: [], total: 0 });
    await flushPromises();
    const empty = wrapper.find('[data-testid="history-empty"]');
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("暂无发布记录");
  });
});

describe("W4 · 发布阶段（真实 PublishingTab）", () => {
  it("新账号（接口返回 0 条）时表单下方渲染空状态文案，不出现「共 8 条」", async () => {
    publishListMock.mockResolvedValue({ items: [], total: 0 });
    getListMock.mockResolvedValue({ items: [], total: 0 });

    const wrapper = mountTab(PublishingTab);
    await flushPromises();

    const empty = wrapper.find('[data-testid="history-empty"]');
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("暂无发布记录");
    expect(wrapper.text()).not.toContain("共 8 条");
  });

  it("接口失败时不伪造发布记录，仍渲染空状态文案", async () => {
    publishListMock.mockRejectedValue(new Error("backend down"));
    getListMock.mockRejectedValue(new Error("backend down"));

    const wrapper = mountTab(PublishingTab);
    await flushPromises();

    expect(wrapper.find('[data-testid="history-empty"]').exists()).toBe(true);
    expect(wrapper.findAll(".history-item-compact")).toHaveLength(0);
    expect(wrapper.text()).not.toContain("人工智能发展趋势");
    expect(wrapper.text()).not.toContain("共 8 条");
  });

  it("多次刷新/切换页签（反复挂载卸载）后空状态文案稳定存在", async () => {
    publishListMock.mockResolvedValue({ items: [], total: 0 });
    getListMock.mockResolvedValue({ items: [], total: 0 });

    for (let round = 1; round <= 4; round += 1) {
      const wrapper = mountTab(PublishingTab);
      await flushPromises();

      const empty = wrapper.find('[data-testid="history-empty"]');
      expect(empty.exists(), `第 ${round} 次挂载应显示空状态文案`).toBe(true);
      expect(empty.text()).toContain("暂无发布记录");

      wrapper.unmount();
    }
  });
});
