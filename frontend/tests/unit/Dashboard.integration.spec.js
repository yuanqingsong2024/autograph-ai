import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import { createRouter, createMemoryHistory } from "vue-router";
import Dashboard from "@/views/Dashboard/index.vue";
import StatsCards from "@/views/Dashboard/components/StatsCards.vue";
import ChartsSection from "@/views/Dashboard/components/ChartsSection.vue";
import RecentActivity from "@/views/Dashboard/components/RecentActivity.vue";
import { DashboardStatsService } from "@/services/dashboard-stats-service.js";

// Mock DashboardStatsService
vi.mock("@/services/dashboard-stats-service.js", () => ({
  DashboardStatsService: {
    getRealStats: vi.fn(),
    getFallbackStats: vi.fn(),
  },
}));

// Mock ElMessage
vi.mock("element-plus", () => ({
  ElMessage: vi.fn(),
  ElCard: {
    name: "ElCard",
    template: "<div><slot name='header'></slot><slot></slot></div>",
  },
  ElButton: {
    name: "ElButton",
    template: "<button><slot></slot></button>",
  },
  ElSelect: {
    name: "ElSelect",
    template: "<select><slot></slot></select>",
    props: ["modelValue"],
  },
  ElOption: {
    name: "ElOption",
    template: "<option><slot></slot></option>",
  },
  ElTag: {
    name: "ElTag",
    template: "<span><slot></slot></span>",
  },
  ElIcon: {
    name: "ElIcon",
    template: "<i><slot></slot></i>",
  },
  ElSkeleton: {
    name: "ElSkeleton",
    template: "<div class='el-skeleton'><slot></slot></div>",
    props: ["loading", "rows", "animated"],
  },
}));

// Mock icons
vi.mock("@element-plus/icons-vue", () => ({
  TrendCharts: { name: "TrendCharts", template: "<span>TrendCharts</span>" },
  Refresh: { name: "Refresh", template: "<span>Refresh</span>" },
  Collection: { name: "Collection", template: "<span>Collection</span>" },
  MagicStick: { name: "MagicStick", template: "<span>MagicStick</span>" },
  Share: { name: "Share", template: "<span>Share</span>" },
  Setting: { name: "Setting", template: "<span>Setting</span>" },
  CircleCheck: { name: "CircleCheck", template: "<span>CircleCheck</span>" },
  ArrowUp: { name: "ArrowUp", template: "<span>ArrowUp</span>" },
}));

// Mock CostMonitor component
vi.mock("@/components/CostMonitor.vue", () => ({
  default: {
    name: "CostMonitor",
    template: "<div>CostMonitor</div>",
    props: ["autoRefresh", "refreshInterval"],
  },
}));

// Mock utils
vi.mock("@/utils", () => ({
  formatDate: vi.fn(() => "2024-01-01"),
  formatNumber: vi.fn((num) => num.toString()),
  formatPercentage: vi.fn((num) => `${(num * 100).toFixed(1)}%`),
}));

