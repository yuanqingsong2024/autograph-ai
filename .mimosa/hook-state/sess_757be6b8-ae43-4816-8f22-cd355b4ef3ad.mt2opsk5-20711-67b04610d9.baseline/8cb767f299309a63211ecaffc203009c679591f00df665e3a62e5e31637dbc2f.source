/**
 * Auto-Save Manager
 * 自动保存和数据持久化管理器
 *
 * 功能:
 * 1. 自动保存 - 2秒不活动后自动保存
 * 2. 偏好设置持久化 - localStorage持久化
 * 3. 表单数据恢复 - 浏览器关闭前保存，下次访问恢复
 * 4. 跨标签页同步 - 使用BroadcastChannel或localStorage事件
 * 5. 保存重试机制 - 自动重试失败的保存，指数退避策略
 */

import { LocalStorageCache } from "./cache-manager";

/** 保存回调集合 */
interface SaveCallback {
  saveFunction: (data: unknown) => Promise<void> | void;
  onSaveStart?: () => void;
  onSaveSuccess?: () => void;
  onSaveError?: (error: unknown) => void;
  onCrossTabUpdate?: (value: unknown) => void;
}

/** 单个 key 的保存状态 */
interface SaveStatus {
  isSaving: boolean;
  lastSaveTime: number | null;
  lastSaveSuccess: boolean;
  errorCount: number;
}

/** 失败保存记录 */
interface FailedSave {
  data: unknown;
  error: unknown;
  timestamp: number;
  retryCount: number;
}

/** AutoSaveManager 构造选项 */
interface AutoSaveManagerOptions {
  debounceDelay?: number;
  maxRetries?: number;
  retryDelay?: number;
  backoffMultiplier?: number;
  storagePrefix?: string;
  persistenceKey?: string;
}

/** 跨标签页消息 */
interface CrossTabMessage {
  type: string;
  key: string;
  value?: unknown;
  source?: string;
  timestamp?: number;
}

/** registerAutoSave 选项 */
interface RegisterAutoSaveOptions {
  onSaveStart?: () => void;
  onSaveSuccess?: () => void;
  onSaveError?: (error: unknown) => void;
  onCrossTabUpdate?: (value: unknown) => void;
  debounceDelay?: number;
}

/**
 * 自动保存管理器
 */
export class AutoSaveManager {
  // 配置项
  debounceDelay: number;
  maxRetries: number;
  retryDelay: number;
  backoffMultiplier: number;
  storagePrefix: string;
  persistenceKey: string;

  // 运行时状态
  debounceTimers: Map<string, ReturnType<typeof setTimeout>>;
  retryQueues: Map<string, ReturnType<typeof setTimeout>>;
  saveCallbacks: Map<string, SaveCallback>;
  cache: LocalStorageCache;
  broadcastChannel: BroadcastChannel | null;
  saveStatus: Map<string, SaveStatus>;
  failedSaves: Map<string, FailedSave>;

  constructor(options: AutoSaveManagerOptions = {}) {
    this.debounceDelay = options.debounceDelay || 2000; // 2秒不活动后保存
    this.maxRetries = options.maxRetries || 3;
    this.retryDelay = options.retryDelay || 1000; // 初始重试延迟
    this.backoffMultiplier = options.backoffMultiplier || 2; // 指数退避倍数
    this.storagePrefix = options.storagePrefix || "autosave_";
    this.persistenceKey = options.persistenceKey || "autosave_data";

    this.debounceTimers = new Map();
    this.retryQueues = new Map();
    this.saveCallbacks = new Map();
    this.cache = new LocalStorageCache({ prefix: this.storagePrefix });
    this.broadcastChannel = null;
    this.saveStatus = new Map(); // 保存状态跟踪
    this.failedSaves = new Map(); // 失败的保存记录

    // 初始化BroadcastChannel用于跨标签页同步
    this._initBroadcastChannel();
  }

