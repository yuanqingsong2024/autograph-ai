/**
 * W1 回归用例（Kanban t_b831aa21）
 *
 * 缺陷：创作中心「数据采集 · 高级」按钮跳 /data-collection，但路由表里没有该路由
 * ⇒ 落到 NotFound.vue（404）。
 *
 * 用例设计原则：每条都必须**能证伪**——把修复点改坏（删掉 data-collection 路由），
 * 用例必须转红。用「解析路径 + 变异对照」双层断言，不依赖组件渲染/网络。
 */
import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
// 直接使用真实 router 实例：守卫只在真实导航时才跑，resolve 是纯静态匹配，安全。
import router from "@/router";

/** 读取 frontend 下的源码文件（vitest cwd = frontend） */
const readSource = (relPath: string) =>
  readFileSync(resolve(process.cwd(), relPath), "utf8");

/* ==================================================================== */
describe("W1 · /data-collection 路由已注册（点击「数据采集」不再 404）", () => {
  it("创作中心按钮目标路径 /data-collection 能匹配到真实组件路由（非 NotFound）", () => {
    // 复刻 DataCollectionTab.vue 的 handleGoToFullPage 导航目标
    const resolved = router.resolve({
      path: "/data-collection",
      query: { from: "creation-center" },
    });

    // 落到 NotFound 说明路由未注册（正是本次缺陷的变异形态）
    expect(resolved.name).not.toBe("NotFound");
    expect(resolved.name).toBe("DataCollection");
    // 必须解析到真实渲染组件，而不是 redirect 壳
    expect(resolved.matched.length).toBeGreaterThan(0);
    expect(resolved.matched.at(-1)?.components?.default).toBeDefined();
  });

  it("变异对照：不存在的路径确实会落到 NotFound（证明上一条用例不是空跑）", () => {
    const resolved = router.resolve("/this-route-does-not-exist");
    expect(resolved.name).toBe("NotFound");
  });

  /**
   * ⚠️ 该用例会 `import` 整个 `@/views/DataCollection/index.vue`（其 chunk 约 1MB，
   * 依赖树庞大）。在全量套件的**冷缓存 + 并行**负载下，单次 transform 可超过默认的
   * 5s ⇒ 用例因超时而红，与断言语义无关（单独跑 3/3 通过，耗时 3.4s/3.2s/3.0s）。
   * 这里显式给足超时：断言一字未改，只解决「测模块是否存在」被性能抖动干扰的问题。
   */
  it(
    "数据采集完整页面入口文件存在（恢复被删的 index.vue）",
    { timeout: 30000 },
    async () => {
      const mod = await import("@/views/DataCollection/index.vue");
      // defineLazyView 返回的组件对象必须有 render/setup，说明是可渲染组件
      expect(mod.default).toBeTruthy();
      expect(typeof mod.default).toBe("object");
    },
  );

  it("ReturnToCreationCenter 的 sourcePage 取值全部对应已注册路由（回跳不自洽）", () => {
    // 该组件把这三个值当作「已有页面」处理；路由表必须真的都有，否则回跳 404
    const sourcePages = ["data-collection", "ai-generation", "publishing"];
    for (const page of sourcePages) {
      const resolved = router.resolve(`/${page}`);
      expect(resolved.name, `/${page} 应为已注册路由`).not.toBe("NotFound");
    }
  });

  it("路由以真实组件注册（不是 redirect 壳，保证进入可用页面）", () => {
    const records = router
      .getRoutes()
      .filter((r) => r.name === "DataCollection");
    expect(records.length).toBe(1);
    const rec = records[0];
    // 关键防线：若有人改回当年的 redirect 壳，这里会转红
    expect(rec.redirect).toBeUndefined();
    expect(rec.components?.default).toBeDefined();
  });

  it("浮动工具栏「前往完整设置」用 Settings 页识别的 tab 键（否则落不到数据采集设置区）", () => {
    // Settings/index.vue 的 tabMenuMap 只认 api-config / data-collection-api
    const src = readSource(
      "src/views/DataCollection/components/FloatingToolbar/SettingsPanel.vue",
    );
    expect(src).toContain("/settings?tab=data-collection-api");
    expect(src).not.toContain('/settings?tab=data-collection"');
  });
});
