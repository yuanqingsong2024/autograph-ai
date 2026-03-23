/**
 * usePublishing - 发布逻辑组合式函数
 *
 * 提供发布相关的状态管理和业务逻辑，包括：
 * - 发布表单管理
 * - 发布进度跟踪
 * - 历史记录管理
 * - 草稿保存
 * - 统计数据
 *
 * @returns {Object} 发布相关的状态和方法
 * @returns {Object} publishForm - 发布表单数据
 * @returns {Ref<boolean>} publishing - 是否正在发布
 * @returns {Ref<Array>} publishProgress - 发布进度列表
 * @returns {Ref<Array>} historyData - 历史记录数据
 * @returns {Ref<boolean>} historyLoading - 历史记录加载状态
 * @returns {Ref<Array>} availableContents - 可用内容列表
 * @returns {Ref<Array>} availablePlatforms - 可用平台列表
 * @returns {Object} stats - 统计数据
 * @returns {Object} pagination - 分页信息
 * @returns {Function} publishContent - 发布内容
 * @returns {Function} refreshHistory - 刷新历史记录
 * @returns {Function} retryPublish - 重试发布
 * @returns {Function} deleteRecord - 删除记录
 * @returns {Function} saveDraft - 保存草稿
 * @returns {Function} loadInitialData - 加载初始数据
 *
 * @example
 * const {
 *   publishForm,
 *   publishing,
 *   publishContent,
 *   refreshHistory
 * } = usePublishing()
 */

