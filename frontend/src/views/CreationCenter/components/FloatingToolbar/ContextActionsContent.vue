<template>
  <div class="context-actions-content">
    <!-- 当前标签页指示器 -->
    <div class="tab-indicator">
      <el-icon class="tab-icon"><component :is="currentTabInfo.icon" /></el-icon>
      <span class="tab-name">{{ currentTabInfo.name }}</span>
    </div>

    <!-- 操作列表 -->
    <div class="actions-list">
      <button
        v-for="action in currentActions"
        :key="action.key"
        class="action-item"
        :class="{ 'is-disabled': action.disabled }"
        :disabled="action.disabled"
        @click="handleActionClick(action)"
      >
        <div class="action-icon" :class="action.iconClass">
          <el-icon><component :is="action.icon" /></el-icon>
        </div>
        <div class="action-info">
          <div class="action-name">{{ action.label }}</div>
          <div v-if="action.description" class="action-desc">{{ action.description }}</div>
        </div>
        <el-icon class="arrow-icon"><ArrowRight /></el-icon>
      </button>
    </div>

    <!-- 快捷提示 -->
    <div class="tips-section">
      <el-icon class="tips-icon"><InfoFilled /></el-icon>
      <span class="tips-text">{{ currentTabInfo.tip }}</span>
    </div>
  </div>
</template>

<script setup>
/**
 * ContextActionsContent - 上下文操作面板内容组件
 * 
 * 根据当前标签页显示上下文感知的快速操作
 * - 采集标签页: 快速采集、关键词搜索操作 (Requirements 6.1)
 * - 生成标签页: 快速生成、模板库操作 (Requirements 6.2)
 * - 发布标签页: 快速发布、定时发布操作 (Requirements 6.3)
 * - 点击执行对应操作或跳转 (Requirements 6.4)
 * 
 * @component
 */

import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useWorkflowStore } from '@/stores/workflow'
import { ElMessage } from 'element-plus'
import { 
  Collection, 
  Search, 
  Link,
  Refresh,
  MagicStick, 
  Document,
  EditPen,
  Histogram,
  Upload,
  Timer,
  Share,
  ArrowRight,
  InfoFilled
} from '@element-plus/icons-vue'

const props = defineProps({
  /** 当前标签页 */
  currentTab: {
    type: String,
    default: 'collection',
    validator: (value) => ['collection', 'generation', 'publishing'].includes(value)
  }
})

const emit = defineEmits(['action-click', 'close-panel'])

const router = useRouter()
const workflowStore = useWorkflowStore()

// 标签页信息
const tabInfoMap = {
  collection: {
    name: '数据采集',
    icon: Collection,
    tip: '使用快速操作可以更高效地采集内容'
  },
  generation: {
    name: 'AI生成',
    icon: MagicStick,
    tip: '选择模板可以快速生成高质量内容'
  },
  publishing: {
    name: '内容发布',
    icon: Upload,
    tip: '支持多平台同时发布，提高效率'
  }
}

// 当前标签页信息
const currentTabInfo = computed(() => tabInfoMap[props.currentTab] || tabInfoMap.collection)

/**
 * 执行采集相关操作 - Requirements 6.1, 6.4
 * @param {string} actionKey - 操作键
 */
const executeCollectionAction = (actionKey) => {
  switch (actionKey) {
    case 'quick-collect':
      // 触发快速采集 - 切换到采集标签页并触发主要操作
      workflowStore.switchTab('collection')
      // 使用延迟确保 DataCollectionTab 异步组件完全加载和挂载
      // 异步组件需要更长的时间来加载和注册回调
      const tryExecuteAction = (retries = 5) => {
        setTimeout(() => {
          // 传递 true 参数表示快速采集模式，直接弹出对话框
          const hasCallback = workflowStore.executePrimaryAction('collection', true)
          // 如果回调未注册且还有重试次数，继续重试
          if (!hasCallback && retries > 0) {
            tryExecuteAction(retries - 1)
          }
        }, 150)
      }
      tryExecuteAction()
      ElMessage.info('正在启动快速采集...')
      break
    case 'keyword-search':
      // 聚焦到关键词搜索输入框
      workflowStore.switchTab('collection')
      // 通过事件通知父组件聚焦搜索框
      emit('action-click', { key: actionKey, action: 'focus-keyword-input', tab: 'collection' })
      break
    case 'url-collect':
      // 切换到URL采集模式
      workflowStore.switchTab('collection')
      emit('action-click', { key: actionKey, action: 'switch-to-url-mode', tab: 'collection' })
      break
    case 'refresh-data':
      // 刷新采集数据
      workflowStore.refreshPipelineCounts()
      ElMessage.success('数据已刷新')
      break
  }
}

