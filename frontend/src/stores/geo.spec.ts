import { beforeEach, describe, expect, it, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import api from "@/api";
import { useGeoStore } from "@/stores/geo";

// Mock API
vi.mock("@/api", () => ({
  default: {
    geo: {
      getPlatforms: vi.fn(),
      analyze: vi.fn(),
      compare: vi.fn(),
      generatePdfReport: vi.fn(),
      getDetailedReport: vi.fn(),
      getReportTemplate: vi.fn(),
      listMonitoredBrands: vi.fn(),
      getBrandMentions: vi.fn(),
      getBrandStats: vi.fn(),
      addBrandMention: vi.fn(),
      deleteBrandMention: vi.fn(),
    },
  },
}));

const mockGeoApi = (api as any).geo;

describe("GEO Store", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  describe("fetchPlatforms", () => {
    it("should fetch platforms and cache them", async () => {
      const mockPlatforms = [
        { id: "doubao", name: "豆包", category: "国内", tier: "essential" },
        { id: "chatgpt", name: "ChatGPT", category: "国际", tier: "essential" },
      ];
      mockGeoApi.getPlatforms.mockResolvedValue({
        success: true,
        data: { platforms: mockPlatforms },
      });

      const store = useGeoStore();
      await store.fetchPlatforms();

      expect(store.platforms).toEqual(mockPlatforms);
      expect(store.domesticPlatforms).toHaveLength(1);
      expect(store.internationalPlatforms).toHaveLength(1);
      expect(store.essentialPlatforms).toHaveLength(2);
    });

    it("should use cached platforms on second call", async () => {
      mockGeoApi.getPlatforms.mockResolvedValue({
        success: true,
        data: {
          platforms: [
            { id: "doubao", name: "豆包", category: "国内", tier: "essential" },
          ],
        },
      });

      const store = useGeoStore();
      await store.fetchPlatforms();
      await store.fetchPlatforms(); // Second call should use cache

      expect(mockGeoApi.getPlatforms).toHaveBeenCalledTimes(1);
    });

    it("should use default platforms on API failure", async () => {
      mockGeoApi.getPlatforms.mockRejectedValue(new Error("API Error"));

      const store = useGeoStore();
      await store.fetchPlatforms();

      expect(store.platforms.length).toBeGreaterThan(0);
      expect(store.platforms[0].id).toBe("doubao");
    });
  });

  describe("runAnalyze", () => {
    it("should analyze content successfully", async () => {
      const mockResult = {
        score: 85,
        fit_level: "high",
        suggestions: ["增加结构化数据", "添加引用来源"],
      };
      mockGeoApi.analyze.mockResolvedValue({
        success: true,
        data: mockResult,
      });

      const store = useGeoStore();
      const result = await store.runAnalyze({
        content: "测试内容",
        title: "测试标题",
        platform: "chatgpt",
        content_type: "article",
      });

      expect(result).toBe(true);
      expect(store.analyzeResult).toEqual(mockResult);
    });

    it("should reject empty content", async () => {
      const store = useGeoStore();
      const result = await store.runAnalyze({ content: "" });

      expect(result).toBe(false);
    });
  });

  describe("runCompare", () => {
    it("should compare content across multiple platforms", async () => {
      const mockResults = [
        { platform: "chatgpt", name: "ChatGPT", score: 85, grade: "A", fit: "high" },
        { platform: "claude", name: "Claude", score: 78, grade: "B", fit: "medium" },
      ];
      mockGeoApi.compare.mockResolvedValue({
        success: true,
        data: { results: mockResults, summary: "总体评分较高" },
      });

      const store = useGeoStore();
      const result = await store.runCompare("测试内容", ["chatgpt", "claude"]);

      expect(result).toBe(true);
      expect(store.compareResults).toEqual(mockResults);
    });

    it("should reject empty content", async () => {
      const store = useGeoStore();
      const result = await store.runCompare("", ["chatgpt"]);

      expect(result).toBe(false);
    });

    it("should reject when no platform selected", async () => {
      const store = useGeoStore();
      const result = await store.runCompare("测试内容", []);

      expect(result).toBe(false);
    });
  });

  describe("togglePlatform", () => {
    it("should add platform when not selected", () => {
      const store = useGeoStore();
      store.selectedPlatforms = ["chatgpt"];

      store.togglePlatform("claude");

      expect(store.selectedPlatforms).toContain("claude");
      expect(store.selectedPlatforms).toHaveLength(2);
    });

    it("should remove platform when already selected", () => {
      const store = useGeoStore();
      store.selectedPlatforms = ["chatgpt", "claude"];

      store.togglePlatform("chatgpt");

      expect(store.selectedPlatforms).not.toContain("chatgpt");
      expect(store.selectedPlatforms).toHaveLength(1);
    });
  });

  describe("resetResult", () => {
    it("should reset analyze and compare results", () => {
      const store = useGeoStore();
      store.analyzeResult = { score: 80 };
      store.compareResults = [{ platform: "chatgpt", score: 85 }];
      store.error = "some error";

      store.resetResult();

      expect(store.analyzeResult).toBeNull();
      expect(store.compareResults).toEqual([]);
      expect(store.error).toBeNull();
    });
  });

  describe("brand monitoring", () => {
    it("should fetch monitored brands", async () => {
      const mockBrands = [
        { brand_name: "Apple", mention_count: 100, last_update: "2024-01-01" },
        { brand_name: "Google", mention_count: 80, last_update: "2024-01-01" },
      ];
      mockGeoApi.listMonitoredBrands.mockResolvedValue({
        success: true,
        data: { brands: mockBrands },
      });

      const store = useGeoStore();
      await store.fetchMonitoredBrands();

      expect(store.monitoredBrands).toEqual(mockBrands);
    });

    it("should fetch brand mentions", async () => {
      const mockMentions = [
        { id: 1, platform: "twitter", context: "Great product" },
        { id: 2, platform: "weibo", context: "很棒的产品" },
      ];
      mockGeoApi.getBrandMentions.mockResolvedValue({
        success: true,
        data: { mentions: mockMentions },
      });

      const store = useGeoStore();
      await store.fetchBrandMentions("Apple");

      expect(store.currentBrandMentions).toEqual(mockMentions);
    });

    it("should add brand mention successfully", async () => {
      mockGeoApi.addBrandMention.mockResolvedValue({ success: true });
      mockGeoApi.listMonitoredBrands.mockResolvedValue({
        success: true,
        data: { brands: [] },
      });
      mockGeoApi.getBrandMentions.mockResolvedValue({
        success: true,
        data: { mentions: [] },
      });

      const store = useGeoStore();
      const result = await store.addBrandMention({
        brand_name: "TestBrand",
        platform: "twitter",
        context: "Test context",
      });

      expect(result).toBe(true);
    });

    it("should delete brand mention successfully", async () => {
      mockGeoApi.deleteBrandMention.mockResolvedValue({ success: true });
      mockGeoApi.getBrandMentions.mockResolvedValue({
        success: true,
        data: { mentions: [] },
      });

      const store = useGeoStore();
      const result = await store.deleteBrandMention(1, "TestBrand");

      expect(result).toBe(true);
    });
  });

  describe("report generation", () => {
    it("should generate PDF report", async () => {
      const mockBlob = new Blob(["PDF content"], { type: "application/pdf" });
      mockGeoApi.generatePdfReport.mockResolvedValue(mockBlob);

      const store = useGeoStore();
      const result = await store.generatePdfReport({
        content: "测试内容",
        title: "测试报告",
      });

      expect(result).toBe(true);
    });

    it("should fetch detailed report", async () => {
      const mockReport = {
        content: "详细内容",
        platforms: ["chatgpt", "claude"],
      };
      mockGeoApi.getDetailedReport.mockResolvedValue({
        success: true,
        data: mockReport,
      });

      const store = useGeoStore();
      const result = await store.fetchDetailedReport({ content: "测试" });

      expect(result).toEqual(mockReport);
    });
  });
});
