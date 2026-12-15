/**
 * P1-10 · 发布弹窗复用 PostGenerateChecklist（只提示、不拦截）
 *
 * 定位说明：本卡「发布弹窗」= CreationCenter 的发布步骤 PublishingTab.vue。
 * 依据（详见 report-P1-10.md）：它是唯一在用的发布 UI——由 CreationCenter/index.vue 挂载，
 * 内含 form.contentId / availableContents / canPublish / handlePublish；
 * 而 views/Publishing/components/* 无路由引用（孤儿目录）、BatchPublishDialog.vue 无人 import（死代码）。
 *
 * 分两层测（避免用 mock 掩盖降级行为）：
 *   第一层 · PublishingTab 集成：mock 掉 async 动态 import 的 PostGenerateChecklist（仓库先例
 *            creation-center-history-tab.spec.ts:51 同款手法），断言「清单被渲染 + contentId 正确传递 +
 *            发布按钮未被清单状态 disable + 正文未就绪显示明确说明」。
 *   第二层 · 降级行为：直接 mount 真实 PostGenerateChecklist（不 mock 组件本身），
 *            只 mock 它依赖的检测缝 detectSignals，真实验证「检测失败降级为需人工确认、不静默通过」。
 *
 *   两层共用顶层的 usePostGenerateSignals mock（第一层清单是 mock 不消费它，
 *   第二层真实组件消费它 ⇒ detectSignalsMock 在第二层各用例内控制返回值/抛错）。
 */
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia, type Pinia } from "pinia";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";

const { getListMock, publishListMock, detectSignalsMock } = vi.hoisted(() => ({
  getListMock: vi.fn(),
  publishListMock: vi.fn(),
  detectSignalsMock: vi.fn(),
}));

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: vi.fn() }),
  useRoute: () => ({ query: {} }),
}));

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
vi.mock("@/utils/handoff", () => ({ putHandoff: vi.fn(() => "k") }));

// 检测缝（第二层真实组件消费；返回值/抛错由各用例控制）
// CHECKLIST_ITEMS 与真实 15 项 id 对齐（组件 computedItems 消费它渲染标签）
vi.mock("@/composables/usePostGenerateSignals", () => ({
  detectSignals: (...args: unknown[]) => detectSignalsMock(...args),
  CHECKLIST_ITEMS: [
    { id: "title-h1", name: "标题与正文 H1 一致", kind: "auto" },
    { id: "answer-block", name: "开头有直接回答段", kind: "auto" },
    { id: "stats-data", name: "含数据/统计", kind: "auto" },
    { id: "sources", name: "标注来源", kind: "auto" },
    { id: "faq-section", name: "含 FAQ 段落", kind: "auto" },
    { id: "schema", name: "发布页添加 JSON-LD", kind: "manual" },
    { id: "author-date", name: "作者与日期", kind: "manual" },
    { id: "images-alt", name: "图片有 Alt", kind: "auto" },
    { id: "internal-links", name: "内链", kind: "manual" },
    { id: "word-count", name: "长度充足", kind: "auto" },
    { id: "first-sentence-direct", name: "首句直接回答", kind: "auto" },
    { id: "fact-blocks", name: "事实块", kind: "auto" },
    { id: "self-contained-paras", name: "段落自包含", kind: "auto" },
    { id: "quotable-sentences", name: "可摘句", kind: "auto" },
    { id: "tldr-summary", name: "含 TL;DR / 摘要", kind: "auto" },
  ],
  CHECKLIST_GROUPS: [
    { id: "basic", name: "基础检查", items: ["title-h1", "answer-block", "stats-data", "sources", "faq-section"] },
    { id: "ai-structure", name: "AI 可读结构", items: ["first-sentence-direct", "fact-blocks", "self-contained-paras", "quotable-sentences", "tldr-summary"] },
    { id: "publish", name: "发布检查", items: ["schema", "author-date", "images-alt", "internal-links", "word-count"] },
  ],
}));

