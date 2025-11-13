/**
 * 操作历史和撤销/重做 Composable
 * 提供撤销/重做功能的统一管理
 */

import { ref, computed } from "vue";

export function useHistory(options = {}) {
  const {
    maxSize = 50, // 最大历史记录数
    onUndo = null, // 撤销回调
    onRedo = null, // 重做回调
  } = options;

  const history = ref([]);
  const currentIndex = ref(-1);

  // 是否可以撤销
  const canUndo = computed(() => currentIndex.value > 0);

  // 是否可以重做
  const canRedo = computed(() => currentIndex.value < history.value.length - 1);

  /**
   * 添加历史记录
   * @param {Object} action - 操作对象
   */
  const push = (action) => {
    // 如果当前不在最新位置,删除后面的记录
    if (currentIndex.value < history.value.length - 1) {
      history.value = history.value.slice(0, currentIndex.value + 1);
    }

    // 添加新记录
    history.value.push({
      ...action,
      timestamp: Date.now(),
    });

    // 限制历史记录数量
    if (history.value.length > maxSize) {
      history.value.shift();
    } else {
      currentIndex.value++;
    }
  };

  /**
   * 撤销操作
   */
  const undo = async () => {
    if (!canUndo.value) return false;

    const action = history.value[currentIndex.value];
    currentIndex.value--;

    if (action.undo) {
      await action.undo();
    }

    if (onUndo) {
      onUndo(action);
    }

    return true;
  };

  /**
   * 重做操作
   */
  const redo = async () => {
    if (!canRedo.value) return false;

    currentIndex.value++;
    const action = history.value[currentIndex.value];

    if (action.redo) {
      await action.redo();
    }

    if (onRedo) {
      onRedo(action);
    }

    return true;
  };

  /**
   * 清空历史记录
   */
  const clear = () => {
    history.value = [];
    currentIndex.value = -1;
  };

  /**
   * 获取历史记录列表
   */
  const getHistory = () => {
    return history.value.map((action, index) => ({
      ...action,
      isCurrent: index === currentIndex.value,
    }));
  };

  return {
    history: computed(() => history.value),
    currentIndex: computed(() => currentIndex.value),
    canUndo,
    canRedo,
    push,
    undo,
    redo,
    clear,
    getHistory,
  };
}
