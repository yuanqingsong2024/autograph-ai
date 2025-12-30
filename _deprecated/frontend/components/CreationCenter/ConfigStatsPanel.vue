<!--
  @deprecated 此文件已弃用
  原路径: frontend/src/views/CreationCenter/components/ConfigStatsPanel.vue
  弃用原因: 功能已整合到 FloatingToolbar
  迁移日期: 2025-12-10
-->

<template>
  <div class="config-stats-panel">
    <div class="stats-grid">
      <!-- AI模型统计 -->
      <div 
        class="stat-item" 
        :class="{ 'has-warning': !configStats.aiModels.hasDefault }"
        @click="navigateToSettings('ai')"
      >
        <div class="stat-icon ai-icon">
          <el-icon><MagicStick /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">
            {{ configStats.aiModels.enabled }}
            <span class="stat-total">/ {{ configStats.aiModels.total }}</span>
          </div>
          <div class="stat-label">AI模型</div>
        </div>
        <div v-if="!configStats.aiModels.hasDefault" class="warning-badge">
          <el-tooltip content="未设置默认模型" placement="top">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <el-icon class="arrow-icon"><ArrowRight /></el-icon>
      </div>

      <!-- API服务统计 -->
      <div 
        class="stat-item"
        :class="{ 'has-warning': configStats.apiServices.configured === 0 }"
        @click="navigateToSettings('data-collection-api')"
      >
        <div class="stat-icon api-icon">
          <el-icon><Connection /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">
            {{ configStats.apiServices.configured }}
            <span class="stat-total">/ {{ configStats.apiServices.total }}</span>
          </div>
          <div class="stat-label">采集服务</div>
        </div>
        <div v-if="configStats.apiServices.configured === 0" class="warning-badge">
          <el-tooltip content="未配置采集服务" placement="top">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <el-icon class="arrow-icon"><ArrowRight /></el-icon>
      </div>

      <!-- 平台统计 -->
      <div 
        class="stat-item"
        :class="{ 'has-warning': configStats.platforms.enabled === 0 || (configStats.platforms.enabled > 0 && configStats.platforms.connected === 0) }"
        @click="navigateToSettings('platforms')"
      >
        <div class="stat-icon platform-icon">
          <el-icon><Platform /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">
            {{ configStats.platforms.connected }}
            <span class="stat-total">/ {{ configStats.platforms.enabled }}</span>
          </div>
          <div class="stat-label">发布平台</div>
        </div>
        <div v-if="configStats.platforms.enabled === 0" class="warning-badge">
          <el-tooltip content="未启用发布平台" placement="top">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <div v-else-if="configStats.platforms.connected === 0" class="warning-badge">
          <el-tooltip content="有平台未连接，请完成授权" placement="top">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <div v-else-if="configStats.platforms.connected < configStats.platforms.enabled" class="warning-badge warning-partial">
          <el-tooltip :content="`${configStats.platforms.enabled - configStats.platforms.connected}个平台未连接`" placement="top">
            <el-icon><Warning /></el-icon>
          </el-tooltip>
        </div>
        <el-icon class="arrow-icon"><ArrowRight /></el-icon>
      </div>

      <!-- 刷新按钮 -->
      <div class="stat-item refresh-item" @click="handleRefresh">
        <div class="stat-icon refresh-icon" :class="{ 'is-loading': loading }">
          <el-icon><Refresh /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-label">刷新配置</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * ConfigStatsPanel - 配置统计面板组件
 * 
 * @deprecated 此组件已弃用，功能已整合到 FloatingToolbar
 * 
 * 显示系统配置状态概览，包括：
 * - AI模型数量和状态
 * - API服务数量和状态
 * - 平台数量和状态
 * 
 * @component
 */
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { 
  MagicStick, 
  Connection, 
  Platform, 
  ArrowRight, 
  Warning,
  Refresh
} from '@element-plus/icons-vue'

const props = defineProps({
  configStats: {
    type: Object,
    required: true,
    default: () => ({
      aiModels: { total: 0, enabled: 0, hasDefault: false },
      apiServices: { total: 0, configured: 0, types: [] },
      platforms: { total: 0, enabled: 0, connected: 0 }
    })
  },
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['refresh'])

const router = useRouter()

/**
 * 跳转到设置页面
 */
const navigateToSettings = (section) => {
  router.push({
    path: '/settings',
    query: { section }
  })
}

/**
 * 刷新配置
 */
const handleRefresh = () => {
  emit('refresh')
}
</script>

<style lang="scss" scoped>
.config-stats-panel {
  margin-bottom: 12px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(102, 126, 234, 0.2);
    border-color: #c7d2fe;
    background: #ffffff;

    .arrow-icon {
      opacity: 1;
      transform: translateX(0);
    }
  }

  &.has-warning {
    border-color: #fbbf24;
    background: #fffbeb;

    &:hover {
      box-shadow: 0 6px 16px rgba(251, 191, 36, 0.25);
    }
  }
}

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  color: white;
  flex-shrink: 0;

  &.ai-icon {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  }

  &.api-icon {
    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
  }

  &.platform-icon {
    background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
  }

  &.refresh-icon {
    background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);

    &.is-loading {
      animation: spin 1s linear infinite;
    }
  }
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.stat-content {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: 20px !important;
  font-weight: 700 !important;
  color: #1e293b !important;
  line-height: 1.2;

  .stat-total {
    font-size: 13px !important;
    font-weight: 600 !important;
    color: #64748b !important;
  }
}

.stat-label {
  font-size: 13px !important;
  font-weight: 600 !important;
  color: #475569 !important;
  margin-top: 3px;
}

.warning-badge {
  position: absolute;
  top: 8px;
  right: 8px;
  color: #f59e0b;
  font-size: 14px;

  &.warning-partial {
    color: #fb923c;
  }
}

.arrow-icon {
  color: #9ca3af;
  font-size: 14px;
  opacity: 0;
  transform: translateX(-4px);
  transition: all 0.2s ease;
}

.refresh-item {
  .stat-content {
    text-align: center;
  }

  .stat-label {
    margin-top: 0;
  }
}

/* 深色主题 */
.dark {
  .stat-item {
    background: rgba(31, 41, 55, 0.9);
    border-color: rgba(75, 85, 99, 0.6);
    backdrop-filter: blur(8px);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);

    &:hover {
      box-shadow: 0 6px 16px rgba(139, 92, 246, 0.25);
      border-color: rgba(139, 92, 246, 0.4);
      background: rgba(31, 41, 55, 0.95);
    }

    &.has-warning {
      background: rgba(66, 32, 6, 0.9);
      border-color: rgba(146, 64, 14, 0.7);
    }
  }

  .stat-value {
    color: #f9fafb !important;

    .stat-total {
      color: #9ca3af !important;
    }
  }

  .stat-label {
    color: #d1d5db !important;
  }

  .arrow-icon {
    color: #9ca3af;
  }
}

/* 响应式布局 */
@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .stat-item {
    padding: 10px 14px;
  }

  .stat-icon {
    width: 36px;
    height: 36px;
    font-size: 16px;
  }

  .stat-value {
    font-size: 16px;
  }
}
</style>
