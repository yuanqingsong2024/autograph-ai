/**
 * N6 · 仪表盘成本数据加载失败误报闪现 —— 回归测试
 *
 * 验收映射：
 * - 401（认证未就绪/会话过期）⇒ 不弹「加载成本数据失败」toast
 * - 500（真故障）⇒ 仍弹 toast（变异防线：把 catch 改成无条件静默，本用例转红）
 * - 组件卸载后请求返回 ⇒ 不弹 toast（竞态误报）
 *
 * 变异验证：把 CostMonitor catch 里的 ElMessage.error 无条件删掉 ⇒
 * 「500 弹 toast」用例变红；把 isDisposed 守卫去掉 ⇒ 「卸载后返回」用例变红。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { shallowMount, flushPromises } from "@vue/test-utils";

// 必须在 import 组件之前 mock element-plus，拦截 ElMessage
// 只覆盖 ElMessage（拦截 toast），其余 element-plus 组件用真实导出，
// 避免 unplugin 自动导入的 ElIcon/ElSelect 等在 mock 里缺失。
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

// 提升阶段创建 mock 句柄（vi.hoisted 保证先于 vi.mock 工厂执行，
// 否则工厂内引用未初始化的顶层变量会抛 ReferenceError）
const { getSummary, getTrend, getAlerts } = vi.hoisted(() => ({
  getSummary: vi.fn(),
  getTrend: vi.fn(),
  getAlerts: vi.fn(),
}));

// mock api 层（CostMonitor 通过 api.cost.getSummary/getTrend/getAlerts 取数）
vi.mock("@/api", () => ({
  default: {
    cost: { getSummary, getTrend, getAlerts },
  },
}));

import { ElMessage } from "element-plus";
import CostMonitor from "@/components/CostMonitor.vue";

const errorMock = ElMessage.error as unknown as ReturnType<typeof vi.fn>;

// 401「本来就没登录」错误（模拟 client.ts 拦截器 markUnauthenticatedError 的产物）
const makeUnauthenticatedError = () => {
  const err: Record<string, unknown> = new Error("请先登录");
  (err as any).response = { status: 401 };
  (err as any).__authNotAuthenticated = true;
  return err;
};

// 401「会话确实过期」错误（模拟 client.ts markSessionExpiredError 的产物）
const makeSessionExpiredError = () => {
  const err: Record<string, unknown> = new Error("登录状态已过期");
  (err as any).response = { status: 401 };
  (err as any).__authSessionExpired = true;
  return err;
};

const shallowMountCostMonitor = () =>
  shallowMount(CostMonitor, {
    global: {
      stubs: { "el-card": true, VChart: true },
    },
  });

beforeEach(() => {
  vi.clearAllMocks();
  // 默认：trend/alerts 成功返回空，让 getSummary 单独控制成败
  getTrend.mockResolvedValue({ data: { trend: [] } });
  getAlerts.mockResolvedValue({ data: { alerts: [], config: {} } });
});

describe("N6 · CostMonitor 加载成本数据失败误报闪现", () => {
  it("401 认证未就绪（请求没带 token）⇒ 不弹「加载成本数据失败」toast", async () => {
    getSummary.mockRejectedValue(makeUnauthenticatedError());

    const wrapper = shallowMountCostMonitor();
    await flushPromises();

    expect(errorMock).not.toHaveBeenCalledWith("加载成本数据失败");
    wrapper.unmount();
  });

  it("401 会话过期（带了 token）⇒ 不重复弹 toast（横幅由拦截器承载）", async () => {
    getSummary.mockRejectedValue(makeSessionExpiredError());

    const wrapper = shallowMountCostMonitor();
    await flushPromises();

    expect(errorMock).not.toHaveBeenCalledWith("加载成本数据失败");
    wrapper.unmount();
  });

  it("500 真故障 ⇒ 仍弹「加载成本数据失败」toast（不静默吞掉）", async () => {
    getSummary.mockRejectedValue(new Error("Internal Server Error"));

    const wrapper = shallowMountCostMonitor();
    await flushPromises();

    expect(errorMock).toHaveBeenCalledWith("加载成本数据失败");
    wrapper.unmount();
  });

  it("组件卸载后请求返回 ⇒ 不弹 toast（竞态误报）", async () => {
    // 让 getSummary 挂起，等组件卸载后再 resolve
    let resolveSummary!: (v: unknown) => void;
    getSummary.mockReturnValue(
      new Promise((resolve) => {
        resolveSummary = resolve;
      }),
    );

    const wrapper = shallowMountCostMonitor();
    // 不 await：此刻请求仍在飞行中
    wrapper.unmount();
    resolveSummary({ data: { summary: {}, by_service: {} } });
    await flushPromises();

    expect(errorMock).not.toHaveBeenCalledWith("加载成本数据失败");
  });

  it("加载中状态：请求未完成时 loading=true", async () => {
    let resolveSummary!: (v: unknown) => void;
    getSummary.mockReturnValue(
      new Promise((resolve) => {
        resolveSummary = resolve;
      }),
    );

    const wrapper = shallowMountCostMonitor();
    // onMounted 同步触发 loadCostData，请求挂起 ⇒ loading 应为 true
    expect((wrapper.vm as any).loading).toBe(true);

    resolveSummary({ data: { summary: {}, by_service: {} } });
    await flushPromises();
    expect((wrapper.vm as any).loading).toBe(false);
    wrapper.unmount();
  });
});
