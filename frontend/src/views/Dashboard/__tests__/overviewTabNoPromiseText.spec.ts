/**
 * W2 回归：仪表盘概览底部不得渲染 `[object Promise]` 原文。
 *
 * 根因：OverviewTab 用 `defineLazyView`（返回异步 loader 函数，路由专用）
 * 当成组件放进模板 `<CostMonitor />`，Vue 把该函数当函数组件调用后拿到
 * 一个 Promise，序列化成字符串 `[object Promise]`。
 * 修复：改用 `defineLazyComponent`（返回真正的异步组件）。
 *
 * 本用例直接挂载真实 OverviewTab，断言：
 * (a) 任何位置都不出现 `[object Promise]` / `[object Object]`；
 * (b) 概览底部的成本监控区块渲染出真实标题，而非 Promise 原文。
 * 变异测试打红：把 OverviewTab 退回 defineLazyView 即 (a)(b) 全部失败。
 */
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { describe, expect, it, vi, beforeEach } from "vitest";

// ---- 仅 mock 不可避免的缝：路由 / API / NextActions 组合式 ----
vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<Record<string, unknown>>();
  return { ...actual, useRouter: () => ({ push: vi.fn() }) };
});

vi.mock("@/api", () => ({
  default: {
    cost: {
      getSummary: vi.fn().mockResolvedValue({
        data: { summary: {}, by_service: {} },
      }),
      getTrend: vi.fn().mockResolvedValue({ data: { trend: [] } }),
      getAlerts: vi.fn().mockResolvedValue({ data: { alerts: [] } }),
    },
  },
}));

vi.mock("@/composables/useNextActions", () => ({
  useNextActions: () => ({
    loading: { value: false },
    actions: { value: [] },
    loadSignals: vi.fn(),
    navigateToAction: vi.fn(),
  }),
}));

// DashboardStatsService 内部会打接口，直接返回稳定快照
vi.mock("@/services/dashboard-stats-service", () => ({
  DashboardStatsService: {
    getSnapshot: vi.fn().mockResolvedValue({
      stats: {},
      activities: [],
      degraded: false,
    }),
  },
}));

import OverviewTab from "../components/OverviewTab.vue";

const OBJECT_ORIGINAL_TEXT = ["[object Promise]", "[object Object]"];

/**
 * 轮询等待异步组件（CostMonitor）真正渲染完成。
 *
 * 根因链（并发 flaky）：
 *   OverviewTab 用 defineLazyComponent 包 CostMonitor（defineAsyncComponent），
 *   外层再套 <Suspense>。动态 import 的 resolve 在「单文件跑」时远快于固定 sleep，
 *   但 vitest 4 全量并发跑时 CPU 被 78 个文件抢占，chunk 解析 + 模块求值会被推迟，
 *   固定 `setTimeout(50)` 返回时 Suspense 仍停在 fallback 骨架屏 ⇒ 断言读到不到「成本监控」。
 *
 * 修复思路（不削弱断言）：把「赌一次固定 sleep」换成「轮询到组件真正上屏」——
 *   每轮 flushPromises 逼出微任务队列，再让出真实宏任务（setTimeout 0）给
 *   动态 import 的 chunk 求值，直到 wrapper 文本包含目标标记或超时。
 *   超时仍不出现则放行到断言，由既有的 toContain 断言如实报红（不掩盖真实缺陷）。
 *
 * @param wrapper 已 mount 的组件包装器
 * @param marker  标记异步组件已渲染的目标文本
 * @param timeoutMs 总超时（默认 2000ms，覆盖并发下的 chunk 解析抖动）
 */
async function waitForAsyncContent(
  wrapper: ReturnType<typeof mount>,
  marker: string,
  timeoutMs = 2000,
): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    await flushPromises();
    // 让出真实宏任务：动态 import 的 chunk 解析 / 模块求值发生在宏任务里
    await new Promise((r) => setTimeout(r, 0));
    if (wrapper.text().includes(marker)) return;
  }
  // 最后一轮 flush，确保即使刚好在 deadline 前完成的渲染也被冲刷到 DOM
  await flushPromises();
}

describe("W2 · 概览底部不得渲染 [object Promise]", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setActivePinia(createPinia());
  });

  it("挂载真实 OverviewTab，全文不出现 Promise / Object 对象原文", async () => {
    const wrapper = mount(OverviewTab, {
      global: { stubs: { "v-chart": true, "el-skeleton": true } },
    });
    // 轮询等待异步组件（CostMonitor）与 onMounted 异步数据全部 settle
    await waitForAsyncContent(wrapper, "成本监控");

    const text = wrapper.text();
    for (const bad of OBJECT_ORIGINAL_TEXT) {
      expect(text, `页面不应出现对象原文 ${bad}`).not.toContain(bad);
    }
  });

  it("概览底部成本监控区块渲染出真实标题（而非 Promise 原文）", async () => {
    const wrapper = mount(OverviewTab, {
      global: { stubs: { "v-chart": true, "el-skeleton": true } },
    });
    // 轮询等待 CostMonitor 真正渲染出标题，而非赌一次固定 sleep
    await waitForAsyncContent(wrapper, "成本监控");

    const text = wrapper.text();
    // 成本监控卡片的真实标题（若被渲染成 Promise 原文则此断言失败）
    expect(text).toContain("成本监控");
    expect(text).not.toContain("[object Promise]");
  });
});
