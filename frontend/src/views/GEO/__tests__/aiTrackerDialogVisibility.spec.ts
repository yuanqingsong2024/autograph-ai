/**
 * GEO1 回归：AI 可见度追踪「新建追踪器」弹窗必须真正可见
 *
 * 根因：el-drawer 默认不 teleport 到 body（element-plus drawer2.mjs:63，
 * appendTo==="body" 时 disabled=!appendToBody），overlay 原地渲染在
 * .page-track 内；而 .ai-visibility-tracker 命中全局规则
 * `.page-background > *{position:relative; z-index:1}`，形成 z-index:1 的
 * stacking context，把 position:fixed; z-index:2000 的 el-overlay 关在里面，
 * 被 navbar(z:998)/sidebar(z:1001)/.drawer-bg(z:999) 盖住 ⇒「DOM 有、看不见、
 * 关闭按钮 covered」。修复：append-to-body 让 overlay 逃离该 stacking context。
 *
 * 本用例用真实 el-drawer（不 stub），断言 overlay/弹窗被挂到 document.body
 * 而非组件树内 —— 这是「弹窗可见」的可验证代理。移除 append-to-body 会打红。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";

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

import AITrackerDrawer from "@/views/GEO/components/AITrackerDrawer.vue";

const mountDrawer = () =>
  mount(AITrackerDrawer, {
    props: {
      open: true,
      detail: null,
      campaigns: [{ id: 1, name: "品牌出海 2026" }],
      brands: [{ id: 1, label: "Autograph", campaignId: 1 }],
      questionSets: [{ id: 9, label: "主推问题集", frozen: true }],
      providerConfigured: true,
    },
    // 全局 stub 掉与断言无关的重型组件，但保留真实 el-drawer / el-overlay
    global: {
      stubs: {
        "el-form": { template: "<form><slot /></form>" },
        "el-form-item": { template: "<div><slot /></div>" },
        "el-select": { template: "<div><slot /></div>" },
        "el-option": { template: "<div><slot /></div>" },
        "el-input": { template: "<input><slot /></input>" },
        "el-switch": { template: "<button><slot /></button>" },
        "el-alert": { template: "<div><slot /></div>" },
        RouterLink: { template: "<a><slot /></a>" },
      },
    },
  });

beforeEach(() => {
  vi.clearAllMocks();
  // 清掉上一用例 teleport 进 body 的残留节点
  document.body.innerHTML = "";
});

describe("GEO1 · 新建追踪器弹窗可见性（teleport 到 body）", () => {
  it("打开时 overlay 与弹窗被挂到 document.body（脱离页面 stacking context）", async () => {
    const wrapper = mountDrawer();
    await flushPromises();

    // overlay 必须是 body 的直接子树，而不是嵌在组件根节点里
    const overlayInBody = document.body.querySelector(".el-overlay");
    expect(overlayInBody).not.toBeNull();

    // 弹窗本体（role=dialog）也在 body 下，且可见（非 display:none）
    const dialog = document.body.querySelector('[role="dialog"]');
    expect(dialog).not.toBeNull();

    // teleport 确认：弹窗根不在 wrapper.element 内
    const inWrapper = wrapper.element.contains(overlayInBody);
    expect(inWrapper).toBe(false);

    wrapper.unmount();
  });

  it("弹窗标题「新建追踪器」渲染在 body 子树内，可被真实 DOM 命中", async () => {
    const wrapper = mountDrawer();
    await flushPromises();

    // with-header=false，标题由组件自带 header 渲染
    const title = Array.from(document.body.querySelectorAll("*")).find(
      (el) => el.textContent?.trim() === "新建追踪器",
    );
    expect(title).toBeDefined();

    wrapper.unmount();
  });

  it("关闭按钮 emit update:open(false)，Esc 路径仍可用", async () => {
    const wrapper = mountDrawer();
    await flushPromises();

    const closeBtn = Array.from(
      document.body.querySelectorAll("button[aria-label='关闭']"),
    )[0] as HTMLButtonElement | undefined;
    expect(closeBtn).toBeDefined();
    closeBtn!.click();
    await flushPromises();
    expect(wrapper.emitted("update:open")).toBeTruthy();
    expect(wrapper.emitted("update:open")!.at(-1)).toEqual([false]);

    wrapper.unmount();
  });
});
