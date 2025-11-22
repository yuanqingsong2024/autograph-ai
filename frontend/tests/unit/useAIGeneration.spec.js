import { describe, it, expect, vi, beforeEach } from "vitest";
import { useAIGeneration } from "@/composables/useAIGeneration";
import { nextTick } from "vue";

// Mock dependencies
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

vi.mock("@/utils", () => ({
  copyToClipboard: vi.fn(),
}));

vi.mock("@/utils/error-handler", () => ({
  handleApiError: vi.fn(),
  showSuccess: vi.fn(),
}));

vi.mock("element-plus", () => ({
  ElMessage: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
  },
  ElMessageBox: {
    confirm: vi.fn(),
  },
}));

describe("useAIGeneration", () => {
  let composable;

  beforeEach(() => {
    vi.clearAllMocks();
    composable = useAIGeneration();
  });

  describe("初始化状态", () => {
    it("应该初始化默认状态", () => {
      expect(composable.generating.value).toBe(false);
      expect(composable.optimizing.value).toBe(false);
      expect(composable.generateProgress.value).toBe(0);
      expect(composable.generatedContent.value).toBe(null);
      expect(composable.availableDataSources.value).toEqual([]);
      expect(composable.historyData.value).toEqual([]);
    });

    it("应该初始化表单数据", () => {
      expect(composable.generateForm.value.contentType).toBe("article");
      expect(composable.generateForm.value.writingStyle).toBe("professional");
      expect(composable.generateForm.value.targetPlatform).toBe("wechat");
      expect(composable.generateForm.value.wordCount).toBe(1000);
      expect(composable.generateForm.value.sourceDataIds).toEqual([]);
    });
  });

  describe("生成内容", () => {
    it("应该在生成时更新状态", async () => {
      const { default: api } = await import("@/api");
      api.aiGeneration.generateContent.mockResolvedValue({
        data: {
          title: "测试标题",
          content: "测试内容",
          word_count: 500,
          quality_score: 85,
          seo_score: 78,
          tags: ["测试"],
        },
      });

      composable.generateForm.value.keywords = "测试";
      composable.generateForm.value.requirements = "测试要求";
      composable.generateForm.value.sourceDataIds = [1];

      await composable.generateContent();

      expect(composable.generatedContent.value).toBeTruthy();
      expect(composable.generatedContent.value.title).toBe("测试标题");
      expect(composable.generatedContent.value.wordCount).toBe(500);
    });

    it("应该处理API错误并提供后备内容", async () => {
      const { default: api } = await import("@/api");
      api.aiGeneration.generateContent.mockRejectedValue(new Error("API错误"));

      composable.generateForm.value.keywords = "测试";
      composable.generateForm.value.requirements = "测试要求";
      composable.generateForm.value.sourceDataIds = [1];

      await composable.generateContent();

      expect(composable.generatedContent.value).toBeTruthy();
      expect(composable.generatedContent.value.title).toContain("测试");
    });
  });

  describe("数据源管理", () => {
    it("应该刷新数据源列表", async () => {
      const { default: api } = await import("@/api");
      api.dataCollection.getList.mockResolvedValue({
        data: {
          items: [
            {
              id: 1,
              title: "数据源1",
              content: "内容1",
              platform: "wechat",
              engagement: 100,
            },
          ],
        },
      });

      await composable.refreshDataSources();

      expect(composable.availableDataSources.value).toHaveLength(1);
      expect(composable.availableDataSources.value[0].title).toBe("数据源1");
    });

    it("应该处理数据源加载错误", async () => {
      const { default: api } = await import("@/api");
      api.dataCollection.getList.mockRejectedValue(new Error("加载失败"));

      await composable.refreshDataSources();

      expect(composable.availableDataSources.value).toHaveLength(2);
    });
  });

  describe("历史记录管理", () => {
    it("应该刷新历史记录", async () => {
      const { default: api } = await import("@/api");
      api.aiGeneration.getList.mockResolvedValue({
        data: {
          items: [
            {
              id: 1,
              title: "历史内容",
              content_type: "article",
              target_platform: "wechat",
              word_count: 1000,
              quality_score: 85,
            },
          ],
        },
      });

      await composable.refreshHistory();

      expect(composable.historyData.value).toHaveLength(1);
      expect(composable.historyData.value[0].title).toBe("历史内容");
    });

    it("应该保存内容到历史记录", async () => {
      composable.generatedContent.value = {
        title: "新内容",
        content: "内容文本",
        wordCount: 500,
        qualityScore: 80,
        seoScore: 75,
      };

      await composable.saveContent();

      expect(composable.historyData.value).toHaveLength(1);
      expect(composable.historyData.value[0].title).toBe("新内容");
    });
  });

  describe("内容操作", () => {
    it("应该优化内容", async () => {
      composable.generatedContent.value = {
        title: "测试",
        content: "内容",
        wordCount: 500,
        qualityScore: 70,
        seoScore: 65,
      };

      const initialQuality = composable.generatedContent.value.qualityScore;
      await composable.optimizeContent();

      expect(composable.generatedContent.value.qualityScore).toBeGreaterThan(
        initialQuality,
      );
    });

    it("应该复制内容到剪贴板", async () => {
      const utils = await import("@/utils");

      composable.generatedContent.value = {
        title: "测试标题",
        content: "<p>测试内容</p>",
      };

      composable.copyContent();

      expect(utils.copyToClipboard).toHaveBeenCalled();
    });

    it("应该删除历史记录", async () => {
      const { ElMessageBox } = await import("element-plus");
      ElMessageBox.confirm.mockResolvedValue(true);

      composable.historyData.value = [
        { id: 1, title: "内容1" },
        { id: 2, title: "内容2" },
      ];

      await composable.deleteContent({ id: 1 });

      expect(composable.historyData.value).toHaveLength(1);
      expect(composable.historyData.value[0].id).toBe(2);
    });
  });
});
