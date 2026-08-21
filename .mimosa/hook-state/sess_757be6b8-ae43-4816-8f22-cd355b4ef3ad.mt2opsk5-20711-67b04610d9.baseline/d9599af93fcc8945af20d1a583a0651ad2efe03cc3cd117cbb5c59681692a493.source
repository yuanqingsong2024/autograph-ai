/**
 * Offline Handler
 * 离线状态管理和操作队列系统
 *
 * 功能：
 * - 离线状态检测和监听
 * - 离线指示器管理
 * - 操作队列和自动重试
 * - 网络恢复时自动同步
 *
 * Validates: Requirements 7.2
 */

import { ref, computed, type Ref } from "vue";
import { ElMessage, ElNotification } from "element-plus";

/**
 * 操作队列项的状态
 */
export const OperationStatus = {
  PENDING: "pending", // 待处理
  RETRYING: "retrying", // 重试中
  SUCCESS: "success", // 成功
  FAILED: "failed", // 失败
  CANCELLED: "cancelled", // 已取消
};

/**
 * 操作类型
 */
export const OperationType = {
  API_CALL: "api_call", // API调用
  DATA_SAVE: "data_save", // 数据保存
  CONFIG_UPDATE: "config_update", // 配置更新
  COLLECTION_START: "collection_start", // 采集开始
};

/** 队列操作项 */
export interface QueueItem {
  id: string;
  type: string;
  name: string;
  fn: (...args: any[]) => Promise<any>;
  args: any[];
  retries: number;
  maxRetries: number;
  status: string;
  createdAt: Date;
  updatedAt: Date;
  error: unknown | null;
  result: any;
}

/** OfflineHandler 构造选项 */
export interface OfflineHandlerOptions {
  maxQueueSize?: number;
  autoRetry?: boolean;
  maxRetries?: number;
  retryDelay?: number;
  maxRetryDelay?: number;
}

/** 离线统计信息 */
interface OfflineStats {
  totalQueued: number;
  totalSucceeded: number;
  totalFailed: number;
  totalRetried: number;
}

/**
 * 离线处理器类
 */
export class OfflineHandler {
  // 离线状态
  isOffline: Ref<boolean>;
  offlineStartTime: Ref<number | null>;
  offlineDuration: Ref<number>;

  // 操作队列
  operationQueue: Ref<QueueItem[]>;
  maxQueueSize: number;
  autoRetry: boolean;
  maxRetries: number;
  retryDelay: number;
  maxRetryDelay: number;

  // 监听器
  listeners: Map<string, Array<(data?: any) => void>>;
  retryTimers: Map<string, ReturnType<typeof setTimeout>>;

  // 统计信息
  stats: Ref<OfflineStats>;

  constructor(options: OfflineHandlerOptions = {}) {
    // 离线状态
    this.isOffline = ref(!navigator.onLine);
    this.offlineStartTime = ref(null);
    this.offlineDuration = ref(0);

    // 操作队列
    this.operationQueue = ref([]);
    this.maxQueueSize = options.maxQueueSize || 50;
    this.autoRetry = options.autoRetry !== false;
    this.maxRetries = options.maxRetries || 3;
    this.retryDelay = options.retryDelay || 2000; // 初始延迟2秒
    this.maxRetryDelay = options.maxRetryDelay || 30000; // 最大延迟30秒

    // 监听器
    this.listeners = new Map();
    this.retryTimers = new Map();

    // 统计信息
    this.stats = ref({
      totalQueued: 0,
      totalSucceeded: 0,
      totalFailed: 0,
      totalRetried: 0,
    });

    // 初始化事件监听
    this.initializeListeners();
  }

  /**
   * 初始化事件监听
   */
  initializeListeners() {
    // 监听在线/离线事件
    window.addEventListener("online", () => this.handleOnline());
    window.addEventListener("offline", () => this.handleOffline());

    // 定期更新离线时长
    setInterval(() => {
      if (this.isOffline.value && this.offlineStartTime.value) {
        this.offlineDuration.value = Date.now() - this.offlineStartTime.value;
      }
    }, 1000);
  }

  /**
   * 处理离线事件
   */
  handleOffline() {
    this.isOffline.value = true;
    this.offlineStartTime.value = Date.now();
    this.offlineDuration.value = 0;

    // 触发离线回调
    this.emit("offline", {
      timestamp: new Date(),
      queueSize: this.operationQueue.value.length,
    });

    // 显示离线通知
    this.showOfflineNotification();
  }

  /**
   * 处理在线事件
   */
  handleOnline() {
    const wasOffline = this.isOffline.value;
    this.isOffline.value = false;

    const offlineDuration = this.offlineDuration.value;
    this.offlineStartTime.value = null;
    this.offlineDuration.value = 0;

    // 触发在线回调
    this.emit("online", {
      timestamp: new Date(),
      offlineDuration,
      queueSize: this.operationQueue.value.length,
    });

    if (wasOffline) {
      // 显示恢复通知
      this.showOnlineNotification(offlineDuration);

      // 自动重试队列中的操作
      if (this.autoRetry && this.operationQueue.value.length > 0) {
        this.retryQueuedOperations();
      }
    }
  }

