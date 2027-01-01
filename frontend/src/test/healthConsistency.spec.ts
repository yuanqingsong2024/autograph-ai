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
 *  - 四态口径：healthy/degraded/unhealthy/**disabled(未启用)**，disabled≠unhealthy；
 *  - 顶部徽章读真实探针，缺省「未知」（绝不伪造「正常」）。
 *  - OBS-3b：disabled 文案由「未配置」改为「未启用」（可选组件的预期状态，非漏配）。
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
import {
  __resetDashboardDataForTests,
  useDashboardData,
} from "@/views/Dashboard/composables/useDashboardData";
import OverviewTab from "@/views/Dashboard/components/OverviewTab.vue";
import StatsCards from "@/views/Dashboard/components/StatsCards.vue";
import RecentActivity from "@/views/Dashboard/components/RecentActivity.vue";
import {
  deriveOverallStatus,
  normalizeServiceStatuses,
  healthText,
} from "@/utils/healthStatus";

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
        data: {
          status,
          timestamp: "2026-12-03T06:00:00",
          services: {
            database: { status: database },
            minio: { status: minio },
          },
          system: {},
        },
      });
    }
    if (url.endsWith("/list"))
      return Promise.resolve({ success: true, data: { items: [], total: 0 } });
    if (url === "/ai-generation/stats")
      return Promise.resolve({
        success: true,
        data: { total: 0, today: 0, success_rate: 0, totalWords: 0 },
      });
    if (url === "/publishing/stats")
      return Promise.resolve({
        success: true,
        data: { total: 0, totalPublished: 0, successRate: 0, platforms: [] },
      });
    if (url === "/statistics/content")
      return Promise.resolve({
        success: true,
        data: {
          basic: {},
          quality: {
            avg_quality: 0,
            high_quality: 0,
            medium_quality: 0,
            low_quality: 0,
          },
        },
      });
    if (url === "/statistics/growth")
      return Promise.resolve({
        success: true,
        data: {
          data_collection: { week_count: 0, week_growth: 0 },
          content_generation: { week_count: 0, week_growth: 0 },
          publishing: { week_count: 0, week_growth: 0 },
        },
      });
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
    {
      name: "全绿",
      health: {
        available: true,
        status: "healthy",
        database: "healthy",
        minio: "healthy",
      },
      expectLabel: "正常",
    },
    {
      name: "有真实故障⇒降级",
      health: {
        available: true,
        status: "degraded",
        database: "unhealthy",
        minio: "healthy",
      },
      expectLabel: "降级",
    },
    {
      name: "整体异常",
      health: {
        available: true,
        status: "unhealthy",
        database: "unhealthy",
        minio: "unhealthy",
      },
      expectLabel: "异常",
    },
  ];

  for (const c of cases) {
    it(`${c.name}：顶部与底部显示同一结论「${c.expectLabel}」`, () => {
      feedHealth(c.health);
      const top = mount(StatsCards, {
        props: { stats: {}, systemHealth: c.health },
      });
      const bottom = mount(RecentActivity, {
        props: { activities: [], systemHealth: c.health },
      });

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
    const health = {
      available: false,
      status: "unknown",
      database: "unknown",
      minio: "unknown",
    };
    const top = mount(StatsCards, {
      props: { stats: {}, systemHealth: health },
    });
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health },
    });
    expect(top.find(".status-badge").text()).not.toBe("正常");
    expect(top.text()).toContain("未知");
    expect(bottom.text()).toContain("未知");
    top.unmount();
    bottom.unmount();
  });
});

/* ----------------------------- ② 未启用 ⇒「未启用」而非「异常」（OBS-3b 措辞） ----------------------------- */

