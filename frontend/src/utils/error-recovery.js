/**
 * Error Recovery System
 * 自动错误恢复系统 - 错误状态自动清除、功能自动恢复、重试机制
 *
 * 功能：
 * - 错误状态自动清除（基于时间或条件）
 * - 功能自动恢复（恢复到错误前的状态）
 * - 智能重试机制（指数退避、条件判断）
 * - 错误恢复监控和统计
 * - 恢复失败处理和降级策略
 *
 * Validates: Requirements 7.5
 */

import { ref, computed, watch } from "vue";
import { ElMessage, ElNotification } from "element-plus";
import { logError, LogLevel } from "./error-logger";

/**
 * 恢复策略类型
 */
export const RecoveryStrategy = {
  IMMEDIATE: "immediate", // 立即恢复
  DELAYED: "delayed", // 延迟恢复
  EXPONENTIAL_BACKOFF: "exponential_backoff", // 指数退避
  LINEAR_BACKOFF: "linear_backoff", // 线性退避
  MANUAL: "manual", // 手动恢复
};

/**
 * 恢复状态
 */
export const RecoveryStatus = {
  IDLE: "idle", // 空闲
  RECOVERING: "recovering", // 恢复中
  RECOVERED: "recovered", // 已恢复
  FAILED: "failed", // 恢复失败
  CANCELLED: "cancelled", // 已取消
};

/**
 * 错误恢复系统类
 */
export class ErrorRecoverySystem {
  constructor(options = {}) {
    // 配置
    this.autoRecoveryEnabled = options.autoRecoveryEnabled !== false;
    this.autoRecoveryDelay = options.autoRecoveryDelay || 3000; // 3秒后自动恢复
    this.maxRecoveryAttempts = options.maxRecoveryAttempts || 3;
    this.recoveryStrategy =
      options.recoveryStrategy || RecoveryStrategy.EXPONENTIAL_BACKOFF;
    this.baseRetryDelay = options.baseRetryDelay || 1000;
    this.maxRetryDelay = options.maxRetryDelay || 30000;
    this.errorStateClearDelay = options.errorStateClearDelay || 5000; // 5秒后清除错误状态

    // 状态
    this.errorStates = ref(new Map()); // 错误状态映射
    this.recoveryStates = ref(new Map()); // 恢复状态映射
    this.recoveryTimers = new Map(); // 恢复定时器
    this.stateBackups = new Map(); // 状态备份（用于恢复）

    // 恢复处理器注册表
    this.recoveryHandlers = new Map();

    // 统计信息
    this.stats = ref({
      totalErrors: 0,
      totalRecovered: 0,
      totalRecoveryFailed: 0,
      totalRecoveryAttempts: 0,
      averageRecoveryTime: 0,
      recoveryTimes: [],
    });

    // 监听器
    this.listeners = new Map();
  }

  /**
   * 注册错误恢复处理器
   * @param {string} errorCode - 错误代码
   * @param {Function} handler - 恢复处理函数
   */
  registerRecoveryHandler(errorCode, handler) {
    if (typeof handler !== "function") {
      throw new Error("Recovery handler must be a function");
    }
    this.recoveryHandlers.set(errorCode, handler);
  }

  /**
   * 注册多个恢复处理器
   * @param {Object} handlers - 处理器映射
   */
  registerRecoveryHandlers(handlers) {
    Object.entries(handlers).forEach(([errorCode, handler]) => {
      this.registerRecoveryHandler(errorCode, handler);
    });
  }

  /**
   * 记录错误状态
   * @param {string} errorId - 错误ID
   * @param {Object} errorInfo - 错误信息
   * @param {Object} options - 选项
   */
  recordErrorState(errorId, errorInfo, options = {}) {
    const {
      context = "unknown",
      severity = "medium",
      recoverable = true,
      stateBackup = null,
      autoRecover = this.autoRecoveryEnabled,
      recoveryDelay = this.autoRecoveryDelay,
    } = options;

    // 创建错误状态
    const errorState = {
      id: errorId,
      code: errorInfo.code || "UNKNOWN_ERROR",
      message: errorInfo.message || "Unknown error",
      context,
      severity,
      recoverable,
      timestamp: Date.now(),
      stateBackup,
      autoRecover,
      recoveryDelay,
      recoveryAttempts: 0,
      maxRecoveryAttempts: this.maxRecoveryAttempts,
      lastRecoveryAttempt: null,
      recoveryStatus: RecoveryStatus.IDLE,
      error: errorInfo,
    };

    // 保存错误状态
    this.errorStates.value.set(errorId, errorState);
    this.stats.value.totalErrors++;

    // 备份状态（用于恢复）
    if (stateBackup) {
      this.stateBackups.set(errorId, stateBackup);
    }

    // 触发错误记录事件
    this.emit("error-recorded", errorState);

    // 如果启用自动恢复，设置恢复定时器
    if (autoRecover && recoverable) {
      this.scheduleRecovery(errorId, recoveryDelay);
    }

    return errorState;
  }

