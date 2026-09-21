<template>
  <div class="page-container">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="page-header-left">
        <div class="page-title">
          <span v-if="icon" class="page-icon ti" :class="icon"></span>
          <span v-else-if="iconComponent" class="page-icon">
            <component :is="iconComponent" />
          </span>
          {{ title }}
        </div>
        <div v-if="subtitle" class="page-subtitle">{{ subtitle }}</div>
      </div>
      <div v-if="$slots.actions" class="page-actions">
        <slot name="actions" />
      </div>
    </div>

    <!-- 内容区域 -->
    <div class="page-content">
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  title: string
  subtitle?: string
  icon?: string  // Tabler icon class, e.g., 'ti-dashboard'
  iconComponent?: any  // Element Plus icon component
}>()
</script>

<style scoped lang="scss">
.page-container {
  width: 100%;
  padding: 12px;
}

.page-header {
  background: var(--surface-card);
  border-radius: 10px;
  padding: 14px 18px;
  margin-bottom: 12px;
  box-shadow: 0 1px 4px var(--color-shadow-light);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-header-left {
  flex: 1;
}

.page-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-ink);
  display: flex;
  align-items: center;
  gap: 8px;
}

.page-icon {
  font-size: 18px;
  color: var(--action-accent);
}

.page-subtitle {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
}

.page-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.page-content {
  // 内容区域样式
}

// 响应式
@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  
  .page-actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style>
