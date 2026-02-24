/**
 * useFormRecovery - 表单数据恢复组合式函数
 *
 * 功能：
 * 1. 自动保存表单数据到localStorage
 * 2. 页面卸载前保存未保存的数据
 * 3. 页面加载时恢复之前的表单数据
 * 4. 检测未保存的数据
 * 5. 清除恢复的数据
 *
 * @example
 * const {
 *   recoverFormData,
 *   saveFormData,
 *   hasUnsavedData,
 *   clearFormData,
 *   setupFormRecovery
 * } = useFormRecovery()
 */

import { ref, reactive, onMounted, onBeforeUnmount, watch } from "vue";
import { useAutoSave } from "./useAutoSave";

export function useFormRecovery() {
  const {
    saveFormData: autoSaveFormData,
    recoverFormData: autoRecoverFormData,
    hasUnsavedData: autoHasUnsavedData,
    clearFormData: autoClearFormData,
    setupBeforeUnloadSave,
    onFormRecovery,
  } = useAutoSave();

  // 恢复状态
  const recoveryState = reactive({
    hasRecoveredData: false,
    recoveredFormId: null,
    recoveredData: null,
    recoveryTime: null,
  });

  /**
   * 设置表单恢复
   */
  const setupFormRecovery = (formId, formDataRef, options = {}) => {
    const { autoSaveDelay = 1000, onRecovery = null, onSave = null } = options;

    // 尝试恢复数据
    const recoveredData = autoRecoverFormData(formId);
    if (recoveredData) {
      recoveryState.hasRecoveredData = true;
      recoveryState.recoveredFormId = formId;
      recoveryState.recoveredData = recoveredData;
      recoveryState.recoveryTime = Date.now();

      // 触发恢复回调
      if (onRecovery) {
        onRecovery(recoveredData);
      }

      // 触发自动恢复回调
      onFormRecovery(formId, (data) => {
        if (onRecovery) {
          onRecovery(data);
        }
      });
    }

    // 监听表单数据变化，自动保存
    watch(
      () => formDataRef.value,
      (newValue) => {
        if (newValue) {
          autoSaveFormData(formId, newValue);
          if (onSave) {
            onSave(newValue);
          }
        }
      },
      { deep: true, throttle: autoSaveDelay },
    );

    // 设置页面卸载前保存
    const removeBeforeUnloadListener = setupBeforeUnloadSave(
      formId,
      () => formDataRef.value,
    );

    // 返回清理函数
    return () => {
      removeBeforeUnloadListener();
    };
  };

  /**
   * 保存表单数据
   */
  const saveFormData = (formId, data) => {
    autoSaveFormData(formId, data);
  };

  /**
   * 恢复表单数据
   */
  const recoverFormData = (formId) => {
    return autoRecoverFormData(formId);
  };

  /**
   * 检查是否有未保存的数据
   */
  const hasUnsavedData = (formId) => {
    return autoHasUnsavedData(formId);
  };

  /**
   * 清除表单数据
   */
  const clearFormData = (formId) => {
    autoClearFormData(formId);
    if (recoveryState.recoveredFormId === formId) {
      recoveryState.hasRecoveredData = false;
      recoveryState.recoveredFormId = null;
      recoveryState.recoveredData = null;
      recoveryState.recoveryTime = null;
    }
  };

  /**
   * 接受恢复的数据（清除恢复标记）
   */
  const acceptRecovery = (formId) => {
    if (recoveryState.recoveredFormId === formId) {
      recoveryState.hasRecoveredData = false;
      recoveryState.recoveredFormId = null;
      recoveryState.recoveredData = null;
      recoveryState.recoveryTime = null;
    }
  };

  /**
   * 拒绝恢复的数据（清除恢复的数据）
   */
  const rejectRecovery = (formId) => {
    clearFormData(formId);
  };

  /**
   * 获取恢复状态
   */
  const getRecoveryStatus = () => {
    return {
      hasRecoveredData: recoveryState.hasRecoveredData,
      recoveredFormId: recoveryState.recoveredFormId,
      recoveredData: recoveryState.recoveredData,
      recoveryTime: recoveryState.recoveryTime,
    };
  };

  /**
   * 设置多个表单的恢复
   */
  const setupMultipleFormRecovery = (forms, options = {}) => {
    const cleanupFunctions = [];

    forms.forEach(({ formId, formDataRef, onRecovery, onSave }) => {
      const cleanup = setupFormRecovery(formId, formDataRef, {
        autoSaveDelay: options.autoSaveDelay,
        onRecovery,
        onSave,
      });
      cleanupFunctions.push(cleanup);
    });

    // 返回清理所有表单的函数
    return () => {
      cleanupFunctions.forEach((cleanup) => cleanup());
    };
  };

  /**
   * 批量清除表单数据
   */
  const clearMultipleFormData = (formIds) => {
    formIds.forEach((formId) => {
      clearFormData(formId);
    });
  };

  return {
    recoveryState,
    setupFormRecovery,
    saveFormData,
    recoverFormData,
    hasUnsavedData,
    clearFormData,
    acceptRecovery,
    rejectRecovery,
    getRecoveryStatus,
    setupMultipleFormRecovery,
    clearMultipleFormData,
  };
}

export default useFormRecovery;
