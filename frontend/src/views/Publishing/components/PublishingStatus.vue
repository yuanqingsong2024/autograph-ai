<template>
  <div class="publishing-status">
    <el-card class="status-card">
      <template #header>
        <div class="card-header">
          <h3>发布状态</h3>
          <el-button 
            v-if="hasHistory" 
            size="small" 
            text 
            @click="showHistory = !showHistory"
          >
            {{ showHistory ? '隐藏历史' : '查看历史' }}
          </el-button>
        </div>
      </template>

      <!-- 当前状态 -->
      <div class="current-status">
        <div class="status-overview">
          <div class="status-badge" :class="`status-${currentStatus}`">
            <el-icon class="status-icon">
              <Loading v-if="currentStatus === 'publishing'" />
              <CircleCheck v-else-if="currentStatus === 'success'" />
              <CircleClose v-else-if="currentStatus === 'failed'" />
              <Clock v-else-if="currentStatus === 'scheduled'" />
              <Document v-else />
            </el-icon>
            <span class="status-label">{{ statusLabel }}</span>
          </div>
          
          <div class="status-meta" v-if="lastPublishTime">
            <span class="meta-label">最后发布：</span>
            <span class="meta-value">{{ formatTime(lastPublishTime) }}</span>
          </div>
        </div>

        <!-- 进度条 -->
        <div class="progress-section" v-if="currentStatus === 'publishing'">
          <el-progress 
            :percentage="progress" 
            :status="progressStatus"
            :stroke-width="8"
          />
          <div class="progress-text">{{ progressText }}</div>
        </div>

        <!-- 平台状态 -->
        <div class="platform-status" v-if="platforms.length > 0">
          <h4>平台发布状态</h4>
          <div class="platform-list">
            <div 
              v-for="platform in platforms" 
              :key="platform.id"
              class="platform-item"
              :class="`platform-${platform.status}`"
            >
              <div class="platform-info">
                <el-icon class="platform-icon">
                  <component :is="getPlatformIcon(platform.type)" />
                </el-icon>
                <span class="platform-name">{{ platform.name }}</span>
              </div>
              <div class="platform-status-badge">
                <el-tag 
                  :type="getStatusType(platform.status)" 
                  size="small"
                >
                  {{ getStatusText(platform.status) }}
                </el-tag>
              </div>
            </div>
          </div>
        </div>

        <!-- 错误信息 -->
        <el-alert
          v-if="errorMessage"
          :title="errorMessage"
          type="error"
          :closable="false"
          show-icon
          class="error-alert"
        />
      </div>

      <!-- 历史记录 -->
      <el-collapse-transition>
        <div class="history-section" v-show="showHistory">
          <el-divider />
          <h4>发布历史</h4>
          <el-timeline>
            <el-timeline-item
              v-for="item in history"
              :key="item.id"
              :timestamp="formatTime(item.time)"
              :type="getTimelineType(item.status)"
              :icon="getTimelineIcon(item.status)"
            >
              <div class="history-item">
                <div class="history-title">{{ item.title }}</div>
                <div class="history-platforms">
                  <el-tag 
                    v-for="platform in item.platforms" 
                    :key="platform"
                    size="small"
                    class="platform-tag"
                  >
                    {{ platform }}
                  </el-tag>
                </div>
              </div>
            </el-timeline-item>
          </el-timeline>
        </div>
      </el-collapse-transition>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import {
  Loading,
  CircleCheck,
  CircleClose,
  Clock,
  Document,
  Platform,
  ChatDotRound,
  VideoPlay
} from '@element-plus/icons-vue'
import { formatDate } from '@/utils/format/date'