describe("R3-② 未启用项判定为「未启用」而非「异常」，且顶底同源", () => {
  it("探针 disabled 的对象存储 ⇒ 显示「未启用」，不显示「异常」也不显示旧措辞「未配置」", () => {
    const health = {
      available: true,
      status: "healthy",
      database: "healthy",
      minio: "disabled",
    };
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health },
    });
    const text = bottom.text();
    expect(text).toContain("未启用"); // OBS-3b：disabled 的真实文案
    expect(text).not.toContain("异常"); // 不得把未启用报成故障
    expect(text).not.toContain("未配置"); // ⛔ 旧措辞必须彻底下线
    bottom.unmount();
  });

  it("顶底同源：disabled 文案来自同一张表，顶部徽章(总体)与底部逐项互不污染", () => {
    // 顶部徽章渲染的是**总体** status（healthy/degraded/unknown，绝无 disabled）；
    // 底部逐项才可能有 disabled。改共享表 disabled 文案 ⇒ 只影响底部逐项，顶部总体结论不受污染。
    const health = {
      available: true,
      status: "healthy",
      database: "healthy",
      minio: "disabled",
    };
    const top = mount(StatsCards, {
      props: { stats: {}, systemHealth: health },
    });
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health },
    });
    // 底部对象存储行显示「未启用」
    expect(bottom.text()).toContain("未启用");
    // 顶部总体徽章仍为「正常」——不被单个可选组件的未启用污染（R3 红线）
    expect(top.find(".status-badge").text()).toBe("正常");
    // 顶部总体徽章**不出现**「未启用」后缀（PM Q2 裁决）
    expect(top.find(".status-badge").text()).not.toContain("未启用");
    top.unmount();
    bottom.unmount();
  });

  it("底部总体结论在 minio=disabled 下仍为「正常」，不带「未启用」后缀（PM Q2）", () => {
    const health = {
      available: true,
      status: "healthy",
      database: "healthy",
      minio: "disabled",
    };
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health },
    });
    // 「服务状态」行的总体结论仍是「正常」
    expect(bottom.findAll(".status-item")[0].text()).toContain("正常");
    // ⛔ 不允许出现「正常（对象存储未启用）」这类带后缀的总体结论
    expect(bottom.text()).not.toContain("正常（");
    bottom.unmount();
  });

  it("未启用(disabled)不把整体拖成降级：deriveOverallStatus({db:healthy,minio:disabled})=healthy", () => {
    expect(
      deriveOverallStatus({ database: "healthy", minio: "disabled" }),
    ).toBe("healthy");
    expect(deriveOverallStatus({ database: "healthy", minio: "unknown" })).toBe(
      "healthy",
    );
  });

  it("服务层把探针 disabled 归一为 disabled（不落到 unknown/异常）", async () => {
    stubHealth("healthy", { database: "healthy", minio: "disabled" });
    const { DashboardStatsService } =
      await import("@/services/dashboard-stats-service");
    const snap = await DashboardStatsService.getSnapshot({
      activityLimit: 1,
      period: "7d",
    });
    expect(snap.systemHealth.minio).toBe("disabled");
    expect(snap.systemHealth.status).toBe("healthy"); // 未启用不算故障
  });
});

/* ------------- ②-b 明细含「可选」语义（OBS-3 第四轮 PM 候选 2 消歧） ------------- */

describe("OBS-3 对象存储明细含「可选」语义（仅在关闭态解释可选性）", () => {
  it("对象存储未启用 ⇒ 明细显示「未启用（可选）」，状态词仍取自 healthStatus 同源映射", () => {
    const health = {
      available: true,
      status: "healthy",
      database: "healthy",
      minio: "disabled",
    };
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health },
    });
    const text = bottom.text();
    expect(text).toContain("未启用（可选）"); // 明细消歧：未启用 + 可选语义
    expect(text).toContain("未启用"); // 状态词未被替换（仍同源）
    expect(text).not.toContain("异常"); // 不得把未启用报成故障
    bottom.unmount();
  });

  it("已启用(healthy)/异常(unhealthy)/未知(unknown) 不加「（可选）」后缀（不稀释真实读数）", () => {
    for (const minio of ["healthy", "unhealthy", "unknown"]) {
      const health = {
        available: true,
        status: "healthy",
        database: "healthy",
        minio,
      };
      const bottom = mount(RecentActivity, {
        props: { activities: [], systemHealth: health },
      });
      expect(bottom.text()).not.toContain("（可选）");
      bottom.unmount();
    }
  });

  it("「可选」只出现在对象存储明细，总体结论（顶/底）均不带后缀", () => {
    const health = {
      available: true,
      status: "healthy",
      database: "healthy",
      minio: "disabled",
    };
    const top = mount(StatsCards, {
      props: { stats: {}, systemHealth: health },
    });
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health },
    });
    // 总体结论仍为「正常」且无任何后缀（PM 裁决「保持不变」）
    expect(top.find(".status-badge").text()).toBe("正常");
    expect(top.find(".status-badge").text()).not.toContain("（可选）");
    expect(bottom.findAll(".status-item")[0].text()).not.toContain("（可选）");
    // 「可选」语义只由对象存储明细行承载
    const detailRows = bottom
      .findAll(".status-detail")
      .map((d: any) => d.text());
    const optionalRows = detailRows.filter((t: string) =>
      t.includes("（可选）"),
    );
    expect(optionalRows.length).toBe(1);
    expect(optionalRows[0]).toContain("对象存储");
    top.unmount();
    bottom.unmount();
  });
});