  /**
   * 显示离线通知
   */
  showOfflineNotification() {
    ElNotification({
      title: "网络连接已断开",
      message: "您已离线。系统将在网络恢复时自动重试待处理的操作。",
      type: "warning",
      duration: 0,
      position: "top-right",
      customClass: "offline-notification",
      icon: "⚠️",
    });
  }

  /**
   * 显示在线通知
   * @param {number} offlineDuration - 离线时长（毫秒）
   */
  showOnlineNotification(offlineDuration: number) {
    const minutes = Math.floor(offlineDuration / 60000);
    const seconds = Math.floor((offlineDuration % 60000) / 1000);

    let durationText = "";
    if (minutes > 0) {
      durationText = `${minutes}分钟${seconds}秒`;
    } else {
      durationText = `${seconds}秒`;
    }

    ElNotification({
      title: "网络已恢复",
      message: `网络连接已恢复（离线时长：${durationText}）。系统正在同步待处理的操作...`,
      type: "success",
      duration: 5000,
      position: "top-right",
      customClass: "online-notification",
      icon: "✓",
    });
  }

  /**
   * 添加操作到队列
   * @param {Object} operation - 操作对象
   * @returns {string} 操作ID
   */
  queueOperation(operation: { type?: string; name?: string; fn: (...args: any[]) => Promise<any>; args?: any[]; maxRetries?: number }) {
    // 检查队列大小
    if (this.operationQueue.value.length >= this.maxQueueSize) {
      ElMessage.error(`操作队列已满（最多${this.maxQueueSize}个操作）`);
      return null;
    }

    // 生成操作ID
    const operationId = this.generateOperationId();

    // 创建队列项
    const queueItem = {
      id: operationId,
      type: operation.type || OperationType.API_CALL,
      name: operation.name || "未命名操作",
      fn: operation.fn, // 操作函数
      args: operation.args || [],
      retries: 0,
      maxRetries: operation.maxRetries || this.maxRetries,
      status: OperationStatus.PENDING,
      createdAt: new Date(),
      updatedAt: new Date(),
      error: null,
      result: null,
    };

    // 添加到队列
    this.operationQueue.value.push(queueItem);
    this.stats.value.totalQueued++;

    // 如果在线，立即执行
    if (!this.isOffline.value) {
      this.executeOperation(operationId);
    } else {
      // 离线状态下，显示队列通知
      ElMessage.info(
        `操作已加入队列（${this.operationQueue.value.length}/${this.maxQueueSize}）`,
      );
    }

    return operationId;
  }

  /**
   * 执行单个操作
   * @param {string} operationId - 操作ID
   */
  async executeOperation(operationId: string) {
    const queueItem = this.operationQueue.value.find(
      (item) => item.id === operationId,
    );
    if (!queueItem) return;

    // 如果离线，不执行
    if (this.isOffline.value) {
      return;
    }

    try {
      queueItem.status = OperationStatus.RETRYING;
      queueItem.updatedAt = new Date();

      // 执行操作函数
      const result = await queueItem.fn(...queueItem.args);

      // 标记为成功
      queueItem.status = OperationStatus.SUCCESS;
      queueItem.result = result;
      queueItem.updatedAt = new Date();
      this.stats.value.totalSucceeded++;

      // 从队列中移除
      this.operationQueue.value = this.operationQueue.value.filter(
        (item) => item.id !== operationId,
      );

      ElMessage.success(`操作成功：${queueItem.name}`);
    } catch (error) {
      queueItem.error = error;
      queueItem.updatedAt = new Date();

      // 检查是否需要重试
      if (queueItem.retries < queueItem.maxRetries) {
        queueItem.retries++;
        this.stats.value.totalRetried++;

        // 计算重试延迟（指数退避）
        const delay = Math.min(
          this.retryDelay * Math.pow(2, queueItem.retries - 1),
          this.maxRetryDelay,
        );

        // 设置重试定时器
        const timerId = setTimeout(() => {
          this.executeOperation(operationId);
        }, delay);

        this.retryTimers.set(operationId, timerId);

        ElMessage.warning(
          `操作失败，${Math.floor(delay / 1000)}秒后重试：${queueItem.name}`,
        );
      } else {
        // 重试次数已用完
        queueItem.status = OperationStatus.FAILED;
        this.stats.value.totalFailed++;

        ElMessage.error(
          `操作失败（已重试${queueItem.retries}次）：${queueItem.name}`,
        );
      }
    }
  }

  /**
   * 重试队列中的所有操作
   */
  async retryQueuedOperations() {
    const pendingOperations = this.operationQueue.value.filter(
      (item) =>
        item.status === OperationStatus.PENDING ||
        item.status === OperationStatus.RETRYING,
    );

    if (pendingOperations.length === 0) {
      return;
    }

    ElMessage.info(`正在重试${pendingOperations.length}个待处理的操作...`);

    // 逐个执行操作
    for (const operation of pendingOperations) {
      await this.executeOperation(operation.id);
      // 添加延迟避免请求过于频繁
      await new Promise((resolve) => setTimeout(resolve, 500));
    }
  }

