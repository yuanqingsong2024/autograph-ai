import { describe, it, expect, beforeEach, vi } from "vitest";
import { useDataCollection } from "@/composables/useDataCollection";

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

describe("DataCollection Integration", () => {
  let composable;

  beforeEach(async () => {
    vi.clearAllMocks();

    const api = await import("@/api");
    api.default.dataCollection.getList.mockResolvedValue({
      items: [],
      total: 0,
    });

    composable = useDataCollection();
  });

  describe("组件集成", () => {
    it("应该正确初始化composable", () => {
      expect(composable).toBeDefined();
      expect(composable.collectionForm).toBeDefined();
      expect(composable.collectionData).toBeDefined();
    });

    it("应该有所有必需的方法", () => {
      expect(typeof composable.startCollection).toBe("function");
      expect(typeof composable.stopCollection).toBe("function");
      expect(typeof composable.loadCollectionData).toBe("function");
      expect(typeof composable.deleteData).toBe("function");
      expect(typeof composable.batchDelete).toBe("function");
      expect(typeof composable.collectFromUrl).toBe("function");
    });
  });

  describe("采集流程集成", () => {
    it("应该完整执行采集流程", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collect.mockResolvedValue({
        data: { collected_count: 10 },
      });
      api.default.dataCollection.getList.mockResolvedValue({
        items: [{ id: 1, title: "Test" }],
        total: 1,
      });

      await composable.startCollection();

      expect(api.default.dataCollection.collect).toHaveBeenCalled();
      expect(api.default.dataCollection.getList).toHaveBeenCalled();
    });

    it("应该在采集过程中更新进度", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collect.mockResolvedValue({
        data: { collected_count: 10 },
      });
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      const promise = composable.startCollection();

      expect(composable.collecting.value).toBe(true);

      await promise;

      expect(composable.collecting.value).toBe(false);
      expect(composable.collectionProgress.value.status).toBe("success");
    });
  });

  describe("数据管理集成", () => {
    it("应该能够加载和管理数据", async () => {
      const api = await import("@/api");
      const mockData = [
        { id: 1, title: "Test 1", source: "weibo" },
        { id: 2, title: "Test 2", source: "zhihu" },
      ];

      api.default.dataCollection.getList.mockResolvedValue({
        items: mockData,
        total: 2,
      });

      await composable.loadCollectionData();

      expect(composable.collectionData.value).toEqual(mockData);
      expect(composable.pagination.value.total).toBe(2);
    });

    it("应该能够删除数据并刷新列表", async () => {
      const api = await import("@/api");
      const { ElMessageBox } = await import("element-plus");

      ElMessageBox.confirm.mockResolvedValue("confirm");
      api.default.dataCollection.delete.mockResolvedValue({});
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      await composable.deleteData({ id: 1, title: "Test" });

      expect(api.default.dataCollection.delete).toHaveBeenCalledWith(1);
      expect(api.default.dataCollection.getList).toHaveBeenCalled();
    });

    it("应该能够批量删除数据", async () => {
      const api = await import("@/api");
      const { ElMessageBox } = await import("element-plus");

      ElMessageBox.confirm.mockResolvedValue("confirm");
      api.default.dataCollection.batchDelete.mockResolvedValue({});
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      await composable.batchDelete([1, 2, 3]);

      expect(api.default.dataCollection.batchDelete).toHaveBeenCalledWith([
        1, 2, 3,
      ]);
      expect(api.default.dataCollection.getList).toHaveBeenCalled();
    });
  });

  describe("筛选和分页集成", () => {
    it("应该能够应用筛选条件并加载数据", async () => {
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

    it("应该能够切换分页并加载数据", async () => {
      const api = await import("@/api");
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      composable.pagination.value.currentPage = 2;
      composable.pagination.value.pageSize = 50;

      await composable.loadCollectionData();

      expect(api.default.dataCollection.getList).toHaveBeenCalledWith(
        expect.objectContaining({
          page: 2,
          size: 50,
        }),
      );
    });
  });

  describe("URL采集集成", () => {
    it("应该能够从URL采集并刷新列表", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collectFromUrl.mockResolvedValue({
        status: "success",
      });
      api.default.dataCollection.getList.mockResolvedValue({
        items: [{ id: 1, title: "From URL" }],
        total: 1,
      });

      await composable.collectFromUrl(["https://example.com"]);

      expect(api.default.dataCollection.collectFromUrl).toHaveBeenCalled();
      expect(api.default.dataCollection.getList).toHaveBeenCalled();
    });
  });

  describe("错误处理集成", () => {
    it("应该处理采集失败", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collect.mockRejectedValue(
        new Error("采集失败"),
      );

      await expect(composable.startCollection()).rejects.toThrow("采集失败");

      expect(composable.collecting.value).toBe(false);
      expect(composable.collectionProgress.value.status).toBe("exception");
    });

    it("应该处理数据加载失败", async () => {
      const api = await import("@/api");
      api.default.dataCollection.getList.mockRejectedValue(
        new Error("加载失败"),
      );

      await composable.loadCollectionData();

      expect(composable.collectionData.value).toEqual([]);
      expect(composable.error.value).toBeTruthy();
    });
  });

  describe("功能完整性验证", () => {
    it("应该维护正确的状态流转", async () => {
      const api = await import("@/api");
      api.default.dataCollection.collect.mockResolvedValue({
        data: { collected_count: 5 },
      });
      api.default.dataCollection.getList.mockResolvedValue({
        items: [],
        total: 0,
      });

      // 初始状态
      expect(composable.collecting.value).toBe(false);
      expect(composable.collectionProgress.value.percentage).toBe(0);

      // 开始采集
      const promise = composable.startCollection();
      expect(composable.collecting.value).toBe(true);

      // 等待完成
      await promise;
      expect(composable.collecting.value).toBe(false);
      expect(composable.collectionProgress.value.percentage).toBe(100);
      expect(composable.collectionProgress.value.status).toBe("success");
    });

    it("应该正确管理表单数据", () => {
      // 修改表单数据
      composable.collectionForm.value.count = 50;
      composable.collectionForm.value.platforms = ["weibo", "zhihu"];
      composable.collectionForm.value.strategy = "hybrid";

      // 验证数据已更新
      expect(composable.collectionForm.value.count).toBe(50);
      expect(composable.collectionForm.value.platforms).toEqual(["weibo", "zhihu"]);
      expect(composable.collectionForm.value.strategy).toBe("hybrid");
    });

    it("应该正确管理筛选和分页状态", () => {
      // 修改筛选条件
      composable.filters.value.platform = "zhihu";
      composable.filters.value.status = "success";

      // 修改分页
      composable.pagination.value.currentPage = 3;
      composable.pagination.value.pageSize = 50;

      // 验证状态已更新
      expect(composable.filters.value.platform).toBe("zhihu");
      expect(composable.filters.value.status).toBe("success");
      expect(composable.pagination.value.currentPage).toBe(3);
      expect(composable.pagination.value.pageSize).toBe(50);
    });
  });
});
