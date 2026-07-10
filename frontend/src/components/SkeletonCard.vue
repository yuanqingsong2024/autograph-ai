<template>
  <div class="skeleton-card" :class="[size, { animated }]">
    <div v-if="showHeader" class="skeleton-header shimmer"></div>
    <div class="skeleton-content">
      <div
        v-for="line in lines"
        :key="line"
        class="skeleton-line shimmer"
        :class="{ short: line === lines && shortLastLine }"
      ></div>
    </div>
    <div v-if="showFooter" class="skeleton-footer">
      <div class="skeleton-avatar shimmer"></div>
      <div class="skeleton-text shimmer"></div>
    </div>
  </div>
</template>

<script setup>
/**
 * SkeletonCard - 骨架屏卡片组件
 * 
 * 用于内容加载时的占位显示，提升用户体验
 * 支持多种尺寸和配置选项
 * 
 * @component
 * @example
 * <SkeletonCard :lines="3" show-header show-footer />
 */

const props = defineProps({
  // 显示的文本行数
  lines: {
    type: Number,
    default: 3,
  },
  // 是否显示头部
  showHeader: {
    type: Boolean,
    default: true,
  },
  // 是否显示底部
  showFooter: {
    type: Boolean,
    default: false,
  },
  // 最后一行是否短一些
  shortLastLine: {
    type: Boolean,
    default: true,
  },
  // 是否启用动画
  animated: {
    type: Boolean,
    default: true,
  },
  // 尺寸：small / default / large
  size: {
    type: String,
    default: 'default',
    validator: (value) => ['small', 'default', 'large'].includes(value),
  },
})
</script>

<style lang="scss" scoped>
/* 骨架屏卡片基础样式 */
.skeleton-card {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--el-border-radius-base);
  padding: 16px;
  box-sizing: border-box;
  
  &.small {
    padding: 12px;
  }
  
  &.large {
    padding: 20px;
  }
}

/* 骨架屏头部 */
.skeleton-header {
  width: 100%;
  height: 48px;
  border-radius: var(--el-border-radius-base);
  margin-bottom: 16px;
  
  .small & {
    height: 36px;
    margin-bottom: 12px;
  }
  
  .large & {
    height: 60px;
    margin-bottom: 20px;
  }
}

/* 骨架屏内容区 */
.skeleton-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
  
  .small & {
    gap: 8px;
  }
  
  .large & {
    gap: 16px;
  }
}

/* 骨架屏文本行 */
.skeleton-line {
  width: 100%;
  height: 16px;
  border-radius: 4px;
  
  &.short {
    width: 60%;
  }
  
  .small & {
    height: 14px;
  }
  
  .large & {
    height: 18px;
  }
}

/* 骨架屏底部 */
.skeleton-footer {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 16px;
  
  .small & {
    margin-top: 12px;
    gap: 8px;
  }
  
  .large & {
    margin-top: 20px;
    gap: 16px;
  }
}

/* 骨架屏头像 */
.skeleton-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  flex-shrink: 0;
  
  .small & {
    width: 24px;
    height: 24px;
  }
  
  .large & {
    width: 40px;
    height: 40px;
  }
}

/* 骨架屏文本 */
.skeleton-text {
  flex: 1;
  height: 16px;
  border-radius: 4px;
  
  .small & {
    height: 14px;
  }
  
  .large & {
    height: 18px;
  }
}

/* 非动画模式 */
.skeleton-card:not(.animated) .shimmer {
  animation: none;
  background: var(--el-fill-color-light);
}
</style>
