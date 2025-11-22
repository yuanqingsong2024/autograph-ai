import { describe, it, expect, vi, beforeEach } from "vitest";
import { usePublishing } from "@/composables/usePublishing";
import { nextTick } from "vue";

// Mock API
vi.mock("@/api", () => ({
  default: {
    publishing: {
      publish: vi.fn(),
      getList: vi.fn(),
      deleteRecord: vi.fn(),
      saveDraft: vi.fn(),
      getStats: vi.fn(),
      getPlatforms: vi.fn(),
    },
    aiGeneration: {
      getList: vi.fn(),
    },
  },
}));

// Mock Element Plus
vi.mock("element-plus", () => ({
  ElMessage: {
    success: vi.fn(),
    warning: vi.fn(),
    error: vi.fn(),
  },
  ElMessageBox: {
    confirm: vi.fn(),
  },
}));

// Mock error handler
vi.mock("@/utils/error-handler", () => ({
  handleApiError: vi.fn(),
  showSuccess: vi.fn(),
  showWarning: vi.fn(),
}));

describe("usePublishing", () => {
  let composable;

  beforeEach(() => {
    vi.clearAllMocks();
    composable = usePublishing();
  });

  describe("初始化状态", () => {
    it("应该初始化默认状态", () => {
      expect(composable.publishing.value).toBe(false);
      expect(composable.historyLoading.value).toBe(false);
      expect(composable.publishProgress.value).toEqual([]);
      expect(composable.historyData.value).toEqual([]);
      expect(composable.availableContents.value).toEqual([]);
      expect(composable.availablePlatforms.value).toEqual([]);
    });

    it("应该初始化发布表单", () => {
      expect(composable.publishForm.contentId).toBe("");
      expect(composable.publishForm.platforms).toEqual([]);
      expect(composable.publishForm.publishType).toBe("immediate");
      expect(composable.publishForm.autoOptimize).toBe(true);
      expect(composable.publishForm.addWatermark).toBe(false);
      expect(composable.publishForm.enableComments).toBe(true);
    });

    it("应该初始化统计数据", () => {
      expect(composable.stats.todayPublished).toBe(0);
      expect(composable.stats.monthlyPublished).toBe(0);
      expect(composable.stats.successRate).toBe(0);
      expect(composable.stats.totalPublished).toBe(0);
    });

    it("应该初始化分页信息", () => {
      expect(composable.pagination.currentPage).toBe(1);
      expect(composable.pagination.pageSize).toBe(10);
      expect(composable.pagination.total).toBe(0);
    });
  });

  describe("resetForm", () => {
    it("应该重置表单到默认值", () => {
      // 修改表单
      composable.publishForm.contentId = "test-id";
      composable.publishForm.platforms = ["weibo"];
      composable.publishForm.notes = "test notes";

      // 重置
      composable.resetForm();

      // 验证
      expect(composable.publishForm.contentId).toBe("");
      expect(composable.publishForm.platforms).toEqual([]);
      expect(composable.publishForm.notes).toBe("");
    });
  });

  describe("cleanup", () => {
    it("应该清理所有资源", () => {
      // 设置一些数据
      composable.publishing.value = true;
      composable.historyData.value = [{ id: 1 }];
      composable.publishForm.contentId = "test";

      // 清理
      composable.cleanup();

      // 验证
      expect(composable.publishing.value).toBe(false);
      expect(composable.historyData.value).toEqual([]);
      expect(composable.publishForm.contentId).toBe("");
    });
  });
});