import { ref, reactive, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import {
import { createLogger } from "@/utils/logger";
const log = createLogger("usePublishing");
  handleApiError,
  showSuccess,
  showWarning,
} from "@/utils/error-handler";

/**
 * usePublishing - 发布逻辑组合式函数
 *
 * 与创作中心集成：
 * - 支持通过 syncWithWorkflowStore 选项与 workflow store 同步状态
 * - 支持通过 preSelectedContentId 预选内容
 * - 提供 getRecentItems 方法获取最近发布项目（最多5条）
 *
 * @param {Object} options - 配置选项
 * @param {boolean} options.syncWithWorkflowStore - 是否与 workflow store 同步状态
 * @param {string} options.preSelectedContentId - 预选的内容ID
 * @returns {Object} 发布相关的状态和方法
 */
export function usePublishing(options = {}) {
  const { syncWithWorkflowStore = false, preSelectedContentId = null } =
    options;
  // 响应式状态
  const publishing = ref(false);
  const historyLoading = ref(false);
  const publishProgress = ref([]);
  const historyData = ref([]);
  const availableContents = ref([]);
  const availablePlatforms = ref([]);

  // 表单数据
  const publishForm = reactive({
    contentId: "",
    platforms: [],
    publishType: "immediate",
    publishTime: "",
    autoOptimize: true,
    addWatermark: false,
    enableComments: true,
    notes: "",
  });

  // 统计数据
  const stats = reactive({
    todayPublished: 0,
    monthlyPublished: 0,
    successRate: 0,
    totalPublished: 0,
  });

  // 分页
  const pagination = reactive({
    currentPage: 1,
    pageSize: 10,
    total: 0,
  });

  /**
   * 发布内容
   * @param {Object} formRef - 表单引用
   * @returns {Promise<void>}
   */
  const publishContent = async (formRef) => {
    try {
      if (formRef) {
        await formRef.validate();
      }

      publishing.value = true;

      // 初始化发布进度
      publishProgress.value = publishForm.platforms.map((platform) => {
        const platformInfo = availablePlatforms.value.find(
          (p) => p.value === platform,
        );
        return {
          name: platform,
          label: platformInfo?.label || platform,
          icon: platformInfo?.icon || "Platform",
          progress: 0,
          status: "",
          message: "准备发布...",
        };
      });

      // 调用发布API
      try {
        const response = await api.publishing.publish({
          content_id: publishForm.contentId,
          platforms: publishForm.platforms,
          publish_type: publishForm.publishType,
          publish_time: publishForm.publishTime,
          auto_optimize: publishForm.autoOptimize,
          add_watermark: publishForm.addWatermark,
          enable_comments: publishForm.enableComments,
          notes: publishForm.notes,
        });

        // 更新发布进度为成功
        publishProgress.value.forEach((platform) => {
          platform.progress = 100;
          platform.status = "success";
          platform.message = "发布成功";
        });

        ElMessage.success("发布成功！");

        // 刷新历史记录
        await refreshHistory();

        // 重置表单
        resetForm();
      } catch (error) {
        // 更新发布进度为失败
        publishProgress.value.forEach((platform) => {
          platform.progress = 100;
          platform.status = "exception";
          platform.message = "发布失败";
        });

        handleApiError(error, "内容发布", publishContent);
      }
    } catch (error) {
      showWarning("请检查表单输入", [
        "确保所有必填字段已填写",
        "检查数据格式是否正确",
        "查看表单中的错误提示",
      ]);
    } finally {
      publishing.value = false;
      // 3秒后清除进度
      setTimeout(() => {
        publishProgress.value = [];
      }, 3000);
    }
  };

  /**
   * 刷新历史记录
   * @returns {Promise<void>}
   */
  const refreshHistory = async () => {
    try {
      historyLoading.value = true;

      const response = await api.publishing.getList({
        page: pagination.currentPage,
        size: pagination.pageSize,
      });

      historyData.value = response.data?.items || [];
      pagination.total = response.data?.total || 0;

      ElMessage.success("历史记录已刷新");
    } catch (error) {
      handleApiError(error, "刷新历史记录", refreshHistory);
    } finally {
      historyLoading.value = false;
    }
  };

  /**
   * 重试发布
   * @param {Object} record - 发布记录
   * @returns {Promise<void>}
   */
  const retryPublish = async (record) => {
    try {
      await ElMessageBox.confirm("确定要重试发布此内容吗？", "确认操作", {
        type: "warning",
      });

      // 设置表单数据
      publishForm.contentId = record.contentId;
      publishForm.platforms = [record.platform];

      // 执行发布
      await publishContent();
    } catch (error) {
      if (error !== "cancel") {
        handleApiError(error, "重试发布", () => retryPublish(record));
      }
    }
  };

  /**
   * 删除发布记录
   * @param {Object} record - 发布记录
   * @returns {Promise<boolean>}
   */
  const deleteRecord = async (record) => {
    try {
      await ElMessageBox.confirm("确定要删除此发布记录吗？", "确认删除", {
        type: "warning",
      });

      // 调用删除API
      await api.publishing.deleteRecord(record.id);

      // 从本地数据中移除
      const index = historyData.value.findIndex(
        (item) => item.id === record.id,
      );
      if (index > -1) {
        historyData.value.splice(index, 1);
        pagination.total = Math.max(0, pagination.total - 1);
      }

      ElMessage.success("删除成功");
      return true;
    } catch (error) {
      if (error !== "cancel") {
        handleApiError(error, "删除发布记录", () => deleteRecord(record));
      }
      return false;
    }
  };

  /**
   * 保存草稿
   * @returns {Promise<void>}
   */
  const saveDraft = async () => {
    try {
      const response = await api.publishing.saveDraft({
        content_id: publishForm.contentId,
        platforms: publishForm.platforms,
        publish_type: publishForm.publishType,
        publish_time: publishForm.publishTime,
        auto_optimize: publishForm.autoOptimize,
        add_watermark: publishForm.addWatermark,
        enable_comments: publishForm.enableComments,
        notes: publishForm.notes,
      });

      showSuccess("草稿已保存", ["可以稍后继续编辑"]);
    } catch (error) {
      handleApiError(error, "保存草稿", saveDraft);
    }
  };

  /**
   * 加载初始数据
   * @returns {Promise<void>}
   */
  const loadInitialData = async () => {
    try {
      // 获取发布统计数据
      try {
        const statsResponse = await api.publishing.getStats();
        if (statsResponse?.data) {
          stats.todayPublished = statsResponse.data.todayPublished || 0;
          stats.monthlyPublished = statsResponse.data.monthlyPublished || 0;
          stats.successRate = statsResponse.data.successRate || 0;
          stats.totalPublished = statsResponse.data.totalPublished || 0;
        }
      } catch (error) {
        log.warn("获取发布统计失败:", error);
        // 保持默认值
        stats.todayPublished = 0;
        stats.monthlyPublished = 0;
        stats.successRate = 0;
        stats.totalPublished = 0;
      }

      // 获取可用内容
      try {
        const contentsResponse = await api.aiGeneration.getList({
          page: 1,
          size: 100,
        });
        availableContents.value = contentsResponse.data?.items || [];
      } catch (error) {
        log.error("获取可用内容失败:", error);
        availableContents.value = [];
      }

      // 获取可用平台
      try {
        const platformsResponse = await api.publishing.getPlatforms();
        availablePlatforms.value = platformsResponse.data || [];
      } catch (error) {
        log.error("获取可用平台失败:", error);
        availablePlatforms.value = [];
      }

      // 获取发布历史
      try {
        const historyResponse = await api.publishing.getList({
          page: pagination.currentPage,
          size: pagination.pageSize,
        });
        historyData.value = historyResponse.data?.items || [];
        pagination.total = historyResponse.data?.total || 0;
      } catch (error) {
        log.error("获取发布历史失败:", error);
        historyData.value = [];
        pagination.total = 0;
      }
    } catch (error) {
      handleApiError(error, "初始化数据", loadInitialData);
    }
  };

  /**
   * 重置表单
   */
  const resetForm = () => {
    publishForm.contentId = "";
    publishForm.platforms = [];
    publishForm.publishType = "immediate";
    publishForm.publishTime = "";
    publishForm.autoOptimize = true;
    publishForm.addWatermark = false;
    publishForm.enableComments = true;
    publishForm.notes = "";
  };

  /**
   * 清理资源
   */
  const cleanup = () => {
    // 停止任何正在进行的发布
    if (publishing.value) {
      publishing.value = false;
    }

    // 清除所有响应式数据
    historyData.value = [];
    availableContents.value = [];
    availablePlatforms.value = [];
    publishProgress.value = [];

    // 重置表单
    resetForm();

    // 重置统计数据
    stats.todayPublished = 0;
    stats.monthlyPublished = 0;
    stats.successRate = 0;
    stats.totalPublished = 0;

    // 重置加载状态
    historyLoading.value = false;
  };

  // ==================== 创作中心集成方法 ====================

  /**
   * 获取最近发布项目（最多5条）
   * 用于创作中心的紧凑历史记录显示
   * @returns {Array} 最近发布项目列表
   */
  const getRecentItems = () => {
    return historyData.value.slice(0, 5);
  };

  /**
   * 设置内容选择
   * 用于从生成标签页传递内容时自动填充
   * @param {string} contentId - 内容ID
   */
  const setContentId = (contentId) => {
    if (contentId) {
      publishForm.contentId = contentId;
    }
  };

  /**
   * 检查是否有选中的内容
   * 用于启用/禁用发布按钮
   * @returns {boolean} 是否有选中内容
   */
  const hasSelectedContent = () => {
    return !!publishForm.contentId;
  };

  /**
   * 获取发布进度（按平台）
   * @returns {Object} 平台进度映射
   */
  const getPlatformProgress = () => {
    const progressMap = {};
    publishProgress.value.forEach((p) => {
      progressMap[p.name] = {
        progress: p.progress,
        status: p.status,
        message: p.message,
      };
    });
    return progressMap;
  };

  // 如果有预选的内容ID，设置到表单中
  if (preSelectedContentId) {
    publishForm.contentId = preSelectedContentId;
  }

  // 如果启用了与 workflow store 的同步，设置监听器
  if (syncWithWorkflowStore) {
    // 动态导入 workflow store 以避免循环依赖
    import("@/stores/workflow").then(({ useWorkflowStore }) => {
      const workflowStore = useWorkflowStore();

      // 监听发布状态变化，同步到 workflow store
      watch(publishing, (isPublishing) => {
        workflowStore.updatePublishingState({ isPublishing });
      });

      // 监听发布进度变化，同步到 workflow store
      watch(
        publishProgress,
        (progress) => {
          const progressMap = {};
          progress.forEach((p) => {
            progressMap[p.name] = {
              progress: p.progress,
              status: p.status,
              message: p.message,
            };
          });
          workflowStore.updatePublishingState({
            platformProgress: progressMap,
          });
        },
        { deep: true },
      );

      // 监听历史数据变化，更新最近项目
      watch(
        historyData,
        (data) => {
          workflowStore.updatePublishingState({
            recentItems: data.slice(0, 5),
          });
        },
        { deep: true },
      );

      // 监听 workflow store 中的选中生成内容，自动填充内容选择
      watch(
        () => workflowStore.selectedGenerationId,
        (contentId) => {
          if (contentId) {
            setContentId(contentId);
          }
        },
        { immediate: true },
      );
    });
  }

  return {
    // 状态
    publishForm,
    publishing,
    publishProgress,
    historyData,
    historyLoading,
    availableContents,
    availablePlatforms,
    stats,
    pagination,

    // 方法
    publishContent,
    refreshHistory,
    retryPublish,
    deleteRecord,
    saveDraft,
    loadInitialData,
    resetForm,
    cleanup,

    // 创作中心集成方法
    getRecentItems,
    setContentId,
    hasSelectedContent,
    getPlatformProgress,
  };
}