const props = defineProps({
  // 当前状态
  currentStatus: {
    type: String,
    default: 'idle',
    validator: (value) => ['idle', 'publishing', 'success', 'failed', 'scheduled'].includes(value)
  },
  // 进度
  progress: {
    type: Number,
    default: 0
  },
  // 进度文本
  progressText: {
    type: String,
    default: ''
  },
  // 最后发布时间
  lastPublishTime: {
    type: [Date, String, Number],
    default: null
  },
  // 平台列表
  platforms: {
    type: Array,
    default: () => []
  },
  // 错误信息
  errorMessage: {
    type: String,
    default: ''
  },
  // 历史记录
  history: {
    type: Array,
    default: () => []
  }
})

const showHistory = ref(false)

// 计算属性
const statusLabel = computed(() => {
  const labels = {
    idle: '待发布',
    publishing: '发布中',
    success: '发布成功',
    failed: '发布失败',
    scheduled: '已定时'
  }
  return labels[props.currentStatus] || '未知'
})

const progressStatus = computed(() => {
  if (props.progress === 100) return 'success'
  if (props.currentStatus === 'failed') return 'exception'
  return undefined
})

const hasHistory = computed(() => {
  return props.history && props.history.length > 0
})

// 方法
const formatTime = (time) => {
  if (!time) return '-'
  return formatDate(time, 'YYYY-MM-DD HH:mm:ss')
}

const getPlatformIcon = (type) => {
  const icons = {
    weibo: ChatDotRound,
    wechat: ChatDotRound,
    douyin: VideoPlay,
    default: Platform
  }
  return icons[type] || icons.default
}

const getStatusType = (status) => {
  const types = {
    success: 'success',
    failed: 'danger',
    publishing: 'warning',
    pending: 'info'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    success: '成功',
    failed: '失败',
    publishing: '发布中',
    pending: '待发布'
  }
  return texts[status] || '未知'
}

const getTimelineType = (status) => {
  const types = {
    success: 'success',
    failed: 'danger',
    publishing: 'warning'
  }
  return types[status] || 'primary'
}

const getTimelineIcon = (status) => {
  const icons = {
    success: CircleCheck,
    failed: CircleClose,
    publishing: Loading
  }
  return icons[status] || Document
}
</script>

<style scoped>
.publishing-status {
  width: 100%;
}

.status-card {
  border-radius: 8px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 500;
}

.current-status {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.status-overview {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  border-radius: 6px;
  font-size: 16px;
  font-weight: 500;
  width: fit-content;
}

.status-icon {
  font-size: 20px;
}

.status-idle {
  background: var(--el-color-info-light-9);
  color: var(--el-color-info);
}

.status-publishing {
  background: var(--el-color-warning-light-9);
  color: var(--el-color-warning);
}

.status-success {
  background: var(--el-color-success-light-9);
  color: var(--el-color-success);
}

.status-failed {
  background: var(--el-color-error-light-9);
  color: var(--el-color-error);
}

.status-scheduled {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}

.status-meta {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.meta-label {
  margin-right: 4px;
}

.meta-value {
  font-weight: 500;
  color: var(--el-text-color-regular);
}

.progress-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.progress-text {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-align: center;
}

.platform-status h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-regular);
}

.platform-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.platform-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border-radius: 6px;
  background: var(--el-bg-color-page);
  border: 1px solid var(--el-border-color-lighter);
  transition: all 0.3s;
}

.platform-item:hover {
  border-color: var(--el-border-color);
}

.platform-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-icon {
  font-size: 18px;
  color: var(--el-text-color-secondary);
}

.platform-name {
  font-size: 14px;
  font-weight: 500;
}

.error-alert {
  margin-top: 12px;
}

.history-section {
  margin-top: 20px;
}

.history-section h4 {
  margin: 0 0 16px 0;
  font-size: 14px;
  font-weight: 500;
}

.history-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.history-title {
  font-size: 14px;
  font-weight: 500;
}

.history-platforms {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.platform-tag {
  font-size: 12px;
}

/* 深色模式适配 */
.dark .status-card {
  background: var(--el-bg-color);
}

.dark .platform-item {
  background: var(--el-fill-color-light);
}
</style>