  /**
   * 初始化BroadcastChannel
   */
  _initBroadcastChannel() {
    try {
      if (typeof BroadcastChannel !== "undefined") {
        this.broadcastChannel = new BroadcastChannel("autosave_channel");
        this.broadcastChannel.onmessage = (event) => {
          this._handleCrossTabMessage(event.data);
        };
      }
    } catch (error) {
      console.warn(
        "BroadcastChannel not available, using localStorage events:",
        error,
      );
      // 降级到localStorage事件
      window.addEventListener("storage", (event) => {
        this._handleStorageEvent(event);
      });
    }
  }

  /**
   * 处理跨标签页消息
   */
  _handleCrossTabMessage(data: CrossTabMessage) {
    if (data.type === "autosave_update") {
      // 触发更新回调
      const callback = this.saveCallbacks.get(data.key);
      if (callback && callback.onCrossTabUpdate) {
        callback.onCrossTabUpdate(data.value);
      }
    }
  }

  /**
   * 处理localStorage事件（跨标签页同步降级方案）
   */
  _handleStorageEvent(event: StorageEvent) {
    if (event.key && event.key.startsWith(this.storagePrefix)) {
      const key = event.key.substring(this.storagePrefix.length);
      const callback = this.saveCallbacks.get(key);
      if (callback && callback.onCrossTabUpdate) {
        try {
          const value = JSON.parse(event.newValue || "null");
          callback.onCrossTabUpdate(value);
        } catch (error) {
          console.error("Failed to parse cross-tab update:", error);
        }
      }
    }
  }

  /**
   * 广播跨标签页更新
   */
  _broadcastUpdate(key: string, value: unknown) {
    if (this.broadcastChannel) {
      try {
        this.broadcastChannel.postMessage({
          type: "autosave_update",
          key,
          value,
          timestamp: Date.now(),
        });
      } catch (error) {
        console.warn("Failed to broadcast update:", error);
      }
    }
  }

  /**
   * 注册自动保存
   * @param {string} key - 数据键
   * @param {Function} saveFunction - 保存函数，返回Promise
   * @param {Object} options - 选项
   * @param {Function} options.onSaveStart - 保存开始回调
   * @param {Function} options.onSaveSuccess - 保存成功回调
   * @param {Function} options.onSaveError - 保存失败回调
   * @param {Function} options.onCrossTabUpdate - 跨标签页更新回调
   * @param {number} options.debounceDelay - 防抖延迟（毫秒）
   */
  registerAutoSave(
    key: string,
    saveFunction: (data: unknown) => Promise<void> | void,
    options: RegisterAutoSaveOptions = {},
  ) {
    const debounceDelay = options.debounceDelay || this.debounceDelay;

    // 保存回调
    this.saveCallbacks.set(key, {
      saveFunction,
      onSaveStart: options.onSaveStart,
      onSaveSuccess: options.onSaveSuccess,
      onSaveError: options.onSaveError,
      onCrossTabUpdate: options.onCrossTabUpdate,
    });

    // 初始化保存状态
    this.saveStatus.set(key, {
      isSaving: false,
      lastSaveTime: null,
      lastSaveSuccess: false,
      errorCount: 0,
    });

    // 返回触发自动保存的函数
    return (data: unknown) => {
      this._triggerAutoSave(key, data, debounceDelay);
    };
  }

  /**
   * 触发自动保存
   */
  _triggerAutoSave(key: string, data: unknown, debounceDelay: number) {
    // 清除现有的防抖计时器
    if (this.debounceTimers.has(key)) {
      clearTimeout(this.debounceTimers.get(key)!);
    }

    // 设置新的防抖计时器
    const timer = setTimeout(async () => {
      await this._performSave(key, data);
    }, debounceDelay);

    this.debounceTimers.set(key, timer);
  }