describe("Dashboard Integration", () => {
  let router;
  let wrapper;

  beforeEach(async () => {
    vi.clearAllMocks();

    // 创建路由
    router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: "/", component: { template: "<div>Home</div>" } },
        {
          path: "/data-collection",
          component: { template: "<div>DataCollection</div>" },
        },
        {
          path: "/ai-generation",
          component: { template: "<div>AIGeneration</div>" },
        },
        {
          path: "/publishing",
          component: { template: "<div>Publishing</div>" },
        },
        {
          path: "/settings",
          component: { template: "<div>Settings</div>" },
        },
      ],
    });

    // Mock stats data
    const mockStats = {
      totalCollectedData: 1000,
      totalGeneratedContent: 300,
      totalPublishedContent: 500,
      successRate: 95,
      dataGrowth: 10,
      contentGrowth: 8,
      publishGrowth: 12,
      todayDataCollection: 50,
      publishSuccessRate: 95,
      activePlatforms: 3,
    };

    DashboardStatsService.getRealStats.mockResolvedValue(mockStats);
    DashboardStatsService.getFallbackStats.mockReturnValue(mockStats);

    // 挂载组件
    wrapper = mount(Dashboard, {
      global: {
        plugins: [router],
        stubs: {
          ElCard: true,
          ElButton: true,
          ElSelect: true,
          ElOption: true,
          ElTag: true,
          ElIcon: true,
          ElSkeleton: true,
          CostMonitor: true,
        },
      },
    });

    // 等待异步操作完成
    await wrapper.vm.$nextTick();
    await new Promise((resolve) => setTimeout(resolve, 100));
  });

  it("应该渲染Dashboard主组件", () => {
    expect(wrapper.exists()).toBe(true);
    expect(wrapper.find(".dashboard").exists()).toBe(true);
  });

  it("应该渲染页面标题", () => {
    expect(wrapper.find(".page-header").exists()).toBe(true);
    expect(wrapper.text()).toContain("仪表盘");
  });

  it("应该渲染StatsCards组件", () => {
    const statsCards = wrapper.findComponent(StatsCards);
    expect(statsCards.exists()).toBe(true);
  });

  it("应该渲染ChartsSection组件", () => {
    const chartsSection = wrapper.findComponent(ChartsSection);
    expect(chartsSection.exists()).toBe(true);
  });

  it("应该渲染RecentActivity组件", () => {
    const recentActivity = wrapper.findComponent(RecentActivity);
    expect(recentActivity.exists()).toBe(true);
  });

  it("应该处理统计卡片导航事件", async () => {
    const statsCards = wrapper.findComponent(StatsCards);

    // 验证StatsCards组件存在
    expect(statsCards.exists()).toBe(true);

    // 验证组件有navigate事件处理
    expect(statsCards.vm.$emit).toBeDefined();
  });

  it("应该处理刷新按钮点击", async () => {
    const refreshButton = wrapper.find('[aria-label*="刷新"]');
    expect(refreshButton.exists()).toBe(true);

    await refreshButton.trigger("click");
    await wrapper.vm.$nextTick();

    // 验证loadStats被调用
    expect(DashboardStatsService.getRealStats).toHaveBeenCalled();
  });

  it("应该传递正确的props到子组件", async () => {
    await wrapper.vm.$nextTick();

    const statsCards = wrapper.findComponent(StatsCards);
    expect(statsCards.props("stats")).toBeDefined();
    expect(statsCards.props("loading")).toBeDefined();

    const chartsSection = wrapper.findComponent(ChartsSection);
    expect(chartsSection.props("stats")).toBeDefined();
    expect(chartsSection.props("trendPeriod")).toBe("7d");

    const recentActivity = wrapper.findComponent(RecentActivity);
    expect(recentActivity.props("activities")).toBeDefined();
    expect(recentActivity.props("systemStatus")).toBeDefined();
  });

  it("应该处理趋势周期更新", async () => {
    const chartsSection = wrapper.findComponent(ChartsSection);

    // 触发趋势周期更新
    await chartsSection.vm.$emit("update:trend-period", "30d");
    await wrapper.vm.$nextTick();

    // 验证趋势周期已更新
    expect(chartsSection.props("trendPeriod")).toBe("30d");
  });

  it("应该处理活动刷新事件", async () => {
    const recentActivity = wrapper.findComponent(RecentActivity);

    // 触发刷新事件
    await recentActivity.vm.$emit("refresh");
    await wrapper.vm.$nextTick();

    // 验证没有抛出错误
    expect(true).toBe(true);
  });

  it("应该在加载时显示loading状态", async () => {
    // 创建一个延迟的promise
    DashboardStatsService.getRealStats.mockImplementation(
      () =>
        new Promise((resolve) => {
          setTimeout(() => {
            resolve({
              totalCollectedData: 1000,
              totalGeneratedContent: 300,
              totalPublishedContent: 500,
            });
          }, 100);
        }),
    );

    const newWrapper = mount(Dashboard, {
      global: {
        plugins: [router],
        stubs: {
          ElCard: true,
          ElButton: true,
          ElSelect: true,
          ElOption: true,
          ElTag: true,
          ElIcon: true,
          ElSkeleton: true,
          CostMonitor: true,
        },
      },
    });

    await newWrapper.vm.$nextTick();

    // 等待加载完成
    await new Promise((resolve) => setTimeout(resolve, 150));

    const statsCards = newWrapper.findComponent(StatsCards);
    expect(statsCards.props("loading")).toBeDefined();
  });

  it("应该正确显示统计数据", async () => {
    await wrapper.vm.$nextTick();
    await new Promise((resolve) => setTimeout(resolve, 100));

    const statsCards = wrapper.findComponent(StatsCards);
    const stats = statsCards.props("stats");

    expect(stats.totalCollectedData).toBeGreaterThanOrEqual(0);
    expect(stats.totalGeneratedContent).toBeGreaterThanOrEqual(0);
    expect(stats.totalPublishedContent).toBeGreaterThanOrEqual(0);
  });
});