  /**
   * 安排恢复
   * @param {string} errorId - 错误ID
   * @param {number} delay - 延迟时间（毫秒）
   */
  scheduleRecovery(errorId, delay = this.autoRecoveryDelay) {
    // 清除已存在的定时器
    if (this.recoveryTimers.has(errorId)) {
      clearTimeout(this.recoveryTimers.get(errorId));
    }

    // 设置新的恢复定时器
    const timerId = setTimeout(() => {
      this.attemptRecovery(errorId);
    }, delay);

    this.recoveryTimers.set(errorId, timerId);
  }

  /**
   * 尝试恢复
   * @param {string} errorId - 错误ID
   */
  async attemptRecovery(errorId) {
    const errorState = this.errorStates.value.get(errorId);
    if (!errorState) {
      return;
    }

    // 检查错误是否可恢复
    if (!errorState.recoverable) {
      return;
    }

    // 检查是否已达到最大重试次数
    if (errorState.recoveryAttempts >= errorState.maxRecoveryAttempts) {
      this.handleRecoveryFailure(errorId, "Max recovery attempts exceeded");
      return;
    }

    try {
      // 更新恢复状态
      errorState.recoveryStatus = RecoveryStatus.RECOVERING;
      errorState.recoveryAttempts++;
      errorState.lastRecoveryAttempt = Date.now();
      this.stats.value.totalRecoveryAttempts++;

      // 触发恢复开始事件
      this.emit("recovery-started", {
        errorId,
        attempt: errorState.recoveryAttempts,
        maxAttempts: errorState.maxRecoveryAttempts,
      });

      // 获取恢复处理器
      const handler = this.recoveryHandlers.get(errorState.code);

      if (handler) {
        // 使用自定义恢复处理器
        await handler(errorState, this.stateBackups.get(errorId));
      } else {
        // 使用默认恢复策略
        await this.executeDefaultRecovery(errorState);
      }

      // 标记为已恢复
      errorState.recoveryStatus = RecoveryStatus.RECOVERED;
      this.stats.value.totalRecovered++;

      // 计算恢复时间
      const recoveryTime = Date.now() - errorState.timestamp;
      this.stats.value.recoveryTimes.push(recoveryTime);
      this.updateAverageRecoveryTime();

      // 触发恢复成功事件
      this.emit("recovery-succeeded", {
        errorId,
        recoveryTime,
        attempt: errorState.recoveryAttempts,
      });

      // 显示恢复成功消息
      ElMessage.success(`错误已自动恢复：${errorState.message}`);

      // 安排错误状态清除
      this.scheduleErrorStateClear(errorId);
    } catch (error) {
      // 恢复失败
      errorState.recoveryStatus = RecoveryStatus.FAILED;

      // 触发恢复失败事件
      this.emit("recovery-failed", {
        errorId,
        attempt: errorState.recoveryAttempts,
        error: error.message,
      });

      // 如果还有重试次数，安排下次恢复
      if (errorState.recoveryAttempts < errorState.maxRecoveryAttempts) {
        const nextDelay = this.calculateNextRetryDelay(
          errorState.recoveryAttempts,
          this.recoveryStrategy,
        );

        ElMessage.warning(
          `错误恢复失败，${Math.floor(nextDelay / 1000)}秒后重试...`,
        );

        this.scheduleRecovery(errorId, nextDelay);
      } else {
        // 所有恢复尝试都失败了
        this.handleRecoveryFailure(errorId, error.message);
      }
    }
  }

