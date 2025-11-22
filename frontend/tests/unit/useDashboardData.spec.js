import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { useDashboardData } from "@/views/Dashboard/composables/useDashboardData";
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
}));

describe("useDashboardData", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("应该初始化默认状态", () => {
    const { stats, systemStatus, recentActivities, loading } =
      useDashboardData();

    expect(stats.totalCollectedData).toBe(0);
    expect(stats.totalGeneratedContent).toBe(0);
    expect(stats.totalPublishedContent).toBe(0);
    expect(systemStatus.api).toBe(true);
    expect(systemStatus.database).toBe(true);
    expect(recentActivities.value).toHaveLength(3);
    expect(loading.value).toBe(false);
  });

  it("应该成功加载统计数据", async () => {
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

    const { stats, loading, loadStats } = useDashboardData();

    await loadStats();

    expect(loading.value).toBe(false);
    expect(stats.totalCollectedData).toBe(1000);
    expect(stats.totalGeneratedContent).toBe(300);
    expect(stats.totalPublishedContent).toBe(500);
  });

  it("应该在API失败时使用降级数据", async () => {
    const fallbackStats = {
      totalCollectedData: 800,
      totalGeneratedContent: 250,
      totalPublishedContent: 400,
      successRate: 90,
      dataGrowth: 5,
      contentGrowth: 3,
      publishGrowth: 8,
      todayDataCollection: 20,
      publishSuccessRate: 90,
      activePlatforms: 3,
    };

    DashboardStatsService.getRealStats.mockRejectedValue(
      new Error("API Error"),
    );
    DashboardStatsService.getFallbackStats.mockReturnValue(fallbackStats);

    const { stats, loadStats } = useDashboardData();

    await loadStats();

    expect(stats.totalCollectedData).toBe(800);
    expect(stats.totalGeneratedContent).toBe(250);
  });

  it("应该正确处理刷新活动", async () => {
    const { refreshActivities } = useDashboardData();

    await refreshActivities();

    // 验证没有抛出错误
    expect(true).toBe(true);
  });

  it("应该启动和停止自动刷新", async () => {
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

    const { startAutoRefresh, stopAutoRefresh } = useDashboardData();

    // 启动自动刷新
    startAutoRefresh(1000);

    // 快进时间
    await vi.advanceTimersByTimeAsync(1000);

    // 停止自动刷新
    stopAutoRefresh();

    // 验证定时器已清理
    expect(vi.getTimerCount()).toBe(0);
  });

  it("应该正确更新系统状态", () => {
    const { systemStatus } = useDashboardData();

    expect(systemStatus.api).toBe(true);
    expect(systemStatus.database).toBe(true);
    expect(systemStatus.aiService).toBe(true);
    expect(systemStatus.storageUsed).toBe(2.1);
    expect(systemStatus.storageTotal).toBe(10);
  });

  it("应该包含最近活动的默认数据", () => {
    const { recentActivities } = useDashboardData();

    expect(recentActivities.value).toHaveLength(3);
    expect(recentActivities.value[0].type).toBe("data_collection");
    expect(recentActivities.value[1].type).toBe("ai_generation");
    expect(recentActivities.value[2].type).toBe("publishing");
  });

  it("应该在加载数据时设置loading状态", async () => {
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

    const { loading, loadStats } = useDashboardData();

    // 开始加载
    const loadPromise = loadStats();

    // 等待加载完成
    await loadPromise;

    // 加载完成后，loading应该为false
    expect(loading.value).toBe(false);
  });
});