  /**
   * 执行保存
   */
  async _performSave(key: string, data: unknown) {
    const callback = this.saveCallbacks.get(key);
    if (!callback) return;

    const status = this.saveStatus.get(key);
    if (!status) return;
    status.isSaving = true;

    // 触发保存开始回调
    if (callback.onSaveStart) {
      callback.onSaveStart();
    }

    try {
      // 执行保存函数
      await callback.saveFunction(data);

      // 保存成功
      status.lastSaveTime = Date.now();
      status.lastSaveSuccess = true;
      status.errorCount = 0;

      // 清除失败记录
      this.failedSaves.delete(key);

      // 触发保存成功回调
      if (callback.onSaveSuccess) {
        callback.onSaveSuccess();
      }

      // 广播跨标签页更新
      this._broadcastUpdate(key, data);
    } catch (error) {
      console.error(`Auto-save failed for key: ${key}`, error);

      status.errorCount++;
      status.lastSaveSuccess = false;

      // 记录失败的保存
      this.failedSaves.set(key, {
        data,
        error,
        timestamp: Date.now(),
        retryCount: 0,
      });

      // 触发保存失败回调
      if (callback.onSaveError) {
        callback.onSaveError(error);
      }

      // 启动重试机制
      this._scheduleRetry(key, data);
    } finally {
      status.isSaving = false;
    }
  }

  /**
   * 调度重试
   */
  _scheduleRetry(key: string, data: unknown) {
    const failedSave = this.failedSaves.get(key);
    if (!failedSave) return;

    if (failedSave.retryCount >= this.maxRetries) {
      console.error(`Max retries reached for key: ${key}`);
      return;
    }

    // 计算重试延迟（指数退避）
    const delay =
      this.retryDelay * Math.pow(this.backoffMultiplier, failedSave.retryCount);

    // 清除现有的重试计时器
    if (this.retryQueues.has(key)) {
      clearTimeout(this.retryQueues.get(key)!);
    }

    // 设置新的重试计时器
    const timer = setTimeout(async () => {
      failedSave.retryCount++;
      console.log(
        `Retrying save for key: ${key} (attempt ${failedSave.retryCount}/${this.maxRetries})`,
      );
      await this._performSave(key, data);
    }, delay);

    this.retryQueues.set(key, timer);
  }

  /**
   * 立即保存（不等待防抖）
   */
  async saveNow(key: string, data: unknown) {
    // 清除防抖计时器
    if (this.debounceTimers.has(key)) {
      clearTimeout(this.debounceTimers.get(key)!);
      this.debounceTimers.delete(key);
    }

    // 执行保存
    await this._performSave(key, data);
  }

  /**
   * 获取保存状态
   */
  getSaveStatus(key: string): SaveStatus | null {
    return this.saveStatus.get(key) || null;
  }

  /**
   * 获取所有保存状态
   */
  getAllSaveStatus() {
    return Object.fromEntries(this.saveStatus);
  }

  /**
   * 清理资源
   */
  destroy() {
    // 清除所有防抖计时器
    for (const timer of this.debounceTimers.values()) {
      clearTimeout(timer);
    }
    this.debounceTimers.clear();

    // 清除所有重试计时器
    for (const timer of this.retryQueues.values()) {
      clearTimeout(timer);
    }
    this.retryQueues.clear();

    // 关闭BroadcastChannel
    if (this.broadcastChannel) {
      this.broadcastChannel.close();
    }

    // 清除回调
    this.saveCallbacks.clear();
    this.saveStatus.clear();
    this.failedSaves.clear();
  }
}

/** PreferencePersistenceManager 构造选项 */
interface PreferencePersistenceOptions {
  storagePrefix?: string;
}

/**
 * 偏好设置持久化管理器
 */
export class PreferencePersistenceManager {
  storagePrefix: string;
  cache: LocalStorageCache;
  preferences: Map<string, unknown>;
  changeCallbacks: Map<string, Array<(value: unknown) => void>>;

  constructor(options: PreferencePersistenceOptions = {}) {
    this.storagePrefix = options.storagePrefix || "preference_";
    this.cache = new LocalStorageCache({ prefix: this.storagePrefix });
    this.preferences = new Map();
    this.changeCallbacks = new Map();
  }

  /**
   * 设置偏好
   */
  setPreference(key: string, value: unknown) {
    this.preferences.set(key, value);
    this.cache.set(key, value);

    // 触发变更回调
    const callbacks = this.changeCallbacks.get(key) || [];
    callbacks.forEach((callback) => callback(value));
  }

  /**
   * 获取偏好
   */
  getPreference(key: string, defaultValue: unknown = null) {
    // 先从内存获取
    if (this.preferences.has(key)) {
      return this.preferences.get(key);
    }

    // 从localStorage获取
    const value = this.cache.get(key);
    if (value !== null) {
      this.preferences.set(key, value);
      return value;
    }

    return defaultValue;
  }

