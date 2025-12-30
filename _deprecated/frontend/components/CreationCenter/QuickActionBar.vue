<!--
  @deprecated 此文件已弃用
  原路径: frontend/src/views/CreationCenter/components/QuickActionBar.vue
  弃用原因: 与标签页内操作重复
  迁移日期: 2025-12-10
-->

<template>
  <div :class="['quick-action-bar', { compact }]">
    <el-tooltip
      v-for="action in actions"
      :key="action.key"
      :content="action.shortcut ? `${action.label} (${action.shortcut})` : action.label"
      placement="top"
      :show-after="500"
    >
      <button
        class="quick-action-btn"
        @click="action.handler"
      >
        <el-icon class="action-icon">
          <component :is="action.icon" />
        </el-icon>
        <span class="action-label">{{ action.label }}</span>
      </button>
    </el-tooltip>
  </div>
</template>

<script setup>
/**
 * QuickActionBar - 快速操作栏组件
 * 
 * @deprecated 此组件已弃用，与标签页内操作重复
 * 
 * 提供常用操作的快捷入口
 * 
 * @component
 */
defineProps({
  actions: {
    type: Array,
    required: true
  },
  compact: {
    type: Boolean,
    default: false
  }
})
</script>

<style lang="scss" scoped>
.quick-action-bar {
  display: flex;
  gap: 12px;
  padding: 12px 16px;
  background: var(--el-bg-color);
  border-radius: 8px;

  .dark & {
    background: rgba(31, 41, 55, 0.6);
  }

  &.compact {
    padding: 8px 12px;
    gap: 8px;
  }
}

.quick-action-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 10px 16px;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: transparent;
  color: var(--el-text-color-regular);
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    border-color: var(--el-color-primary);
    color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
  }

  &:active {
    transform: scale(0.98);
  }

  .compact & {
    padding: 8px 12px;
  }
}

.action-icon {
  font-size: 18px;
}

.action-label {
  font-size: 14px;
  font-weight: 500;
}

/* 响应式布局 */
@media (max-width: 1200px) {
  .quick-action-bar {
    padding: 10px 12px;
    gap: 10px;
  }

  .quick-action-btn {
    padding: 8px 12px;
    gap: 6px;
  }

  .action-icon {
    font-size: 16px;
  }

  .action-label {
    font-size: 13px;
  }

  .action-shortcut {
    font-size: 10px;
    padding: 2px 4px;
  }
}

@media (max-width: 992px) {
  .quick-action-bar {
    padding: 8px 10px;
    gap: 8px;
  }
}

@media (max-width: 768px) {
  .quick-action-bar {
    flex-wrap: wrap;
    padding: 8px;
    gap: 6px;
  }

  .quick-action-btn {
    min-width: calc(50% - 3px);
    padding: 8px 10px;
  }

  .action-label {
    font-size: 12px;
  }

  .action-icon {
    font-size: 14px;
  }
}

@media (max-width: 480px) {
  .quick-action-btn {
    min-width: 100%;
  }
}
</style>
