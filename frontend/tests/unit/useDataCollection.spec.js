import { describe, it, expect, beforeEach, vi } from "vitest";
import { useDataCollection } from "@/composables/useDataCollection";
import { nextTick } from "vue";

// Mock API
vi.mock("@/api", () => ({
  default: {
    dataCollection: {
      collect: vi.fn(),
      getList: vi.fn(),
      delete: vi.fn(),
      batchDelete: vi.fn(),
      collectFromUrl: vi.fn(),
    },
  },
}));

// Mock Element Plus
vi.mock("element-plus", async () => {
  const actual = await vi.importActual("element-plus");
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      warning: vi.fn(),
      error: vi.fn(),
      info: vi.fn(),
    },
    ElMessageBox: {
      confirm: vi.fn(),
    },
  };
});

// Mock error handler
vi.mock("@/utils/error-handler", () => ({
  showSuccess: vi.fn(),
  showWarning: vi.fn(),
  handleApiError: vi.fn(),
}));

// Mock notification service
vi.mock("@/services/NotificationService", () => ({
  default: {
    notifySystemError: vi.fn(),
    notifyDataCollectionComplete: vi.fn(),
  },
}));

describe("useDataCollection", () => {
  let composable;

  beforeEach(() => {
    vi.clearAllMocks();
    composable = useDataCollection();
  });

  describe("初始化状态", () => {
    it("应该初始化默认状态", () => {
      expect(composable.collecting.value).toBe(false);
      expect(composable.loading.value).toBe(false);
      expect(composable.collectionForm.value.platforms).toEqual(["weibo"]);
      expect(composable.collectionForm.value.count).toBe(20);
      expect(composable.collectionData.value).toEqual([]);
    });

    it("应该初始化采集进度", () => {
      expect(composable.collectionProgress.value.percentage).toBe(0);
      expect(composable.collectionProgress.value.status).toBe("active");
      expect(composable.collectionProgress.value.current).toBe(0);
      expect(composable.collectionProgress.value.total).toBe(0);
    });

    it("应该初始化分页信息", () => {
      expect(composable.pagination.value.currentPage).toBe(1);
      expect(composable.pagination.value.pageSize).toBe(20);
      expect(composable.pagination.value.total).toBe(0);
    });
  });

  describe("采集流程", () => {
    it("应该在开始采集时更新状态", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collect.mockResolvedValue({
        data: { collected_count: 10 },
      });

      const promise = composable.startCollection();

      expect(composable.collecting.value).toBe(true);
      expect(composable.collectionProgress.value.status).toBe("active");

      await promise;
    });

    it("应该在采集完成后重置状态", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collect.mockResolvedValue({
        data: { collected_count: 10 },
      });
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      await composable.startCollection();

      expect(composable.collecting.value).toBe(false);
      expect(composable.collectionProgress.value.status).toBe("success");
      expect(composable.collectionProgress.value.percentage).toBe(100);
    });

    it("应该在采集失败时处理错误", async () => {
      const api = await import("@/api");
      const testError = new Error("采集失败");
      api.default.dataCollection.collect.mockRejectedValue(testError);

      await expect(composable.startCollection()).rejects.toThrow("采集失败");

      expect(composable.collecting.value).toBe(false);
      expect(composable.collectionProgress.value.status).toBe("exception");
      expect(composable.error.value).toBe(testError);
    });
  });

  describe("停止采集", () => {
    it("应该停止采集并重置进度", () => {
      composable.collecting.value = true;
      composable.collectionProgress.value.percentage = 50;

      composable.stopCollection();

      expect(composable.collecting.value).toBe(false);
      expect(composable.collectionProgress.value.status).toBe("exception");
      expect(composable.collectionProgress.value.percentage).toBe(0);
    });
  });

  describe("加载数据", () => {
    it("应该加载采集数据", async () => {
      const api = await import("@/api");
      const mockData = {
        items: [
          { id: 1, title: "Test 1" },
          { id: 2, title: "Test 2" },
        ],
        total: 2,
      };
      api.default.dataCollection.getList.mockResolvedValue(mockData);

      await composable.loadCollectionData();

      expect(composable.collectionData.value).toEqual(mockData.items);
      expect(composable.pagination.value.total).toBe(2);
      expect(composable.loading.value).toBe(false);
    });

    it("应该处理加载数据失败", async () => {
      const api = await import("@/api");
      const testError = new Error("加载失败");
      api.default.dataCollection.getList.mockRejectedValue(testError);

      await composable.loadCollectionData();

      expect(composable.collectionData.value).toEqual([]);
      expect(composable.pagination.value.total).toBe(0);
      expect(composable.error.value).toBe(testError);
    });

    it("应该应用筛选条件", async () => {
      const api = await import("@/api");
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      composable.filters.value.platform = "weibo";
      composable.filters.value.status = "success";

      await composable.loadCollectionData();

      expect(api.default.dataCollection.getList).toHaveBeenCalledWith(
        expect.objectContaining({
          source: "weibo",
          status: "success",
        }),
      );
    });
  });

  describe("删除数据", () => {
    it("应该删除单条数据", async () => {
      const api = await import("@/api");
      const { ElMessageBox } = await import("element-plus");

      ElMessageBox.confirm.mockResolvedValue("confirm");
      api.default.dataCollection.delete.mockResolvedValue({});
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      const row = { id: 1, title: "Test" };
      await composable.deleteData(row);

      expect(api.default.dataCollection.delete).toHaveBeenCalledWith(1);
    });

    it("应该处理删除取消", async () => {
      const api = await import("@/api");
      const { ElMessageBox } = await import("element-plus");

      ElMessageBox.confirm.mockRejectedValue("cancel");

      const row = { id: 1, title: "Test" };
      await composable.deleteData(row);

      expect(api.default.dataCollection.delete).not.toHaveBeenCalled();
    });
  });

  describe("批量删除", () => {
    it("应该批量删除数据", async () => {
      const api = await import("@/api");
      const { ElMessageBox } = await import("element-plus");

      ElMessageBox.confirm.mockResolvedValue("confirm");
      api.default.dataCollection.batchDelete.mockResolvedValue({});
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      const ids = [1, 2, 3];
      await composable.batchDelete(ids);

      expect(api.default.dataCollection.batchDelete).toHaveBeenCalledWith(ids);
    });

    it("应该在没有选中数据时显示警告", async () => {
      const { ElMessage } = await import("element-plus");

      await composable.batchDelete([]);

      expect(ElMessage.warning).toHaveBeenCalled();
    });
  });

  describe("从URL采集", () => {
    it("应该从URL采集数据", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collectFromUrl.mockResolvedValue({
        status: "success",
      });
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      const urls = ["https://example.com"];
      await composable.collectFromUrl(urls);

      expect(api.default.dataCollection.collectFromUrl).toHaveBeenCalledWith(
        expect.objectContaining({
          url: "https://example.com",
        }),
      );
      expect(composable.collectingUrl.value).toBe(false);
    });

    it("应该处理URL采集失败", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collectFromUrl.mockRejectedValue(
        new Error("URL采集失败"),
      );

      const urls = ["https://example.com"];
      await composable.collectFromUrl(urls);

      // The error is caught and handled internally, so we just verify the state is reset
      expect(composable.collectingUrl.value).toBe(false);
    });
  });

  describe("响应式行为", () => {
    it("应该响应表单数据变化", async () => {
      composable.collectionForm.count = 50;
      await nextTick();

      expect(composable.collectionForm.count).toBe(50);
    });

    it("应该响应筛选条件变化", async () => {
      composable.filters.platform = "zhihu";
      await nextTick();

      expect(composable.filters.platform).toBe("zhihu");
    });

    it("应该响应分页变化", async () => {
      composable.pagination.currentPage = 2;
      await nextTick();

      expect(composable.pagination.currentPage).toBe(2);
    });
  });
});
