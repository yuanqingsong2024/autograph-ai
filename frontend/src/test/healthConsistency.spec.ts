/**
 * R3 回归：仪表盘顶部「系统状态」与底部「系统健康」必须同源一致
 *
 * 缺陷（R3 卡片）：
 *  顶部 StatsCards 把徽章硬编码成 getStatusClass('normal') + <span>正常</span>，从不读探针；
 *  底部 RecentActivity 读真实 /monitoring/health。于是同一页「顶部正常 vs 底部降级 /
 *  数据库异常 / 对象存储异常」自相矛盾。另外探针把「未启用 MinIO（disabled）」
 *  误报成「异常（unhealthy）」，把「环境未配置」伪装成「服务故障」。
 *
 * 修复口径：
 *  - 顶/底共用 src/utils/healthStatus 的同一套 status→文案/样式 映射与整体判定；
 *  - 四态口径：healthy/degraded/unhealthy/**disabled(未配置)**，disabled≠unhealthy；
 *  - 顶部徽章读真实探针，缺省「未知」（绝不伪造「正常」）。
 *
 * 每条用例都标注「变异防线」：把对应修复点改坏，用例必须转红。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { flushPromises } from "@vue/test-utils";

const { serviceGetMock } = vi.hoisted(() => ({ serviceGetMock: vi.fn() }));

// 只 mock 数据缝：service（useDashboardData → DashboardStatsService 走这里）
vi.mock("@/api/client", () => ({ service: { get: serviceGetMock } }));

import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { __resetDashboardDataForTests, useDashboardData } from "@/views/Dashboard/composables/useDashboardData";
import OverviewTab from "@/views/Dashboard/components/OverviewTab.vue";
import StatsCards from "@/views/Dashboard/components/StatsCards.vue";
import RecentActivity from "@/views/Dashboard/components/RecentActivity.vue";
import { deriveOverallStatus, normalizeServiceStatuses, healthText } from "@/utils/healthStatus";

beforeEach(() => {
  setActivePinia(createPinia());
  vi.clearAllMocks();
  __resetDashboardDataForTests();
});

/* ----------------------------- 数据缝 ----------------------------- */

/** 健康探针响应（真实后端 /monitoring/health 的 services.*.status 形状） */
function stubHealth(status, { database = "healthy", minio = "healthy" } = {}) {
  serviceGetMock.mockImplementation((url: string) => {
    if (url === "/monitoring/health") {
      return Promise.resolve({
        success: true,
        data: { status, timestamp: "2026-12-03T06:00:00", services: { database: { status: database }, minio: { status: minio } }, system: {} },
      });
    }
    if (url.endsWith("/list")) return Promise.resolve({ success: true, data: { items: [], total: 0 } });
    if (url === "/ai-generation/stats") return Promise.resolve({ success: true, data: { total: 0, today: 0, success_rate: 0, totalWords: 0 } });
    if (url === "/publishing/stats") return Promise.resolve({ success: true, data: { total: 0, totalPublished: 0, successRate: 0, platforms: [] } });
    if (url === "/statistics/content") return Promise.resolve({ success: true, data: { basic: {}, quality: { avg_quality: 0, high_quality: 0, medium_quality: 0, low_quality: 0 } } });
    if (url === "/statistics/growth") return Promise.resolve({ success: true, data: { data_collection: { week_count: 0, week_growth: 0 }, content_generation: { week_count: 0, week_growth: 0 }, publishing: { week_count: 0, week_growth: 0 } } });
    return Promise.reject(new Error(`R3 spec: unexpected url ${url}`));
  });
}

/** 把「各服务项状态」直接写进单例（绕过网络，聚焦顶/底一致性） */
function feedHealth(health) {
  const { systemHealth } = useDashboardData();
  Object.assign(systemHealth, health);
}

/* ----------------------------- ① 顶/底结论一致 ----------------------------- */

describe("R3-① 顶部系统状态 与 底部系统健康 同真同假", () => {
  const cases = [
    { name: "全绿", health: { available: true, status: "healthy", database: "healthy", minio: "healthy" }, expectLabel: "正常" },
    { name: "有真实故障⇒降级", health: { available: true, status: "degraded", database: "unhealthy", minio: "healthy" }, expectLabel: "降级" },
    { name: "整体异常", health: { available: true, status: "unhealthy", database: "unhealthy", minio: "unhealthy" }, expectLabel: "异常" },
  ];

  for (const c of cases) {
    it(`${c.name}：顶部与底部显示同一结论「${c.expectLabel}」`, () => {
      feedHealth(c.health);
      const top = mount(StatsCards, { props: { stats: {}, systemHealth: c.health } });
      const bottom = mount(RecentActivity, { props: { activities: [], systemHealth: c.health } });

      const topText = top.text();
      const bottomText = bottom.text();

      // 顶部徽章出现该结论
      expect(topText).toContain(c.expectLabel);
      // 底部「服务状态」出现同一结论
      expect(bottomText).toContain(c.expectLabel);

      // 关键不变量：若为降级/异常，顶部**绝不能**再显示孤立的「正常」徽章
      if (c.expectLabel !== "正常") {
        expect(top.find(".status-badge").text()).not.toBe("正常");
      }
      top.unmount();
      bottom.unmount();
    });
  }

  it("探针不可用：顶/底都显示「未知」，顶部绝不伪造「正常」", () => {
    const health = { available: false, status: "unknown", database: "unknown", minio: "unknown" };
    const top = mount(StatsCards, { props: { stats: {}, systemHealth: health } });
    const bottom = mount(RecentActivity, { props: { activities: [], systemHealth: health } });
    expect(top.find(".status-badge").text()).not.toBe("正常");
    expect(top.text()).toContain("未知");
    expect(bottom.text()).toContain("未知");
    top.unmount();
    bottom.unmount();
  });
});