/* ----------------------------- ③ 异常项在两处都体现 ----------------------------- */

describe("R3-③ 异常服务项在顶部与底部都体现", () => {
  it("数据库 unhealthy ⇒ 底部列出「数据库 异常」；顶部徽章显示降级（非正常）", () => {
    const health = {
      available: true,
      status: "degraded",
      database: "unhealthy",
      minio: "healthy",
    };
    const top = mount(StatsCards, {
      props: { stats: {}, systemHealth: health },
    });
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health },
    });

    // 底部明确点名异常服务项
    expect(bottom.text()).toContain("异常");
    // 顶部徽章同步降级
    expect(top.find(".status-badge").text()).not.toBe("正常");
    expect(top.text()).toContain("降级");
    top.unmount();
    bottom.unmount();
  });

  it("deriveOverallStatus：任一 unhealthy ⇒ degraded（变异防线）", () => {
    expect(
      deriveOverallStatus({ database: "unhealthy", minio: "healthy" }),
    ).toBe("degraded");
    expect(
      deriveOverallStatus({ database: "healthy", minio: "unhealthy" }),
    ).toBe("degraded");
    expect(deriveOverallStatus({})).toBe("unknown");
  });

  it("normalizeServiceStatuses 只认四态，其余归 unknown", () => {
    const s = normalizeServiceStatuses({
      services: { database: { status: "healthy" }, minio: { status: "weird" } },
    });
    expect(s).toEqual({ database: "healthy", minio: "unknown" });
  });
});

/* ----------------------------- 端到端：真实挂载 OverviewTab ----------------------------- */

describe("R3 端到端：OverviewTab 顶/底一次拉取、结论一致", () => {
  it("降级探针下，同一页不再出现「顶部正常 vs 底部降级」的矛盾", async () => {
    stubHealth("degraded", { database: "unhealthy", minio: "healthy" });
    const wrapper = mount(OverviewTab, {
      global: {
        stubs: {
          "v-chart": true,
          "el-skeleton": true,
          NextActionsPanel: true,
          CostMonitor: true,
        },
      },
    });
    await flushPromises();
    await flushPromises();

    const text = wrapper.text();
    expect(text).toContain("降级"); // 底部服务状态
    expect(text).toContain("异常"); // 底部数据库项
    // 顶部徽章已被降级结论驱动，不再是一块硬编码的「正常」
    expect(wrapper.find(".status-badge").text()).not.toBe("正常");
    wrapper.unmount();
  });
});

/* ----------------------------- OBS-3 加载中间态不闪现结论 ----------------------------- */

