/**
 * useSettingsData Composable Unit Tests
 *
 * Tests for the settings data management composable
 * Validates: Requirements 13.2, 13.4
 */

import { describe, it, expect, beforeEach, vi } from "vitest";
import { useSettingsData } from "@/views/Settings/composables/useSettingsData";

// Mock API service
vi.mock("@/api", () => ({
  service: {
    get: vi.fn(),
  },
}));

describe("useSettingsData", () => {
  let mockService;

  beforeEach(async () => {
    // Reset mocks
    vi.clearAllMocks();

    // Get mock service
    const api = await import("@/api");
    mockService = api.service;
  });

  it("应该初始化默认状态", () => {
    const { overviewData, loading } = useSettingsData();

    expect(overviewData).toBeDefined();
    expect(overviewData.ai_models).toBeDefined();
    expect(overviewData.platforms).toBeDefined();
    expect(loading.value).toBe(false);
  });

  it("应该正确初始化概览数据结构", () => {
    const { overviewData } = useSettingsData();

    expect(overviewData.ai_models.total).toBe(0);
    expect(overviewData.ai_models.enabled).toBe(0);
    expect(overviewData.platforms.total).toBe(8);
    expect(overviewData.platforms.configured).toBe(0);
    expect(overviewData.platforms.enabled).toBe(0);
  });

  it("应该成功加载概览数据", async () => {
    const mockData = {
      ai_models: { total: 5, enabled: 3 },
      platforms: { total: 8, configured: 6, enabled: 4 },
    };

    mockService.get.mockResolvedValueOnce({
      success: true,
      data: mockData,
    });

    const { overviewData, loadOverviewData, loading } = useSettingsData();

    await loadOverviewData();

    expect(mockService.get).toHaveBeenCalledWith("/api/configs/overview");
    expect(overviewData.ai_models.total).toBe(5);
    expect(overviewData.ai_models.enabled).toBe(3);
    expect(overviewData.platforms.configured).toBe(6);
    expect(overviewData.platforms.enabled).toBe(4);
    expect(loading.value).toBe(false);
  });

  it("应该在加载时设置loading状态", async () => {
    mockService.get.mockImplementation(() => {
      return new Promise((resolve) => {
        setTimeout(() => {
          resolve({
            success: true,
            data: {
              ai_models: { total: 0, enabled: 0 },
              platforms: { total: 8, configured: 0, enabled: 0 },
            },
          });
        }, 100);
      });
    });

    const { loadOverviewData, loading } = useSettingsData();

    const loadPromise = loadOverviewData();

    // Loading should be true during the request
    expect(loading.value).toBe(true);

    await loadPromise;

    // Loading should be false after completion
    expect(loading.value).toBe(false);
  });

  it("应该处理加载失败的情况", async () => {
    const consoleErrorSpy = vi
      .spyOn(console, "error")
      .mockImplementation(() => {});

    mockService.get.mockRejectedValueOnce(new Error("Network error"));

    const { loadOverviewData, loading } = useSettingsData();

    await loadOverviewData();

    expect(consoleErrorSpy).toHaveBeenCalled();
    expect(loading.value).toBe(false);

    consoleErrorSpy.mockRestore();
  });

  it("应该在加载失败后保持原有数据", async () => {
    const consoleErrorSpy = vi
      .spyOn(console, "error")
      .mockImplementation(() => {});

    mockService.get.mockRejectedValueOnce(new Error("Network error"));

    const { overviewData, loadOverviewData } = useSettingsData();

    const initialAITotal = overviewData.ai_models.total;
    const initialPlatformsTotal = overviewData.platforms.total;

    await loadOverviewData();

    expect(overviewData.ai_models.total).toBe(initialAITotal);
    expect(overviewData.platforms.total).toBe(initialPlatformsTotal);

    consoleErrorSpy.mockRestore();
  });

  it("应该正确处理响应式更新", async () => {
    const mockData = {
      ai_models: { total: 3, enabled: 2 },
      platforms: { total: 8, configured: 5, enabled: 3 },
    };

    mockService.get.mockResolvedValueOnce({
      success: true,
      data: mockData,
    });

    const { overviewData, loadOverviewData } = useSettingsData();

    // Initial state
    expect(overviewData.ai_models.total).toBe(0);

    await loadOverviewData();

    // Updated state
    expect(overviewData.ai_models.total).toBe(3);
    expect(overviewData.ai_models.enabled).toBe(2);
  });

  it("应该通过refreshData方法刷新数据", async () => {
    const mockData = {
      ai_models: { total: 4, enabled: 2 },
      platforms: { total: 8, configured: 4, enabled: 2 },
    };

    mockService.get.mockResolvedValue({
      success: true,
      data: mockData,
    });

    const { overviewData, refreshData } = useSettingsData();

    await refreshData();

    expect(mockService.get).toHaveBeenCalledWith("/api/configs/overview");
    expect(overviewData.ai_models.total).toBe(4);
  });

  it("应该处理空响应数据", async () => {
    mockService.get.mockResolvedValueOnce({
      success: false,
      data: null,
    });

    const { overviewData, loadOverviewData } = useSettingsData();

    const initialData = { ...overviewData };

    await loadOverviewData();

    // Data should remain unchanged
    expect(overviewData.ai_models.total).toBe(initialData.ai_models.total);
  });

  it("应该正确更新部分数据", async () => {
    const mockData = {
      ai_models: { total: 10, enabled: 5 },
      // platforms data is missing
    };

    mockService.get.mockResolvedValueOnce({
      success: true,
      data: mockData,
    });

    const { overviewData, loadOverviewData } = useSettingsData();

    const initialPlatformsTotal = overviewData.platforms.total;

    await loadOverviewData();

    expect(overviewData.ai_models.total).toBe(10);
    expect(overviewData.platforms.total).toBe(initialPlatformsTotal);
  });
});