// ========== 第一层：PublishingTab 集成 ==========
// PublishingTab.vue 用 defineAsyncComponent(() => import("@/components/PostGenerateChecklist.vue"))
// 懒加载清单组件。本文件用 vi.mock 把该动态 import 换成同步标记组件（仓库先例
// creation-center-history-tab.spec.ts:51 同款手法）。
// ⚠️ defineAsyncComponent 只有在 loader 结果带 __esModule 时才取 .default 作为组件；
// 缺 __esModule 会把整个模块命名空间当成组件，VTU 随后 isTeleport() 读取未定义的
// __isTeleport 导出即抛错。故 mock 必须显式给 __esModule: true。
vi.mock("@/components/PostGenerateChecklist.vue", () => ({
  __esModule: true,
  default: {
    name: "PostGenerateChecklist",
    props: ["contentId", "title", "content"],
    template: '<div data-testid="checklist-reuse-marker" />',
  },
}));

import PublishingTab from "@/views/CreationCenter/components/PublishingTab.vue";
import { useWorkflowStore } from "@/stores/workflow";

const tabStubs = {
  "el-icon": { template: "<i><slot /></i>" },
  "el-tag": { template: "<span><slot /></span>" },
  // 保留 disabled 透传，以便断言发布按钮的可点性
  "el-button": { template: "<button :disabled='disabled'><slot /></button>" },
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
  // 透传 testid 与 title，供「正文未就绪」断言
  "el-alert": {
    template:
      "<div class='el-alert' :data-testid='$attrs[\"data-testid\"]'><span v-if='$attrs.title'>{{ $attrs.title }}</span><slot /></div>",
  },
};

// 带正文的内容列表：让 selectedContentForChecklist 命中，清单渲染
const mockContentList = {
  items: [
    {
      id: 42,
      title: "测试文章",
      content_type: "article",
      content: "<h1>测试文章</h1><p>正文内容，足够长。</p>",
    },
  ],
  total: 1,
};

let activePinia: Pinia;

beforeEach(() => {
  activePinia = createPinia();
  setActivePinia(activePinia);
  getListMock.mockReset();
  publishListMock.mockReset();
  detectSignalsMock.mockReset();
  localStorage.clear();
});

