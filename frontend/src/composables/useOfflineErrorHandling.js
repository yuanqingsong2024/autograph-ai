/**
 * useOfflineErrorHandling - 离线错误处理组合式函数
 *
 * 集成离线处理和错误处理，提供统一的网络错误和离线状态管理
 *
 * Validates: Requirements 7.2
 */

import { computed, onMounted, onUnmounted } from "vue";
import { useOfflineHandler } from "@/utils/offline-handler";
import { dataCollectionErrorHandler } from "@/utils/data-collection-error-handler";

/**
 * 离线错误处理组合式函数
 * @returns {Object} 离线错误处理相关的状态和方法
 */
export function useOfflineErrorHandling() {
  const {
    isOffline,
    isOnline,
    offlineDuration,
    operationQueue,
    queueSize,
    hasQueuedOperations,
    offlineStats,
    on,
    off,
  } = useOfflineHandler();

  // 计算属性
  const systemStatus = computed(() => {
    if (isOffline.value) {
      return {
        status: "offline",
        message: "网络离线",
        severity: "high",
        icon: "⚠️",
      };
    }
    if (hasQueuedOperations.value) {
      return {
        status: "syncing",
        message: `正在同步 ${queueSize.value} 个操作`,
        severity: "medium",
        icon: "🔄",
      };
    }
    return {
      status: "online",
      message: "网络正常",
      severity: "low",
      icon: "✓",
    };
  });

  /**
   * 处理API错误，考虑离线状态
   * @param {Error} error - 错误对象
   * @param {Object} options - 选项
   * @returns {Object} 错误信息
   */
  const handleApiErrorWithOfflineSupport = (error, options = {}) => {
    const {
      context = "操作",
      showNotification = true,
      queueIfOffline = true,
      onRetry = null,
    } = options;

    // 如果离线且允许队列化，则将操作加入队列
    if (isOffline.value && queueIfOffline && options.operation) {
      const { offlineHandler } = require("@/utils/offline-handler");
      const operationId = offlineHandler.queueOperation(options.operation);

      if (operationId) {
        return {
          queued: true,
          operationId,
          message: "网络离线，操作已加入队列",
        };
      }
    }

    // 使用数据采集错误处理器处理错误
    return dataCollectionErrorHandler.handleError(error, {
      context,
      showNotification,
      onRetry,
    });
  };

  /**
   * 检查网络连接并返回状态
   * @returns {Object} 网络状态信息
   */
  const checkNetworkStatus = () => {
    return {
      isOnline: isOnline.value,
      isOffline: isOffline.value,
      offlineDuration: offlineDuration.value,
      queueSize: queueSize.value,
      hasQueuedOperations: hasQueuedOperations.value,
      systemStatus: systemStatus.value,
    };
  };

  /**
   * 获取离线统计信息
   * @returns {Object} 统计信息
   */
  const getOfflineStats = () => {
    return {
      ...offlineStats.value,
      errorLog: dataCollectionErrorHandler.getErrorLog(),
      errorStats: dataCollectionErrorHandler.getErrorStats(),
    };
  };

  /**
   * 初始化离线事件监听
   */
  const initializeOfflineListeners = () => {
    // 监听离线事件
    on("offline", (data) => {
      console.log("[Offline] Network disconnected", data);
    });

    // 监听在线事件
    on("online", (data) => {
      console.log("[Online] Network restored", data);
    });
  };

  /**
   * 清理离线事件监听
   */
  const cleanupOfflineListeners = () => {
    // 清理监听器
    off("offline", null);
    off("online", null);
  };

  // 生命周期钩子
  onMounted(() => {
    initializeOfflineListeners();
  });

  onUnmounted(() => {
    cleanupOfflineListeners();
  });

  return {
    // 状态
    isOffline,
    isOnline,
    offlineDuration,
    operationQueue,
    queueSize,
    hasQueuedOperations,
    systemStatus,
    offlineStats,

    // 方法
    handleApiErrorWithOfflineSupport,
    checkNetworkStatus,
    getOfflineStats,
    initializeOfflineListeners,
    cleanupOfflineListeners,
  };
}

export default useOfflineErrorHandling;
