/**
 * useVirtualScroll - 虚拟滚动组合式函数
 *
 * 使用@vueuse/core的useVirtualList实现高性能虚拟滚动
 * 适用于大列表渲染场景，显著提升性能
 * 支持动态项目高度和自适应滚动
 *
 * @param {Ref<Array>} list - 完整的数据列表
 * @param {Object} options - 配置选项
 * @param {number} options.itemHeight - 每项的高度（像素）
 * @param {number} options.overscan - 预渲染的额外项数
 * @param {Function} options.getItemHeight - 动态获取项目高度的函数
 * @param {boolean} options.enabled - 是否启用虚拟滚动，默认true
 * @param {number} options.threshold - 启用虚拟滚动的最小项目数，默认100
 * @returns {Object} 虚拟滚动相关的状态和方法
 * @returns {Ref<Array>} virtualList - 当前可见的虚拟列表项
 * @returns {Object} containerProps - 容器元素的props
 * @returns {Object} wrapperProps - 包装元素的props
 * @returns {Function} scrollTo - 滚动到指定索引
 * @returns {Ref<boolean>} isEnabled - 虚拟滚动是否启用
 *
 * @example
 * const { virtualList, containerProps, wrapperProps, isEnabled } = useVirtualScroll(
 *   items,
 *   { itemHeight: 50, overscan: 5, threshold: 100 }
 * )
 */

import { useVirtualList } from "@vueuse/core";
import { computed, ref, watch } from "vue";

interface UseVirtualScrollOptions<T> {
  itemHeight?: number;
  overscan?: number;
  getItemHeight?: (item: T, index: number) => number | undefined | null;
  enabled?: boolean;
  threshold?: number;
}

export function useVirtualScroll<T>(
  list: { value?: T[] },
  options: UseVirtualScrollOptions<T> = {},
) {
  const {
    itemHeight = 50,
    overscan = 5,
    getItemHeight = null,
    enabled = true,
    threshold = 100,
  } = options;

  // 判断是否应该启用虚拟滚动
  const isEnabled = computed(() => {
    return enabled && (list.value?.length || 0) >= threshold;
  });

  // 动态高度支持
  const itemHeights = ref(new Map<number, number>());

  /**
   * 更新项目高度
   * @param {number} index - 项目索引
   * @param {number} height - 项目高度
   */
  const updateItemHeight = (index: number, height: number): void => {
    if (getItemHeight) {
      itemHeights.value.set(index, height);
    }
  };

  /**
   * 获取项目高度
   * @param {number} index - 项目索引
   * @returns {number} 项目高度
   */
  const getHeight = (index: number): number => {
    if (getItemHeight) {
      const item = list.value?.[index];
      return (
        itemHeights.value.get(index) ||
        (item !== undefined ? getItemHeight(item, index) : undefined) ||
        itemHeight
      );
    }
    return itemHeight;
  };

  // 使用@vueuse/core的useVirtualList
  const {
    list: virtualList,
    containerProps,
    wrapperProps,
    scrollTo,
  } = useVirtualList(list.value ?? [], {
    itemHeight: getItemHeight ? getHeight : itemHeight,
    overscan,
  });

  // 如果虚拟滚动未启用，返回完整列表
  const effectiveList = computed(() => {
    if (!isEnabled.value) {
      return list.value?.map((data: T, index: number) => ({ data, index })) || [];
    }
    return virtualList.value;
  });

  // 计算虚拟列表统计信息
  const stats = computed(() => {
    const total = list.value?.length || 0;
    const visible = effectiveList.value?.length || 0;

    return {
      total,
      visible,
      ratio: total > 0 ? ((visible / total) * 100).toFixed(1) : 0,
      enabled: isEnabled.value,
      threshold,
    };
  });

  // 性能监控
  const performanceStats = ref({
    renderTime: 0,
    scrollTime: 0,
    updateCount: 0,
  });

  // 监控渲染性能
  watch(effectiveList, () => {
    const start = performance.now();
    requestAnimationFrame(() => {
      performanceStats.value.renderTime = performance.now() - start;
      performanceStats.value.updateCount++;
    });
  });

  /**
   * 滚动到指定项目（带平滑动画）
   * @param {number} index - 目标索引
   * @param {Object} scrollOptions - 滚动选项
   */
  const smoothScrollTo = (index: number, scrollOptions: { behavior?: ScrollBehavior; block?: ScrollLogicalPosition } = {}): void => {
    const { behavior = "smooth", block = "start" } = scrollOptions;

    if (isEnabled.value) {
      scrollTo(index);
    } else {
      // 如果虚拟滚动未启用，使用原生滚动
      const element = document.querySelector(`[data-index="${index}"]`);
      if (element) {
        element.scrollIntoView({ behavior, block });
      }
    }
  };

  /**
   * 重置虚拟滚动状态
   */
  const reset = (): void => {
    itemHeights.value.clear();
    performanceStats.value = {
      renderTime: 0,
      scrollTime: 0,
      updateCount: 0,
    };
  };

  return {
    // 核心功能
    virtualList: effectiveList,
    containerProps: isEnabled.value ? containerProps : {},
    wrapperProps: isEnabled.value ? wrapperProps : {},
    scrollTo: smoothScrollTo,

    // 状态
    isEnabled,
    stats,
    performanceStats,

    // 动态高度支持
    updateItemHeight,
    getHeight,

    // 工具方法
    reset,
  };
}
