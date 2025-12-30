<template>
  <div 
    class="floating-toolbar"
    :class="{ 'floating-toolbar--mobile': isMobile }"
    ref="toolbarContainerRef"
  >
    <!-- 桌面端工具栏 - Requirements 1.1, 2.1, 3.1 -->
    <div 
      v-if="!isMobile" 
      class="toolbar-container"
      ref="toolbarRef"
    >
      <!-- 热门话题按钮 -->
      <ToolbarButton
        :icon="TrendChartsIcon"
        label="热门话题"
        :active="activePanel === 'topics'"
        @click="handleButtonClick('topics')"
      />
      
      <!-- 刷新按钮 -->
      <ToolbarButton
        :icon="RefreshIcon"
        label="刷新数据"
        @click="handleRefresh"
      />
      
      <!-- 帮助文档按钮 -->
      <ToolbarButton
        :icon="QuestionFilledIcon"
        label="帮助文档"
        :active="activePanel === 'help'"
        @click="handleButtonClick('help')"
      />
      
      <!-- 弹出面板 -->
      <div class="panels-container" ref="panelsRef">
        <!-- 热门话题面板 - Requirements 1.1, 1.2, 1.3, 1.4 -->
        <PopupPanel
          :visible="activePanel === 'topics'"
          title="热门话题"
          position="left"
          @close="closePanel"
        >
          <HotTopicsPanel
            @topic-click="handleTopicClick"
            @close-panel="closePanel"
          />
        </PopupPanel>
        
        <!-- 帮助文档面板 - Requirements 3.1, 3.2, 3.3 -->
        <PopupPanel
          :visible="activePanel === 'help'"
          title="帮助文档"
          position="left"
          @close="closePanel"
        >
          <HelpPanel
            @close-panel="closePanel"
          />
        </PopupPanel>
      </div>
    </div>
    
    <!-- 移动端浮动操作按钮 - Requirements 4.1 -->
    <div v-else class="mobile-fab-container">
      <button 
        class="mobile-fab"
        :class="{ 'mobile-fab--active': mobileSheetOpen }"
        @click="toggleMobileSheet"
        aria-label="打开工具栏"
      >
        <el-icon :size="24">
          <component :is="mobileSheetOpen ? CloseIcon : MenuIcon" />
        </el-icon>
      </button>
      
      <!-- 移动端底部弹出层 - Requirements 4.2, 4.3 -->
      <Transition name="sheet-slide">
        <div 
          v-if="mobileSheetOpen" 
          class="mobile-sheet-overlay"
          @click.self="closeMobileSheet"
        >
          <div class="mobile-sheet">
            <div class="mobile-sheet__header">
              <h3 class="mobile-sheet__title">工具栏</h3>
              <button class="mobile-sheet__close" @click="closeMobileSheet">
                <el-icon :size="20"><Close /></el-icon>
              </button>
            </div>
            
            <div class="mobile-sheet__content">
              <!-- 移动端按钮列表 -->
              <div class="mobile-buttons">
                <button 
                  class="mobile-button"
                  :class="{ 'mobile-button--active': activePanel === 'topics' }"
                  @click="handleMobileButtonClick('topics')"
                >
                  <div class="mobile-button__icon">
                    <el-icon :size="20"><TrendCharts /></el-icon>
                  </div>
                  <span class="mobile-button__label">热门话题</span>
                </button>
                
                <button 
                  class="mobile-button"
                  :class="{ 'mobile-button--active': activePanel === 'help' }"
                  @click="handleMobileButtonClick('help')"
                >
                  <div class="mobile-button__icon">
                    <el-icon :size="20"><QuestionFilled /></el-icon>
                  </div>
                  <span class="mobile-button__label">帮助文档</span>
                </button>
              </div>
              
              <!-- 移动端面板内容 -->
              <div v-if="activePanel" class="mobile-panel-content">
                <!-- 热门话题面板 - Requirements 1.1, 1.2, 1.3, 1.4 -->
                <HotTopicsPanel
                  v-if="activePanel === 'topics'"
                  @topic-click="handleMobileTopicClick"
                  @close-panel="closeMobileSheet"
                />
                <!-- 帮助文档面板 - Requirements 3.1, 3.2, 3.3 -->
                <HelpPanel
                  v-else-if="activePanel === 'help'"
                  @close-panel="closeMobileSheet"
                />
              </div>
            </div>
          </div>
        </div>
      </Transition>
    </div>
  </div>
</template>

<script setup>
/**
 * FloatingToolbar - 数据采集页面浮动工具栏主组件
 * 
 * 垂直渲染工具栏按钮，管理面板可见性状态
 * 处理按钮点击切换面板，支持桌面端和移动端响应式布局
 * 
 * Requirements: 1.1, 2.1, 3.1, 4.1, 4.2, 4.3
 */

import { ref, watch, onMounted, onUnmounted, shallowRef } from 'vue'
import { 
  Setting, 
  TrendCharts,
  Refresh,
  QuestionFilled,
  Close,
  Menu
} from '@element-plus/icons-vue'

