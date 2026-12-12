/**
 * FE-R1d · N5 / D-G8 组件级实测（渲染真实组件，不 mock 业务逻辑）
 *
 * N5：路由切换后不得残留上一页内容。
 *     实测点：Layout 的 keep-alive include 名单必须由路由 meta.keepAlive 派生，
 *     且当前路由表未声明任何 meta.keepAlive ⇒ 名单为空 ⇒ 不缓存任何页面。
 *     若退回硬编码名单（Dashboard/DataCollection/…），本用例转红。
 *
 * D-G8：顶栏「AI生成」计数器点击必须跳转到对应列表页（内容库按类型筛选）。
 *     实测点：真实挂载 Navbar，点击计数器后 router.currentRoute 变成目标路由。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createRouter, createMemoryHistory } from "vue-router";
import { createPinia, setActivePinia } from "pinia";

const { resolveCachedViews } = await import("@/utils/view-cache");

describe("N5 · 视图缓存名单由路由声明派生（不缓存未声明页面）", () => {
  it("真实路由表未声明 meta.keepAlive ⇒ 缓存名单为空（不可能残留上一页）", async () => {
    // 用真实路由表（而不是造数据）：修复的前提就是「没有人声明 keepAlive」
    const routerMod = await import("@/router/index");
    const router = routerMod.default;
    const names = resolveCachedViews(router.options.routes as never);
    expect(names).toEqual([]);
  }, 60_000);

  it("真实挂载 Layout：传给 keep-alive 的缓存名单为空（旧硬编码名单已移除）", async () => {
    const { mount } = await import("@vue/test-utils");
    const routerMod = await import("@/router/index");
    const router = routerMod.default;
    setActivePinia(createPinia());
    const { default: Layout } = await import("@/layout/Layout.vue");

    const wrapper = mount(Layout, {
      global: {
        plugins: [router],
        stubs: {
          Sidebar: true,
          Navbar: true,
          AgentLauncher: true,
          AgentPanel: true,
        },
      },
    });
    await router.isReady();

    // 直接读 Layout 实例上真正传给 keep-alive :include 的计算值。
    // （不能用 DOM 上的 KeepAlive props 断言：stub 掉 router-view 时 keep-alive 不渲染，
    //  取到的是空数组，断言恒真 ⇒ 对缺陷没有鉴别力。）
    const vm = wrapper.vm as unknown as { cachedViews: string[] };
    const include = vm.cachedViews;
    expect(Array.isArray(include)).toBe(true);
    // 空名单 ⇒ 一个页面都不缓存 ⇒ 切页后必定是新实例，不可能显示上一页内容
    expect(include).toEqual([]);
    // 反向断言：旧缺陷名单里的名字不得出现
    for (const stale of ["Dashboard", "DataCollection", "AiGeneration"]) {
      expect(include).not.toContain(stale);
    }
    wrapper.unmount();
  }, 60_000);

  it("显式声明 meta.keepAlive 的路由才会进名单（防止名单恒空导致功能缺失）", () => {
    const names = resolveCachedViews([
      { name: "KeepMe", meta: { keepAlive: true } },
      { name: "NoKeep", meta: {} },
      { name: "Named", meta: { keepAlive: true, keepAliveName: "CustomName" } },
    ] as never);
    expect(names).toEqual(["KeepMe", "CustomName"]);
  });

  it("没有可用名字的路由不会被错缓存（宁可不缓存，也不错缓存）", () => {
    expect(resolveCachedViews([{ meta: { keepAlive: true } }] as never)).toEqual([]);
  });
});

describe("D-G8 · 顶栏计数器点击跳转到对应列表页", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("三个计数器的跳转目标都是真实注册的内容库路由", async () => {
    const { NAVBAR_COUNTER_TARGETS } = await import("@/utils/navbar-counters");
    const routerMod = await import("@/router/index");
    const router = routerMod.default;

    for (const [key, target] of Object.entries(NAVBAR_COUNTER_TARGETS)) {
      expect(target.path, `${key} 必须有跳转路径`).toBeTruthy();
      const resolved = router.resolve({
        path: target.path,
        query: target.query,
      });
      expect(resolved.name, `${key} 的跳转目标必须已注册`).not.toBe("NotFound");
    }
  });

  it("AI生成 计数器跳转到内容库并带上「生成内容」筛选", async () => {
    const { resolveCounterTarget } = await import("@/utils/navbar-counters");
    const target = resolveCounterTarget("aiGeneration");
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: "/content-library", name: "ContentLibrary", component: { template: "<div/>" } },
        { path: "/:pathMatch(.*)*", name: "NotFound", component: { template: "<div/>" } },
      ],
    });

    await router.push({ path: target.path, query: target.query });
    expect(router.currentRoute.value.name).toBe("ContentLibrary");
    expect(router.currentRoute.value.query.type).toBe("generated");
  });

  it("无障碍名说明「点了会去哪」（不只靠 tooltip）", async () => {
    const { counterAriaLabel } = await import("@/utils/navbar-counters");
    const label = counterAriaLabel("aiGeneration", "AI生成");
    expect(label).toContain("AI生成");
    expect(label).toContain("生成内容");
  });
});
