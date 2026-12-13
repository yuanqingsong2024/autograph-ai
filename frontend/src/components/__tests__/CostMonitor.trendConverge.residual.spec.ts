/**
 * N4 · 仪表盘成本趋势「加载中...」必须及时收敛 —— 回归测试
 *
 * 缺陷：三个请求（summary → trend → alerts）串行 await，趋势区挂在同一个 `loading` 上，
 * 必须等 alerts 也回来才收敛 ⇒ 趋势区「加载中...」停留数秒才变「暂无趋势数据」。
 *
 * 修复：三请求并行 + 趋势区用独立 `loadingTrend`，趋势请求落地即收敛。
 *
 * 鉴别力（每条用例都能被变异打红）：
 * - 用例 1：让 trend 先返回、summary 仍挂起 ⇒ 趋势区必须已经收敛（旧串行写法会一直是「加载中...」）
 * - 用例 2：trend 失败也必须收敛到「暂无趋势数据」（不能永远 loading）
 * - 用例 3：有数据时画图，且不再显示「加载中...」
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { shallowMount, flushPromises } from "@vue/test-utils";

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return {
    ...actual,
    ElMessage: {
      error: vi.fn(),
      success: vi.fn(),
      warning: vi.fn(),
      info: vi.fn(),
    },
  };
});

const { getSummary, getTrend, getAlerts } = vi.hoisted(() => ({
  getSummary: vi.fn(),
  getTrend: vi.fn(),
  getAlerts: vi.fn(),
}));

vi.mock("@/api", () => ({
  default: { cost: { getSummary, getTrend, getAlerts } },
}));

import CostMonitor from "@/components/CostMonitor.vue";

/** 可手动 resolve 的 deferred */
function deferred<T = unknown>() {
  let resolve!: (v: T) => void;
  let reject!: (e: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

const mountCost = () =>
  shallowMount(CostMonitor, {
    global: {
      // ⛔ 不能用 el-card: true —— 那会把整张卡的内容（含趋势区）全部丢掉，
      //    断言会假通过。必须透传默认 slot 才能看到趋势区的真实渲染态。
      stubs: {
        "el-card": { template: "<div class='el-card'><slot name='header'/><slot /></div>" },
        VChart: true,
      },
    },
  });

/** 读趋势区的渲染态：'loading' | 'empty' | 'chart' */
function trendState(wrapper: ReturnType<typeof mountCost>): string {
  const html = wrapper.html();
  if (html.includes("加载中...")) return "loading";
  if (html.includes("暂无趋势数据")) return "empty";
  return "chart";
}

beforeEach(() => {
  vi.clearAllMocks();
  getSummary.mockResolvedValue({
    data: { summary: { total_cost: 1, total_calls: 2, average_cost_per_call: 0.5 }, by_service: {} },
  });
  getTrend.mockResolvedValue({ data: { trend: [] } });
  getAlerts.mockResolvedValue({ data: { alerts: [], config: {} } });
});

describe("N4 · 成本趋势加载及时收敛", () => {
  it("趋势请求先返回、其余请求仍挂起 ⇒ 趋势区已收敛为空态（不卡在「加载中...」）", async () => {
    const trend = deferred();
    const summary = deferred();
    const alerts = deferred();
    getTrend.mockReturnValue(trend.promise);
    getSummary.mockReturnValue(summary.promise);
    getAlerts.mockReturnValue(alerts.promise);

    const wrapper = mountCost();
    await flushPromises();
    // 全部未返回 ⇒ 趋势区应在加载中
    expect(trendState(wrapper)).toBe("loading");

    // 只让 trend 返回（空数组）
    trend.resolve({ data: { trend: [] } });
    await flushPromises();

    // 变异：把 loadingTrend 去掉、趋势区继续挂在 `loading` 上（串行 await）⇒
    // 此处仍是 'loading' ⇒ 本条转红（这正是线上「数秒才变空态」的根因）
    expect(trendState(wrapper)).toBe("empty");

    // 收尾，避免悬挂 promise 影响后续用例
    summary.resolve({ data: { summary: {}, by_service: {} } });
    alerts.resolve({ data: { alerts: [], config: {} } });
    await flushPromises();
    wrapper.unmount();
  });

  it("趋势请求失败也必须收敛到空态（不允许永远停在「加载中...」）", async () => {
    const trend = deferred();
    getTrend.mockReturnValue(trend.promise);
    getSummary.mockResolvedValue({ data: { summary: {}, by_service: {} } });
    getAlerts.mockResolvedValue({ data: { alerts: [], config: {} } });

    const wrapper = mountCost();
    await flushPromises();
    expect(trendState(wrapper)).toBe("loading");

    trend.reject(new Error("trend failed"));
    await flushPromises();

    // 变异：finally 里去掉 loadingTrend.value=false ⇒ 永久 loading ⇒ 本条转红
    expect(trendState(wrapper)).not.toBe("loading");
    wrapper.unmount();
  });

  it("趋势有数据时渲染图表，且不再显示「加载中...」", async () => {
    getTrend.mockResolvedValue({
      data: {
        trend: [
          { date: "2026-12-01", cost: 1.2 },
          { date: "2026-12-02", cost: 2.4 },
        ],
      },
    });

    const wrapper = mountCost();
    await flushPromises();

    expect(trendState(wrapper)).toBe("chart");
    wrapper.unmount();
  });

  it("三个请求是并行发出的（不是串行 await）——用调用时机判定", async () => {
    const summary = deferred();
    getSummary.mockReturnValue(summary.promise);
    getTrend.mockResolvedValue({ data: { trend: [] } });
    getAlerts.mockResolvedValue({ data: { alerts: [], config: {} } });

    const wrapper = mountCost();
    await flushPromises();

    // 变异：改回「先 await summary，再调 getTrend」⇒ summary 未 resolve 时 getTrend/getAlerts
    // 根本不会被调用 ⇒ 下面两条断言转红
    expect(getTrend).toHaveBeenCalledTimes(1);
    expect(getAlerts).toHaveBeenCalledTimes(1);

    summary.resolve({ data: { summary: {}, by_service: {} } });
    await flushPromises();
    wrapper.unmount();
  });

  /**
   * 首帧语义：`loadCostData()` 在 onMounted 才调用，而 Vue 首次渲染早于 onMounted。
   *
   * ⛔ 这条必须**不 flush、且把请求挂住**才能捕获首帧——
   *    一旦 flush，onMounted 已经把 loadingTrend 翻成 true，缺陷被掩盖。
   *
   * 变异：把 `const loadingTrend = ref(true)` 改回 `ref(false)` ⇒
   * 首帧命中 `v-else-if="!costTrend.length"` ⇒ 显示「暂无趋势数据」⇒ 本条转红。
   * 那就是「空态 → 加载中 → 空态」的反向闪烁（与 N4 同族缺陷）。
   */
  it("首帧（请求尚未发出）不得先闪「暂无趋势数据」空态", () => {
    // 三个请求全部挂起，永不 resolve：首帧与首帧之后都停在加载态
    getTrend.mockReturnValue(new Promise(() => {}));
    getSummary.mockReturnValue(new Promise(() => {}));
    getAlerts.mockReturnValue(new Promise(() => {}));

    const wrapper = mountCost();
    // ⛔ 不 await / 不 flushPromises：只取同步渲染出来的首帧
    const firstFrame = trendState(wrapper);

    expect(firstFrame).toBe("loading");
    expect(wrapper.html()).not.toContain("暂无趋势数据");

    wrapper.unmount();
  });
});