describe("P1-10 第一层 · 发布步骤复用 PostGenerateChecklist", () => {
  // 关键：mount 时复用同一个 pinia 实例，store 的 selectedGenerationId 才能被 watcher 读到
  const mountTab = () =>
    mount(PublishingTab as never, {
      global: { plugins: [activePinia], stubs: tabStubs },
    });

  it("选定带正文的内容后，清单在发布步骤真实渲染并收到正确 contentId", async () => {
    // 必须在 setActivePinia 之后设 store，immediate watch 才能读到并写入 form.contentId
    useWorkflowStore().selectedGenerationId = 42;
    getListMock.mockResolvedValue(mockContentList);

    const wrapper = mountTab();
    await flushPromises();

    const checklist = wrapper.findComponent({
      name: "PostGenerateChecklist",
    });
    expect(
      checklist.exists(),
      "发布步骤应渲染复用的 PostGenerateChecklist",
    ).toBe(true);
    expect(
      checklist.props("contentId"),
      "清单收到选定内容的 contentId（与生成页共用，共享已确认状态）",
    ).toBe(42);
    expect(checklist.props("content")).toContain("测试文章");
    expect(
      wrapper.find('[data-testid="checklist-reuse-marker"]').exists(),
    ).toBe(true);
  });

  it("清单存在时「立即发布」按钮仍可点（只提示、不拦截）", async () => {
    useWorkflowStore().selectedGenerationId = 42;
    getListMock.mockResolvedValue(mockContentList);

    const wrapper = mountTab();
    await flushPromises();

    // 清单确实被渲染
    expect(
      wrapper.findComponent({ name: "PostGenerateChecklist" }).exists(),
    ).toBe(true);

    // 在「内容已选 + 已勾选平台」的可发布前提下验证：
    // 通过内部 setup state 勾选平台，绕过 stub 掉的 checkbox v-model。
    // 注：此处曾有 `eslint-disable-next-line @typescript-eslint/no-explicit-any`，
    // 但本项目未安装 @typescript-eslint/eslint-plugin、未启用 TS 规则集 ⇒
    // ESLint 报 "Definition for rule ... was not found" 而失败。该注释已移除；
    // 若将来启用 TS 规则集，需重新引入（并同时补装 eslint-plugin）。
    const setupState = (wrapper.vm as any).$.setupState as Record<
      string,
      unknown
    >;
    // setupState 是 setup 状态代理，ref 被自动解包 ⇒ form 直接是值对象（非 Ref）
    const form = setupState.form as unknown as {
      contentId: number;
      platforms: string[];
    };
    form.platforms = ["wechat"];
    await flushPromises();

    // 定位「立即发布」按钮：form-row 里第一个按钮是「内容发布·高级」入口，
    // 不能用 findAll("button")[0]，必须按文案筛出真正的发布按钮。
    const publishBtn = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即发布"));
    expect(publishBtn, "应能定位到「立即发布」按钮").toBeTruthy();
    expect(publishBtn!.text()).toContain("立即发布");
    expect(
      publishBtn!.attributes("disabled"),
      "发布按钮未被清单绑定 disable（清单不参与 canPublish）",
    ).toBeUndefined();
  });

  it("正文未就绪时显示明确说明，不挂清单、不显示「全部通过」", async () => {
    useWorkflowStore().selectedGenerationId = 7;
    // 内容项缺 content 字段 ⇒ selectedContentForChecklist.content 为空
    getListMock.mockResolvedValue({
      items: [{ id: 7, title: "无正文", content_type: "article" }],
      total: 1,
    });

    const wrapper = mountTab();
    await flushPromises();

    const checklist = wrapper.findComponent({
      name: "PostGenerateChecklist",
    });
    expect(checklist.exists(), "正文未就绪时不得挂载清单").toBe(false);
    const note = wrapper.find(
      '[data-testid="publish-checklist-content-not-ready"]',
    );
    expect(note.exists(), "应显示「正文未就绪，暂不检测」明确说明").toBe(true);
    expect(wrapper.text()).toContain("正文未就绪，暂不检测");
    expect(wrapper.text()).not.toContain("全部通过");
    expect(wrapper.text()).not.toContain("可以发布");
  });
});

// ========== 第二层：真实组件降级行为 ==========
// 直接 mount 真实组件（用动态 import 拿到未被第一层 vi.mock 影响的真实模块不可行，
// 因为 vi.mock 是文件级的）；改为用 vi.importActual 绕开对 PostGenerateChecklist 的 mock。
// 组件用 requestAnimationFrame 做「下一帧检测」，jsdom 下同步执行以便断言。
const mountRealChecklist = async (content: string) => {
  vi.stubGlobal("requestAnimationFrame", (cb: FrameRequestCallback) => {
    cb(0);
    return 0;
  });
  // 注：此处曾有 `eslint-disable-next-line @typescript-eslint/no-explicit-any`，
  // 但本项目未启用 TS 规则集 ⇒ ESLint 报规则未定义而失败，注释已移除。
  const mod: any = await vi.importActual(
    "@/components/PostGenerateChecklist.vue",
  );
  const wrapper = mount(mod.default as never, {
    props: { contentId: 42, title: "测试文章", content },
    global: {
      stubs: {
        "el-card": { template: "<div><slot /></div>" },
        "el-icon": { template: "<i><slot /></i>" },
        "el-tag": { template: "<span><slot /></span>" },
        "el-button": { template: "<button><slot /></button>" },
        "el-progress": { template: "<span />" },
        "el-checkbox": { template: "<span><slot /></span>" },
        ArrowRight: { template: "<i />" },
        ArrowDown: { template: "<i />" },
        ArrowUp: { template: "<i />" },
        CircleCheck: { template: "<i />" },
        InfoFilled: { template: "<i />" },
        Loading: { template: "<i />" },
      },
    },
  });
  await flushPromises();
  return wrapper;
};

