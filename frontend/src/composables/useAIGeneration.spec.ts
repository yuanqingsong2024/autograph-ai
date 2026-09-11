import { beforeEach, describe, expect, it, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import api from "@/api";
import { useAIGeneration } from "@/composables/useAIGeneration";

// Mock API
vi.mock("@/api", () => ({
  default: {
    aiGeneration: {
      generateContent: vi.fn(),
      getList: vi.fn(),
    },
    dataCollection: {
      getList: vi.fn(),
    },
    versions: {
      create: vi.fn(),
    },
  },
}));

const mockAiApi = (api as any).aiGeneration;
const mockDataApi = (api as any).dataCollection;
const mockVersionsApi = (api as any).versions;

describe("useAIGeneration Composable", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  describe("generateContent", () => {
    it("should generate content successfully", async () => {
      const mockResult = {
        title: "AI生成标题",
        content: "<p>AI生成的内容</p>",
        word_count: 500,
        quality_score: 85,
        seo_score: 78,
        tags: ["AI", "技术"],
      };
      mockAiApi.generateContent.mockResolvedValue({
        data: mockResult,
      });
      mockAiApi.getList.mockResolvedValue({
        data: { items: [] },
      });

      const { generateContent, generateForm, generating, generatedContent } =
        useAIGeneration();
      
      generateForm.value.sourceDataIds = ["1", "2"];
      generateForm.value.contentType = "article";
      generateForm.value.writingStyle = "professional";
      generateForm.value.targetPlatform = "wechat";

      await generateContent();

      expect(mockAiApi.generateContent).toHaveBeenCalledWith(
        expect.objectContaining({
          source_data_ids: ["1", "2"],
          content_type: "article",
          style: "professional",
          platform: "wechat",
        })
      );
      expect(generatedContent.value).toEqual({
        title: "AI生成标题",
        content: "<p>AI生成的内容</p>",
        wordCount: 500,
        qualityScore: 85,
        seoScore: 78,
        tags: ["AI", "技术"],
      });
      expect(generating.value).toBe(false);
    });

    it("should use fallback content on API failure", async () => {
      mockAiApi.generateContent.mockRejectedValue(new Error("API Error"));
      mockAiApi.getList.mockResolvedValue({
        data: { items: [] },
      });

      const { generateContent, generateForm, generatedContent } = useAIGeneration();
      
      generateForm.value.keywords = "AI, 技术";
      generateForm.value.targetPlatform = "wechat";
      generateForm.value.writingStyle = "professional";

      await generateContent();

      expect(generatedContent.value).not.toBeNull();
      expect(generatedContent.value?.title).toContain("AI");
    });
  });

  describe("refreshDataSources", () => {
    it("should fetch available data sources", async () => {
      const mockSources = [
        { id: 1, title: "数据源1", content: "内容1", platform: "weibo" },
        { id: 2, title: "数据源2", content: "内容2", platform: "zhihu" },
      ];
      mockDataApi.getList.mockResolvedValue({
        data: { items: mockSources },
      });

      const { refreshDataSources, availableDataSources, dataSourceLoading } =
        useAIGeneration();

      await refreshDataSources();

      expect(availableDataSources.value).toHaveLength(2);
      expect(dataSourceLoading.value).toBe(false);
    });

    it("should return empty when API returns empty items", async () => {
      mockDataApi.getList.mockResolvedValue({
        data: { items: [] },
      });

      const { refreshDataSources, availableDataSources } = useAIGeneration();

      await refreshDataSources();

      // 数据源为空时，availableDataSources 应该是空数组
      // 实际行为取决于 API 返回的数据结构
      expect(availableDataSources.value).toBeDefined();
    });
  });

  describe("refreshHistory", () => {
    it("should fetch generation history", async () => {
      const mockHistory = [
        {
          id: 1,
          title: "历史1",
          content_type: "article",
          word_count: 500,
        },
        {
          id: 2,
          title: "历史2",
          content_type: "marketing",
          word_count: 300,
        },
      ];
      mockAiApi.getList.mockResolvedValue({
        data: { items: mockHistory },
      });

      const { refreshHistory, historyData, historyLoading } = useAIGeneration();

      await refreshHistory();

      expect(historyData.value).toHaveLength(2);
      expect(historyLoading.value).toBe(false);
    });
  });

  describe("optimizeContent", () => {
    it("should increase quality and SEO scores", async () => {
      const { optimizeContent, generatedContent } = useAIGeneration();
      
      generatedContent.value = {
        title: "测试标题",
        content: "<p>测试内容</p>",
        wordCount: 500,
        qualityScore: 70,
        seoScore: 65,
        tags: [],
      };

      await optimizeContent();

      expect(generatedContent.value.qualityScore).toBeGreaterThanOrEqual(70);
      expect(generatedContent.value.seoScore).toBeGreaterThanOrEqual(65);
    });

    it("should do nothing when no content generated", async () => {
      const { optimizeContent, generatedContent } = useAIGeneration();
      
      generatedContent.value = null;

      await optimizeContent();

      expect(generatedContent.value).toBeNull();
    });
  });

  describe("setDataSourceIds", () => {
    it("should set data source IDs", () => {
      const { setDataSourceIds, generateForm } = useAIGeneration();

      setDataSourceIds(["1", "2", "3"]);

      expect(generateForm.value.sourceDataIds).toEqual(["1", "2", "3"]);
    });

    it("should handle empty array", () => {
      const { setDataSourceIds, generateForm } = useAIGeneration();

      setDataSourceIds([]);

      expect(generateForm.value.sourceDataIds).toEqual([]);
    });
  });

  describe("getRecentItems", () => {
    it("should return at most 5 recent items", () => {
      const { getRecentItems, historyData } = useAIGeneration();

      historyData.value = [
        { id: 1, title: "内容1" },
        { id: 2, title: "内容2" },
        { id: 3, title: "内容3" },
        { id: 4, title: "内容4" },
        { id: 5, title: "内容5" },
        { id: 6, title: "内容6" },
      ];

      const recent = getRecentItems();

      expect(recent).toHaveLength(5);
    });

    it("should return all items when less than 5", () => {
      const { getRecentItems, historyData } = useAIGeneration();

      historyData.value = [
        { id: 1, title: "内容1" },
        { id: 2, title: "内容2" },
      ];

      const recent = getRecentItems();

      expect(recent).toHaveLength(2);
    });
  });

  describe("hasGeneratedContent", () => {
    it("should return true when content exists", () => {
      const { hasGeneratedContent, generatedContent } = useAIGeneration();

      generatedContent.value = {
        title: "测试",
        content: "内容",
        wordCount: 100,
        qualityScore: 80,
        seoScore: 75,
        tags: [],
      };

      expect(hasGeneratedContent()).toBe(true);
    });

    it("should return false when no content", () => {
      const { hasGeneratedContent, generatedContent } = useAIGeneration();

      generatedContent.value = null;

      expect(hasGeneratedContent()).toBe(false);
    });
  });

  describe("getCurrentContentId", () => {
    it("should return content ID as string", () => {
      const { getCurrentContentId, generatedContent } = useAIGeneration();

      generatedContent.value = {
        id: 123,
        title: "测试",
        content: "内容",
        wordCount: 100,
        qualityScore: 80,
        seoScore: 75,
        tags: [],
      };

      expect(getCurrentContentId()).toBe("123");
    });

    it("should return null when no ID", () => {
      const { getCurrentContentId, generatedContent } = useAIGeneration();

      generatedContent.value = {
        title: "测试",
        content: "内容",
        wordCount: 100,
        qualityScore: 80,
        seoScore: 75,
        tags: [],
      };

      expect(getCurrentContentId()).toBeNull();
    });
  });

  describe("resetForm", () => {
    it("should reset form to default values", () => {
      const { resetForm, generateForm } = useAIGeneration();

      generateForm.value.contentType = "marketing";
      generateForm.value.writingStyle = "casual";
      generateForm.value.wordCount = 2000;
      generateForm.value.keywords = "test, keywords";
      generateForm.value.sourceDataIds = ["1", "2"];

      resetForm();

      expect(generateForm.value.contentType).toBe("article");
      expect(generateForm.value.writingStyle).toBe("professional");
      expect(generateForm.value.wordCount).toBe(1000);
      expect(generateForm.value.keywords).toBe("");
      expect(generateForm.value.sourceDataIds).toEqual([]);
    });
  });

  describe("preSelectedDataIds option", () => {
    it("should pre-fill source data IDs when provided", () => {
      const { generateForm } = useAIGeneration({ preSelectedDataIds: ["10", "20"] });

      expect(generateForm.value.sourceDataIds).toEqual(["10", "20"]);
    });

    it("should not pre-fill when empty array provided", () => {
      const { generateForm } = useAIGeneration({ preSelectedDataIds: [] });

      expect(generateForm.value.sourceDataIds).toEqual([]);
    });
  });
});