  /**
   * 执行默认恢复策略
   * @param {Object} errorState - 错误状态
   */
  async executeDefaultRecovery(errorState) {
    // 根据错误代码执行相应的恢复操作
    switch (errorState.code) {
      case "NETWORK_TIMEOUT":
      case "NETWORK_ERROR":
      case "NETWORK_OFFLINE":
        // 网络错误 - 重新连接
        await this.recoverNetworkError(errorState);
        break;

      case "API_CONNECTION_FAILED":
        // API连接失败 - 重新测试连接
        await this.recoverAPIConnectionError(errorState);
        break;

      case "COLLECTION_FAILED":
      case "PLATFORM_NOT_AVAILABLE":
        // 采集失败 - 重新尝试采集
        await this.recoverCollectionError(errorState);
        break;

      case "RATE_LIMIT_EXCEEDED":
        // 限流 - 等待后重试
        await this.recoverRateLimitError(errorState);
        break;

      case "STORAGE_ERROR":
        // 存储错误 - 清理存储后重试
        await this.recoverStorageError(errorState);
        break;

      default:
        // 其他错误 - 基本恢复（清除错误状态）
        await this.recoverGenericError(errorState);
    }
  }

  /**
   * 恢复网络错误
   * @param {Object} errorState - 错误状态
   */
  async recoverNetworkError(errorState) {
    // 检查网络连接
    if (!navigator.onLine) {
      throw new Error("Network is still offline");
    }

    // 等待网络稳定
    await new Promise((resolve) => setTimeout(resolve, 1000));

    // 验证网络连接
    try {
      const response = await fetch("/api/health", { method: "HEAD" });
      if (!response.ok) {
        throw new Error("Health check failed");
      }
    } catch (error) {
      throw new Error("Network recovery failed: " + error.message);
    }
  }

  /**
   * 恢复API连接错误
   * @param {Object} errorState - 错误状态
   */
  async recoverAPIConnectionError(errorState) {
    // 重新测试API连接
    if (window.__apiConfigManager && window.__apiConfigManager.testConnection) {
      try {
        await window.__apiConfigManager.testConnection();
      } catch (error) {
        throw new Error("API connection recovery failed: " + error.message);
      }
    } else {
      throw new Error("API config manager not available");
    }
  }

  /**
   * 恢复采集错误
   * @param {Object} errorState - 错误状态
   */
  async recoverCollectionError(errorState) {
    // 恢复采集状态
    if (
      window.__dataCollectionManager &&
      window.__dataCollectionManager.resetCollectionState
    ) {
      try {
        await window.__dataCollectionManager.resetCollectionState();
      } catch (error) {
        throw new Error("Collection recovery failed: " + error.message);
      }
    } else {
      throw new Error("Data collection manager not available");
    }
  }

  /**
   * 恢复限流错误
   * @param {Object} errorState - 错误状态
   */
  async recoverRateLimitError(errorState) {
    // 限流错误需要等待更长时间
    const waitTime = 60000; // 等待60秒
    await new Promise((resolve) => setTimeout(resolve, waitTime));
  }

  /**
   * 恢复存储错误
   * @param {Object} errorState - 错误状态
   */
  async recoverStorageError(errorState) {
    try {
      // 清理过期的存储数据
      const keys = Object.keys(localStorage);
      const now = Date.now();
      const maxAge = 7 * 24 * 60 * 60 * 1000; // 7天

      keys.forEach((key) => {
        try {
          const item = localStorage.getItem(key);
          if (item) {
            const data = JSON.parse(item);
            if (data.timestamp && now - data.timestamp > maxAge) {
              localStorage.removeItem(key);
            }
          }
        } catch (e) {
          // 忽略解析错误
        }
      });

      // 检查存储空间
      const testKey = "__storage_test__";
      try {
        localStorage.setItem(testKey, "test");
        localStorage.removeItem(testKey);
      } catch (error) {
        throw new Error("Storage space is full");
      }
    } catch (error) {
      throw new Error("Storage recovery failed: " + error.message);
    }
  }

  /**
   * 恢复通用错误
   * @param {Object} errorState - 错误状态
   */
  async recoverGenericError(errorState) {
    // 基本恢复 - 只是清除错误状态
    // 实际的恢复逻辑由应用层处理
    await new Promise((resolve) => setTimeout(resolve, 500));
  }

  /**
   * 处理恢复失败
   * @param {string} errorId - 错误ID
   * @param {string} reason - 失败原因
   */
  handleRecoveryFailure(errorId, reason) {
    const errorState = this.errorStates.value.get(errorId);
    if (!errorState) {
      return;
    }

    errorState.recoveryStatus = RecoveryStatus.FAILED;
    this.stats.value.totalRecoveryFailed++;

    // 触发恢复最终失败事件
    this.emit("recovery-final-failed", {
      errorId,
      reason,
      attempts: errorState.recoveryAttempts,
    });

    // 显示失败通知
    ElNotification({
      title: "错误恢复失败",
      message: `无法自动恢复错误：${errorState.message}。请手动处理或联系技术支持。`,
      type: "error",
      duration: 0,
      position: "top-right",
    });

    // 记录错误日志
    logError(new Error(`Recovery failed: ${reason}`), {
      context: `Error Recovery: ${errorState.code}`,
      module: "error_recovery",
      level: LogLevel.ERROR,
      metadata: {
        errorId,
        errorCode: errorState.code,
        attempts: errorState.recoveryAttempts,
        reason,
      },
    });
  }

