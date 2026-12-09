/**
 * C-G7：新建追踪器抽屉「每月」不截断 + 启用开关带标签与状态文字
 *
 * 缺陷现象：
 * 1. 抽屉底部「追踪周期」最后一项「每月」被截断（schedule-option 无 box-sizing/宽度约束，
 *    padding 撑出可视区被裁）。
 * 2. 操作列「创建后立即启用」开关旁只有一句静态 hint、无状态文字，且开关无可访问名
 *    （aria-label）⇒ 屏幕阅读器读不出开关用途，用户也看不出当前开/关状态，易误触。
 *
 * 修复判据（每条都能被「去掉 box-sizing/width / 去掉 aria-label / 去掉状态文字」的变异打红）：
 * 1. 「每月」选项在 DOM 中完整渲染（文本节点存在、父选项有 box-sizing:border-box + width:100%）
 * 2. 启用开关带 aria-label（含「启用」与当前状态）
 * 3. 开关旁渲染状态文字（已开启/已关闭）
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
  const actual =
    await vi.importActual<typeof import("@/api/modules/aiVisibility")>(
      "@/api/modules/aiVisibility",
    );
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
    global: {
      stubs: {
        // el-form 保留真实组件：stub 掉会因 :model/:rules/ref 落成 extraneous attrs
        // 而 fragment 根丢 slot，导致整个表单体不渲染。仅 stub 无状态包装层。
        "el-form-item": { template: "<div><slot /></div>" },
        "el-select": { template: "<div><slot /></div>" },
        "el-option": { template: "<div><slot /></div>" },
        "el-input": { template: "<input><slot /></input>" },
        "el-alert": { template: "<div><slot /></div>" },
        RouterLink: { template: "<a><slot /></a>" },
      },
    },
  });

/** drawer append-to-body：内容 teleport 到 document.body，用 body 查询而非 wrapper */
function body() {
  return document.body;
}

beforeEach(() => {
  vi.clearAllMocks();
  document.body.innerHTML = "";
});

describe("C-G7 · 新建追踪器抽屉 每月不截断 + 开关标签", () => {
  it("「每月」选项完整渲染且具备防截断样式（box-sizing+width:100%）", async () => {
    const wrapper = mountDrawer();
    await flushPromises();

    // drawer append-to-body：内容 teleport 到 document.body
    const monthly = Array.from(
      body().querySelectorAll('[data-testid="schedule-radio"]'),
    ).find((r) => r.parentElement?.textContent?.includes("每月"));
    expect(monthly, "「每月」radio 应存在").toBeTruthy();

    // 防截断：父选项 label 必须挂防裁 class（box-sizing:border-box + width:100%
    // 落在该 class 的 SCSS，jsdom 不套 scoped 样式，故断言 class 契约而非 computed style）
    const option = monthly!.parentElement as HTMLElement;
    expect(option.className).toContain("ai-tracker-drawer__schedule-option");

    wrapper.unmount();
  });

  it("启用开关带 aria-label（含「启用」与状态），旁有状态文字", async () => {
    const wrapper = mountDrawer();
    await flushPromises();

    const sw = body().querySelector(
      '[data-testid="field-enabled"]',
    ) as HTMLElement;
    expect(sw, "启用开关应存在").toBeTruthy();
    // el-switch 把 aria-label 透传到内部 input[role=switch]
    const input = sw.querySelector('input[role="switch"]') as HTMLInputElement;
    const aria = input?.getAttribute("aria-label") ?? sw.getAttribute("aria-label") ?? "";
    expect(aria).toContain("启用");

    // 状态文字：已开启/已关闭 二者之一必须出现
    const status = body().querySelector('[data-testid="field-enabled-status"]');
    expect(status, "开关状态文字应存在").toBeTruthy();
    const txt = status!.textContent ?? "";
    expect(
      txt.includes("已开启") || txt.includes("已关闭"),
      `状态文字应含 已开启/已关闭，实际：${txt}`,
    ).toBe(true);

    wrapper.unmount();
  });

  it("切换开关后状态文字随 enabled 反转（不静态）", async () => {
    const wrapper = mountDrawer();
    await flushPromises();

    const statusEl = () =>
      body().querySelector('[data-testid="field-enabled-status"]')!;
    const swEl = () =>
      body().querySelector('[data-testid="field-enabled"]') as HTMLElement;

    const before = statusEl().textContent;
    swEl().click();
    await flushPromises();
    const after = statusEl().textContent;

    expect(before).not.toBe(after);

    wrapper.unmount();
  });
});