  /**
   * 加载所有偏好
   */
  loadAllPreferences() {
    const keys = this.cache.keys();
    keys.forEach((key) => {
      const value = this.cache.get(key);
      if (value !== null) {
        this.preferences.set(key, value);
      }
    });
  }

  /**
   * 监听偏好变更
   */
  onPreferenceChange(key: string, callback: (value: unknown) => void) {
    if (!this.changeCallbacks.has(key)) {
      this.changeCallbacks.set(key, []);
    }
    this.changeCallbacks.get(key)!.push(callback);

    // 返回取消监听函数
    return () => {
      const callbacks = this.changeCallbacks.get(key);
      if (!callbacks) return;
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    };
  }

  /**
   * 删除偏好
   */
  deletePreference(key: string) {
    this.preferences.delete(key);
    this.cache.delete(key);
  }

  /**
   * 清空所有偏好
   */
  clearAllPreferences() {
    this.preferences.clear();
    this.cache.clear();
  }
}

/** 表单恢复数据条目 */
interface FormRecoveryEntry {
  data: unknown;
  timestamp: number;
}

/** FormDataRecoveryManager 构造选项 */
interface FormDataRecoveryOptions {
  storagePrefix?: string;
}

/**
 * 表单数据恢复管理器
 */
export class FormDataRecoveryManager {
  storagePrefix: string;
  cache: LocalStorageCache;
  formData: Map<string, FormRecoveryEntry>;
  recoveryCallbacks: Map<string, Array<(data: unknown) => void>>;

  constructor(options: FormDataRecoveryOptions = {}) {
    this.storagePrefix = options.storagePrefix || "form_recovery_";
    this.cache = new LocalStorageCache({ prefix: this.storagePrefix });
    this.formData = new Map();
    this.recoveryCallbacks = new Map();
  }

  /**
   * 保存表单数据
   */
  saveFormData(formId: string, data: unknown) {
    this.formData.set(formId, {
      data,
      timestamp: Date.now(),
    });
    this.cache.set(formId, data);
  }

  /**
   * 恢复表单数据
   */
  recoverFormData(formId: string): unknown {
    // 先从内存获取
    if (this.formData.has(formId)) {
      return this.formData.get(formId)!.data;
    }

    // 从localStorage获取
    const data = this.cache.get(formId);
    if (data !== null) {
      this.formData.set(formId, {
        data,
        timestamp: Date.now(),
      });
      return data;
    }

    return null;
  }

  /**
   * 检查是否有未保存的数据
   */
  hasUnsavedData(formId: string) {
    return this.formData.has(formId) || this.cache.has(formId);
  }

  /**
   * 清除表单数据
   */
  clearFormData(formId: string) {
    this.formData.delete(formId);
    this.cache.delete(formId);
  }

  /**
   * 清除所有表单数据
   */
  clearAllFormData() {
    this.formData.clear();
    this.cache.clear();
  }

  /**
   * 注册恢复回调
   */
  onFormRecovery(formId: string, callback: (data: unknown) => void) {
    if (!this.recoveryCallbacks.has(formId)) {
      this.recoveryCallbacks.set(formId, []);
    }
    this.recoveryCallbacks.get(formId)!.push(callback);

    // 返回取消注册函数
    return () => {
      const callbacks = this.recoveryCallbacks.get(formId);
      if (!callbacks) return;
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    };
  }

  /**
   * 触发恢复回调
   */
  triggerRecovery(formId: string, data: unknown) {
    const callbacks = this.recoveryCallbacks.get(formId) || [];
    callbacks.forEach((callback) => callback(data));
  }

  /**
   * 在页面卸载前保存数据
   */
  setupBeforeUnloadSave(
    formId: string,
    getFormDataFn: () => unknown,
  ) {
    const handleBeforeUnload = () => {
      const data = getFormDataFn();
      if (data) {
        this.saveFormData(formId, data);
      }
    };

    window.addEventListener("beforeunload", handleBeforeUnload);

    // 返回移除监听器的函数
    return () => {
      window.removeEventListener("beforeunload", handleBeforeUnload);
    };
  }
}

