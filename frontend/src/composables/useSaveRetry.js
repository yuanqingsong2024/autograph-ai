/**
 * useSaveRetry - 保存重试机制组合式函数
 *
 * 功能：
 * 1. 自动重试失败的保存操作
 * 2. 指数退避策略
 * 3. 最大重试次数限制
 * 4. 重试状态跟踪
 * 5. 持续失败通知
 *
 * @example
 * const {
 *   registerSaveWithRetry,
 *   getRetryStatus,
 *   manualRetry,
 *   clearRetryQueue
 * } = useSaveRetry()
 */

import { ref, reactive, onBeforeUnmount } from "vue";
import { ElMessage, ElNotification } from "element-plus";

export function useSaveRetry() {
  // 重试队列
  const retryQueue = reactive({});

  // 重试状态
  const retryStatus = reactive({});

  // 重试计时器
  const retryTimers = new Map();

  /**
   * 注册带重试的保存
   */
  const registerSaveWithRetry = (key, saveFunction, options = {}) => {
    const {
      maxRetries = 3,
      initialDelay = 1000,
      backoffMultiplier = 2,
      maxDelay = 30000,
      onRetryStart = null,
      onRetrySuccess = null,
      onRetryFailed = null,
      onMaxRetriesReached = null,
    } = options;

    // 初始化重试状态
    retryStatus[key] = {
      isRetrying: false,
      retryCount: 0,
      maxRetries,
      lastError: null,
      lastRetryTime: null,
      nextRetryTime: null,
      totalAttempts: 0,
    };

    /**
     * 执行保存（带重试）
     */
    const performSaveWithRetry = async (data, isRetry = false) => {
      const status = retryStatus[key];

      if (!isRetry) {
        status.totalAttempts = 0;
        status.retryCount = 0;
      }

      status.totalAttempts++;

      try {
        // 执行保存函数
        const result = await saveFunction(data);

        // 保存成功
        status.isRetrying = false;
        status.retryCount = 0;
        status.lastError = null;

        // 清除重试队列
        if (retryQueue[key]) {
          delete retryQueue[key];
        }

        // 清除重试计时器
        if (retryTimers.has(key)) {
          clearTimeout(retryTimers.get(key));
          retryTimers.delete(key);
        }

        // 触发成功回调
        if (onRetrySuccess) {
          onRetrySuccess(result, status.totalAttempts);
        }

        return result;
      } catch (error) {
        console.error(`Save failed for key: ${key}`, error);

        status.lastError = error.message;
        status.lastRetryTime = Date.now();

        // 检查是否已达到最大重试次数
        if (status.retryCount >= maxRetries) {
          status.isRetrying = false;

          // 触发最大重试次数回调
          if (onMaxRetriesReached) {
            onMaxRetriesReached(error, status.totalAttempts);
          }

          // 显示持续失败通知
          ElNotification({
            title: "保存失败",
            message: `${key} 保存失败，已重试 ${status.totalAttempts} 次，请检查网络连接或稍后重试`,
            type: "error",
            duration: 0,
            onClick: () => {
              // 用户点击通知时可以手动重试
              manualRetry(key, data);
            },
          });

          // 触发失败回调
          if (onRetryFailed) {
            onRetryFailed(error, status.totalAttempts);
          }

          throw error;
        }

        // 计算重试延迟（指数退避）
        const delay = Math.min(
          initialDelay * Math.pow(backoffMultiplier, status.retryCount),
          maxDelay,
        );

        status.retryCount++;
        status.nextRetryTime = Date.now() + delay;

        // 触发重试开始回调
        if (onRetryStart) {
          onRetryStart(status.retryCount, delay);
        }

        // 记录到重试队列
        retryQueue[key] = {
          data,
          retryCount: status.retryCount,
          nextRetryTime: status.nextRetryTime,
          error: error.message,
        };

        // 清除现有的重试计时器
        if (retryTimers.has(key)) {
          clearTimeout(retryTimers.get(key));
        }

        // 设置新的重试计时器
        const timer = setTimeout(async () => {
          status.isRetrying = true;
          await performSaveWithRetry(data, true);
        }, delay);

        retryTimers.set(key, timer);

        throw error;
      }
    };

    return performSaveWithRetry;
  };

  /**
   * 手动重试
   */
  const manualRetry = async (key, data) => {
    const status = retryStatus[key];
    if (!status) {
      ElMessage.warning("未找到重试信息");
      return;
    }

    // 重置重试计数
    status.retryCount = 0;
    status.isRetrying = true;

    // 清除现有的重试计时器
    if (retryTimers.has(key)) {
      clearTimeout(retryTimers.get(key));
      retryTimers.delete(key);
    }

    // 立即重试
    const saveFunction = retryQueue[key]?.saveFunction;
    if (saveFunction) {
      try {
        await saveFunction(data);
        ElMessage.success("保存成功");
      } catch (error) {
        ElMessage.error("保存失败，请稍后重试");
      }
    }
  };

  /**
   * 获取重试状态
   */
  const getRetryStatus = (key) => {
    return retryStatus[key] || null;
  };

  /**
   * 获取所有重试状态
   */
  const getAllRetryStatus = () => {
    return { ...retryStatus };
  };

  /**
   * 获取重试队列
   */
  const getRetryQueue = () => {
    return { ...retryQueue };
  };

  /**
   * 清除重试队列
   */
  const clearRetryQueue = (key = null) => {
    if (key) {
      // 清除特定键的重试
      if (retryTimers.has(key)) {
        clearTimeout(retryTimers.get(key));
        retryTimers.delete(key);
      }
      delete retryQueue[key];
      delete retryStatus[key];
    } else {
      // 清除所有重试
      for (const timer of retryTimers.values()) {
        clearTimeout(timer);
      }
      retryTimers.clear();
      Object.keys(retryQueue).forEach((k) => delete retryQueue[k]);
      Object.keys(retryStatus).forEach((k) => delete retryStatus[k]);
    }
  };

  /**
   * 暂停重试
   */
  const pauseRetry = (key) => {
    const status = retryStatus[key];
    if (status) {
      status.isRetrying = false;
      if (retryTimers.has(key)) {
        clearTimeout(retryTimers.get(key));
        retryTimers.delete(key);
      }
    }
  };

  /**
   * 恢复重试
   */
  const resumeRetry = async (key, data) => {
    const status = retryStatus[key];
    if (!status) {
      ElMessage.warning("未找到重试信息");
      return;
    }

    status.isRetrying = true;

    // 立即重试
    const saveFunction = retryQueue[key]?.saveFunction;
    if (saveFunction) {
      try {
        await saveFunction(data);
      } catch (error) {
        // 错误已在registerSaveWithRetry中处理
      }
    }
  };

  /**
   * 获取待重试的项目数
   */
  const getPendingRetryCount = () => {
    return Object.keys(retryQueue).length;
  };

  /**
   * 检查是否有待重试的项目
   */
  const hasPendingRetries = () => {
    return getPendingRetryCount() > 0;
  };

  /**
   * 批量重试
   */
  const retryAll = async (dataMap) => {
    const results = {};

    for (const [key, data] of Object.entries(dataMap)) {
      try {
        await manualRetry(key, data);
        results[key] = { success: true };
      } catch (error) {
        results[key] = { success: false, error: error.message };
      }
    }

    return results;
  };

  /**
   * 获取重试统计信息
   */
  const getRetryStats = () => {
    const stats = {
      totalRetrying: 0,
      totalFailed: 0,
      totalAttempts: 0,
      averageRetries: 0,
    };

    Object.values(retryStatus).forEach((status) => {
      if (status.isRetrying) {
        stats.totalRetrying++;
      }
      if (status.lastError) {
        stats.totalFailed++;
      }
      stats.totalAttempts += status.totalAttempts || 0;
    });

    if (stats.totalFailed > 0) {
      stats.averageRetries = stats.totalAttempts / stats.totalFailed;
    }

    return stats;
  };

  // 组件卸载时清理
  onBeforeUnmount(() => {
    clearRetryQueue();
  });

  return {
    registerSaveWithRetry,
    manualRetry,
    getRetryStatus,
    getAllRetryStatus,
    getRetryQueue,
    clearRetryQueue,
    pauseRetry,
    resumeRetry,
    getPendingRetryCount,
    hasPendingRetries,
    retryAll,
    getRetryStats,
  };
}

export default useSaveRetry;