// 子组件
import ToolbarButton from './ToolbarButton.vue'
import PopupPanel from './PopupPanel.vue'
import HotTopicsPanel from './HotTopicsPanel.vue'
import HelpPanel from './HelpPanel.vue'

// Composable
import { useDataCollectionToolbar } from '../../composables/useDataCollectionToolbar'

// Emits
const emit = defineEmits([
  'topic-click',
  'refresh'
])

// 使用浮动工具栏 composable
const {
  activePanel,
  isMobile,
  mobileSheetOpen,
  isPanelOpen,
  togglePanel,
  closePanel,
  openMobileSheet,
  closeMobileSheet,
  setPanelRef,
  setToolbarRef
} = useDataCollectionToolbar()

// 图标组件引用（使用 shallowRef 避免深度响应式）
const TrendChartsIcon = shallowRef(TrendCharts)
const RefreshIcon = shallowRef(Refresh)
const QuestionFilledIcon = shallowRef(QuestionFilled)
const CloseIcon = shallowRef(Close)
const MenuIcon = shallowRef(Menu)

// DOM 引用
const toolbarContainerRef = ref(null)
const toolbarRef = ref(null)
const panelsRef = ref(null)

/**
 * 处理桌面端按钮点击
 * @param {string} panelId - 面板ID
 */
const handleButtonClick = (panelId) => {
  togglePanel(panelId)
}

/**
 * 处理移动端按钮点击
 * @param {string} panelId - 面板ID
 */
const handleMobileButtonClick = (panelId) => {
  if (activePanel.value === panelId) {
    activePanel.value = null
  } else {
    activePanel.value = panelId
  }
}

/**
 * 切换移动端底部弹出层
 */
const toggleMobileSheet = () => {
  if (mobileSheetOpen.value) {
    closeMobileSheet()
  } else {
    openMobileSheet()
  }
}

/**
 * 处理刷新
 */
const handleRefresh = () => {
  emit('refresh')
}

/**
 * 处理话题点击 - Requirements 1.3
 * 将话题关键词填充到采集表单
 * @param {Object} topic - 话题对象
 */
const handleTopicClick = (topic) => {
  emit('topic-click', topic)
}

/**
 * 处理移动端话题点击 - Requirements 1.3
 * @param {Object} topic - 话题对象
 */
const handleMobileTopicClick = (topic) => {
  closeMobileSheet()
  emit('topic-click', topic)
}

/**
 * 处理点击外部关闭面板
 * @param {MouseEvent} event - 点击事件
 */
const handleClickOutside = (event) => {
  if (!isPanelOpen.value) return
  
  const target = event.target
  
  // 检查是否点击在工具栏内
  if (toolbarRef.value && toolbarRef.value.contains(target)) {
    return
  }
  
  // 检查是否点击在面板内
  if (panelsRef.value && panelsRef.value.contains(target)) {
    return
  }
  
  // 点击外部，关闭面板
  closePanel()
}

/**
 * 处理 Escape 键关闭面板
 * @param {KeyboardEvent} event - 键盘事件
 */
const handleEscapeKey = (event) => {
  if (event.key === 'Escape') {
    if (mobileSheetOpen.value) {
      closeMobileSheet()
    } else if (isPanelOpen.value) {
      closePanel()
    }
  }
}

// 设置引用供 composable 使用
watch(toolbarRef, (el) => {
  if (el) setToolbarRef(el)
})

watch(panelsRef, (el) => {
  if (el) setPanelRef(el)
})

// 生命周期
onMounted(() => {
  // 监听点击外部
  document.addEventListener('click', handleClickOutside)
  
  // 监听 Escape 键
  document.addEventListener('keydown', handleEscapeKey)
})

onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside)
  document.removeEventListener('keydown', handleEscapeKey)
})
</script>


<style scoped>
/**
 * FloatingToolbar 样式
 * 
 * 浮动工具栏主组件样式，支持桌面端和移动端
 * Requirements: 1.1, 2.1, 3.1, 4.1, 4.2, 4.3, 5.1, 5.2, 5.3, 5.4
 */

.floating-toolbar {
  /* 固定定位 */
  position: fixed;
  z-index: 1000;
  background: transparent;
}

/* ==================== 桌面端样式 ==================== */

/* 桌面端工具栏容器 */
.toolbar-container {
  position: fixed;
  right: 24px;
  top: 50%;
  transform: translateY(-50%);
  
  display: flex;
  flex-direction: column;
  gap: 14px;
  
  /* 面板定位参考 */
  z-index: 1000;
  
  /* 背景透明 */
  background: transparent;
}

/* 面板容器 */
.panels-container {
  position: absolute;
  top: 0;
  right: 0;
  pointer-events: none;
}

.panels-container > * {
  pointer-events: auto;
}