/**
 * 执行生成相关操作 - Requirements 6.2, 6.4
 * @param {string} actionKey - 操作键
 */
const executeGenerationAction = (actionKey) => {
  switch (actionKey) {
    case 'quick-generate':
      // 触发快速生成
      workflowStore.switchTab('generation')
      workflowStore.executePrimaryAction('generation')
      ElMessage.info('正在启动AI生成...')
      break
    case 'template-library':
      // 打开模板库
      workflowStore.switchTab('generation')
      emit('action-click', { key: actionKey, action: 'open-template-library', tab: 'generation' })
      break
    case 'edit-content':
      // 编辑内容 - 跳转到内容库
      router.push({ path: '/content-library', query: { type: 'generated' } })
      break
    case 'quality-check':
      // 质量检测
      workflowStore.switchTab('generation')
      emit('action-click', { key: actionKey, action: 'run-quality-check', tab: 'generation' })
      ElMessage.info('正在进行质量检测...')
      break
  }
}

/**
 * 执行发布相关操作 - Requirements 6.3, 6.4
 * @param {string} actionKey - 操作键
 */
const executePublishingAction = (actionKey) => {
  switch (actionKey) {
    case 'quick-publish':
      // 触发快速发布
      workflowStore.switchTab('publishing')
      workflowStore.executePrimaryAction('publishing')
      ElMessage.info('正在准备发布...')
      break
    case 'schedule-publish':
      // 定时发布
      workflowStore.switchTab('publishing')
      emit('action-click', { key: actionKey, action: 'open-schedule-dialog', tab: 'publishing' })
      break
    case 'multi-platform':
      // 多平台发布
      workflowStore.switchTab('publishing')
      emit('action-click', { key: actionKey, action: 'open-multi-platform', tab: 'publishing' })
      break
  }
}

// 数据采集标签页操作 - Requirements 6.1
const collectionActions = [
  { 
    key: 'quick-collect', 
    label: '快速采集', 
    description: '一键采集热门内容',
    icon: Collection, 
    iconClass: 'icon-primary',
    handler: () => executeCollectionAction('quick-collect')
  },
  { 
    key: 'keyword-search', 
    label: '关键词搜索', 
    description: '按关键词搜索内容',
    icon: Search, 
    iconClass: 'icon-success',
    handler: () => executeCollectionAction('keyword-search')
  },
  { 
    key: 'url-collect', 
    label: 'URL采集', 
    description: '通过链接采集指定内容',
    icon: Link, 
    iconClass: 'icon-info',
    handler: () => executeCollectionAction('url-collect')
  },
  { 
    key: 'refresh-data', 
    label: '刷新数据', 
    description: '更新已采集的内容',
    icon: Refresh, 
    iconClass: 'icon-warning',
    handler: () => executeCollectionAction('refresh-data')
  }
]

// AI生成标签页操作 - Requirements 6.2
const generationActions = [
  { 
    key: 'quick-generate', 
    label: '快速生成', 
    description: '使用默认模板生成内容',
    icon: MagicStick, 
    iconClass: 'icon-primary',
    handler: () => executeGenerationAction('quick-generate')
  },
  { 
    key: 'template-library', 
    label: '模板库', 
    description: '浏览和选择内容模板',
    icon: Document, 
    iconClass: 'icon-success',
    handler: () => executeGenerationAction('template-library')
  },
  { 
    key: 'edit-content', 
    label: '编辑内容', 
    description: '修改已生成的内容',
    icon: EditPen, 
    iconClass: 'icon-info',
    handler: () => executeGenerationAction('edit-content')
  },
  { 
    key: 'quality-check', 
    label: '质量检测', 
    description: '检查内容质量和SEO',
    icon: Histogram, 
    iconClass: 'icon-warning',
    handler: () => executeGenerationAction('quality-check')
  }
]

