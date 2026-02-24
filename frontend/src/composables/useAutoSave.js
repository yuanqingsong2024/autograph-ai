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

// 全局实例
let globalAutoSaveManager = null;
let globalPreferenceManager = null;
let globalFormRecoveryManager = null;
let globalCrossTabSyncManager = null;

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
  const saveStatuses = reactive({});
  const failedSaves = reactive({});
  const crossTabUpdates = reactive({});

  /**
   * 注册自动保存
   */
  const registerAutoSave = (key, saveFunction, options = {}) => {
    const autoSaveFn = globalAutoSaveManager.registerAutoSave(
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
        onSaveError: (error) => {
          saveStatuses[key] = { isSaving: false, error: error.message };
          failedSaves[key] = {
            error: error.message,
            timestamp: Date.now(),
          };
        },
        onCrossTabUpdate: (value) => {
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
  const saveNow = async (key, data) => {
    await globalAutoSaveManager.saveNow(key, data);
  };

  /**
   * 获取保存状态
   */
  const getSaveStatus = (key) => {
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
  const setPreference = (key, value) => {
    globalPreferenceManager.setPreference(key, value);
  };

  /**
   * 获取偏好
   */
  const getPreference = (key, defaultValue = null) => {
    return globalPreferenceManager.getPreference(key, defaultValue);
  };

  /**
   * 加载所有偏好
   */
  const loadAllPreferences = () => {
    globalPreferenceManager.loadAllPreferences();
  };

  /**
   * 监听偏好变更
   */
  const onPreferenceChange = (key, callback) => {
    return globalPreferenceManager.onPreferenceChange(key, callback);
  };

  /**
   * 删除偏好
   */
  const deletePreference = (key) => {
    globalPreferenceManager.deletePreference(key);
  };

  /**
   * 保存表单数据
   */
  const saveFormData = (formId, data) => {
    globalFormRecoveryManager.saveFormData(formId, data);
  };

  /**
   * 恢复表单数据
   */
  const recoverFormData = (formId) => {
    return globalFormRecoveryManager.recoverFormData(formId);
  };

  /**
   * 检查是否有未保存的数据
   */
  const hasUnsavedData = (formId) => {
    return globalFormRecoveryManager.hasUnsavedData(formId);
  };

  /**
   * 清除表单数据
   */
  const clearFormData = (formId) => {
    globalFormRecoveryManager.clearFormData(formId);
  };

  /**
   * 设置页面卸载前保存
   */
  const setupBeforeUnloadSave = (formId, getFormDataFn) => {
    return globalFormRecoveryManager.setupBeforeUnloadSave(
      formId,
      getFormDataFn,
    );
  };

  /**
   * 注册表单恢复回调
   */
  const onFormRecovery = (formId, callback) => {
    return globalFormRecoveryManager.onFormRecovery(formId, callback);
  };

  /**
   * 广播跨标签页更新
   */
  const broadcastCrossTabUpdate = (key, value) => {
    globalCrossTabSyncManager.broadcastUpdate(key, value);
  };

  /**
   * 监听跨标签页同步
   */
  const onCrossTabSync = (key, callback) => {
    return globalCrossTabSyncManager.onSync(key, callback);
  };

  /**
   * 清理资源
   */
  const cleanup = () => {
    globalAutoSaveManager.destroy();
    globalCrossTabSyncManager.destroy();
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
