/**
 * W3 仪表盘四处口径统一 · 回归用例
 *
 * 现象（W3 卡片）：
 *  1) 新账号 autograph-qa-20261129 四处数字互相矛盾：概览卡片 0/0/0、
 *     「数据趋势」两次刷新给出 63/46/39 与 38/28/35（前端 Math.random），
 *     「平台分布」文案 0 个平台却画了 微博/微信/抖音/其他 四段饼图（硬编码），
 *     「深入分析」显示 系统状态 98.5%、活跃 4 个平台（模板写死）。
 *  2) 深入分析三张图表（发布趋势 / 平台占比 / 质量分布）空白且无空态文案。
 *
 * 修复口径：四处共用 useDashboardData 单例 → DashboardStatsService 同一批真实接口；
 * 无数据 ⇒ 0 / 空态文案，不再出现示例数据与随机数。
 *
 * 每条用例都标注「变异防线」：把对应修复点改坏，用例必须转红。
 */
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import { flushPromises } from "@vue/test-utils";

const { serviceGetMock } = vi.hoisted(() => ({ serviceGetMock: vi.fn() }));
const { axiosGetMock } = vi.hoisted(() => ({ axiosGetMock: vi.fn() }));

// 两个数据访问缝都 mock 掉：service（新）与 axios（AnalyticsTab 旧路径，应为 0 次）
vi.mock("@/api/client", () => ({ service: { get: serviceGetMock } }));
vi.mock("axios", () => ({ default: { get: axiosGetMock } }));

