/**
 * R4-1 回归契约：创作中心「生成 / 发布」阶段加载期不得出现「只有标题、下方空白」。
 *
 * 为什么需要它（真实根因）：
 * 上一轮 R4 只把 useHistoryList 的 loading 初值改成 true，单测因此通过；
 * 但 SkeletonCard 的骨架条是空的 div.skeleton-line.shimmer，可见性完全依赖全局
 * styles/utilities/animations.css 里的 .shimmer 渐变背景。若该样式未及时生效，
 * 加载态列表区就是一排「透明空 div」——DOM 存在、可访问文本为空字符串，
 * 用户看到的就是「只有标题、下方空白」。本文件用【真实 SkeletonCard】
 * （不 stub 成空 div）断言加载态列表区始终有可访问的加载文案。
 *
 * 断言全部基于渲染后的 DOM 与运行时行为，无快照、无源码文本扫描。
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
  () => ({ default: { template: "<div />" } }),
);

import AIGenerationTab from "@/views/CreationCenter/components/AIGenerationTab.vue";
import PublishingTab from "@/views/CreationCenter/components/PublishingTab.vue";
import AIGenerationHistoryList from "@/views/CreationCenter/components/AIGenerationHistoryList.vue";
import PublishingHistoryList from "@/views/CreationCenter/components/PublishingHistoryList.vue";

// 关键：这里【不 stub SkeletonCard】，保留真实组件，才能复现「骨架不可见 ⇒ 空白」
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
};

const mountTab = (Component: unknown) =>
  mount(Component as never, { global: { plugins: [createPinia()], stubs } });

// 挂起一个永不 resolve 的列表请求，模拟「点击瞬间 / 弱网下加载中」
const hangRequest = (mock: ReturnType<typeof vi.fn>) => {
  mock.mockImplementation(
    () =>
      new Promise(() => {
        /* 永久挂起，模拟加载中 */
      }),
  );
};

beforeEach(() => {
  setActivePinia(createPinia());
  getListMock.mockReset();
  publishListMock.mockReset();
});

describe("R4-1 · 加载态必须可见（真实 AIGenerationTab，生成阶段）", () => {
  it("点击瞬间（load pending）列表区有可访问加载文案，不是空白", () => {
    hangRequest(getListMock);
    const wrapper = mountTab(AIGenerationTab);

    const section = wrapper.find(".generation-history-section");
    expect(section.exists(), "加载中列表区块必须存在").toBe(true);

    const loading = wrapper.find('[data-testid="history-loading"]');
    expect(loading.exists(), "加载中必须渲染加载文案块").toBe(true);
    expect(
      loading.text().trim().length,
      "加载文案块必须有非空可访问文本（不能是透明空 div）",
    ).toBeGreaterThan(0);
    expect(loading.text()).toContain("正在加载");

    // 不得提前渲染空态文案
    expect(wrapper.find('[data-testid="history-empty"]').exists()).toBe(false);
  });

  it("切走再切回（卸载后重新挂载）瞬间同样有可见加载文案", () => {
    hangRequest(getListMock);
    // 第一次进入
    const first = mountTab(AIGenerationTab);
    expect(first.find('[data-testid="history-loading"]').exists()).toBe(true);
    // 切走：卸载
    first.unmount();
    // 切回：重新挂载（等价于 tab 二次进入）
    const second = mountTab(AIGenerationTab);
    const loading = second.find('[data-testid="history-loading"]');
    expect(loading.exists(), "二次进入加载中必须渲染加载文案块").toBe(true);
    expect(loading.text()).toContain("正在加载");
    second.unmount();
  });

  it("加载完成后（0 条）回落到空态文案，加载文案消失", async () => {
    getListMock.mockResolvedValue({ items: [], total: 0 });
    const wrapper = mountTab(AIGenerationTab);
    await flushPromises();

    expect(wrapper.find('[data-testid="history-loading"]').exists()).toBe(
      false,
    );
    const empty = wrapper.find('[data-testid="history-empty"]');
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("暂无生成记录");
  });
});

describe("R4-1 · 加载态必须可见（真实 PublishingTab，发布阶段）", () => {
  it("点击瞬间（load pending）列表区有可访问加载文案，不是空白", () => {
    hangRequest(publishListMock);
    getListMock.mockResolvedValue({ items: [], total: 0 });
    const wrapper = mountTab(PublishingTab);

    const section = wrapper.find(".publishing-history-section");
    expect(section.exists(), "加载中列表区块必须存在").toBe(true);

    const loading = wrapper.find('[data-testid="history-loading"]');
    expect(loading.exists(), "加载中必须渲染加载文案块").toBe(true);
    expect(loading.text().trim().length).toBeGreaterThan(0);
    expect(loading.text()).toContain("正在加载");
    expect(wrapper.find('[data-testid="history-empty"]').exists()).toBe(false);
  });

  it("切走再切回（卸载后重新挂载）瞬间同样有可见加载文案", () => {
    hangRequest(publishListMock);
    getListMock.mockResolvedValue({ items: [], total: 0 });
    const first = mountTab(PublishingTab);
    expect(first.find('[data-testid="history-loading"]').exists()).toBe(true);
    first.unmount();
    const second = mountTab(PublishingTab);
    expect(second.find('[data-testid="history-loading"]').text()).toContain(
      "正在加载",
    );
    second.unmount();
  });
});

describe("R4-1 · 列表组件直挂（真实 SkeletonCard，隔离骨架可见性）", () => {
  it("生成列表 loading=true 时加载文案块有非空文本", () => {
    const wrapper = mount(AIGenerationHistoryList, {
      props: {
        items: [],
        total: 0,
        loading: true,
        contentTypeLabel: (v: unknown) => String(v ?? ""),
        contentTypeTagType: () => "info",
      },
      global: { stubs },
    });
    const loading = wrapper.find('[data-testid="history-loading"]');
    expect(loading.exists()).toBe(true);
    expect(loading.text()).toContain("正在加载生成记录");
  });

  it("发布列表 loading=true 时加载文案块有非空文本", () => {
    const wrapper = mount(PublishingHistoryList, {
      props: {
        items: [],
        total: 0,
        loading: true,
        platformName: (v: unknown) => String(v ?? ""),
      },
      global: { stubs },
    });
    const loading = wrapper.find('[data-testid="history-loading"]');
    expect(loading.exists()).toBe(true);
    expect(loading.text()).toContain("正在加载发布记录");
  });
});