  /**
   * 安排错误状态清除
   * @param {string} errorId - 错误ID
   */
  scheduleErrorStateClear(errorId, delay = this.errorStateClearDelay) {
    setTimeout(() => {
      this.clearErrorState(errorId);
    }, delay);
  }

  /**
   * 清除错误状态
   * @param {string} errorId - 错误ID
   */
  clearErrorState(errorId) {
    const errorState = this.errorStates.value.get(errorId);
    if (!errorState) {
      return;
    }

    // 清除定时器
    if (this.recoveryTimers.has(errorId)) {
      clearTimeout(this.recoveryTimers.get(errorId));
      this.recoveryTimers.delete(errorId);
    }

    // 清除状态备份
    this.stateBackups.delete(errorId);

    // 从错误状态映射中移除
    this.errorStates.value.delete(errorId);

    // 触发错误状态清除事件
    this.emit("error-state-cleared", {
      errorId,
      recoveryStatus: errorState.recoveryStatus,
    });
  }

  /**
   * 手动触发恢复
   * @param {string} errorId - 错误ID
   */
  manualRecover(errorId) {
    const errorState = this.errorStates.value.get(errorId);
    if (!errorState) {
      ElMessage.error("Error not found");
      return;
    }

    if (!errorState.recoverable) {
      ElMessage.error("This error is not recoverable");
      return;
    }

    // 重置恢复尝试计数
    errorState.recoveryAttempts = 0;
    errorState.recoveryStatus = RecoveryStatus.IDLE;

    // 立即尝试恢复
    this.attemptRecovery(errorId);
  }

  /**
   * 取消恢复
   * @param {string} errorId - 错误ID
   */
  cancelRecovery(errorId) {
    const errorState = this.errorStates.value.get(errorId);
    if (!errorState) {
      return;
    }

    // 清除定时器
    if (this.recoveryTimers.has(errorId)) {
      clearTimeout(this.recoveryTimers.get(errorId));
      this.recoveryTimers.delete(errorId);
    }

    // 更新状态
    errorState.recoveryStatus = RecoveryStatus.CANCELLED;

    // 触发取消事件
    this.emit("recovery-cancelled", { errorId });

    ElMessage.info("Error recovery cancelled");
  }

  /**
   * 计算下次重试延迟
   * @param {number} attemptNumber - 尝试次数
   * @param {string} strategy - 重试策略
   * @returns {number} 延迟时间（毫秒）
   */
  calculateNextRetryDelay(attemptNumber, strategy = this.recoveryStrategy) {
    switch (strategy) {
      case RecoveryStrategy.IMMEDIATE:
        return 0;

      case RecoveryStrategy.DELAYED:
        return this.baseRetryDelay;

      case RecoveryStrategy.EXPONENTIAL_BACKOFF:
        return Math.min(
          this.baseRetryDelay * Math.pow(2, attemptNumber),
          this.maxRetryDelay,
        );

      case RecoveryStrategy.LINEAR_BACKOFF:
        return Math.min(
          this.baseRetryDelay * (attemptNumber + 1),
          this.maxRetryDelay,
        );

      default:
        return this.baseRetryDelay;
    }
  }

  /**
   * 更新平均恢复时间
   */
  updateAverageRecoveryTime() {
    if (this.stats.value.recoveryTimes.length === 0) {
      this.stats.value.averageRecoveryTime = 0;
      return;
    }

    const sum = this.stats.value.recoveryTimes.reduce((a, b) => a + b, 0);
    this.stats.value.averageRecoveryTime = Math.round(
      sum / this.stats.value.recoveryTimes.length,
    );
  }

  /**
   * 获取错误状态
   * @param {string} errorId - 错误ID
   * @returns {Object|null} 错误状态
   */
  getErrorState(errorId) {
    return this.errorStates.value.get(errorId) || null;
  }

  /**
   * 获取所有错误状态
   * @returns {Array} 错误状态数组
   */
  getAllErrorStates() {
    return Array.from(this.errorStates.value.values());
  }

