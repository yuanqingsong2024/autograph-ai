/**
 * useVirtualScroll - 虚拟滚动组合式函数
 *
 * 使用@vueuse/core的useVirtualList实现高性能虚拟滚动
 * 适用于大列表渲染场景，显著提升性能
 *
 * @param {Ref<Array>} list - 完整的数据列表
 * @param {Object} options - 配置选项
 * @param {number} options.itemHeight - 每项的高度（像素）
 * @param {number} options.overscan - 预渲染的额外项数
 * @returns {Object} 虚拟滚动相关的状态和方法
 * @returns {Ref<Array>} virtualList - 当前可见的虚拟列表项
 * @returns {Object} containerProps - 容器元素的props
 * @returns {Object} wrapperProps - 包装元素的props
 * @returns {Function} scrollTo - 滚动到指定索引
 *
 * @example
 * const { virtualList, containerProps, wrapperProps } = useVirtualScroll(
 *   items,
 *   { itemHeight: 50, overscan: 5 }
 * )
 */

import { useVirtualList } from "@vueuse/core";
import { computed } from "vue";

export function useVirtualScroll(list, options = {}) {
  const { itemHeight = 50, overscan = 5 } = options;

  // 使用@vueuse/core的useVirtualList
  const {
    list: virtualList,
    containerProps,
    wrapperProps,
    scrollTo,
  } = useVirtualList(list, {
    itemHeight,
    overscan,
  });

  // 计算虚拟列表统计信息
  const stats = computed(() => ({
    total: list.value?.length || 0,
    visible: virtualList.value?.length || 0,
    ratio:
      list.value?.length > 0
        ? (
            ((virtualList.value?.length || 0) / list.value.length) *
            100
          ).toFixed(1)
        : 0,
  }));

  return {
    virtualList,
    containerProps,
    wrapperProps,
    scrollTo,
    stats,
  };
}
