<template>
  <el-card
    class="common-card"
    :class="[
      `card-${variant}`,
      `card-${size}`,
      { 'card-clickable': clickable, 'card-bordered': bordered }
    ]"
    :shadow="shadow"
    v-bind="$attrs"
  >
    <!-- 卡片头部 -->
    <template #header v-if="title || $slots.header">
      <div class="card-header" :class="{ 'header-center': headerCenter }">
        <div v-if="icon" class="header-icon">
          <el-icon><component :is="icon" /></el-icon>
        </div>
        <div class="header-content">
          <h3 v-if="title" class="header-title">{{ title }}</h3>
          <p v-if="subtitle" class="header-subtitle">{{ subtitle }}</p>
        </div>
        <div v-if="$slots.actions" class="header-actions">
          <slot name="actions" />
        </div>
      </div>
    </template>

    <!-- 卡片内容 -->
    <div class="card-body" :class="{ 'body-padding': bodyPadding }">
      <slot />
    </div>

    <!-- 卡片底部 -->
    <template #footer v-if="$slots.footer">
      <slot name="footer" />
    </template>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  title?: string
  subtitle?: string
  icon?: any
  variant?: 'default' | 'primary' | 'success' | 'warning' | 'danger' | 'info'
  size?: 'small' | 'default' | 'large'
  shadow?: 'never' | 'hover' | 'always'
  clickable?: boolean
  bordered?: boolean
  headerCenter?: boolean
  bodyPadding?: boolean
}>(), {
  variant: 'default',
  size: 'default',
  shadow: 'hover',
  clickable: false,
  bordered: true,
  headerCenter: false,
  bodyPadding: true
})
</script>

<style scoped lang="scss">
.common-card {
  border-radius: 12px;
  transition: all 0.25s var(--easing-standard, ease);
  
  /* 变体颜色 */
  &.card-primary {
    border-left: 3px solid var(--el-color-primary);
  }
  
  &.card-success {
    border-left: 3px solid var(--el-color-success);
  }
  
  &.card-warning {
    border-left: 3px solid var(--el-color-warning);
  }
  
  &.card-danger {
    border-left: 3px solid var(--el-color-danger);
  }
  
  &.card-info {
    border-left: 3px solid var(--el-color-info);
  }
  
  /* 可点击样式 */
  &.card-clickable {
    cursor: pointer;
    
    &:hover {
      transform: translateY(-2px);
      box-shadow: 0 8px 24px rgba(102, 126, 234, 0.15);
    }
  }
  
  /* 尺寸 */
  &.card-small {
    :deep(.el-card__header) {
      padding: 10px 14px;
    }
    :deep(.el-card__body) {
      padding: 14px;
    }
  }
  
  &.card-large {
    :deep(.el-card__header) {
      padding: 18px 20px;
    }
    :deep(.el-card__body) {
      padding: 20px;
    }
  }
}

/* 头部样式 */
.card-header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  
  &.header-center {
    justify-content: center;
    text-align: center;
  }
}

.header-icon {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-color-primary-light-9);
  border-radius: 8px;
  flex-shrink: 0;
  
  .el-icon {
    font-size: 18px;
    color: var(--el-color-primary);
  }
}

.header-content {
  flex: 1;
  min-width: 0;
}

.header-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.4;
}

.header-subtitle {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.header-actions {
  flex-shrink: 0;
}

/* 内容样式 */
.card-body {
  &.body-padding {
    padding: 4px 0;
  }
}

/* 响应式 */
@media (max-width: 768px) {
  .card-header {
    flex-wrap: wrap;
  }
  
  .header-actions {
    width: 100%;
    margin-top: 8px;
    display: flex;
    justify-content: flex-end;
  }
}
</style>
