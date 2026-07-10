<template>
  <div class="skeleton-grid" :class="[`cols-${columns}`, { animated }]">
    <SkeletonCard
      v-for="item in count"
      :key="item"
      :lines="lines"
      :show-header="showHeader"
      :show-footer="showFooter"
      :size="size"
      :animated="animated"
      class="skeleton-grid-item"
    />
  </div>
</template>

<script setup>
/**
 * SkeletonGrid - 骨架屏网格组件
 * 
 * 用于网格布局内容加载时的占位显示
 * 
 * @component
 * @example
 * <SkeletonGrid :count="6" :columns="3" />
 */
import SkeletonCard from './SkeletonCard.vue'

const props = defineProps({
  // 显示的卡片数量
  count: {
    type: Number,
    default: 6,
  },
  // 列数
  columns: {
    type: Number,
    default: 3,
    validator: (value) => [1, 2, 3, 4, 6].includes(value),
  },
  // 卡片文本行数
  lines: {
    type: Number,
    default: 3,
  },
  // 是否显示卡片头部
  showHeader: {
    type: Boolean,
    default: true,
  },
  // 是否显示卡片底部
  showFooter: {
    type: Boolean,
    default: false,
  },
  // 卡片尺寸
  size: {
    type: String,
    default: 'default',
  },
  // 是否启用动画
  animated: {
    type: Boolean,
    default: true,
  },
})
</script>

<style lang="scss" scoped>
.skeleton-grid {
  display: grid;
  gap: 16px;
  width: 100%;
  
  &.cols-1 {
    grid-template-columns: repeat(1, 1fr);
  }
  
  &.cols-2 {
    grid-template-columns: repeat(2, 1fr);
  }
  
  &.cols-3 {
    grid-template-columns: repeat(3, 1fr);
  }
  
  &.cols-4 {
    grid-template-columns: repeat(4, 1fr);
  }
  
  &.cols-6 {
    grid-template-columns: repeat(6, 1fr);
  }
}

.skeleton-grid-item {
  width: 100%;
}

/* 响应式 */
@media (max-width: 1200px) {
  .skeleton-grid.cols-4,
  .skeleton-grid.cols-6 {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 768px) {
  .skeleton-grid.cols-3,
  .skeleton-grid.cols-4,
  .skeleton-grid.cols-6 {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 480px) {
  .skeleton-grid {
    grid-template-columns: repeat(1, 1fr);
  }
}
</style>