// 内容发布标签页操作 - Requirements 6.3
const publishingActions = [
  { 
    key: 'quick-publish', 
    label: '立即发布', 
    description: '快速发布到选定平台',
    icon: Upload, 
    iconClass: 'icon-primary',
    handler: () => executePublishingAction('quick-publish')
  },
  { 
    key: 'schedule-publish', 
    label: '定时发布', 
    description: '设置发布时间',
    icon: Timer, 
    iconClass: 'icon-success',
    handler: () => executePublishingAction('schedule-publish')
  },
  { 
    key: 'multi-platform', 
    label: '多平台发布', 
    description: '同时发布到多个平台',
    icon: Share, 
    iconClass: 'icon-info',
    handler: () => executePublishingAction('multi-platform')
  }
]

// 根据当前标签页获取操作列表
const currentActions = computed(() => {
  switch (props.currentTab) {
    case 'collection':
      return collectionActions
    case 'generation':
      return generationActions
    case 'publishing':
      return publishingActions
    default:
      return collectionActions
  }
})

/**
 * 处理操作点击 - Requirements 6.4
 * @param {Object} action - 操作项
 */
const handleActionClick = (action) => {
  if (action.disabled) return
  
  // 执行操作处理函数
  if (action.handler) {
    action.handler()
  }
  
  // 关闭面板（可选，根据操作类型决定）
  emit('close-panel')
}
</script>

<style scoped>
/**
 * ContextActionsContent 样式
 * 
 * 为浮动工具栏弹出面板优化的上下文操作样式
 */

.context-actions-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 标签页指示器 */
.tab-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
  border-radius: 10px;
  border: 1px solid rgba(99, 102, 241, 0.15);
}

.tab-icon {
  font-size: 16px;
  color: var(--el-color-primary, #409eff);
}

.tab-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-color-primary, #409eff);
}

/* 操作列表 */
.actions-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* 操作项 */
.action-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: rgba(0, 0, 0, 0.02);
  border: 1px solid rgba(0, 0, 0, 0.04);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  text-align: left;
  width: 100%;
}

.action-item:hover:not(.is-disabled) {
  background: rgba(0, 0, 0, 0.04);
  border-color: rgba(0, 0, 0, 0.08);
  transform: translateX(-2px);
}

.action-item:hover:not(.is-disabled) .arrow-icon {
  opacity: 1;
  transform: translateX(0);
}

.action-item.is-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 操作图标 */
.action-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  color: white;
  flex-shrink: 0;
}

.action-icon.icon-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.action-icon.icon-success {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
}

.action-icon.icon-info {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
}

.action-icon.icon-warning {
  background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
}

/* 操作信息 */
.action-info {
  flex: 1;
  min-width: 0;
}

.action-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text-primary, #303133);
  line-height: 1.3;
  margin-bottom: 2px;
}

.action-desc {
  font-size: 11px;
  color: var(--color-text-secondary, #909399);
  line-height: 1.3;
}

/* 箭头图标 */
.arrow-icon {
  color: var(--color-text-secondary, #909399);
  font-size: 14px;
  opacity: 0;
  transform: translateX(-4px);
  transition: all 0.2s ease;
  flex-shrink: 0;
}

/* 提示区域 */
.tips-section {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  background: rgba(0, 0, 0, 0.02);
  border-radius: 8px;
  margin-top: 4px;
}

.tips-icon {
  font-size: 14px;
  color: var(--el-color-info, #909399);
  flex-shrink: 0;
  margin-top: 1px;
}

.tips-text {
  font-size: 12px;
  color: var(--color-text-secondary, #909399);
  line-height: 1.5;
}

/* ==================== 暗色主题 ==================== */

:global(.dark) .tab-indicator {
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(139, 92, 246, 0.15) 100%);
  border-color: rgba(99, 102, 241, 0.25);
}

:global(.dark) .tab-icon,
:global(.dark) .tab-name {
  color: var(--el-color-primary-light-3, #79bbff);
}

:global(.dark) .action-item {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.06);
}

:global(.dark) .action-item:hover:not(.is-disabled) {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.1);
}

:global(.dark) .action-name {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .action-desc {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .arrow-icon {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .tips-section {
  background: rgba(255, 255, 255, 0.03);
}

:global(.dark) .tips-icon {
  color: var(--el-color-info-light-3, #a6a9ad);
}

:global(.dark) .tips-text {
  color: var(--color-text-secondary, #a3a6ad);
}
</style>
