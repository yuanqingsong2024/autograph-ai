/**
 * useAutoSave - 自动保存组合式函数
 *
 * 提供自动保存、偏好设置持久化、表单数据恢复和跨标签页同步功能
 *
 * @example
 * const {
 *   registerAutoSave,
 *   saveNow,
 *   getSaveStatus,
 *   setPreference,
 *   getPreference,
 *   saveFormData,
 *   recoverFormData
 * } = useAutoSave()
 */

import { ref, reactive, onMounted, onBeforeUnmount, watch } from "vue";
import {
  AutoSaveManager,
  PreferencePersistenceManager,
  FormDataRecoveryManager,
  CrossTabSyncManager,
} from "@/utils/auto-save-manager";

/** 保存状态条目 */
interface SaveStatusEntry {
  isSaving: boolean;
  error: string | null;
  lastSaveTime?: number;
}

/** 失败保存条目 */
interface FailedSaveEntry {
  error: string;
  timestamp: number;
}

/** 跨标签页更新条目 */
interface CrossTabUpdateEntry {
  value: unknown;
  timestamp: number;
  source: string;
}

/** registerAutoSave 透传选项 */
interface RegisterAutoSavePassthroughOptions {
  onCrossTabUpdate?: (value: unknown) => void;
  debounceDelay?: number;
}

// 全局实例
let globalAutoSaveManager: AutoSaveManager | null = null;
let globalPreferenceManager: PreferencePersistenceManager | null = null;
let globalFormRecoveryManager: FormDataRecoveryManager | null = null;
let globalCrossTabSyncManager: CrossTabSyncManager | null = null;

/**
 * 初始化全局管理器
 */
function initializeGlobalManagers() {
  if (!globalAutoSaveManager) {
    globalAutoSaveManager = new AutoSaveManager({
      debounceDelay: 2000,
      maxRetries: 3,
      retryDelay: 1000,
      backoffMultiplier: 2,
      storagePrefix: "autosave_",
    });
  }

  if (!globalPreferenceManager) {
    globalPreferenceManager = new PreferencePersistenceManager({
      storagePrefix: "preference_",
    });
  }

  if (!globalFormRecoveryManager) {
    globalFormRecoveryManager = new FormDataRecoveryManager({
      storagePrefix: "form_recovery_",
    });
  }

  if (!globalCrossTabSyncManager) {
    globalCrossTabSyncManager = new CrossTabSyncManager({
      channelName: "app_sync_channel",
    });
  }
}

