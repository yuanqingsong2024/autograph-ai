/**
 * useDataCollection - 数据采集逻辑组合式函数
 *
 * @returns {Object} 数据采集相关的状态和方法
 * @returns {Ref<Object>} collectionForm - 采集表单数据
 * @returns {Ref<boolean>} collecting - 是否正在采集
 * @returns {Ref<boolean>} loading - 是否正在加载
 * @returns {Ref<Object>} collectionProgress - 采集进度
 * @returns {Ref<Array>} collectionData - 采集数据列表
 * @returns {Ref<Object>} filters - 筛选条件
 * @returns {Ref<Object>} pagination - 分页信息
 * @returns {Ref<Array>} selectedData - 选中的数据
 * @returns {Ref<Error|null>} error - 错误信息
 * @returns {Function} startCollection - 开始采集
 * @returns {Function} stopCollection - 停止采集
 * @returns {Function} loadCollectionData - 加载采集数据
 * @returns {Function} deleteData - 删除数据
 * @returns {Function} batchDelete - 批量删除
 * @returns {Function} collectFromUrl - 从URL采集
 *
 * @example
 * const {
 *   collectionForm,
 *   collecting,
 *   startCollection,
 *   loadCollectionData
 * } = useDataCollection()
 */

import { ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import {
  showSuccess,
  showWarning,
  handleApiError,
} from "@/utils/error-handler";
import notificationService from "@/services/NotificationService";

export function useDataCollection() {
  // 采集状态
  const collecting = ref(false);
  const loading = ref(false);
  const collectingUrl = ref(false);
  const error = ref(null);

  // 选中的数据
  const selectedData = ref([]);

  // 采集表单 - 使用ref优化性能
  const collectionForm = ref({
    platforms: ["weibo"],
    count: 20,
    keywords: "",
    customUrl: "",
    mode: "trending",
    formats: ["title", "content", "author"],
    strategy: "auto",
    useAIOptimization: false,
  });

  // 采集进度 - 使用ref优化性能
  const collectionProgress = ref({
    percentage: 0,
    status: "active",
    current: 0,
    total: 0,
    platform: "",
  });

  // 筛选器 - 使用ref优化性能
  const filters = ref({
    platform: "",
    status: "",
    dateRange: null,
  });

  // 分页 - 使用ref优化性能
  const pagination = ref({
    currentPage: 1,
    pageSize: 20,
    total: 0,
  });

  // 采集数据
  const collectionData = ref([]);

  /**
   * 开始采集
   * @returns {Promise<void>}
   */
  const startCollection = async () => {
    try {
      error.value = null;
      collecting.value = true;
      collectionProgress.value.percentage = 0;
      collectionProgress.value.status = "active";
      collectionProgress.value.current = 0;
      collectionProgress.value.total = collectionForm.value.count;

      const platforms = collectionForm.value.platforms || ["weibo"];
      let totalCollected = 0;

      showSuccess("数据采集已启动", [
        `正在从 ${platforms.length} 个平台采集数据`,
      ]);

      try {
        const collectParams = {
          platforms: platforms,
          keywords: collectionForm.value.keywords,
          max_count: collectionForm.value.count,
          date_range: collectionForm.value.dateRange || null,
          strategy: collectionForm.value.strategy || "auto",
          use_ai_optimization: collectionForm.value.useAIOptimization || false,
        };

        const response = await api.dataCollection.collect(collectParams);

        // 平滑更新进度条
        const steps = 20;
        for (let step = 0; step < steps; step++) {
          await new Promise((resolve) => setTimeout(resolve, 50));
          collectionProgress.value.percentage = Math.min(
            100,
            ((step + 1) / steps) * 100,
          );
          collectionProgress.value.current = Math.floor(
            (collectionProgress.value.percentage / 100) *
              collectionForm.value.count,
          );
        }

        totalCollected = response.data?.collected_count || 0;
      } catch (err) {
        error.value = err;
        handleApiError(err, "数据采集");

        await notificationService.notifySystemError(
          `数据采集失败: ${err.message}`,
          "数据采集",
          { platforms, error: err.message },
        );
        throw err;
      }

      // 采集完成
      collecting.value = false;
      collectionProgress.value.status = "success";
      collectionProgress.value.percentage = 100.0;
      collectionProgress.value.current = collectionForm.value.count;

      ElMessage.success(`数据采集完成！成功采集 ${totalCollected} 条数据`);

      // 发送通知
      await notificationService.notifyDataCollectionComplete(
        totalCollected,
        platforms.join(", "),
        {
          platforms: platforms,
          keywords: collectionForm.value.keywords,
          mode: collectionForm.value.mode,
        },
      );

      // 刷新数据列表
      await loadCollectionData();
    } catch (err) {
      collecting.value = false;
      collectionProgress.value.status = "exception";
      error.value = err;
      throw err;
    }
  };

  /**
   * 停止采集
   */
  const stopCollection = () => {
    collecting.value = false;
    collectionProgress.value.status = "exception";
    collectionProgress.value.percentage = 0;
    collectionProgress.value.current = 0;
    ElMessage.warning("采集已停止");
  };

  /**
   * 加载采集数据
   * @returns {Promise<void>}
   */
  const loadCollectionData = async () => {
    loading.value = true;
    error.value = null;

    try {
      const params = {
        page: pagination.value.currentPage,
        size: pagination.value.pageSize,
      };

      // 添加筛选条件
      if (filters.value.platform) {
        params.source = filters.value.platform;
      }

      if (filters.value.status) {
        params.status = filters.value.status;
      }

      // 添加日期筛选
      if (filters.value.dateRange && filters.value.dateRange.length === 2) {
        const startDate = new Date(filters.value.dateRange[0]);
        const endDate = new Date(filters.value.dateRange[1]);

        startDate.setHours(0, 0, 0, 0);
        endDate.setHours(23, 59, 59, 999);

        params.start_date = startDate.toISOString();
        params.end_date = endDate.toISOString();
      }

      const response = await api.dataCollection.getList(params);

      if (response && response.items) {
        collectionData.value = response.items || [];
        pagination.value.total = response.total || 0;

        if (collectionData.value.length === 0) {
          ElMessage.info("暂无采集数据，请先进行数据采集");
        }
      } else if (response && response.data) {
        collectionData.value = response.data.items || [];
        pagination.value.total = response.data.total || 0;

        if (collectionData.value.length === 0) {
          ElMessage.info("暂无采集数据，请先进行数据采集");
        }
      } else {
        console.warn("响应数据结构不符合预期:", response);
        collectionData.value = [];
        pagination.value.total = 0;
        ElMessage.warning("数据格式异常，请联系管理员");
      }
    } catch (err) {
      error.value = err;
      handleApiError(err, "刷新数据", loadCollectionData);
      collectionData.value = [];
      pagination.value.total = 0;
    } finally {
      loading.value = false;
    }
  };

  /**
   * 删除数据
   * @param {Object} row - 要删除的数据行
   * @returns {Promise<void>}
   */
  const deleteData = async (row) => {
    try {
      await ElMessageBox.confirm(
        `确定要删除数据 "${row.title}" 吗？`,
        "删除确认",
        {
          confirmButtonText: "确定",
          cancelButtonText: "取消",
          type: "warning",
          customClass: "data-collection-delete-confirm",
        },
      );

      await api.dataCollection.delete(row.id);
      ElMessage.success("删除成功");
      await loadCollectionData();
    } catch (err) {
      if (err !== "cancel") {
        error.value = err;
        handleApiError(err, "删除数据", () => deleteData(row));
        ElMessage.error(
          "删除失败: " + (err.response?.data?.message || err.message),
        );
      }
    }
  };

  /**
   * 批量删除
   * @param {Array} ids - 要删除的ID数组
   * @returns {Promise<void>}
   */
  const batchDelete = async (ids) => {
    if (ids.length === 0) {
      ElMessage.warning("请先选择要删除的数据");
      return;
    }

    try {
      await ElMessageBox.confirm(
        `确定要删除选中的 ${ids.length} 项数据吗？`,
        "批量删除确认",
        {
          confirmButtonText: "确定",
          cancelButtonText: "取消",
          type: "warning",
          customClass: "data-collection-delete-confirm",
        },
      );

      loading.value = true;

      await api.dataCollection.batchDelete(ids);

      showSuccess("批量删除成功", [`已删除 ${ids.length} 条采集数据`]);
      selectedData.value = [];
      await loadCollectionData();
    } catch (err) {
      if (err !== "cancel") {
        error.value = err;
        handleApiError(err, "批量删除");
        ElMessage.error(
          "删除失败: " + (err.response?.data?.message || err.message),
        );
      }
    } finally {
      loading.value = false;
    }
  };

  /**
   * 从自定义URL采集
   * @param {Array} urls - URL数组
   * @returns {Promise<void>}
   */
  const collectFromUrl = async (urls) => {
    collectingUrl.value = true;
    error.value = null;

    try {
      showSuccess("开始从自定义URL采集", [
        `正在采集 ${urls.length} 个URL`,
        "使用Jina Reader智能提取内容",
      ]);

      let successCount = 0;
      let failCount = 0;

      for (const url of urls) {
        try {
          const response = await api.dataCollection.collectFromUrl({
            url: url.trim(),
            use_ai_optimization: collectionForm.value.useAIOptimization,
          });

          if (response && response.status === "success") {
            successCount++;
          } else {
            failCount++;
          }
        } catch (err) {
          console.error(`采集URL失败: ${url}`, err);
          failCount++;
        }
      }

      await loadCollectionData();

      if (failCount === 0) {
        showSuccess("URL采集完成", [
          `成功采集 ${successCount} 个URL`,
          "数据已添加到列表中",
        ]);
      } else {
        showWarning("URL采集部分完成", [
          `成功: ${successCount} 个`,
          `失败: ${failCount} 个`,
        ]);
      }

      // 清空URL输入框
      collectionForm.value.customUrl = "";
    } catch (err) {
      error.value = err;
      handleApiError(err, "URL采集");
    } finally {
      collectingUrl.value = false;
    }
  };

  return {
    // 状态
    collecting,
    loading,
    collectingUrl,
    error,
    collectionForm,
    collectionProgress,
    filters,
    pagination,
    collectionData,
    selectedData,

    // 方法
    startCollection,
    stopCollection,
    loadCollectionData,
    deleteData,
    batchDelete,
    collectFromUrl,
  };
}