/* ----------------------------- ② 未配置 ⇒「未配置」而非「异常」 ----------------------------- */

describe("R3-② 未配置项判定为「未配置」而非「异常」", () => {
  it("探针 disabled 的对象存储 ⇒ 显示「未配置」，不显示「异常」", () => {
    const health = { available: true, status: "healthy", database: "healthy", minio: "disabled" };
    const bottom = mount(RecentActivity, { props: { activities: [], systemHealth: health } });
    const text = bottom.text();
    expect(text).toContain("未配置"); // disabled 的真实文案
    expect(text).not.toContain("异常"); // 不得把未配置报成故障
    bottom.unmount();
  });

  it("未配置(disabled)不把整体拖成降级：deriveOverallStatus({db:healthy,minio:disabled})=healthy", () => {
    expect(deriveOverallStatus({ database: "healthy", minio: "disabled" })).toBe("healthy");
    expect(deriveOverallStatus({ database: "healthy", minio: "unknown" })).toBe("healthy");
  });

  it("服务层把探针 disabled 归一为 disabled（不落到 unknown/异常）", async () => {
    stubHealth("healthy", { database: "healthy", minio: "disabled" });
    const { DashboardStatsService } = await import("@/services/dashboard-stats-service");
    const snap = await DashboardStatsService.getSnapshot({ activityLimit: 1, period: "7d" });
    expect(snap.systemHealth.minio).toBe("disabled");
    expect(snap.systemHealth.status).toBe("healthy"); // 未配置不算故障
  });
});

/* ----------------------------- ③ 异常项在两处都体现 ----------------------------- */

describe("R3-③ 异常服务项在顶部与底部都体现", () => {
  it("数据库 unhealthy ⇒ 底部列出「数据库 异常」；顶部徽章显示降级（非正常）", () => {
    const health = { available: true, status: "degraded", database: "unhealthy", minio: "healthy" };
    const top = mount(StatsCards, { props: { stats: {}, systemHealth: health } });
    const bottom = mount(RecentActivity, { props: { activities: [], systemHealth: health } });

    // 底部明确点名异常服务项
    expect(bottom.text()).toContain("异常");
    // 顶部徽章同步降级
    expect(top.find(".status-badge").text()).not.toBe("正常");
    expect(top.text()).toContain("降级");
    top.unmount();
    bottom.unmount();
  });

  it("deriveOverallStatus：任一 unhealthy ⇒ degraded（变异防线）", () => {
    expect(deriveOverallStatus({ database: "unhealthy", minio: "healthy" })).toBe("degraded");
    expect(deriveOverallStatus({ database: "healthy", minio: "unhealthy" })).toBe("degraded");
    expect(deriveOverallStatus({})).toBe("unknown");
  });

  it("normalizeServiceStatuses 只认四态，其余归 unknown", () => {
    const s = normalizeServiceStatuses({ services: { database: { status: "healthy" }, minio: { status: "weird" } } });
    expect(s).toEqual({ database: "healthy", minio: "unknown" });
  });
});

/* ----------------------------- 端到端：真实挂载 OverviewTab ----------------------------- */

describe("R3 端到端：OverviewTab 顶/底一次拉取、结论一致", () => {
  it("降级探针下，同一页不再出现「顶部正常 vs 底部降级」的矛盾", async () => {
    stubHealth("degraded", { database: "unhealthy", minio: "healthy" });
    const wrapper = mount(OverviewTab, {
      global: { stubs: { "v-chart": true, "el-skeleton": true, NextActionsPanel: true, CostMonitor: true } },
    });
    await flushPromises();
    await flushPromises();

    const text = wrapper.text();
    expect(text).toContain("降级");        // 底部服务状态
    expect(text).toContain("异常");        // 底部数据库项
    // 顶部徽章已被降级结论驱动，不再是一块硬编码的「正常」
    expect(wrapper.find(".status-badge").text()).not.toBe("正常");
    wrapper.unmount();
  });
});

/* ----------------------------- 文案回归 ----------------------------- */

describe("R3 文案：healthText 覆盖四态", () => {
  it("disabled→未配置, degraded→降级, unhealthy→异常, 缺省→未知", () => {
    expect(healthText("disabled")).toBe("未配置");
    expect(healthText("degraded")).toBe("降级");
    expect(healthText("unhealthy")).toBe("异常");
    expect(healthText("healthy")).toBe("正常");
    expect(healthText(undefined)).toBe("未知");
    expect(healthText("nonsense")).toBe("未知");
  });
});
