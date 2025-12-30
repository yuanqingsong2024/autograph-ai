<template>
  <Transition name="panel-slide">
    <div
      v-if="visible"
      class="popup-panel"
      :class="[`popup-panel--${position}`]"
      ref="panelRef"
    >
      <!-- 面板头部 -->
      <div class="popup-panel__header">
        <h3 class="popup-panel__title">{{ title }}</h3>
        <button
          class="popup-panel__close"
          @click="handleClose"
          aria-label="关闭面板"
        >
          <el-icon :size="18">
            <Close />
          </el-icon>
        </button>
      </div>
      
      <!-- 面板内容 -->
      <div class="popup-panel__content">
        <slot></slot>
      </div>
    </div>
  </Transition>
</template>

<script setup>
/**
 * PopupPanel - 弹出面板组件
 * 
 * 实现玻璃拟态样式的弹出面板，支持明暗主题
 * 面板定位在工具栏左侧，间距 8px
 * 
 * Requirements: 5.1, 5.2, 5.3
 */

import { ref } from 'vue'
import { Close } from '@element-plus/icons-vue'

const props = defineProps({
  /** 面板是否可见 */
  visible: {
    type: Boolean,
    default: false
  },
  /** 面板标题 */
  title: {
    type: String,
    required: true
  },
  /** 面板位置：left 用于桌面端，bottom 用于移动端 */
  position: {
    type: String,
    default: 'left',
    validator: (value) => ['left', 'bottom'].includes(value)
  }
})

const emit = defineEmits(['close'])

const panelRef = ref(null)

const handleClose = () => {
  emit('close')
}

// 暴露面板引用供父组件使用
defineExpose({
  panelRef
})
</script>


<style scoped>
/**
 * PopupPanel 样式
 * 
 * 实现玻璃拟态效果的弹出面板
 * Requirements: 5.1, 5.2, 5.3
 */

.popup-panel {
  /* 尺寸 */
  width: 290px;
  max-height: calc(100vh - 120px);
  
  /* 玻璃拟态样式 - 亮色主题 */
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  
  /* 圆角和边框 */
  border-radius: 16px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  
  /* 阴影 */
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.12);
  
  /* 布局 */
  display: flex;
  flex-direction: column;
  overflow: hidden;
  
  /* 主题切换过渡 */
  transition: 
    background-color 0.3s ease,
    border-color 0.3s ease,
    box-shadow 0.3s ease;
}

/* 桌面端定位 - 页面视口垂直居中 */
.popup-panel--left {
  position: fixed;
  right: 80px;
  top: 50%;
  transform: translateY(-50%);
}

/* 移动端定位 - 底部弹出层 */
.popup-panel--bottom {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100%;
  max-height: 70vh;
  border-radius: 16px 16px 0 0;
}

/* 面板头部 */
.popup-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 16px 12px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  flex-shrink: 0;
}

.popup-panel__title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--color-text-primary, #303133);
  line-height: 1.4;
}

.popup-panel__close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  border: none;
  background: transparent;
  color: var(--color-text-secondary, #909399);
  cursor: pointer;
  transition: all 0.2s ease;
}

.popup-panel__close:hover {
  background: rgba(0, 0, 0, 0.06);
  color: var(--color-text-primary, #303133);
}

/* 面板内容 */
.popup-panel__content {
  flex: 1;
  overflow-y: auto;
  padding: 12px 16px 16px;
}

/* 自定义滚动条 */
.popup-panel__content::-webkit-scrollbar {
  width: 4px;
}

.popup-panel__content::-webkit-scrollbar-track {
  background: transparent;
}

.popup-panel__content::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.15);
  border-radius: 2px;
}

.popup-panel__content::-webkit-scrollbar-thumb:hover {
  background: rgba(0, 0, 0, 0.25);
}

/* ==================== 暗色主题 ==================== */

/* 暗色主题面板样式 - 优化背景和边框 */
:global(.dark) .popup-panel,
:global([data-theme="dark"]) .popup-panel {
  background: rgba(30, 41, 59, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.12);
  box-shadow: 
    0 8px 32px rgba(0, 0, 0, 0.5),
    0 0 0 1px rgba(255, 255, 255, 0.05);
}

:global(.dark) .popup-panel__header,
:global([data-theme="dark"]) .popup-panel__header {
  border-bottom-color: rgba(255, 255, 255, 0.1);
  background: rgba(255, 255, 255, 0.02);
}

:global(.dark) .popup-panel__title,
:global([data-theme="dark"]) .popup-panel__title {
  color: #f1f5f9;
}

:global(.dark) .popup-panel__close,
:global([data-theme="dark"]) .popup-panel__close {
  color: #94a3b8;
}

:global(.dark) .popup-panel__close:hover,
:global([data-theme="dark"]) .popup-panel__close:hover {
  background: rgba(255, 255, 255, 0.1);
  color: #f1f5f9;
}

/* 暗色主题面板内容区域 */
:global(.dark) .popup-panel__content,
:global([data-theme="dark"]) .popup-panel__content {
  color: #e2e8f0;
}

:global(.dark) .popup-panel__content::-webkit-scrollbar-thumb,
:global([data-theme="dark"]) .popup-panel__content::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.2);
}

:global(.dark) .popup-panel__content::-webkit-scrollbar-thumb:hover,
:global([data-theme="dark"]) .popup-panel__content::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.3);
}

/* ==================== 动画效果 ==================== */

/* 桌面端滑入/滑出动画 */
.panel-slide-enter-active,
.panel-slide-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.popup-panel--left.panel-slide-enter-from {
  opacity: 0;
  transform: translateY(-50%) translateX(20px);
}

.popup-panel--left.panel-slide-leave-to {
  opacity: 0;
  transform: translateY(-50%) translateX(20px);
}

/* 移动端底部弹出动画 */
.popup-panel--bottom.panel-slide-enter-from {
  opacity: 0;
  transform: translateY(100%);
}

.popup-panel--bottom.panel-slide-leave-to {
  opacity: 0;
  transform: translateY(100%);
}

/* ==================== 降级方案 ==================== */

@supports not (backdrop-filter: blur(12px)) {
  .popup-panel {
    background: rgba(255, 255, 255, 0.98);
  }
  
  :global(.dark) .popup-panel {
    background: rgba(30, 41, 59, 0.98);
  }
}

/* ==================== 响应式调整 ==================== */

@media (max-width: 768px) {
  .popup-panel {
    width: 100%;
    max-height: 70vh;
  }
  
  .popup-panel__header {
    padding: 14px 16px 10px;
  }
  
  .popup-panel__title {
    font-size: 16px;
  }
}
</style>
