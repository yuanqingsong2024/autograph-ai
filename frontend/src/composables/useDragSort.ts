/**
 * 拖拽排序 Composable
 * 基于 Sortable.js 实现的拖拽排序功能
 */

import { ref, onUnmounted } from "vue";
import type Sortable from "sortablejs";

/** useDragSort 配置选项（透传给 Sortable 的部分字段） */
interface UseDragSortOptions {
  animation?: number;
  handle?: string;
  ghostClass?: string;
  chosenClass?: string;
  dragClass?: string;
  onStart?: (evt: Sortable.SortableEvent) => void;
  onEnd?: (evt: Sortable.SortableEvent) => void;
  onMove?: (
    evt: Sortable.MoveEvent,
    originalEvent: DragEvent,
  ) => boolean | -1;
  [key: string]: unknown;
}

export function useDragSort(options: UseDragSortOptions = {}) {
  const sortableInstance = ref<Sortable | null>(null);
  const isDragging = ref(false);

  /**
   * 初始化拖拽排序
   * @param el - 容器元素
   * @param items - 列表项
   * @param onSort - 排序回调函数
   */
  const initSortable = async (
    el: HTMLElement | null,
    items: unknown[],
    onSort: (oldIndex: number, newIndex: number, evt: Sortable.SortableEvent) => void,
  ) => {
    if (!el) return;

    // 动态导入 Sortable.js
    const SortableCtor = (await import("sortablejs")).default;

    sortableInstance.value = new SortableCtor(el, {
      animation: options.animation || 150,
      handle: options.handle || ".drag-handle",
      ghostClass: options.ghostClass || "sortable-ghost",
      chosenClass: options.chosenClass || "sortable-chosen",
      dragClass: options.dragClass || "sortable-drag",
      forceFallback: false,
      fallbackOnBody: true,
      swapThreshold: 0.65,

      onStart: (evt: Sortable.SortableEvent) => {
        isDragging.value = true;
        if (options.onStart) {
          options.onStart(evt);
        }
      },

      onEnd: (evt: Sortable.SortableEvent) => {
        isDragging.value = false;

        if (evt.oldIndex !== null && evt.newIndex !== null && evt.oldIndex !== evt.newIndex) {
          onSort(evt.oldIndex, evt.newIndex, evt);
        }

        if (options.onEnd) {
          options.onEnd(evt);
        }
      },

      onMove: (evt: Sortable.MoveEvent, originalEvent: DragEvent) => {
        if (options.onMove) {
          return options.onMove(evt, originalEvent);
        }
        return true;
      },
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
   * @param newOptions - 新选项
   */
  const updateOptions = (newOptions: Record<string, unknown>) => {
    if (sortableInstance.value) {
      Object.keys(newOptions).forEach((key) => {
        sortableInstance.value!.option(key, newOptions[key] as never);
      });
    }
  };

  /**
   * 启用/禁用拖拽
   * @param enabled - 是否启用
   */
  const setEnabled = (enabled: boolean) => {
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