export function useAutoSave() {
  // 初始化全局管理器
  initializeGlobalManagers();

  // 本地状态
  const saveStatuses = reactive<Record<string, SaveStatusEntry>>({});
  const failedSaves = reactive<Record<string, FailedSaveEntry>>({});
  const crossTabUpdates = reactive<Record<string, CrossTabUpdateEntry>>({});

  /**
   * 注册自动保存
   */
  const registerAutoSave = (
    key: string,
    saveFunction: (data: unknown) => Promise<void> | void,
    options: RegisterAutoSavePassthroughOptions = {},
  ) => {
    const autoSaveFn = globalAutoSaveManager!.registerAutoSave(
      key,
      saveFunction,
      {
        onSaveStart: () => {
          saveStatuses[key] = { isSaving: true, error: null };
        },
        onSaveSuccess: () => {
          saveStatuses[key] = {
            isSaving: false,
            error: null,
            lastSaveTime: Date.now(),
          };
          if (failedSaves[key]) {
            delete failedSaves[key];
          }
        },
        onSaveError: (error: unknown) => {
          const msg = (error as Error)?.message || String(error);
          saveStatuses[key] = { isSaving: false, error: msg };
          failedSaves[key] = {
            error: msg,
            timestamp: Date.now(),
          };
        },
        onCrossTabUpdate: (value: unknown) => {
          crossTabUpdates[key] = {
            value,
            timestamp: Date.now(),
            source: "cross-tab",
          };
          if (options.onCrossTabUpdate) {
            options.onCrossTabUpdate(value);
          }
        },
        ...options,
      },
    );

    return autoSaveFn;
  };

  /**
   * 立即保存
   */
  const saveNow = async (key: string, data: unknown) => {
    await globalAutoSaveManager!.saveNow(key, data);
  };

  /**
   * 获取保存状态
   */
  const getSaveStatus = (key: string) => {
    return saveStatuses[key] || { isSaving: false, error: null };
  };

  /**
   * 获取所有保存状态
   */
  const getAllSaveStatus = () => {
    return { ...saveStatuses };
  };

  /**
   * 设置偏好
   */
  const setPreference = (key: string, value: unknown) => {
    globalPreferenceManager!.setPreference(key, value);
  };

  /**
   * 获取偏好
   */
  const getPreference = (key: string, defaultValue: unknown = null) => {
    return globalPreferenceManager!.getPreference(key, defaultValue);
  };

  /**
   * 加载所有偏好
   */
  const loadAllPreferences = () => {
    globalPreferenceManager!.loadAllPreferences();
  };

  /**
   * 监听偏好变更
   */
  const onPreferenceChange = (
    key: string,
    callback: (value: unknown) => void,
  ) => {
    return globalPreferenceManager!.onPreferenceChange(key, callback);
  };

  /**
   * 删除偏好
   */
  const deletePreference = (key: string) => {
    globalPreferenceManager!.deletePreference(key);
  };

  /**
   * 保存表单数据
   */
  const saveFormData = (formId: string, data: unknown) => {
    globalFormRecoveryManager!.saveFormData(formId, data);
  };

  /**
   * 恢复表单数据
   */
  const recoverFormData = (formId: string) => {
    return globalFormRecoveryManager!.recoverFormData(formId);
  };

  /**
   * 检查是否有未保存的数据
   */
  const hasUnsavedData = (formId: string) => {
    return globalFormRecoveryManager!.hasUnsavedData(formId);
  };

  /**
   * 清除表单数据
   */
  const clearFormData = (formId: string) => {
    globalFormRecoveryManager!.clearFormData(formId);
  };

  /**
   * 设置页面卸载前保存
   */
  const setupBeforeUnloadSave = (
    formId: string,
    getFormDataFn: () => unknown,
  ) => {
    return globalFormRecoveryManager!.setupBeforeUnloadSave(
      formId,
      getFormDataFn,
    );
  };

  /**
   * 注册表单恢复回调
   */
  const onFormRecovery = (formId: string, callback: (data: unknown) => void) => {
    return globalFormRecoveryManager!.onFormRecovery(formId, callback);
  };

  /**
   * 广播跨标签页更新
   */
  const broadcastCrossTabUpdate = (key: string, value: unknown) => {
    globalCrossTabSyncManager!.broadcastUpdate(key, value);
  };

  /**
   * 监听跨标签页同步
   */
  const onCrossTabSync = (
    key: string,
    callback: (value: unknown, source: string) => void,
  ) => {
    return globalCrossTabSyncManager!.onSync(key, callback);
  };

  /**
   * 清理资源
   */
  const cleanup = () => {
    globalAutoSaveManager!.destroy();
    globalCrossTabSyncManager!.destroy();
  };

  // 组件卸载时清理
  onBeforeUnmount(() => {
    // 不在这里清理全局实例，因为可能有其他组件在使用
  });

  return {
    // 自动保存
    registerAutoSave,
    saveNow,
    getSaveStatus,
    getAllSaveStatus,

    // 偏好设置
    setPreference,
    getPreference,
    loadAllPreferences,
    onPreferenceChange,
    deletePreference,

    // 表单数据恢复
    saveFormData,
    recoverFormData,
    hasUnsavedData,
    clearFormData,
    setupBeforeUnloadSave,
    onFormRecovery,

    // 跨标签页同步
    broadcastCrossTabUpdate,
    onCrossTabSync,

    // 工具
    cleanup,
  };
}

export default useAutoSave;