  /**
   * 获取恢复统计
   * @returns {Object} 统计信息
   */
  getRecoveryStats() {
    return {
      ...this.stats.value,
      activeErrors: this.errorStates.value.size,
      pendingRecoveries: Array.from(this.recoveryTimers.keys()).length,
    };
  }

  /**
   * 重置统计信息
   */
  resetStats() {
    this.stats.value = {
      totalErrors: 0,
      totalRecovered: 0,
      totalRecoveryFailed: 0,
      totalRecoveryAttempts: 0,
      averageRecoveryTime: 0,
      recoveryTimes: [],
    };
  }

  /**
   * 注册事件监听器
   * @param {string} event - 事件名称
   * @param {Function} callback - 回调函数
   */
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event).push(callback);
  }

  /**
   * 移除事件监听器
   * @param {string} event - 事件名称
   * @param {Function} callback - 回调函数
   */
  off(event, callback) {
    if (!this.listeners.has(event)) return;

    const callbacks = this.listeners.get(event);
    const index = callbacks.indexOf(callback);
    if (index > -1) {
      callbacks.splice(index, 1);
    }
  }

  /**
   * 触发事件
   * @param {string} event - 事件名称
   * @param {*} data - 事件数据
   */
  emit(event, data) {
    if (!this.listeners.has(event)) return;

    this.listeners.get(event).forEach((callback) => {
      try {
        callback(data);
      } catch (error) {
        console.error(`Event listener error for "${event}":`, error);
      }
    });
  }

  /**
   * 销毁错误恢复系统
   */
  destroy() {
    // 清除所有定时器
    this.recoveryTimers.forEach((timerId) => clearTimeout(timerId));
    this.recoveryTimers.clear();

    // 清除所有状态
    this.errorStates.value.clear();
    this.recoveryStates.value.clear();
    this.stateBackups.clear();
    this.listeners.clear();
  }
}

/**
 * 创建全局错误恢复系统实例
 */
export const errorRecoverySystem = new ErrorRecoverySystem({
  autoRecoveryEnabled: true,
  autoRecoveryDelay: 3000,
  maxRecoveryAttempts: 3,
  recoveryStrategy: RecoveryStrategy.EXPONENTIAL_BACKOFF,
  baseRetryDelay: 1000,
  maxRetryDelay: 30000,
  errorStateClearDelay: 5000,
});

/**
 * 错误恢复组合式函数
 * @returns {Object} 错误恢复相关的状态和方法
 */
export function useErrorRecovery() {
  // 计算属性
  const errorCount = computed(() => errorRecoverySystem.errorStates.value.size);
  const hasErrors = computed(() => errorCount.value > 0);
  const recoveryStats = computed(() => errorRecoverySystem.getRecoveryStats());
  const allErrors = computed(() => errorRecoverySystem.getAllErrorStates());

  return {
    // 状态
    errorStates: errorRecoverySystem.errorStates,
    errorCount,
    hasErrors,
    recoveryStats,
    allErrors,

    // 方法
    recordErrorState: (errorId, errorInfo, options) =>
      errorRecoverySystem.recordErrorState(errorId, errorInfo, options),
    attemptRecovery: (errorId) => errorRecoverySystem.attemptRecovery(errorId),
    manualRecover: (errorId) => errorRecoverySystem.manualRecover(errorId),
    cancelRecovery: (errorId) => errorRecoverySystem.cancelRecovery(errorId),
    clearErrorState: (errorId) => errorRecoverySystem.clearErrorState(errorId),
    getErrorState: (errorId) => errorRecoverySystem.getErrorState(errorId),
    getAllErrorStates: () => errorRecoverySystem.getAllErrorStates(),
    getRecoveryStats: () => errorRecoverySystem.getRecoveryStats(),
    registerRecoveryHandler: (errorCode, handler) =>
      errorRecoverySystem.registerRecoveryHandler(errorCode, handler),
    registerRecoveryHandlers: (handlers) =>
      errorRecoverySystem.registerRecoveryHandlers(handlers),
    on: (event, callback) => errorRecoverySystem.on(event, callback),
    off: (event, callback) => errorRecoverySystem.off(event, callback),
    resetStats: () => errorRecoverySystem.resetStats(),
  };
}

export default {
  RecoveryStrategy,
  RecoveryStatus,
  ErrorRecoverySystem,
  errorRecoverySystem,
  useErrorRecovery,
};