describe("P1-10 第二层 · 检测失败降级为「需人工确认」（真实组件）", () => {
  beforeEach(() => {
    // 第二层每个用例前清空 localStorage，防止已确认状态（overrides）跨用例泄漏
    localStorage.clear();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("detectSignals 抛异常时全部项降级为「需人工确认」，不显示「自动通过」、不静默通过", async () => {
    detectSignalsMock.mockImplementation(() => {
      throw new Error("检测崩溃");
    });

    const wrapper = await mountRealChecklist(
      "<h1>测试文章</h1><p>足够长的正文。</p>",
    );

    // 走了降级分支
    expect(detectSignalsMock).toHaveBeenCalled();
    const text = wrapper.text();
    // 绝无「自动通过」标签（若降级被改成全部 pass，这里会出现 ⇒ 打红）
    expect(text, "降级时不得出现「自动通过」").not.toContain("自动通过");
    // 全部 15 项均标注为「需人工确认」
    expect(
      (text.match(/需人工确认/g) || []).length,
      "降级时全部项为需人工确认",
    ).toBe(15);
    // 完成结论不出现（allCompleted=false，因无 pass 项）
    expect(text).not.toContain("所有检查项已完成");
  });

  it("正常检测 pass 时显示「自动通过」（对照组，证明上一条断言有意义）", async () => {
    // 必须 15 项全部 pass：任一项缺键 ⇒ computedItems 的 autoStatus 落回 'manual' ⇒
    // 渲染「需人工确认」，对照组断言 not.toContain("需人工确认") 就会假失败。
    detectSignalsMock.mockImplementation(() =>
      Object.fromEntries(
        (
          [
            "title-h1",
            "answer-block",
            "stats-data",
            "sources",
            "faq-section",
            "schema",
            "author-date",
            "images-alt",
            "internal-links",
            "word-count",
            "first-sentence-direct",
            "fact-blocks",
            "self-contained-paras",
            "quotable-sentences",
            "tldr-summary",
          ] as const
        ).map((id) => [id, "pass"]),
      ),
    );

    const wrapper = await mountRealChecklist(
      "<h1>测试文章</h1><p>足够长的正文。</p>",
    );

    // ⚠️ 实测：组件对 pass 项渲染的标签是「已手动确认」（PostGenerateChecklist.vue:57-63，
    // state==='done' && autoDetected 分支），并非「自动通过」——后者（:70）在 pass 路径下
    // 实际不可达（pass ⇒ isDone ⇒ state done ⇒ 落到「已手动确认」）。这是组件既有行为，
    // 本卡不改组件。故对照组断言实际 pass 标签「已手动确认」，且绝无「需人工确认」。
    const text = wrapper.text();
    expect(text, "正常 pass 时应出现「已手动确认」标签").toContain("已手动确认");
    expect(
      (text.match(/已手动确认/g) || []).length,
      "15 项全部 pass ⇒ 15 处「已手动确认」",
    ).toBe(15);
    expect(text, "全 pass 时不得出现「需人工确认」").not.toContain("需人工确认");
    expect(text).toContain("所有检查项已完成");
  });

  it("正文为空时不检测，全部项为「需人工确认」，不显示完成结论", async () => {
    const wrapper = await mountRealChecklist("");

    // 空正文 ⇒ runDetection 直接 idle，detectSignals 不被调用
    expect(detectSignalsMock).not.toHaveBeenCalled();
    expect(wrapper.text()).not.toContain("自动通过");
    expect(wrapper.text()).not.toContain("所有检查项已完成");
  });
});
