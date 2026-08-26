<template>
  <div class="page-layout" :class="{ 'compact-mode': compact }">
    <!-- 页面头部 -->
    <div class="page-header" v-if="showHeader">
      <PageHeader
        :title="title"
        :subtitle="subtitle"
        :icon="icon"
        :stats="stats"
        :compact="compact"
      />
    </div>

    <!-- 页面内容 -->
    <div class="page-content" :class="contentClass">
      <slot />
    </div>

    <!-- 页面底部操作栏 -->
    <div v-if="$slots.footer" class="page-footer">
      <slot name="footer" />
    </div>
  </div>
</template>

<script setup lang="ts">
import PageHeader from '@/components/PageHeader.vue'
import { computed } from 'vue'

interface StatItem {
  value: string | number
  label: string
  icon?: any
  type?: string
}

const props = withDefaults(defineProps<{
  title: string
  subtitle?: string
  icon?: any
  stats?: StatItem[]
  compact?: boolean
  showHeader?: boolean
  contentClass?: string
}>(), {
  compact: false,
  showHeader: true,
  contentClass: ''
})
</script>

<style scoped lang="scss">
.page-layout {
  display: flex;
  flex-direction: column;
  gap: var(--page-gap, 12px);
  width: 100%;
  height: 100%;
  min-height: calc(100vh - 120px);
}

.page-header {
  flex-shrink: 0;
}

.page-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--section-gap, 16px);
}

.page-footer {
  flex-shrink: 0;
  padding: 16px;
  background: var(--el-bg-color);
  border-radius: 12px;
  box-shadow: 0 -4px 12px rgba(0, 0, 0, 0.05);
}

/* 紧凑模式 */
.compact-mode {
  gap: var(--page-gap-compact, 8px);
  
  .page-content {
    gap: var(--section-gap-compact, 12px);
  }
}

/* 响应式调整 */
@media (max-width: 768px) {
  .page-layout {
    gap: 8px;
  }
  
  .page-footer {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: 100;
    border-radius: 0;
    padding: 12px 16px;
  }
}
</style>