/* 面板占位内容 */
.panel-placeholder {
  padding: 20px;
  text-align: center;
  color: var(--color-text-secondary, #909399);
  font-size: 14px;
}

/* ==================== 移动端样式 ==================== */

/* 移动端 FAB 容器 */
.mobile-fab-container {
  position: fixed;
  right: 16px;
  bottom: 24px;
  z-index: 1000;
}

/* 移动端浮动操作按钮 */
.mobile-fab {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  
  display: flex;
  align-items: center;
  justify-content: center;
  
  background: var(--el-color-primary, #409eff);
  color: white;
  border: none;
  cursor: pointer;
  
  box-shadow: 
    0 4px 12px rgba(64, 158, 255, 0.4),
    0 2px 6px rgba(0, 0, 0, 0.1);
  
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.mobile-fab:hover {
  transform: scale(1.05);
  box-shadow: 
    0 6px 16px rgba(64, 158, 255, 0.5),
    0 4px 8px rgba(0, 0, 0, 0.15);
}

.mobile-fab--active {
  background: var(--el-color-danger, #f56c6c);
  box-shadow: 
    0 4px 12px rgba(245, 108, 108, 0.4),
    0 2px 6px rgba(0, 0, 0, 0.1);
}

.mobile-fab--active:hover {
  box-shadow: 
    0 6px 16px rgba(245, 108, 108, 0.5),
    0 4px 8px rgba(0, 0, 0, 0.15);
}

/* 移动端底部弹出层遮罩 */
.mobile-sheet-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 1001;
  display: flex;
  align-items: flex-end;
}

/* 移动端底部弹出层 */
.mobile-sheet {
  width: 100%;
  max-height: 80vh;
  background: rgba(255, 255, 255, 0.98);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-radius: 20px 20px 0 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.mobile-sheet__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  flex-shrink: 0;
}

.mobile-sheet__title {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--color-text-primary, #303133);
}

.mobile-sheet__close {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  border: none;
  background: transparent;
  color: var(--color-text-secondary, #909399);
  cursor: pointer;
  transition: all 0.2s ease;
}

.mobile-sheet__close:hover {
  background: rgba(0, 0, 0, 0.06);
  color: var(--color-text-primary, #303133);
}

.mobile-sheet__content {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px 24px;
}

/* 移动端按钮列表 */
.mobile-buttons {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.mobile-button {
  flex: 1;
  min-width: calc(50% - 6px);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px 12px;
  background: rgba(0, 0, 0, 0.02);
  border: 1px solid rgba(0, 0, 0, 0.04);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
}

.mobile-button:hover {
  background: rgba(0, 0, 0, 0.04);
  border-color: rgba(0, 0, 0, 0.08);
}

.mobile-button--active {
  background: rgba(64, 158, 255, 0.1);
  border-color: rgba(64, 158, 255, 0.3);
}

.mobile-button--active .mobile-button__icon {
  color: var(--el-color-primary, #409eff);
}

.mobile-button--active .mobile-button__label {
  color: var(--el-color-primary, #409eff);
}

.mobile-button__icon {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.04);
  border-radius: 10px;
  color: var(--color-text-secondary, #606266);
  transition: all 0.2s ease;
}

.mobile-button__label {
  font-size: 12px;
  font-weight: 500;
  color: var(--color-text-primary, #303133);
  transition: color 0.2s ease;
}

/* 移动端面板内容 */
.mobile-panel-content {
  padding-top: 16px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
}

/* ==================== 暗色主题 ==================== */

/* 工具栏容器深色主题 - 确保背景透明 */
:global(.dark) .toolbar-container,
:global([data-theme="dark"]) .toolbar-container {
  background: transparent;
}

:global(.dark) .mobile-sheet,
:global([data-theme="dark"]) .mobile-sheet {
  background: rgba(30, 41, 59, 0.98);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-bottom: none;
}

:global(.dark) .mobile-sheet__header {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .mobile-sheet__title {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .mobile-sheet__close {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .mobile-sheet__close:hover {
  background: rgba(255, 255, 255, 0.08);
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .mobile-button {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.06);
}

:global(.dark) .mobile-button:hover {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.1);
}

:global(.dark) .mobile-button--active {
  background: rgba(64, 158, 255, 0.15);
  border-color: rgba(64, 158, 255, 0.35);
}

:global(.dark) .mobile-button__icon {
  background: rgba(255, 255, 255, 0.06);
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .mobile-button__label {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .mobile-panel-content {
  border-top-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .panel-placeholder {
  color: var(--color-text-secondary, #a3a6ad);
}

/* ==================== 动画效果 ==================== */

/* 底部弹出层动画 */
.sheet-slide-enter-active,
.sheet-slide-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.sheet-slide-enter-active .mobile-sheet,
.sheet-slide-leave-active .mobile-sheet {
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.sheet-slide-enter-from,
.sheet-slide-leave-to {
  background: rgba(0, 0, 0, 0);
}

.sheet-slide-enter-from .mobile-sheet,
.sheet-slide-leave-to .mobile-sheet {
  transform: translateY(100%);
}

/* ==================== 响应式调整 ==================== */

@media (max-width: 768px) {
  .toolbar-container {
    display: none;
  }
}

@media (min-width: 769px) {
  .mobile-fab-container {
    display: none;
  }
}

/* 大屏幕调整 */
@media (min-width: 1440px) {
  .toolbar-container {
    right: 32px;
  }
}

/* 小屏幕调整 */
@media (max-width: 1024px) {
  .toolbar-container {
    right: 16px;
  }
}
</style>
