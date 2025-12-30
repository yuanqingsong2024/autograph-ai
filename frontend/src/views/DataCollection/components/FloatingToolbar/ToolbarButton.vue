<template>
  <div class="toolbar-button-wrapper">
    <el-tooltip
      :content="label"
      placement="left"
      :show-after="300"
      :hide-after="0"
      :offset="12"
      :popper-class="tooltipClass"
    >
      <button
        class="toolbar-button"
        :class="{ 'toolbar-button--active': active }"
        @click="handleClick"
        :aria-label="label"
        :aria-pressed="active"
      >
        <component :is="icon" class="toolbar-button__icon" />
        
        <!-- 徽章 -->
        <span
          v-if="badge !== undefined && badge !== null && badge !== ''"
          class="toolbar-button__badge"
        >
          {{ typeof badge === 'number' && badge > 99 ? '99+' : badge }}
        </span>
      </button>
    </el-tooltip>
  </div>
</template>

<script setup>
/**
 * ToolbarButton - 工具栏圆形按钮组件
 * 
 * 实现 52px 圆形按钮，支持图标、徽章、悬停和激活状态
 * 全面支持明暗主题
 * 
 * Requirements: 5.1, 5.2, 5.3
 */

import { computed } from 'vue'

const props = defineProps({
  /** 按钮图标组件 */
  icon: {
    type: [Object, Function],
    required: true
  },
  /** 按钮标签（用于 tooltip 和无障碍） */
  label: {
    type: String,
    required: true
  },
  /** 是否处于激活状态 */
  active: {
    type: Boolean,
    default: false
  },
  /** 徽章内容（数字或字符串） */
  badge: {
    type: [Number, String],
    default: undefined
  }
})

const emit = defineEmits(['click'])

// 根据当前主题计算 tooltip 样式类
const tooltipClass = computed(() => {
  return 'toolbar-tooltip'
})

const handleClick = () => {
  emit('click')
}
</script>


<style scoped>
/**
 * ToolbarButton 样式
 * 
 * 实现 52px 圆形按钮，支持明暗主题
 * Requirements: 5.1, 5.2, 5.3
 */

.toolbar-button-wrapper {
  position: relative;
}

.toolbar-button {
  /* 尺寸 - 52px 圆形 */
  width: 52px;
  height: 52px;
  border-radius: 50%;
  
  /* 布局 */
  display: flex;
  align-items: center;
  justify-content: center;
  
  /* 亮色主题样式 */
  background: rgba(255, 255, 255, 0.9);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: none !important;
  outline: none !important;
  
  /* 交互 */
  cursor: pointer;
  position: relative;
  
  /* 主题切换平滑过渡 */
  transition: 
    background-color 0.3s ease,
    box-shadow 0.3s ease,
    transform 0.2s ease;
}

/* 悬停状态 */
.toolbar-button:hover {
  background: rgba(255, 255, 255, 0.95);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
  transform: scale(1.05);
  border: none !important;
  outline: none !important;
}

/* 聚焦状态 */
.toolbar-button:focus {
  border: none !important;
  outline: none !important;
}

/* 激活状态 */
.toolbar-button--active {
  background: var(--el-color-primary);
  border: none !important;
  outline: none !important;
  box-shadow: 0 4px 16px rgba(64, 158, 255, 0.4);
}

.toolbar-button--active:hover {
  background: var(--el-color-primary-light-3);
  box-shadow: 0 6px 20px rgba(64, 158, 255, 0.5);
}

/* 图标样式 */
.toolbar-button__icon {
  width: 24px;
  height: 24px;
  color: var(--color-text-regular, #606266);
  transition: color 0.3s ease;
}

.toolbar-button:hover .toolbar-button__icon {
  color: var(--el-color-primary);
}

.toolbar-button--active .toolbar-button__icon {
  color: white;
}

.toolbar-button--active:hover .toolbar-button__icon {
  color: white;
}

/* 徽章样式 */
.toolbar-button__badge {
  position: absolute;
  top: -4px;
  right: -4px;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  
  display: flex;
  align-items: center;
  justify-content: center;
  
  background: var(--el-color-danger);
  color: white;
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
  border-radius: 9px;
  
  box-shadow: 0 2px 6px rgba(245, 108, 108, 0.4);
  transition: transform 0.2s ease;
}

.toolbar-button:hover .toolbar-button__badge {
  transform: scale(1.1);
}

/* ==================== 暗色主题 ==================== */

/* 暗色主题按钮样式 - 优化深色背景和边框 */
:global(.dark) .toolbar-button,
:global([data-theme="dark"]) .toolbar-button {
  background: rgba(30, 41, 59, 0.95);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  outline: none !important;
}

:global(.dark) .toolbar-button:hover,
:global([data-theme="dark"]) .toolbar-button:hover {
  background: rgba(30, 41, 59, 0.98);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.5);
  border: 1px solid rgba(255, 255, 255, 0.15) !important;
  outline: none !important;
}

:global(.dark) .toolbar-button:focus,
:global([data-theme="dark"]) .toolbar-button:focus {
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  outline: none !important;
}

:global(.dark) .toolbar-button--active,
:global([data-theme="dark"]) .toolbar-button--active {
  background: var(--el-color-primary);
  border: 1px solid rgba(64, 158, 255, 0.5) !important;
  outline: none !important;
  box-shadow: 
    0 4px 16px rgba(64, 158, 255, 0.5),
    0 0 24px rgba(64, 158, 255, 0.2);
}

:global(.dark) .toolbar-button--active:hover,
:global([data-theme="dark"]) .toolbar-button--active:hover {
  border: 1px solid rgba(64, 158, 255, 0.6) !important;
  outline: none !important;
  box-shadow: 
    0 6px 20px rgba(64, 158, 255, 0.6),
    0 0 28px rgba(64, 158, 255, 0.25);
}

/* 暗色主题图标颜色 - 提高可见性 */
:global(.dark) .toolbar-button__icon,
:global([data-theme="dark"]) .toolbar-button__icon {
  color: #e2e8f0;
}

:global(.dark) .toolbar-button:hover .toolbar-button__icon,
:global([data-theme="dark"]) .toolbar-button:hover .toolbar-button__icon {
  color: var(--el-color-primary-light-3);
}

/* ==================== 降级方案 ==================== */

@supports not (backdrop-filter: blur(8px)) {
  .toolbar-button {
    background: rgba(255, 255, 255, 0.98);
  }
  
  :global(.dark) .toolbar-button {
    background: rgba(30, 41, 59, 0.98);
  }
}

/* ==================== 响应式调整 ==================== */

@media (max-width: 768px) {
  .toolbar-button {
    width: 48px;
    height: 48px;
  }
  
  .toolbar-button__icon {
    width: 22px;
    height: 22px;
  }
  
  .toolbar-button__badge {
    min-width: 16px;
    height: 16px;
    font-size: 10px;
  }
}
</style>

<style>
/* Tooltip 全局样式 */
.toolbar-tooltip {
  --el-popper-border-radius: 8px;
}

.toolbar-tooltip .el-popper__arrow::before {
  border-radius: 2px;
}

/* 亮色主题 tooltip */
.toolbar-tooltip {
  background: rgba(255, 255, 255, 0.95) !important;
  color: var(--color-text-primary, #303133) !important;
  border: 1px solid rgba(0, 0, 0, 0.08) !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}

/* 暗色主题 tooltip */
.dark .toolbar-tooltip {
  background: rgba(30, 41, 59, 0.95) !important;
  color: var(--color-text-primary, #e5eaf3) !important;
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
}
</style>