/** 冲突解决函数类型：本地值 vs 远程值，返回胜出值 */
type ConflictResolver = (
  local: { timestamp: number; value: unknown },
  remote: { timestamp: number; value: unknown },
) => unknown;

/** CrossTabSyncManager 构造选项 */
interface CrossTabSyncOptions {
  channelName?: string;
  conflictResolver?: ConflictResolver;
}

/**
 * 跨标签页同步管理器
 */
export class CrossTabSyncManager {
  channelName: string;
  broadcastChannel: BroadcastChannel | null;
  syncCallbacks: Map<string, (value: unknown, source: string) => void>;
  conflictResolver: ConflictResolver;

  constructor(options: CrossTabSyncOptions = {}) {
    this.channelName = options.channelName || "app_sync_channel";
    this.broadcastChannel = null;
    this.syncCallbacks = new Map();
    this.conflictResolver =
      options.conflictResolver || this._defaultConflictResolver;

    this._initBroadcastChannel();
  }

  /**
   * 初始化BroadcastChannel
   */
  _initBroadcastChannel() {
    try {
      if (typeof BroadcastChannel !== "undefined") {
        this.broadcastChannel = new BroadcastChannel(this.channelName);
        this.broadcastChannel.onmessage = (event) => {
          this._handleMessage(event.data);
        };
      }
    } catch (error) {
      console.warn("BroadcastChannel not available:", error);
    }
  }

  /**
   * 处理消息
   */
  _handleMessage(data: CrossTabMessage) {
    if (data.type === "sync_update") {
      const callback = this.syncCallbacks.get(data.key);
      if (callback) {
        callback(data.value, data.source || "");
      }
    }
  }

  /**
   * 广播更新
   */
  broadcastUpdate(key: string, value: unknown) {
    if (this.broadcastChannel) {
      try {
        this.broadcastChannel.postMessage({
          type: "sync_update",
          key,
          value,
          source: window.location.href,
          timestamp: Date.now(),
        });
      } catch (error) {
        console.warn("Failed to broadcast update:", error);
      }
    }
  }

  /**
   * 注册同步回调
   */
  onSync(
    key: string,
    callback: (value: unknown, source: string) => void,
  ) {
    this.syncCallbacks.set(key, callback);

    // 返回取消注册函数
    return () => {
      this.syncCallbacks.delete(key);
    };
  }

  /**
   * 默认冲突解决策略（最后写入获胜）
   */
  _defaultConflictResolver(
    local: { timestamp: number; value: unknown },
    remote: { timestamp: number; value: unknown },
  ): unknown {
    return remote.timestamp > local.timestamp ? remote.value : local.value;
  }

  /**
   * 设置自定义冲突解决策略
   */
  setConflictResolver(resolver: ConflictResolver) {
    this.conflictResolver = resolver;
  }

  /**
   * 关闭同步
   */
  destroy() {
    if (this.broadcastChannel) {
      this.broadcastChannel.close();
    }
    this.syncCallbacks.clear();
  }
}

/** PersistenceManager 构造选项（透传给各子管理器） */
interface PersistenceManagerOptions {
  autoSave?: AutoSaveManagerOptions;
  preferences?: PreferencePersistenceOptions;
  formRecovery?: FormDataRecoveryOptions;
  crossTabSync?: CrossTabSyncOptions;
}

/**
 * 统一的持久化管理器
 */
export class PersistenceManager {
  autoSave: AutoSaveManager;
  preferences: PreferencePersistenceManager;
  formRecovery: FormDataRecoveryManager;
  crossTabSync: CrossTabSyncManager;

  constructor(options: PersistenceManagerOptions = {}) {
    this.autoSave = new AutoSaveManager(options.autoSave);
    this.preferences = new PreferencePersistenceManager(options.preferences);
    this.formRecovery = new FormDataRecoveryManager(options.formRecovery);
    this.crossTabSync = new CrossTabSyncManager(options.crossTabSync);
  }

  /**
   * 销毁所有管理器
   */
  destroy() {
    this.autoSave.destroy();
    this.crossTabSync.destroy();
  }
}

export default PersistenceManager;
