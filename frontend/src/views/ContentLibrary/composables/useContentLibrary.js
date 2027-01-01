/**
 * useContentLibrary - 内容库状态管理 composable
 * 管理内容列表、筛选、分页和批量操作
 *
 * 需求: 3.1, 3.2, 3.3, 3.4
 *
 * @module composables/useContentLibrary
 */
import { ref, computed } from "vue";
import api from "@/api";
import { createLogger } from "@/utils/logger";
const log = createLogger("useContentLibrary");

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

  // 账号默认视图由页面传入，工具栏切换仅影响当前工作区。
  const viewMode = ref("grid");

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

  const setViewMode = (mode) => {
    clearSelection();
    viewMode.value = mode === "table" ? "table" : "grid";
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
   * 加载内容列表 (需求 3.1)
   * 整合采集数据、生成内容、发布记录
   */
  let loadVersion = 0;
  const loadItems = async () => {
    const version = ++loadVersion;
    loading.value = true;
    error.value = null;

    try {
      clearSelection();
      const allItems = [];

      // 根据类型筛选决定加载哪些数据
      const typeFilter = filters.value.type || "all";

      const sources = [
        ["collected", api.dataCollection],
        ["generated", api.aiGeneration],
        ["published", api.publishing],
      ].filter(([kind]) => typeFilter === "all" || kind === typeFilter);
      const warnings = [];
      const results = await Promise.allSettled(
        sources.map(async ([kind, source]) => {
          const rows = [];
          // Each source paginates independently. Merge before slicing the displayed page.
          for (let page = 1; page <= 10; page++) {
            const res = await source.getList({
              page,
              size: 100,
              page_size: 100,
            });
            if (version !== loadVersion) return [];
            const data = res.data ?? res;
            if (
              !Array.isArray(data.items) ||
              data.items.some((row) => row.id == null)
            )
              throw new Error("列表格式错误");
            rows.push(...normalizeItems(data.items, kind));
            if (
              !data.items.length ||
              rows.length >= (data.total ?? rows.length)
            )
              break;
            if (page === 10)
              warnings.push("单个来源仅显示前 1000 条记录，请缩小范围");
          }
          return rows;
        }),
      );
      if (version !== loadVersion) return;
      results.forEach((result, i) => {
        if (result.status === "fulfilled") allItems.push(...result.value);
        else
          warnings.push(
            { collected: "采集", generated: "生成", published: "发布" }[
              sources[i][0]
            ] + "记录加载失败",
          );
      });
      if (warnings.length) error.value = warnings.join("；");

      // 应用搜索筛选 (需求 3.3)
      const { platform, dateRange } = filters.value;
      let filteredItems = platform
        ? allItems.filter((item) => item.platform === platform)
        : allItems;
      if (dateRange?.length === 2) {
        const end = new Date(dateRange[1]);
        end.setDate(end.getDate() + 1);
        filteredItems = filteredItems.filter(
          (item) => item.createdAt >= dateRange[0] && item.createdAt < end,
        );
      }
      if (filters.value.search) {
        const searchLower = filters.value.search.toLowerCase();
        filteredItems = filteredItems.filter(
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
          return aVal.localeCompare(bVal, "zh-CN") * order;
        }
        return 0;
      });

      // 分页
      const lastPage = Math.max(
        1,
        Math.ceil(filteredItems.length / pagination.value.pageSize),
      );
      pagination.value.page = Math.min(pagination.value.page, lastPage);
      const start = (pagination.value.page - 1) * pagination.value.pageSize;
      const end = start + pagination.value.pageSize;

      items.value = filteredItems.slice(start, end);
      pagination.value.total = filteredItems.length;
    } catch (err) {
      if (version !== loadVersion) return;
      log.error("Failed to load items:", err);
      error.value = err.message || "加载失败";
      items.value = [];
      pagination.value.total = 0;
    } finally {
      if (version === loadVersion) loading.value = false;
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
      id: String(item.id),
      selectionKey: `${type}:${item.id}`,
      title: item.title || item.content?.substring(0, 50) || "无标题",
      content: item.content || "",
      type,
      platform: item.platform || item.source_platform || item.source || "",
      source: item.source || item.source_url || "",
      createdAt: item.created_at ? new Date(item.created_at) : new Date(),
      updatedAt: item.updated_at ? new Date(item.updated_at) : null,
      status: item.status || "active",
      thumbnail: item.thumbnail || item.image_url || null,
      tags: Array.isArray(item.tags)
        ? item.tags.map(String)
        : item.tags
          ? [String(item.tags)]
          : [],
      metadata: item.metadata || {},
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
      selectedIds.value = items.value.map((item) => item.selectionKey);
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
    return items.value.filter((item) =>
      selectedIds.value.includes(item.selectionKey),
    );
  };

  /**
   * 删除项目 (需求 3.4)
   * @param {string[]} ids - 要删除的项目ID列表
   */
  const deleteItems = async (ids) => {
    const itemsToDelete = items.value.filter((item) =>
      ids.includes(item.selectionKey),
    );

    if (!itemsToDelete.length || itemsToDelete.length !== ids.length)
      throw new Error("选择已失效");
    const temporary = itemsToDelete
      .filter((i) => i.type === "collected")
      .map((i) => i.id);
    const requests = itemsToDelete
      .filter((i) => i.type !== "collected")
      .map(async (item) => {
        const source =
          item.type === "generated" ? api.aiGeneration : api.publishing;
        const result = await source.delete(item.id);
        if (!result?.success || String(result.data?.id) !== item.id)
          throw new Error("删除未确认");
      });
    if (temporary.length) {
      requests.push(
        api.dataCollection.discardItems(temporary).then((result) => {
          if (
            !result?.success ||
            result.data?.deleted_count !== temporary.length
          )
            throw new Error("丢弃未确认");
        }),
      );
    }
    const results = await Promise.allSettled(requests);
    await loadItems();
    if (results.some((result) => result.status === "rejected"))
      throw new Error("部分删除未确认");
  };

  /**
   * 导出项目 (需求 3.4)
   * @param {string[]} ids - 要导出的项目ID列表
   */
  const exportItems = async (ids) => {
    const itemsToExport = items.value.filter((item) =>
      ids.includes(item.selectionKey),
    );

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
