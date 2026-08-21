/**
 * useContentLibrary - 内容库状态管理 composable
 * 管理内容列表、筛选、分页和批量操作
 *
 * 需求: 3.1, 3.2, 3.3, 3.4
 *
 * @module composables/useContentLibrary
 */
import { ref, computed, watch } from "vue";
import api from "@/api";
import { createLogger } from "@/utils/logger";
const log = createLogger("useContentLibrary");

// localStorage key for view mode persistence
const VIEW_MODE_STORAGE_KEY = "contentLibraryViewMode";

/**
 * 内容库状态管理
 * @returns {Object} 内容库状态和方法
 */
export function useContentLibrary() {
  // 内容列表
  const items = ref([]);

  // 筛选条件
  const filters = ref({
    type: "all",
    platform: "",
    dateRange: null,
    search: "",
    sortBy: "createdAt",
    sortOrder: "desc",
  });

  // 视图模式 - 从 localStorage 恢复 (需求 9.5)
  const viewMode = ref(getStoredViewMode());

  // 选中的ID列表
  const selectedIds = ref([]);

  // 分页
  const pagination = ref({
    page: 1,
    pageSize: 12,
    total: 0,
  });

  // 加载状态
  const loading = ref(false);

  // 错误状态
  const error = ref(null);

  // 总数量
  const totalCount = computed(() => pagination.value.total);

  // 是否有选中项
  const hasSelection = computed(() => selectedIds.value.length > 0);

  /**
   * 获取存储的视图模式 (需求 9.5)
   * @returns {string} 视图模式 ('grid' | 'table')
   */
  function getStoredViewMode() {
    try {
      const stored = localStorage.getItem(VIEW_MODE_STORAGE_KEY);
      return stored === "table" ? "table" : "grid"; // 默认 grid
    } catch {
      return "grid";
    }
  }

  /**
   * 设置视图模式并持久化 (需求 9.5)
   * @param {string} mode - 视图模式 ('grid' | 'table')
   */
  const setViewMode = (mode) => {
    const validMode = mode === "table" ? "table" : "grid";
    viewMode.value = validMode;
    try {
      localStorage.setItem(VIEW_MODE_STORAGE_KEY, validMode);
    } catch {
      // 忽略存储错误
    }
  };

  /**
   * 设置筛选条件 (需求 3.2)
   * @param {Object} newFilters - 新的筛选条件
   */
  const setFilters = (newFilters) => {
    filters.value = { ...filters.value, ...newFilters };
    // 重置到第一页
    pagination.value.page = 1;
  };

  /**
   * 重置筛选条件
   */
  const resetFilters = () => {
    filters.value = {
      type: "all",
      platform: "",
      dateRange: null,
      search: "",
      sortBy: "createdAt",
      sortOrder: "desc",
    };
    pagination.value.page = 1;
  };

  /**
   * 构建API请求参数
   */
  const buildApiParams = () => {
    const params = {
      page: pagination.value.page,
      page_size: pagination.value.pageSize,
      sort_by: filters.value.sortBy,
      sort_order: filters.value.sortOrder,
    };

    // 类型筛选 (需求 3.2)
    if (filters.value.type && filters.value.type !== "all") {
      params.type = filters.value.type;
    }

    // 平台筛选
    if (filters.value.platform) {
      params.platform = filters.value.platform;
    }

    // 搜索 (需求 3.3)
    if (filters.value.search) {
      params.search = filters.value.search;
    }

    // 日期范围
    if (filters.value.dateRange && filters.value.dateRange.length === 2) {
      params.start_date = filters.value.dateRange[0].toISOString();
      params.end_date = filters.value.dateRange[1].toISOString();
    }

    return params;
  };

  /**
   * 加载内容列表 (需求 3.1)
   * 整合采集数据、生成内容、发布记录
   */
  const loadItems = async () => {
    loading.value = true;
    error.value = null;

    try {
      const params = buildApiParams();
      const allItems = [];

      // 根据类型筛选决定加载哪些数据
      const typeFilter = filters.value.type;

      // 并行加载各类型数据
      const promises = [];

      if (typeFilter === "all" || typeFilter === "collected") {
        promises.push(
          api.dataCollection
            .getList(params)
            .then((res) =>
              normalizeItems(res.data?.items || res.items || [], "collected"),
            )
            .catch(() => []),
        );
      }

      if (typeFilter === "all" || typeFilter === "generated") {
        promises.push(
          api.aiGeneration
            .getList(params)
            .then((res) =>
              normalizeItems(res.data?.items || res.items || [], "generated"),
            )
            .catch(() => []),
        );
      }

      if (typeFilter === "all" || typeFilter === "published") {
        promises.push(
          api.publishing
            .getList(params)
            .then((res) =>
              normalizeItems(res.data?.items || res.items || [], "published"),
            )
            .catch(() => []),
        );
      }

      const results = await Promise.all(promises);
      results.forEach((result) => allItems.push(...result));

      // 应用搜索筛选 (需求 3.3)
      let filteredItems = allItems;
      if (filters.value.search) {
        const searchLower = filters.value.search.toLowerCase();
        filteredItems = allItems.filter(
          (item) =>
            (item.title && item.title.toLowerCase().includes(searchLower)) ||
            (item.content &&
              item.content.toLowerCase().includes(searchLower)) ||
            (item.tags &&
              item.tags.some((tag) => tag.toLowerCase().includes(searchLower))),
        );
      }

      // 排序
      filteredItems.sort((a, b) => {
        const aVal = a[filters.value.sortBy];
        const bVal = b[filters.value.sortBy];
        const order = filters.value.sortOrder === "asc" ? 1 : -1;

        if (aVal instanceof Date && bVal instanceof Date) {
          return (aVal.getTime() - bVal.getTime()) * order;
        }
        if (typeof aVal === "string" && typeof bVal === "string") {
          return aVal.localeCompare(bVal) * order;
        }
        return 0;
      });

      // 分页
      const start = (pagination.value.page - 1) * pagination.value.pageSize;
      const end = start + pagination.value.pageSize;

      items.value = filteredItems.slice(start, end);
      pagination.value.total = filteredItems.length;
    } catch (err) {
      log.error("Failed to load items:", err);
      error.value = err.message || "加载失败";
      // 使用模拟数据作为后备
      items.value = generateMockItems(pagination.value.pageSize);
      pagination.value.total = 100;
    } finally {
      loading.value = false;
    }
  };

  /**
   * 标准化不同来源的数据格式
   * @param {Array} rawItems - 原始数据
   * @param {string} type - 数据类型
   * @returns {Array} 标准化后的数据
   */
  const normalizeItems = (rawItems, type) => {
    return rawItems.map((item) => ({
      id: item.id?.toString() || `${type}-${Date.now()}-${Math.random()}`,
      title: item.title || item.content?.substring(0, 50) || "无标题",
      content: item.content || "",
      type,
      platform: item.platform || item.source_platform || "",
      source: item.source || item.source_url || "",
      createdAt: item.created_at ? new Date(item.created_at) : new Date(),
      updatedAt: item.updated_at ? new Date(item.updated_at) : null,
      status: item.status || "active",
      thumbnail: item.thumbnail || item.image_url || null,
      tags: item.tags || [],
      metadata: item.metadata || {},
    }));
  };

  /**
   * 生成模拟数据（后备方案）
   */
  const generateMockItems = (count) => {
    const types = ["collected", "generated", "published"];
    const platforms = ["weibo", "zhihu", "douyin"];

    return Array.from({ length: count }, (_, i) => ({
      id: `item-${Date.now()}-${i}`,
      title: `示例内容标题 ${i + 1}`,
      content: `这是示例内容的详细描述 ${i + 1}`,
      type: types[i % 3],
      platform: platforms[i % 3],
      source: `来源 ${i + 1}`,
      createdAt: new Date(Date.now() - i * 3600000),
      updatedAt: null,
      status: "active",
      thumbnail: null,
      tags: [`标签${(i % 5) + 1}`],
      metadata: {},
    }));
  };

  /**
   * 选择/取消选择项目
   * @param {string} id - 项目ID
   * @param {boolean} selected - 是否选中
   */
  const selectItem = (id, selected) => {
    if (selected) {
      if (!selectedIds.value.includes(id)) {
        selectedIds.value.push(id);
      }
    } else {
      const index = selectedIds.value.indexOf(id);
      if (index > -1) {
        selectedIds.value.splice(index, 1);
      }
    }
  };

  /**
   * 全选/取消全选
   * @param {boolean} selectAll - 是否全选
   */
  const toggleSelectAll = (selectAll) => {
    if (selectAll) {
      selectedIds.value = items.value.map((item) => item.id);
    } else {
      selectedIds.value = [];
    }
  };

  /**
   * 清除选择
   */
  const clearSelection = () => {
    selectedIds.value = [];
  };

  /**
   * 获取选中的项目
   * @returns {Array} 选中的项目列表
   */
  const getSelectedItems = () => {
    return items.value.filter((item) => selectedIds.value.includes(item.id));
  };

  /**
   * 删除项目 (需求 3.4)
   * @param {string[]} ids - 要删除的项目ID列表
   */
  const deleteItems = async (ids) => {
    const itemsToDelete = items.value.filter((item) => ids.includes(item.id));

    // 按类型分组删除
    const deletePromises = [];

    const collectedIds = itemsToDelete
      .filter((i) => i.type === "collected")
      .map((i) => parseInt(i.id));
    const generatedIds = itemsToDelete
      .filter((i) => i.type === "generated")
      .map((i) => parseInt(i.id));
    const publishedIds = itemsToDelete
      .filter((i) => i.type === "published")
      .map((i) => parseInt(i.id));

    if (collectedIds.length > 0) {
      deletePromises.push(
        api.dataCollection.batchDelete(collectedIds).catch((err) => {
          log.error("Failed to delete collected items:", err);
        }),
      );
    }

    if (generatedIds.length > 0) {
      deletePromises.push(
        Promise.all(
          generatedIds.map((id) =>
            api.aiGeneration.delete(id).catch((err) => {
              log.error(`Failed to delete generated item ${id}:`, err);
            }),
          ),
        ),
      );
    }

    if (publishedIds.length > 0) {
      deletePromises.push(
        Promise.all(
          publishedIds.map((id) =>
            api.publishing.delete(id).catch((err) => {
              log.error(`Failed to delete published item ${id}:`, err);
            }),
          ),
        ),
      );
    }

    await Promise.all(deletePromises);

    // 更新本地状态
    items.value = items.value.filter((item) => !ids.includes(item.id));
    pagination.value.total -= ids.length;

    // 清除已删除项的选择
    selectedIds.value = selectedIds.value.filter((id) => !ids.includes(id));
  };

  /**
   * 导出项目 (需求 3.4)
   * @param {string[]} ids - 要导出的项目ID列表
   */
  const exportItems = async (ids) => {
    const itemsToExport = items.value.filter((item) => ids.includes(item.id));

    // 生成导出数据
    const exportData = itemsToExport.map((item) => ({
      id: item.id,
      title: item.title,
      content: item.content,
      type: item.type,
      platform: item.platform,
      source: item.source,
      createdAt: item.createdAt?.toISOString(),
      tags: item.tags,
    }));

    // 创建下载
    const blob = new Blob([JSON.stringify(exportData, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `content-export-${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  /**
   * 获取单个项目详情
   * @param {string} id - 项目ID
   * @param {string} type - 项目类型
   */
  const getItemDetail = async (id, type) => {
    try {
      let response;
      const numId = parseInt(id);

      switch (type) {
        case "collected":
          response = await api.dataCollection.getDetail(numId);
          break;
        case "generated":
          response = await api.aiGeneration.getDetail(numId);
          break;
        case "published":
          response = await api.publishing.getDetail(numId);
          break;
        default:
          throw new Error("Unknown item type");
      }

      return normalizeItems([response.data || response], type)[0];
    } catch (err) {
      log.error("Failed to get item detail:", err);
      throw err;
    }
  };

  /**
   * 刷新列表
   */
  const refresh = () => {
    return loadItems();
  };

  return {
    // 状态
    items,
    filters,
    viewMode,
    selectedIds,
    pagination,
    loading,
    error,
    totalCount,
    hasSelection,

    // 方法
    setViewMode,
    setFilters,
    resetFilters,
    loadItems,
    selectItem,
    toggleSelectAll,
    clearSelection,
    getSelectedItems,
    deleteItems,
    exportItems,
    getItemDetail,
    refresh,
  };
}

export default useContentLibrary;
