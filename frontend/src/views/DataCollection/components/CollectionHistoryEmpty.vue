/**
 * CollectionHistoryEmpty - 采集历史空状态组件
 * 
 * 提取自CollectionHistory的空状态显示功能
 * 
 * @component
 * @example
 * <CollectionHistoryEmpty
 *   :has-filters="hasFilters"
 *   @clear-filters="handleClearFilters"
 *   @start-collection="handleStartCollection"
 * />
 */

<template>
  <div class="empty-state-container">
    <div class="empty-state-content">
      <div class="empty-icon">
        <el-icon v-if="hasFilters"><Search /></el-icon>
        <el-icon v-else><Folder /></el-icon>
      </div>

      <h3 class="empty-title">
        {{ hasFilters ? '没有找到匹配的数据' : '暂无采集数据' }}
      </h3>

      <p class="empty-description">
        {{ hasFilters ? '尝试调整筛选条件或搜索关键词' : '开始采集数据以查看历史记录' }}
      </p>

      <div class="empty-actions">
        <el-button
          v-if="hasFilters"
          type="primary"
          @click="handleClearFilters"
        >
          <el-icon><Delete /></el-icon>
          清除筛选条件
        </el-button>
        <el-button
          v-else
          type="primary"
          @click="handleStartCollection"
        >
          <el-icon><VideoPlay /></el-icon>
          开始采集
        </el-button>
        <el-button @click="handleViewGuide">
          <el-icon><QuestionFilled /></el-icon>
          查看帮助
        </el-button>
      </div>

      <div v-if="!hasFilters" class="empty-tips">
        <h4>快速开始：</h4>
        <ul>
          <li>选择要采集的平台（微博、知乎、抖音等）</li>
          <li>设置采集数量和关键词过滤</li>
          <li>点击"开始采集"按钮启动采集任务</li>
          <li>采集完成后，数据将显示在此列表中</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Search, Folder, Delete, VideoPlay, QuestionFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  hasFilters: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits({
  'clear-filters': () => true,
  'start-collection': () => true
})

const handleClearFilters = () => {
  emit('clear-filters')
}

const handleStartCollection = () => {
  emit('start-collection')
}

const handleViewGuide = () => {
  ElMessage.info('帮助文档功能开发中...')
}
</script>

<style scoped>
.empty-state-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 400px;
  padding: 40px 20px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.empty-state-content {
  text-align: center;
  max-width: 400px;
}

.empty-icon {
  font-size: 64px;
  color: var(--el-text-color-secondary);
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-bottom: 8px;
}

.empty-description {
  font-size: 14px;
  color: var(--el-text-color-secondary);
  margin-bottom: 24px;
  line-height: 1.5;
}

.empty-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-bottom: 24px;
}

.empty-tips {
  text-align: left;
  padding: 16px;
  background: var(--el-bg-color);
  border-radius: 6px;
  border-left: 4px solid var(--el-color-primary);
}

.empty-tips h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.empty-tips ul {
  margin: 0;
  padding-left: 20px;
  list-style: disc;
}

.empty-tips li {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 1.8;
}

.dark .empty-state-container {
  background: rgba(255, 255, 255, 0.05);
}

.dark .empty-tips {
  background: rgba(255, 255, 255, 0.08);
}
</style>
