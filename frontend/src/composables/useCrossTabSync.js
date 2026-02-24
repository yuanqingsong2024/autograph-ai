/**
 * useCrossTabSync - 跨标签页同步组合式函数
 *
 * 功能：
 * 1. 使用BroadcastChannel进行跨标签页通信
 * 2. 降级到localStorage事件（不支持BroadcastChannel的浏览器）
 * 3. 自动冲突解决（最后写入获胜策略）
 * 4. 配置变更同步
 * 5. 状态同步
 *
 * @example
 * const {
 *   broadcastUpdate,
 *   onSync,
 *   syncState,
 *   setConflictResolver
 * } = useCrossTabSync()
 */

import { ref, reactive, onMounted, onBeforeUnmount, watch } from "vue";
import { useAutoSave } from "./useAutoSave";

export function useCrossTabSync() {
  const { broadcastCrossTabUpdate, onCrossTabSync } = useAutoSave();

  // 同步状态
  const syncState = reactive({
    isSupported: false,
    lastSyncTime: null,
    syncedKeys: new Set(),
    conflictCount: 0,
    syncErrors: [],
  });

  // 冲突解决器
  let conflictResolver = (local, remote) => {
    // 默认策略：最后写入获胜
    return remote.timestamp > local.timestamp ? remote.value : local.value;
  };

  /**
   * 初始化跨标签页同步
   */
  const initCrossTabSync = () => {
    // 检查BroadcastChannel支持
    if (typeof BroadcastChannel !== "undefined") {
      syncState.isSupported = true;
    } else {
      // 降级到localStorage事件
      syncState.isSupported = true;
      console.warn("BroadcastChannel not supported, using localStorage events");
    }
  };

  /**
   * 广播更新到其他标签页
   */
  const broadcastUpdate = (key, value, options = {}) => {
    const { includeTimestamp = true, includeSource = true } = options;

    const updateData = {
      value,
      timestamp: includeTimestamp ? Date.now() : null,
      source: includeSource ? window.location.href : null,
    };

    broadcastCrossTabUpdate(key, updateData);
    syncState.syncedKeys.add(key);
    syncState.lastSyncTime = Date.now();
  };

  /**
   * 监听跨标签页同步
   */
  const onSync = (key, callback, options = {}) => {
    const { resolveConflicts = true, onConflict = null } = options;

    return onCrossTabSync(key, (value, source) => {
      if (resolveConflicts && onConflict) {
        // 调用冲突解决回调
        onConflict(value, source);
      }

      // 调用同步回调
      callback(value, source);
    });
  };

  /**
   * 同步状态对象
   */
  const syncStateObject = (key, stateRef, options = {}) => {
    const {
      debounceDelay = 500,
      excludeKeys = [],
      includeKeys = null,
    } = options;

    let debounceTimer = null;

    // 监听本地状态变化
    watch(
      () => stateRef.value,
      (newValue) => {
        // 清除现有的防抖计时器
        if (debounceTimer) {
          clearTimeout(debounceTimer);
        }

        // 设置新的防抖计时器
        debounceTimer = setTimeout(() => {
          // 过滤要同步的字段
          let syncData = newValue;
          if (excludeKeys.length > 0 || includeKeys) {
            syncData = {};
            Object.entries(newValue).forEach(([k, v]) => {
              const shouldInclude = includeKeys
                ? includeKeys.includes(k)
                : !excludeKeys.includes(k);
              if (shouldInclude) {
                syncData[k] = v;
              }
            });
          }

          broadcastUpdate(key, syncData);
        }, debounceDelay);
      },
      { deep: true },
    );

    // 监听来自其他标签页的更新
    onSync(key, (value) => {
      if (value && typeof value === "object") {
        Object.assign(stateRef.value, value);
      }
    });

    // 返回清理函数
    return () => {
      if (debounceTimer) {
        clearTimeout(debounceTimer);
      }
    };
  };

  /**
   * 同步多个状态对象
   */
  const syncMultipleStates = (states, options = {}) => {
    const cleanupFunctions = [];

    states.forEach(({ key, stateRef, excludeKeys, includeKeys }) => {
      const cleanup = syncStateObject(key, stateRef, {
        debounceDelay: options.debounceDelay,
        excludeKeys: excludeKeys || [],
        includeKeys,
      });
      cleanupFunctions.push(cleanup);
    });

    // 返回清理所有状态的函数
    return () => {
      cleanupFunctions.forEach((cleanup) => cleanup());
    };
  };

  /**
   * 设置自定义冲突解决策略
   */
  const setConflictResolver = (resolver) => {
    conflictResolver = resolver;
  };

  /**
   * 处理冲突
   */
  const handleConflict = (key, localValue, remoteValue) => {
    const local = {
      value: localValue,
      timestamp: Date.now(),
    };

    const remote = {
      value: remoteValue,
      timestamp: Date.now(),
    };

    const resolvedValue = conflictResolver(local, remote);
    syncState.conflictCount++;

    return resolvedValue;
  };

  /**
   * 获取同步状态
   */
  const getSyncStatus = () => {
    return {
      isSupported: syncState.isSupported,
      lastSyncTime: syncState.lastSyncTime,
      syncedKeysCount: syncState.syncedKeys.size,
      conflictCount: syncState.conflictCount,
      errorCount: syncState.syncErrors.length,
    };
  };

  /**
   * 清除同步错误
   */
  const clearSyncErrors = () => {
    syncState.syncErrors = [];
  };

  /**
   * 记录同步错误
   */
  const recordSyncError = (error) => {
    syncState.syncErrors.push({
      message: error.message,
      timestamp: Date.now(),
    });

    // 只保留最近10个错误
    if (syncState.syncErrors.length > 10) {
      syncState.syncErrors.shift();
    }
  };

  /**
   * 强制同步（立即同步，不等待防抖）
   */
  const forceSync = (key, value) => {
    broadcastUpdate(key, value, { includeTimestamp: true });
  };

  /**
   * 等待其他标签页的同步
   */
  const waitForSync = (key, timeout = 5000) => {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        reject(new Error(`Sync timeout for key: ${key}`));
      }, timeout);

      const unsubscribe = onSync(key, (value) => {
        clearTimeout(timer);
        unsubscribe();
        resolve(value);
      });
    });
  };

  // 初始化
  onMounted(() => {
    initCrossTabSync();
  });

  return {
    syncState,
    broadcastUpdate,
    onSync,
    syncStateObject,
    syncMultipleStates,
    setConflictResolver,
    handleConflict,
    getSyncStatus,
    clearSyncErrors,
    recordSyncError,
    forceSync,
    waitForSync,
  };
}

export default useCrossTabSync;