import { mount, shallowMount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import {
  existsSync,
  readdirSync,
  readFileSync as fsReadFileSync,
} from "node:fs";
import { resolve } from "node:path";
import {
  __resetDashboardDataForTests,
  useDashboardData,
} from "@/views/Dashboard/composables/useDashboardData";
import ChartsSection from "@/views/Dashboard/components/ChartsSection.vue";
import AnalyticsTab from "@/views/Dashboard/components/AnalyticsTab.vue";
import OverviewTab from "@/views/Dashboard/components/OverviewTab.vue";

/* 注意：ChartsSection 里 useAppStore() 需要 Pinia 活跃实例 */
beforeEach(() => {
  setActivePinia(createPinia());
});

const readFileSync = (relative) =>
  fsReadFileSync(resolve(__dirname, relative), "utf8");

/* ----------------------------- 数据缝 ----------------------------- */

/** 全新账号：所有真实接口都是 0 / 空数组 */
function stubNewAccount() {
  serviceGetMock.mockImplementation((url: string) => {
    const empty = { success: true, data: { items: [], total: 0 } };
    switch (url) {
      case "/data-collection/list":
      case "/ai-generation/list":
      case "/publishing/list":
        return Promise.resolve(empty);
      case "/ai-generation/stats":
        return Promise.resolve({
          success: true,
          data: { total: 0, today: 0, success_rate: 0, totalWords: 0 },
        });
      case "/publishing/stats":
        return Promise.resolve({
          success: true,
          data: {
            total: 0,
            totalPublished: 0,
            successRate: 0,
            platforms: [],
          },
        });
      case "/statistics/content":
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
      case "/statistics/growth":
        return Promise.resolve({
          success: true,
          data: {
            data_collection: { week_count: 0, week_growth: 0 },
            content_generation: { week_count: 0, week_growth: 0 },
            publishing: { week_count: 0, week_growth: 0 },
          },
        });
      case "/monitoring/health":
        return Promise.resolve({
          success: true,
          data: {
            status: "healthy",
            services: {
              database: { status: "healthy" },
              minio: { status: "healthy" },
            },
            system: {
              cpu_percent: 12,
              memory_percent: 34,
              disk_percent: 21,
              disk_free_gb: 88,
            },
          },
        });
      default:
        return Promise.reject(new Error(`W3 spec: unexpected url ${url}`));
    }
  });
}

/** 按 UTC 取日历日（与服务的桶口径一致：utcDateKeys / utcDayStart 都按 UTC 切日） */
function utcDate(offsetDays: number = 0) {
  const now = new Date();
  return new Date(
    Date.UTC(
      now.getUTCFullYear(),
      now.getUTCMonth(),
      now.getUTCDate() + offsetDays,
    ),
  );
}

/** 后端统一格式 `YYYY-MM-DD HH:mm:ss`（UTC naive），与服务 toDate 的解析口径一致 */
function utcTimestamp(offsetDays: number, hhmmss: string) {
  const y = utcDate(offsetDays).getUTCFullYear();
  const m = String(utcDate(offsetDays).getUTCMonth() + 1).padStart(2, "0");
  const d = String(utcDate(offsetDays).getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d} ${hhmmss}`;
}

/** 造数用的「今天 / 昨天」：随运行当天推导，不再写死绝对日期（修日期硬编码漂移） */
const TODAY = utcTimestamp(0, "02:00:00");
const YESTERDAY = utcTimestamp(-1, "02:00:00");

/** 有数据的账号：三处计数 2/2/2、2 个平台、3 天各 1 次发布、质量分布 1/1/0 */
function stubAccountWithData() {
  serviceGetMock.mockImplementation(
    (url: string, config?: { params?: Record<string, unknown> }) => {
      const params = config?.params || {};
      if (url === "/data-collection/list") {
        const isToday = Boolean(params.start_date);
        const items = isToday
          ? [{ id: 1, title: "今天采集", created_at: TODAY }]
          : [
              { id: 1, title: "今天采集", created_at: TODAY },
              { id: 2, title: "昨天采集", created_at: YESTERDAY },
            ];
        return Promise.resolve({
          success: true,
          data: { items, total: isToday ? 1 : 2 },
        });
      }
      if (url === "/ai-generation/list") {
        return Promise.resolve({
          success: true,
          data: {
            items: [
              { id: 1, title: "今天生成", created_at: TODAY },
              { id: 2, title: "昨天生成", created_at: YESTERDAY },
            ],
            total: 2,
          },
        });
      }
      if (url === "/publishing/list") {
        return Promise.resolve({
          success: true,
          data: {
            items: [
              {
                id: 1,
                title: "今天发布1",
                platform: "微博",
                publish_time: utcTimestamp(0, "04:00:00"),
              },
              {
                id: 2,
                title: "今天发布2",
                platform: "微博",
                publish_time: utcTimestamp(0, "05:00:00"),
              },
              {
                id: 3,
                title: "今天发布3",
                platform: "微博",
                publish_time: utcTimestamp(0, "06:00:00"),
              },
              {
                id: 4,
                title: "昨天发布",
                platform: "微信",
                publish_time: utcTimestamp(-1, "04:00:00"),
              },
            ],
            total: 4,
          },
        });
      }
      if (url === "/ai-generation/stats") {
        return Promise.resolve({
          success: true,
          data: { total: 2, today: 1, success_rate: 50, totalWords: 1200 },
        });
      }
      if (url === "/publishing/stats") {
        return Promise.resolve({
          success: true,
          data: {
            total: 2,
            totalPublished: 2,
            successRate: 100,
            platforms: [
              { name: "微博", published: 3 },
              { name: "微信", published: 1 },
            ],
          },
        });
      }
      if (url === "/statistics/content") {
        return Promise.resolve({
          success: true,
          data: {
            basic: { total_content: 2 },
            quality: {
              avg_quality: 72,
              high_quality: 1,
              medium_quality: 1,
              low_quality: 0,
            },
          },
        });
      }
      if (url === "/statistics/growth") {
        return Promise.resolve({
          success: true,
          data: {
            data_collection: { week_count: 2, week_growth: 100 },
            content_generation: { week_count: 2, week_growth: 50 },
            publishing: { week_count: 2, week_growth: 33 },
          },
        });
      }
      if (url === "/monitoring/health") {
        return Promise.resolve({
          success: true,
          data: {
            status: "healthy",
            services: {
              database: { status: "healthy" },
              minio: { status: "healthy" },
            },
            system: {
              cpu_percent: 12,
              memory_percent: 34,
              disk_percent: 21,
              disk_free_gb: 88,
            },
          },
        });
      }
      return Promise.reject(new Error(`W3 spec: unexpected url ${url}`));
    },
  );
}

const GLOBAL_STUBS = {
  "el-card": { template: "<div><slot name='header' /><slot /></div>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-select": { template: "<div><slot /></div>" },
  "el-option": { template: "<div />" },
  "el-radio-group": { template: "<div><slot /></div>" },
  "el-radio-button": { template: "<div><slot /></div>" },
  "el-icon": { template: "<i><slot /></i>" },
  "v-chart": {
    props: ["option"],
    // 把 option 序列化进 DOM，便于断言「画进图里的就是真实数据」
    template:
      "<div class='v-chart' :data-option='JSON.stringify(option)'></div>",
  },
};

describe("W3 · 新账号：概览 / 数据趋势 / 平台分布 / 深入分析 四处口径一致", () => {
  beforeEach(() => {
    serviceGetMock.mockReset();
    axiosGetMock.mockReset();
    stubNewAccount();
  });

  afterEach(() => {
    __resetDashboardDataForTests();
  });

  it("四处共用同一份快照：计数全 0、平台分布空、趋势序列全 0、质量分布全 0", async () => {
    const { DashboardStatsService } =
      await import("@/services/dashboard-stats-service");
    const snapshot = await DashboardStatsService.getSnapshot({ period: "7d" });

    // 概览卡片
    expect(snapshot.stats.totalCollectedData).toBe(0);
    expect(snapshot.stats.totalGeneratedContent).toBe(0);
    expect(snapshot.stats.totalPublishedContent).toBe(0);
    expect(snapshot.stats.successRate).toBe(0);
    expect(snapshot.stats.publishSuccessRate).toBe(0);
    expect(snapshot.stats.todayDataCollection).toBe(0);
    expect(snapshot.stats.todayGeneratedContent).toBe(0);

    // 数据趋势：序列与「今日」都为 0（不得出现 63/46/39 这类随机值）
    expect(snapshot.trend.dates).toHaveLength(7);
    expect(snapshot.trend.collection).toEqual([0, 0, 0, 0, 0, 0, 0]);
    expect(snapshot.trend.generation).toEqual([0, 0, 0, 0, 0, 0, 0]);
    expect(snapshot.trend.publishing).toEqual([0, 0, 0, 0, 0, 0, 0]);

    // 平台分布：空数组 ⇒ 「N 个平台」文案与饼图同源，都为 0
    expect(snapshot.platformDistribution).toEqual([]);
    expect(snapshot.stats.activePlatforms).toBe(
      snapshot.platformDistribution.length,
    );

    // 质量分布：全 0 ⇒ 走空态
    expect(snapshot.qualityDistribution).toEqual({
      high: 0,
      medium: 0,
      low: 0,
      average: 0,
    });
  });

  it("深入分析不再自造数据：系统状态=整体成功率 0.0%，活跃平台=0，且 axios 一次都没调用", async () => {
    const wrapper = shallowMount(AnalyticsTab, {
      global: { stubs: GLOBAL_STUBS },
    });
    await flushPromises();

    const card = wrapper.find('[data-testid="analytics-status-card"]');
    expect(card.exists()).toBe(true);
    expect(card.text()).toContain("0.0%"); // 与概览卡片同一个 stats.successRate
    expect(card.text()).not.toContain("98.5"); // 变异防线：改回写死 98.5% 即转红
    expect(
      wrapper.find('[data-testid="analytics-active-platforms"]').text(),
    ).toContain("0 个平台");
    // 变异防线：把 `stats.activePlatforms || 0` 改回 `|| 4` 即转红
    expect(
      wrapper.find('[data-testid="analytics-active-platforms"]').text(),
    ).not.toContain("4 个平台");

    // 旧的自造数据路径必须彻底断开
    expect(axiosGetMock).not.toHaveBeenCalled();
  });

  it("三张空白图表都有空态文案（发布趋势 / 平台占比 / 质量分布）", async () => {
    const wrapper = shallowMount(AnalyticsTab, {
      global: { stubs: GLOBAL_STUBS },
    });
    await flushPromises();

    expect(
      wrapper.find('[data-testid="analytics-trend-empty"]').text(),
    ).toContain("暂无发布趋势数据");
    expect(
      wrapper.find('[data-testid="analytics-platform-empty"]').text(),
    ).toContain("暂无平台占比数据");
    expect(
      wrapper.find('[data-testid="analytics-quality-empty"]').text(),
    ).toContain("暂无质量分布数据");
    // 空态时不渲染任何图表实例
    expect(wrapper.findAll(".v-chart")).toHaveLength(0);
  });

  it("刷新两次得到完全相同的结果（不得再出现 63/46/39 → 38/28/35）", async () => {
    const { DashboardStatsService } =
      await import("@/services/dashboard-stats-service");

    const first = await DashboardStatsService.getSnapshot({ period: "7d" });
    const second = await DashboardStatsService.getSnapshot({ period: "7d" });

    expect(JSON.stringify(first.trend)).toBe(JSON.stringify(second.trend));
    expect(JSON.stringify(first.platformDistribution)).toBe(
      JSON.stringify(second.platformDistribution),
    );
    expect(JSON.stringify(first.stats)).toBe(JSON.stringify(second.stats));
    // 变异防线：趋势恢复 Math.random，两次快照的 JSON 必然不同，这条会转红。
  });

  it("周期切换后趋势天数随之变化（同一数据源、只是窗口不同）", async () => {
    const { DashboardStatsService } =
      await import("@/services/dashboard-stats-service");

    const week = await DashboardStatsService.getSnapshot({ period: "7d" });
    const month = await DashboardStatsService.getSnapshot({ period: "30d" });
    const quarter = await DashboardStatsService.getSnapshot({ period: "90d" });

    expect(week.trend.dates).toHaveLength(7);
    expect(month.trend.dates).toHaveLength(30);
    expect(quarter.trend.dates).toHaveLength(90);
    expect(month.stats.totalPublishedContent).toBe(
      week.stats.totalPublishedContent,
    );
  });
});

describe("W3 · 有数据时四处取自同一数据源", () => {
  beforeEach(() => {
    serviceGetMock.mockReset();
    axiosGetMock.mockReset();
    stubAccountWithData();
  });

  afterEach(() => {
    __resetDashboardDataForTests();
  });

  it("趋势按日聚合来自真实记录，且与列表 total 同口径", async () => {
    const { DashboardStatsService } =
      await import("@/services/dashboard-stats-service");
    const { stats, trend } = await DashboardStatsService.getSnapshot({
      period: "7d",
    });

    expect(stats.totalCollectedData).toBe(2);
    expect(stats.totalGeneratedContent).toBe(2);
    expect(stats.totalPublishedContent).toBe(4);

    // 发布 3 条（微博 3）落在今天、微信 1 条落在昨天（日期随运行当天推导，不写死）
    const todayKey = trend.dates[trend.dates.length - 1];
    const yesterdayKey = trend.dates[trend.dates.length - 2];
    expect(todayKey).toBe(utcDate(0).toISOString().slice(0, 10));
    expect(yesterdayKey).toBe(utcDate(-1).toISOString().slice(0, 10));
    const idxToday = trend.dates.indexOf(todayKey);
    const idxYesterday = trend.dates.indexOf(yesterdayKey);
    expect(trend.publishing[idxToday]).toBe(3);
    expect(trend.publishing[idxYesterday]).toBe(1);
    expect(trend.totals.publishing).toBe(4);
    // 变异防线：平台分布若仍读 /configs/overview 的 enabled，activePlatforms 会变 0，这条转红
    expect(stats.activePlatforms).toBe(2);
    expect(stats.activePlatforms).toBe(
      await DashboardStatsService.getSnapshot({ period: "7d" }).then(
        (s) => s.platformDistribution.length,
      ),
    );
    expect(stats.totalGeneratedWords).toBe(1200);
    expect(axiosGetMock).not.toHaveBeenCalled();
  });

  it("平台分布文案与饼图共用同一数组（不再出现 0 个平台却有四段饼图）", () => {
    const wrapper = shallowMount(ChartsSection, {
      props: {
        stats: { activePlatforms: 2 },
        trend: {
          dates: [utcDate(0).toISOString().slice(0, 10)],
          collection: [2],
          generation: [2],
          publishing: [4],
          totals: { collection: 2, generation: 2, publishing: 4 },
          truncated: false,
        },
        platformDistribution: [
          { name: "微博", value: 3 },
          { name: "微信", value: 1 },
        ],
        trendPeriod: "7d",
      },
      global: { stubs: GLOBAL_STUBS },
    });

    const badge = wrapper.find('[data-testid="platform-count"]');
    expect(badge.text()).toBe("2 个平台");
    expect(wrapper.find('[data-testid="platform-empty-state"]').exists()).toBe(
      false,
    );

    const pieOption = JSON.parse(
      wrapper
        .find('[data-testid="platform-chart-container"] .v-chart')
        .attributes("data-option"),
    );
    expect(
      pieOption.series[0].data.map((d: { name: string }) => d.name),
    ).toEqual(["微博", "微信"]);
    // 变异防线：恢复硬编码 [35 微博,30 微信,25 抖音,10 其他] 时，抖音会回到饼图，这条转红
    expect(
      pieOption.series[0].data.map((d: { name: string }) => d.name),
    ).not.toContain("抖音");
  });

  it("趋势图画进 chart 的序列就是真实聚合结果（X 轴也来自同一序列的日期键）", () => {
    // 日期由运行当天推导（不写死绝对日期）：昨天 → 今天
    const yesterdayKey = utcDate(-1).toISOString().slice(0, 10);
    const todayKey = utcDate(0).toISOString().slice(0, 10);
    const mmdd = (key: string) => {
      const [, month, day] = key.split("-");
      return `${Number(month)}/${Number(day)}`;
    };
    const trend = {
      dates: [yesterdayKey, todayKey],
      collection: [2, 0],
      generation: [2, 0],
      publishing: [4, 0],
      totals: { collection: 2, generation: 2, publishing: 4 },
      truncated: false,
    };
    const wrapper = shallowMount(ChartsSection, {
      props: {
        stats: {},
        trend,
        platformDistribution: [{ name: "微博", value: 3 }],
        trendPeriod: "7d",
      },
      global: { stubs: GLOBAL_STUBS },
    });

    const option = JSON.parse(
      wrapper
        .find('[data-testid="trend-chart-container"] .v-chart')
        .attributes("data-option"),
    );
    expect(option.xAxis.data).toEqual([mmdd(yesterdayKey), mmdd(todayKey)]);
    expect(option.series[0].data).toEqual([2, 0]);
    expect(option.series[2].data).toEqual([4, 0]);
  });
});

describe("W3 · 空态渲染（无数据 ⇒ 不画图 + 一句文案）", () => {
  beforeEach(() => {
    serviceGetMock.mockReset();
    axiosGetMock.mockReset();
    stubNewAccount();
  });

  afterEach(() => {
    __resetDashboardDataForTests();
  });

  it("ChartsSection：趋势与平台分布都渲染空态，平台计数为 0 个平台", async () => {
    const wrapper = shallowMount(ChartsSection, {
      props: { stats: {}, trendPeriod: "7d" },
      global: { stubs: GLOBAL_STUBS },
    });
    await flushPromises();

    expect(wrapper.find('[data-testid="trend-empty-state"]').text()).toContain(
      "暂无数据趋势数据",
    );
    expect(
      wrapper.find('[data-testid="platform-empty-state"]').text(),
    ).toContain("暂无平台分布数据");
    expect(wrapper.find('[data-testid="platform-count"]').text()).toBe(
      "0 个平台",
    );
    // 变异防线：只要还有任何 v-chart 被渲染，就说明空态没生效
    expect(wrapper.findAll(".v-chart")).toHaveLength(0);
  });
});

describe("W3 · 代码级回归：示例数据与随机数必须从图表链路消失", () => {
  it("图表组件里不再有 Math.random / 硬编码饼图 / 写死的 98.5", () => {
    const charts = readFileSync(
      "../views/Dashboard/components/ChartsSection.vue",
    );
    const analytics = readFileSync(
      "../views/Dashboard/components/AnalyticsTab.vue",
    );

    expect(charts).not.toMatch(/Math\.random/);
    expect(charts).not.toMatch(/value:\s*35/); // 旧硬编码平台饼图
    expect(charts).not.toMatch(/name:\s*"抖音"/);
    expect(analytics).not.toMatch(/98\.5/); // 旧写死的「系统状态 98.5%」
    expect(analytics).not.toMatch(/activePlatforms\s*\|\|\s*4/); // 旧写死的「活跃 4 个平台」
    // 旧的「组件内直连 HTTP」链路：不允许再出现请求调用 / API 配置读取
    expect(analytics).not.toMatch(/\.get\(/);
    expect(analytics).not.toMatch(/apiConfig/);
    expect(analytics).not.toMatch(/Promise\.all\(/);
    expect(analytics).not.toMatch(/onMounted/);
    expect(analytics).not.toMatch(/Math\.random/);
    // 变异防线：任何一处把示例常量 / 本地请求加回来，上面这些断言会转红
  });

  it("随机 mock 服务已被删除（DashboardMockService）", async () => {
    const mockPath = resolve(
      __dirname,
      "../services/dashboard-mock-service.js",
    );
    expect(existsSync(mockPath)).toBe(false);

    // 源码里也不允许再 import 它
    const serviceDir = resolve(__dirname, "../services");
    const files = readdirSync(serviceDir).filter((f: string) =>
      f.endsWith(".js"),
    );
    for (const file of files) {
      const content = fsReadFileSync(resolve(serviceDir, file), "utf8");
      expect(content.includes("DashboardMockService")).toBe(false);
    }
  });
});

describe("W3 · 概览整页集成（同一次挂载里的卡片与图表）", () => {
  const OVERVIEW_STUBS = {
    ...GLOBAL_STUBS,
    NextActionsPanel: { template: "<div class='stub-next-actions' />" },
    CostMonitor: { template: "<div class='stub-cost' />" },
  };

  beforeEach(() => {
    serviceGetMock.mockReset();
    axiosGetMock.mockReset();
    stubNewAccount();
    setActivePinia(createPinia());
  });

  afterEach(() => {
    __resetDashboardDataForTests();
  });

  it("新账号：统计卡片与图表卡片在同一份快照下同时为 0 / 空态", async () => {
    // 用 mount：要验证「卡片数字」与「图表」在同一份快照下一致，不能把子组件 stub 掉
    const wrapper = mount(OverviewTab, {
      global: { stubs: OVERVIEW_STUBS },
    });
    await flushPromises();

    const grid = wrapper.find('[data-testid="stats-grid"]');
    expect(grid.exists()).toBe(true);
    const gridText = grid.text();
    // 概览四卡：新账号真实 0 / 0.0% / 0 个平台
    expect(gridText).toContain("0"); // 三处计数
    expect(gridText).toContain("0.0%"); // 整体成功率
    expect(gridText).toContain("0 个平台"); // 活跃平台数（与平台分布同源）

    // 图表：趋势与平台分布都为空态，且页面上没有画任何曲线/饼图
    expect(wrapper.find('[data-testid="trend-empty-state"]').exists()).toBe(
      true,
    );
    expect(wrapper.find('[data-testid="platform-empty-state"]').exists()).toBe(
      true,
    );
    expect(wrapper.find('[data-testid="platform-count"]').text()).toBe(
      "0 个平台",
    );
    expect(wrapper.findAll(".v-chart")).toHaveLength(0);
    // 旧的两个假数据路径都不允许再出现
    expect(gridText).not.toContain("个平台，已配置 8");
    expect(wrapper.text()).not.toContain("活跃: 4 个平台");
  });

  it("概览与深入分析共用同一个周期源：切换概览周期，深入分析同步（同一单例）", async () => {
    // 只让 7 天窗口有数据：30 天窗口的发布列表为空 ⇒ 改周期后深入分析应转空态
    serviceGetMock.mockImplementation(
      (url: string, config?: { params?: Record<string, unknown> }) => {
        const params = config?.params || {};
        if (url === "/publishing/list" && Number(params.size) === 50) {
          return Promise.resolve({
            success: true,
            data: { items: [], total: 0 },
          });
        }
        return Promise.reject(new Error("not reached"));
      },
    );
    const overview = mount(OverviewTab, {
      global: { stubs: OVERVIEW_STUBS },
    });
    await flushPromises();

    const analytics = shallowMount(AnalyticsTab, {
      global: { stubs: GLOBAL_STUBS },
    });
    await flushPromises();

    // 概览的图表里把周期改成 30 天 → 深入分析读的是同一个 trendPeriod。
    // ChartsSection 用 :model-value + @update:trend-period 上抛，这里直接驱动它的 emit。
    const charts = overview.findComponent(ChartsSection);
    expect(charts.exists()).toBe(true);
    charts.vm.$emit("update:trend-period", "30d");
    await flushPromises();

    // 30 天窗口里没有发布记录 ⇒ 空态；7 天窗口里有 ⇒ 出图。
    expect(
      analytics.find('[data-testid="analytics-trend-empty"]').exists(),
    ).toBe(true);
    expect(analytics.findAll(".v-chart")).toHaveLength(0);

    // 行为断言：周期写入的是同一个单例（深入分析下一帧就跟着变）
    const store = useDashboardData();
    expect(store.trendPeriod.value).toBe("30d");
    // 变异防线：若概览恢复成本地 trendPeriod / 本地 handlePeriodChange，单例仍是 7d，这条转红
  });

  it("概览周期下拉真正绑定单例：ChartsSection 收到的 trendPeriod prop == store.trendPeriod", async () => {
    // 缺陷回归：OverviewTab 模板 :trend-period="trendPeriod" 曾绑定一个未在 script setup
    // 解构的变量 ⇒ prop 恒为 undefined ⇒ ChartsSection 落默认 "7d"，周期标签与数据窗口脱钩。
    // 本用例真正走 OverviewTab 的绑定路径（不 stub ChartsSection），
    // 断言「传给 ChartsSection 的 prop」与「单例 store.trendPeriod」始终相等。
    stubNewAccount();
    const overview = mount(OverviewTab, {
      global: { stubs: OVERVIEW_STUBS },
    });
    await flushPromises();

    const charts = overview.findComponent(ChartsSection);
    expect(charts.exists()).toBe(true);

    const store = useDashboardData();
    // 初始：两者一致（默认 7d）
    expect(charts.props("trendPeriod")).toBe(store.trendPeriod.value);

    // 从图表头部选择器 emit 一次 30 天（真实走 @update:trend-period → setPeriod 的路径）
    charts.vm.$emit("update:trend-period", "30d");
    await flushPromises();

    // 单例已变 30d；若 OverviewTab 解构漏了 trendPeriod，prop 仍是 undefined/默认 7d ⇒ 这条转红
    expect(store.trendPeriod.value).toBe("30d");
    expect(charts.props("trendPeriod")).toBe(store.trendPeriod.value);
    expect(charts.props("trendPeriod")).toBe("30d");

    // 再切回 90d，双向都跟住，排除「只对 30d 生效」的巧合
    charts.vm.$emit("update:trend-period", "90d");
    await flushPromises();
    expect(store.trendPeriod.value).toBe("90d");
    expect(charts.props("trendPeriod")).toBe("90d");
  });
});