  /**
   * 取消操作
   * @param {string} operationId - 操作ID
   */
  cancelOperation(operationId: string) {
    const queueItem = this.operationQueue.value.find(
      (item) => item.id === operationId,
    );
    if (!queueItem) return;

    // 清除重试定时器
    if (this.retryTimers.has(operationId)) {
      clearTimeout(this.retryTimers.get(operationId));
      this.retryTimers.delete(operationId);
    }

    // 标记为已取消
    queueItem.status = OperationStatus.CANCELLED;
    queueItem.updatedAt = new Date();

    ElMessage.info(`已取消操作：${queueItem.name}`);
  }

  /**
   * 清空队列
   */
  clearQueue() {
    // 清除所有重试定时器
    this.retryTimers.forEach((timerId) => clearTimeout(timerId));
    this.retryTimers.clear();

    this.operationQueue.value = [];
  }

  /**
   * 获取队列中的操作
   * @param {Object} filters - 过滤条件
   * @returns {Array} 操作数组
   */
  getQueuedOperations(filters: { status?: string; type?: string } = {}) {
    let operations = [...this.operationQueue.value];

    if (filters.status) {
      operations = operations.filter((op) => op.status === filters.status);
    }

    if (filters.type) {
      operations = operations.filter((op) => op.type === filters.type);
    }

    return operations;
  }

  /**
   * 生成操作ID
   * @returns {string} 操作ID
   */
  generateOperationId() {
    const timestamp = Date.now().toString(36);
    const random = Math.random().toString(36).substring(2, 8);
    return `OP-${timestamp}-${random}`.toUpperCase();
  }

  /**
   * 注册事件监听器
   * @param {string} event - 事件名称
   * @param {Function} callback - 回调函数
   */
  on(event: string, callback: (data?: unknown) => void) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event)!.push(callback);
  }

  /**
   * 移除事件监听器
   * @param {string} event - 事件名称
   * @param {Function} callback - 回调函数
   */
  off(event: string, callback: (data?: unknown) => void) {
    const callbacks = this.listeners.get(event);
    if (!callbacks) return;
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
  emit(event: string, data?: any) {
    if (!this.listeners.has(event)) return;

    this.listeners.get(event)!.forEach((callback) => {
      try {
        callback(data);
      } catch (error) {
        console.error(`Event listener error for "${event}":`, error);
      }
    });
  }

  /**
   * 获取统计信息
   * @returns {Object} 统计信息
   */
  getStats() {
    return {
      ...this.stats.value,
      queueSize: this.operationQueue.value.length,
      isOffline: this.isOffline.value,
      offlineDuration: this.offlineDuration.value,
    };
  }

  /**
   * 重置统计信息
   */
  resetStats() {
    this.stats.value = {
      totalQueued: 0,
      totalSucceeded: 0,
      totalFailed: 0,
      totalRetried: 0,
    };
  }
}

/**
 * 创建全局离线处理器实例
 */
export const offlineHandler = new OfflineHandler({
  maxQueueSize: 50,
  autoRetry: true,
  maxRetries: 3,
  retryDelay: 2000,
  maxRetryDelay: 30000,
});

/**
 * 离线处理器组合式函数
 * @returns {Object} 离线处理相关的状态和方法
 */
export function useOfflineHandler() {
  // 计算属性
  const isOnline = computed(() => !offlineHandler.isOffline.value);
  const queueSize = computed(() => offlineHandler.operationQueue.value.length);
  const hasQueuedOperations = computed(() => queueSize.value > 0);
  const offlineStats = computed(() => offlineHandler.getStats());

  return {
    // 状态
    isOffline: offlineHandler.isOffline,
    isOnline,
    offlineStartTime: offlineHandler.offlineStartTime,
    offlineDuration: offlineHandler.offlineDuration,
    operationQueue: offlineHandler.operationQueue,
    queueSize,
    hasQueuedOperations,
    offlineStats,

    // 方法
    queueOperation: (operation: { type?: string; name?: string; fn: (...args: unknown[]) => Promise<unknown>; args?: unknown[]; maxRetries?: number }) => offlineHandler.queueOperation(operation),
    executeOperation: (operationId: string) =>
      offlineHandler.executeOperation(operationId),
    retryQueuedOperations: () => offlineHandler.retryQueuedOperations(),
    cancelOperation: (operationId: string) =>
      offlineHandler.cancelOperation(operationId),
    clearQueue: () => offlineHandler.clearQueue(),
    getQueuedOperations: (filters?: { status?: string; type?: string }) =>
      offlineHandler.getQueuedOperations(filters),
    on: (event: string, callback: (data?: unknown) => void) => offlineHandler.on(event, callback),
    off: (event: string, callback: (data?: unknown) => void) => offlineHandler.off(event, callback),
    getStats: () => offlineHandler.getStats(),
    resetStats: () => offlineHandler.resetStats(),
  };
}

export default {
  OperationStatus,
  OperationType,
  OfflineHandler,
  offlineHandler,
  useOfflineHandler,
};
