/**
 * 拖拽排序 Composable
 * 基于 Sortable.js 实现的拖拽排序功能
 */

import { ref, onUnmounted } from "vue";

export function useDragSort(options = {}) {
  const sortableInstance = ref(null);
  const isDragging = ref(false);

  /**
   * 初始化拖拽排序
   * @param {HTMLElement} el - 容器元素
   * @param {Array} items - 列表项
   * @param {Function} onSort - 排序回调函数
   */
  const initSortable = async (el, items, onSort) => {
    if (!el) return;

    // 动态导入 Sortable.js
    const Sortable = (await import("sortablejs")).default;

    sortableInstance.value = new Sortable(el, {
      animation: options.animation || 150,
      handle: options.handle || ".drag-handle",
      ghostClass: options.ghostClass || "sortable-ghost",
      chosenClass: options.chosenClass || "sortable-chosen",
      dragClass: options.dragClass || "sortable-drag",
      forceFallback: false,
      fallbackOnBody: true,
      swapThreshold: 0.65,

      onStart: (evt) => {
        isDragging.value = true;
        if (options.onStart) {
          options.onStart(evt);
        }
      },

      onEnd: (evt) => {
        isDragging.value = false;

        if (evt.oldIndex !== evt.newIndex) {
          onSort(evt.oldIndex, evt.newIndex, evt);
        }

        if (options.onEnd) {
          options.onEnd(evt);
        }
      },

      onMove: (evt) => {
        if (options.onMove) {
          return options.onMove(evt);
        }
        return true;
      },

      ...options,
    });
  };

  /**
   * 销毁拖拽排序实例
   */
  const destroy = () => {
    if (sortableInstance.value) {
      sortableInstance.value.destroy();
      sortableInstance.value = null;
    }
  };

  /**
   * 更新拖拽排序选项
   * @param {Object} newOptions - 新选项
   */
  const updateOptions = (newOptions) => {
    if (sortableInstance.value) {
      Object.keys(newOptions).forEach((key) => {
        sortableInstance.value.option(key, newOptions[key]);
      });
    }
  };

  /**
   * 启用/禁用拖拽
   * @param {Boolean} enabled - 是否启用
   */
  const setEnabled = (enabled) => {
    if (sortableInstance.value) {
      sortableInstance.value.option("disabled", !enabled);
    }
  };

  // 组件卸载时自动销毁
  onUnmounted(() => {
    destroy();
  });

  return {
    initSortable,
    destroy,
    updateOptions,
    setEnabled,
    isDragging,
    sortableInstance,
  };
}