describe("OBS-3 加载中间态：探针未就绪时显示骨架屏，不闪现「未知 / —」", () => {
  it("loading=true：底部「系统健康」不出现「未知」「—」「正常」「异常」等结论字样，且渲染骨架占位", () => {
    // 探针尚未返回：systemHealth 仍是空对象（status=undefined），
    // 改动前这里会命中 healthText(undefined)→「未知」+ unitValue(null)→「—」闪现。
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: {}, loading: true },
    });
    const text = bottom.text();

    expect(text).not.toContain("未知"); // 中间态绝不闪「未知」
    expect(text).not.toContain("—"); // 中间态绝不闪「—」占位符
    expect(text).not.toContain("正常"); // 中间态绝不闪看似结论的字样
    expect(text).not.toContain("异常");
    expect(text).not.toContain("降级");

    // 骨架占位已渲染（加载徽章 + 加载列表）
    expect(bottom.find('[data-testid="health-loading-badge"]').exists()).toBe(
      true,
    );
    expect(bottom.find('[data-testid="system-health-loading"]').exists()).toBe(
      true,
    );
    // 真实读数列表此刻不渲染
    expect(bottom.find('[data-testid="system-health-list"]').exists()).toBe(
      false,
    );
    bottom.unmount();
  });

  it("loading=false + 探针不可用：显示「未知」表示故障/不可用（加载态与故障态可分辨）", () => {
    // 探针已返回但失败/不可用 ⇒ 明确渲染「未知」，不得把故障伪装成加载中
    const health = {
      available: false,
      status: "unknown",
      database: "unknown",
      minio: "unknown",
    };
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health, loading: false },
    });
    const text = bottom.text();
    expect(text).toContain("未知"); // 故障态明确报「未知」
    expect(text).toContain("—"); // 数值缺失明确报「—」，不伪造
    // 不再是骨架屏
    expect(bottom.find('[data-testid="health-loading-badge"]').exists()).toBe(
      false,
    );
    expect(bottom.find('[data-testid="system-health-loading"]').exists()).toBe(
      false,
    );
    expect(bottom.find('[data-testid="system-health-list"]').exists()).toBe(
      true,
    );
    bottom.unmount();
  });

  it("loading=true 不影响顶/底结论一致性口径：探针就绪后结论照常渲染（R3 不回退）", () => {
    // 加载结束（loading 翻 false）后，同一份探针读数的结论必须照常渲染
    const health = {
      available: true,
      status: "healthy",
      database: "healthy",
      minio: "healthy",
    };
    const bottom = mount(RecentActivity, {
      props: { activities: [], systemHealth: health, loading: false },
    });
    const text = bottom.text();
    expect(text).toContain("正常"); // 就绪后渲染真实结论
    expect(text).not.toContain("未知");
    expect(bottom.find('[data-testid="system-health-list"]').exists()).toBe(
      true,
    );
    bottom.unmount();
  });
});

/* ----------------------------- OBS-3 端到端：OverviewTab 真实驱动加载态 ----------------------------- */

describe("OBS-3 端到端：OverviewTab 把探针加载态传给底部卡片（变异防线）", () => {
  it("首帧（探针在途）渲染骨架屏且不闪「未知/—」；快照落地后渲染真实读数", async () => {
    // 探针在途：stubHealth 的 promise 尚未 resolve ⇒ loaded=false ⇒ 必须落骨架屏
    stubHealth("degraded", { database: "unhealthy", minio: "healthy" });
    const wrapper = mount(OverviewTab, {
      global: {
        stubs: {
          "v-chart": true,
          "el-skeleton": true,
          NextActionsPanel: true,
          CostMonitor: true,
        },
      },
    });

    // 挂载瞬间（onMounted 的 load 尚未 resolve）：底部「系统健康」卡片必须是骨架屏，
    // 不得闪「未知/—」。⚠️ 只断言底部 .status-card 区域 —— 顶部「系统状态」徽章属 StatsCards/R3，
    // 其加载态不在本卡范围。
    const healthCard = wrapper.find(".status-card");
    const beforeText = healthCard.text();
    expect(wrapper.find('[data-testid="system-health-loading"]').exists()).toBe(
      true,
    );
    expect(wrapper.find('[data-testid="system-health-list"]').exists()).toBe(
      false,
    );
    expect(beforeText).not.toContain("未知");
    expect(beforeText).not.toContain("—");

    // 快照落地：loaded=true ⇒ 骨架屏退场，真实读数登场
    await flushPromises();
    await flushPromises();

    const afterText = wrapper.find(".status-card").text();
    expect(wrapper.find('[data-testid="system-health-loading"]').exists()).toBe(
      false,
    );
    expect(wrapper.find('[data-testid="system-health-list"]').exists()).toBe(
      true,
    );
    expect(afterText).toContain("降级"); // 探针结论照常渲染（R3 不回退）
    expect(afterText).toContain("异常"); // 底部数据库项
    wrapper.unmount();
  });
});

/* ----------------------------- 文案回归 ----------------------------- */

describe("R3 文案：healthText 覆盖四态", () => {
  it("disabled→未启用, degraded→降级, unhealthy→异常, 缺省→未知", () => {
    expect(healthText("disabled")).toBe("未启用");
    expect(healthText("degraded")).toBe("降级");
    expect(healthText("unhealthy")).toBe("异常");
    expect(healthText("healthy")).toBe("正常");
    expect(healthText(undefined)).toBe("未知");
    expect(healthText("nonsense")).toBe("未知");
  });
});
