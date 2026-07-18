/**
 * usePublishing - 发布逻辑组合式函数
 *
 * 提供发布相关的状态管理和业务逻辑，包括：
 * - 发布表单管理
 * - 发布进度跟踪（按平台逐个发布）
 * - 历史记录管理
 * - 统计数据
 *
 * @returns publishForm - 发布表单数据
 * @returns publishing - 是否正在发布
 * @returns publishProgress - 发布进度列表
 * @returns historyData - 历史记录数据
 * @returns historyLoading - 历史记录加载状态
 * @returns availableContents - 可用内容列表
 * @returns availablePlatforms - 可用平台列表
 * @returns stats - 统计数据
 * @returns pagination - 分页信息
 * @returns publishContent - 发布内容
 * @returns refreshHistory - 刷新历史记录
 * @returns retryPublish - 重试发布
 * @returns deleteRecord - 删除记录
 * @returns loadInitialData - 加载初始数据
 * @returns resetForm - 重置表单
 *
 * @example
 * const {
 *   publishForm,
 *   publishing,
 *   publishContent,
 *   refreshHistory,
 * } = usePublishing()
 */

import { ref, reactive, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import type { PublishRecord } from "@/api/modules/content";
import {
  handleApiError,
  showWarning,
} from "@/utils/error-handler";
import { createLogger } from "@/utils/logger";
const log = createLogger("usePublishing");

// 选项接口
export interface UsePublishingOptions {
  /** 是否与 workflow store 同步状态 */
  syncWithWorkflowStore?: boolean;
  /** 预选的内容ID */
  preSelectedContentId?: string | null;
}

/** 发布进度项类型 */
export interface PublishProgressItem {
  name: string;
  label: string;
  icon: string;
  progress: number;
  status: string;
  message: string;
}

/**
 * usePublishing - 发布逻辑组合式函数
 *
 * 与创作中心集成：
 * - 支持通过 syncWithWorkflowStore 选项与 workflow store 同步状态
 * - 支持通过 preSelectedContentId 预选内容
 * - 提供 getRecentItems 方法获取最近发布项目（最多5条）
 *
 * @param {UsePublishingOptions} options - 配置选项
 * @returns {Object} 发布相关的状态和方法
 */
export function usePublishing(options: UsePublishingOptions = {}) {
  const { syncWithWorkflowStore = false, preSelectedContentId = null } =
    options;
  // 响应式状态
  const publishing = ref(false);
  const historyLoading = ref(false);
  const publishProgress = ref<PublishProgressItem[]>([]);
  const historyData = ref<any[]>([]);
  const availableContents = ref<any[]>([]);
  const availablePlatforms = ref<any[]>([]);

  // 表单数据
  const publishForm = reactive({
    contentId: "",
    platforms: [] as string[],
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
   *
   * 按平台逐个调用单平台发布接口；单平台失败只标记该平台进度并继续，
   * 不弹阻塞对话框（避免多平台时连开 N 个弹窗）。全部完成后：
   * - 有成功的：静默刷新历史 + 重置表单 + 汇总 toast
   * - 全部失败：保留表单（便于用户从历史里逐条重试）+ 汇总警告
   *
   * @param formRef - 表单引用（可选，用于发布前校验）
   */
  const publishContent = async (formRef?: any) => {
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

      // 按平台逐个发布（后端单平台接口）
      let successCount = 0;
      let failedCount = 0;
      for (const platform of publishForm.platforms) {
        const platformProgress = publishProgress.value.find((p) => p.name === platform);
        if (platformProgress) platformProgress.progress = 50;

        try {
          await api.publishing.publish({
            content_id: publishForm.contentId,
            platform,
          });

          if (platformProgress) {
            platformProgress.progress = 100;
            platformProgress.status = "success";
            platformProgress.message = "发布成功";
          }
          successCount++;
        } catch (error) {
          // 单平台失败：仅标记该平台，继续下一个；重试入口见历史记录 retryPublish
          if (platformProgress) {
            platformProgress.progress = 100;
            platformProgress.status = "exception";
            platformProgress.message = "发布失败";
          }
          log.error(`发布到 ${platform} 失败:`, error);
          failedCount++;
        }
      }

      const total = publishForm.platforms.length;
      // 收尾：有成功的才刷新历史 + 重置表单
      if (successCount > 0) {
        await refreshHistory(true);
        resetForm();
        if (failedCount === 0) {
          ElMessage.success(`已成功发布到全部 ${total} 个平台`);
        } else {
          showWarning("部分平台发布失败", [
            `成功 ${successCount}/${total}`,
            "失败的平台可在历史记录中重试",
          ]);
        }
      } else {
        showWarning("发布失败", [
          `全部 ${total} 个平台均发布失败`,
          "请在历史记录中查看错误并重试",
        ]);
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
   * @param silent - 静默刷新（不弹"已刷新"toast），发布收尾调用时传 true 避免刷屏
   */
  const refreshHistory = async (silent = false) => {
    try {
      historyLoading.value = true;

      const response = await api.publishing.getList({
        page: pagination.currentPage,
        size: pagination.pageSize,
      });

      historyData.value = response.data?.items || [];
      pagination.total = response.data?.total || 0;

      if (!silent) {
        ElMessage.success("历史记录已刷新");
      }
    } catch (error) {
        handleApiError(error, "刷新历史记录", () => refreshHistory(silent));
    } finally {
      historyLoading.value = false;
    }
  };

  /**
   * 重试发布
   * @param record - 发布记录
   */
  const retryPublish = async (record: Pick<PublishRecord, "content_id" | "platform">) => {
    try {
      await ElMessageBox.confirm("确定要重试发布此内容吗？", "确认操作", {
        type: "warning",
      });

      // 设置表单数据
      publishForm.contentId = record.content_id;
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
   * @param record - 发布记录
   * @returns 是否删除成功
   */
  const deleteRecord = async (record: PublishRecord) => {
    try {
      await ElMessageBox.confirm("确定要删除此发布记录吗？", "确认删除", {
        type: "warning",
      });

      // 调用删除API（后端按数字 id 删除，API 层做 parseInt，这里统一转字符串）
      await api.publishing.deleteRecord(String(record.id));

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
        // onRetry 不关心返回值，丢弃 deleteRecord 的 boolean 以匹配回调签名
        handleApiError(error, "删除发布记录", () => {
          void deleteRecord(record);
        });
      }
      return false;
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
   * @returns 最近发布项目列表
   */
  const getRecentItems = (): PublishRecord[] => {
    return historyData.value.slice(0, 5);
  };

  /**
   * 设置内容选择
   * 用于从生成标签页传递内容时自动填充
   * @param contentId - 内容ID
   */
  const setContentId = (contentId: string) => {
    if (contentId) {
      publishForm.contentId = contentId;
    }
  };

  /**
   * 检查是否有选中的内容
   * 用于启用/禁用发布按钮
   * @returns 是否有选中内容
   */
  const hasSelectedContent = (): boolean => {
    return !!publishForm.contentId;
  };

  /** 单平台进度的快照（用于同步到 workflow store） */
  type PlatformProgressSnapshot = {
    progress: number;
    status: string;
    message: string;
  };

  /**
   * 获取发布进度（按平台）
   * @returns 平台进度映射
   */
  const getPlatformProgress = (): Record<string, PlatformProgressSnapshot> => {
    const progressMap: Record<string, PlatformProgressSnapshot> = {};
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
          const progressMap: Record<string, PlatformProgressSnapshot> = {};
          progress.forEach((p) => {
            progressMap[p.name] = {
              progress: p.progress,
              status: p.status,
              message: p.message,
            };
          });
          workflowStore.updatePublishingState({
            platformProgress: progressMap,
          } as unknown as Record<string, unknown>);
        },
        { deep: true },
      );

      // 监听历史数据变化，更新最近项目
      watch(
        historyData,
        (data) => {
          workflowStore.updatePublishingState({
            recentItems: data.slice(0, 5),
          } as unknown as Record<string, unknown>);
        },
        { deep: true },
      );

      // 监听 workflow store 中的选中生成内容，自动填充内容选择
      watch(
        () => workflowStore.selectedGenerationId,
        (contentId) => {
          if (contentId) {
            setContentId(String(contentId));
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
