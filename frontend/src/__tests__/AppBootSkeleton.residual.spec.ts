/**
 * C-M3 · 首屏骨架接线（App.vue）—— 回归测试
 *
 * 为什么需要这一组：route-pending 的纯状态机语义已有用例覆盖，但
 * 「App.vue 是否真的把骨架接上、骨架是否真的在首屏出现」没有用例守。
 * 那是 C-M3「各页首次打开数秒空白」的**实际修复点**：
 * 状态算得再对，模板没接上就仍然是空白。
 *
 * ⛔ route-pending 是模块级单例状态（pending / firstRouteRendered），
 *    在同一个 spec 文件里跨用例共享。若不复位，前一条用例把
 *    firstRouteRendered 翻成 true，后一条「首屏」用例就假失败。
 *    所以每条用例都走 `vi.resetModules()` + 动态 import 拿全新实例。
 *
 * 鉴别力（每条都能被变异打红）：
 * - 用例 1：首屏（待定 + 未渲染过）⇒ #app 里出现骨架，且 router-view 被隐藏
 * - 用例 2：首屏骨架里必须有真实的骨架结构（侧栏/导航条/卡片占位），不是空 div
 * - 用例 3：真实页面渲染过之后 ⇒ 骨架消失、router-view 重新可见（不每次切页闪骨架）
 * - 用例 4：骨架期间 router-view 不得可见（避免两份内容同时可聚焦/可朗读）
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";

// App.vue 在 onMounted 里初始化 store，本组用例只关心模板接线 ⇒ 打桩掉副作用
const { initApp, checkUserStatus } = vi.hoisted(() => ({
  initApp: vi.fn(),
  checkUserStatus: vi.fn(),
}));

vi.mock("@/stores/app", () => ({
  useAppStore: () => ({ initApp }),
}));

vi.mock("@/stores/user", () => ({
  useUserStore: () => ({ checkUserStatus }),
}));

/**
 * 拿一套全新的模块实例（App + route-pending 必须来自**同一次**模块图，
 * 否则 App 拿到的 routePending 和用例操作的 markRoutePending 不是同一个 ref）。
 */
async function freshApp() {
  vi.resetModules();
  const pending = await import("@/utils/route-pending");
  const { default: App } = await import("@/App.vue");
  return { App, pending };
}

const mountApp = (App: unknown) =>
  mount(App as never, {
    global: {
      stubs: {
        "router-view": { template: '<div data-testid="router-view-slot"></div>' },
      },
    },
  });

/** router-view 是否被隐藏（v-show 会保留 DOM，只切 display） */
function routerViewHidden(wrapper: ReturnType<typeof mountApp>): boolean {
  const rv = wrapper.find('[data-testid="router-view-slot"]');
  if (!rv.exists()) return false;
  const el = rv.element as HTMLElement;
  return el.style.display === "none";
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("C-M3 · App.vue 首屏骨架接线", () => {
  it("首屏（导航待定 + 从未渲染过页面）⇒ 渲染骨架，且隐藏 router-view", async () => {
    // 全新模块实例 = 首屏时刻的语义（pending=true / firstRendered=false）
    const { App } = await freshApp();

    const wrapper = mountApp(App);
    await flushPromises();

    // 变异：删掉 App.vue 里的 <AppBootSkeleton v-if="showBootSkeleton" /> ⇒ 本条转红
    expect(wrapper.find('[data-testid="boot-skeleton"]').exists()).toBe(true);
    expect(routerViewHidden(wrapper)).toBe(true);

    wrapper.unmount();
  });

  it("骨架里有真实的布局占位（侧栏 + 导航条 + 内容卡片），不是空壳", async () => {
    const { App } = await freshApp();

    const wrapper = mountApp(App);
    await flushPromises();

    const skeleton = wrapper.find('[data-testid="boot-skeleton"]');
    expect(skeleton.exists()).toBe(true);

    // 变异：把骨架模板内容清空成 <div data-testid="boot-skeleton" /> ⇒ 本条转红
    // （用户会看到一屏纯色，和原来的空白在观感上没区别）
    expect(skeleton.find(".app-boot-skeleton__sidebar").exists()).toBe(true);
    expect(skeleton.find(".app-boot-skeleton__navbar").exists()).toBe(true);
    expect(skeleton.findAll(".app-boot-skeleton__card").length).toBeGreaterThan(0);
    // 可访问性：骨架必须有可朗读的「加载中」语义，否则读屏用户听到的是无声等待
    expect(skeleton.attributes("role")).toBe("status");

    wrapper.unmount();
  });

  it("真实页面渲染过之后 ⇒ 骨架消失、router-view 恢复可见（不每次切页闪骨架）", async () => {
    const { App, pending } = await freshApp();
    pending.markRouteSettled();
    pending.markFirstRendered();

    const wrapper = mountApp(App);
    await flushPromises();

    // 变异：把 showBootSkeleton 改成只看 routePending（去掉 routeFirstRendered）⇒ 本条转红
    expect(wrapper.find('[data-testid="boot-skeleton"]').exists()).toBe(false);
    expect(routerViewHidden(wrapper)).toBe(false);

    // 再次进入待定（切页）：首屏已渲染过 ⇒ 仍不出骨架
    pending.markRoutePending();
    await flushPromises();
    expect(wrapper.find('[data-testid="boot-skeleton"]').exists()).toBe(false);

    wrapper.unmount();
  });

  it("骨架期间 router-view 不可见：不出现两份内容同时可聚焦/可朗读", async () => {
    const { App } = await freshApp();

    const wrapper = mountApp(App);
    await flushPromises();

    expect(wrapper.find('[data-testid="boot-skeleton"]').exists()).toBe(true);
    // 变异：把 v-show 改成直接渲染（去掉 v-show="!showBootSkeleton"）⇒
    // 真实内容与骨架同时可见，本条转红
    expect(routerViewHidden(wrapper)).toBe(true);

    wrapper.unmount();
  });
});
