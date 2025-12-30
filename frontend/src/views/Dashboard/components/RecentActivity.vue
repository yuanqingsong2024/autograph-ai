<template>
  <div class="content-section">
    <div class="content-row">
      <!-- 最近活动 -->
      <el-card class="activity-card" shadow="hover">
        <template #header>
          <div class="unified-card-header gradient-info compact">
            <h3 class="header-title">
              <el-icon><Clock /></el-icon>
              最近活动
            </h3>
            <div class="header-actions">
              <el-button
                size="small"
                class="header-action-button"
                @click="$emit('refresh')"
              >
                <el-icon><Refresh /></el-icon>
                刷新
              </el-button>
            </div>
          </div>
        </template>
        <div class="activity-list">
          <div v-if="activities.length === 0" class="empty-state">
            <el-icon><Collection /></el-icon>
            <p>暂无最近活动</p>
          </div>
          <div v-else>
            <div
              v-for="activity in activities"
              :key="activity.id"
              class="activity-item"
            >
              <div
                class="activity-icon"
                :class="getActivityIconClass(activity.type)"
              >
                <el-icon>
                  <Collection v-if="activity.type === 'data_collection'" />
                  <MagicStick v-else-if="activity.type === 'ai_generation'" />
                  <Share v-else-if="activity.type === 'publishing'" />
                  <Setting v-else-if="activity.type === 'config'" />
                  <TrendCharts v-else />
                </el-icon>
              </div>
              <div class="activity-content">
                <p class="activity-title">{{ activity.title }}</p>
                <p class="activity-desc">{{ activity.description }}</p>
                <p class="activity-time">
                  {{ formatRelativeTime(activity.time) }}
                </p>
              </div>
              <div class="activity-status" :class="activity.status">
                {{ getStatusText(activity.status) }}
              </div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 系统状态 -->
      <el-card class="status-card" shadow="hover">
        <template #header>
          <div class="unified-card-header gradient-success compact">
            <h3 class="header-title">
              <el-icon><Monitor /></el-icon>
              系统状态
            </h3>
            <div class="header-actions">
              <div class="status-indicator-horizontal" :class="systemStatusClass">
                <el-icon><TrendCharts /></el-icon>
                <span>{{ systemStatusText }}</span>
              </div>
            </div>
          </div>
        </template>
        <div class="status-list">
          <div class="status-item">
            <div class="status-info">
              <span class="status-label">API服务</span>
              <div class="status-value online">
                <el-icon><TrendCharts /></el-icon>
                正常
              </div>
            </div>
            <div class="status-detail">
              响应时间: {{ systemStatus.apiResponseTime || 45 }}ms
            </div>
          </div>

          <div class="status-item">
            <div class="status-info">
              <span class="status-label">数据库</span>
              <div class="status-value online">
                <el-icon><TrendCharts /></el-icon>
                正常
              </div>
            </div>
            <div class="status-detail">
              连接数: {{ systemStatus.dbConnections || 12 }}
            </div>
          </div>

          <div class="status-item">
            <div class="status-info">
              <span class="status-label">AI服务</span>
              <div class="status-value online">
                <el-icon><TrendCharts /></el-icon>
                正常
              </div>
            </div>
            <div class="status-detail">
              队列任务: {{ systemStatus.aiQueueSize || 3 }}
            </div>
          </div>

          <div class="status-item">
            <div class="status-info">
              <span class="status-label">存储空间</span>
              <div class="status-value">
                {{
                  (
                    ((systemStatus.storageUsed || 2.1) /
                      (systemStatus.storageTotal || 10)) *
                    100
                  ).toFixed(1)
                }}%
              </div>
            </div>
            <div class="status-detail">
              已用:
              {{
                formatFileSize(
                  (systemStatus.storageUsed || 2.1) * 1024 * 1024 * 1024,
                )
              }}
              /
              {{
                formatFileSize(
                  (systemStatus.storageTotal || 10) * 1024 * 1024 * 1024,
                )
              }}
            </div>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
/**
 * RecentActivity - 最近活动列表组件
 *
 * @component
 * @example
 * <RecentActivity
 *   :activities="recentActivities"
 *   :system-status="systemStatus"
 *   @refresh="handleRefresh"
 * />
 */
import { computed } from "vue";
import {
  Collection,
  MagicStick,
  Share,
  TrendCharts,
  Refresh,
  Setting,
  Monitor,
  Clock,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 活动列表 */
  activities: {
    type: Array,
    required: true,
    default: () => [],
  },
  /** 系统状态 */
  systemStatus: {
    type: Object,
    required: true,
    default: () => ({
      api: true,
      database: true,
      aiService: true,
      storageUsed: 2.1,
      storageTotal: 10,
      apiResponseTime: 45,
      dbConnections: 12,
      aiQueueSize: 3,
    }),
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 刷新活动列表 */
  refresh: () => true,
});

/**
 * 格式化文件大小
 * @param {number} bytes - 字节数
 * @returns {string} 格式化后的文件大小
 */
const formatFileSize = (bytes) => {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
};

/**
 * 格式化相对时间
 * @param {Date} date - 日期对象
 * @returns {string} 相对时间字符串
 */
const formatRelativeTime = (date) => {
  const now = new Date();
  const diff = now - date;
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);

  if (days > 0) return `${days}天前`;
  if (hours > 0) return `${hours}小时前`;
  if (minutes > 0) return `${minutes}分钟前`;
  return "刚刚";
};

/**
 * 获取状态文本
 * @param {string} status - 状态值
 * @returns {string} 状态文本
 */
const getStatusText = (status) => {
  switch (status) {
    case "success":
      return "成功";
    case "warning":
      return "警告";
    case "error":
      return "错误";
    case "pending":
      return "处理中";
    case "normal":
      return "正常";
    default:
      return "未知";
  }
};

/**
 * 获取系统状态样式类 - 使用computed优化性能
 * @returns {string} CSS类名
 */
const systemStatusClass = computed(() => {
  const allOnline =
    props.systemStatus.api &&
    props.systemStatus.database &&
    props.systemStatus.aiService;
  if (allOnline) return "status-normal";
  if (props.systemStatus.api || props.systemStatus.database)
    return "status-warning";
  return "status-error";
});

/**
 * 获取系统状态文本 - 使用computed优化性能
 * @returns {string} 状态文本
 */
const systemStatusText = computed(() => {
  const allOnline =
    props.systemStatus.api &&
    props.systemStatus.database &&
    props.systemStatus.aiService;
  if (allOnline) return "系统正常";
  if (props.systemStatus.api || props.systemStatus.database) return "部分异常";
  return "系统异常";
});

/**
 * 获取活动图标样式类
 * @param {string} type - 活动类型
 * @returns {string} CSS类名
 */
const getActivityIconClass = (type) => {
  return `activity-${type}`;
};
</script>

<style lang="scss" scoped>
/* 内容区域 - 内边距由父容器 .dashboard 统一控制 (Requirements 1.5, 2.1) */
.content-section {
  padding: 0;
  margin: 0 !important; /* 间距由父容器统一控制 */
  margin-bottom: 0 !important;

  .content-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
    margin-bottom: 0 !important; /* 移除下边距 */

    /* 移除所有卡片的下边距 - 间距由 grid gap 统一控制 */
    > .activity-card,
    > .status-card {
      margin-bottom: 0 !important;
    }
  }

  .activity-card,
  .status-card {
    border-radius: 16px;
    border: 1px solid #e5e7eb;
    overflow: hidden;
    margin-bottom: 0 !important; /* 移除下边距 */

    :deep(.el-card__header) {
      padding: 0;
      border-bottom: none;
    }

    :deep(.el-card__body) {
      padding: 24px;
    }
  }
}

/* 头部操作按钮 */
.header-action-button {
  background: rgba(255, 255, 255, 0.95) !important;
  color: #1f2937 !important;
  border: 1px solid rgba(0, 0, 0, 0.1) !important;
  font-weight: 600 !important;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05) !important;

  &:hover {
    background: rgba(255, 255, 255, 1) !important;
    color: #667eea !important;
    border-color: #667eea !important;
    box-shadow: 0 4px 8px rgba(102, 126, 234, 0.2) !important;
  }

  :deep(.el-icon) {
    color: inherit !important;
  }
}

/* 深色主题下的头部操作按钮 */
html.dark .header-action-button,
.dark .header-action-button {
  background: rgba(51, 65, 85, 0.95) !important;
  color: #f1f5f9 !important;
  border: 1px solid rgba(148, 163, 184, 0.4) !important;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.3) !important;

  &:hover {
    background: rgba(71, 85, 105, 1) !important;
    color: #60a5fa !important;
    border-color: #60a5fa !important;
    box-shadow: 0 4px 8px rgba(96, 165, 250, 0.3) !important;
  }

  :deep(.el-icon) {
    color: inherit !important;
  }

  :deep(span) {
    color: inherit !important;
  }
}

/* 横向状态指示器 */
.status-indicator-horizontal {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.3s ease;
  height: 32px;
  line-height: 1;
  background: transparent;
  border: 2px solid transparent;

  &.status-normal {
    color: #16a34a;
    border-color: #16a34a;

    .el-icon {
      color: #16a34a;
    }

    .dark & {
      color: #34d399;
      border-color: #34d399;

      .el-icon {
        color: #34d399;
      }
    }
  }

  &.status-warning {
    color: #d97706;
    border-color: #d97706;

    .el-icon {
      color: #d97706;
    }

    .dark & {
      color: #fbbf24;
      border-color: #fbbf24;

      .el-icon {
        color: #fbbf24;
      }
    }
  }

  &.status-error {
    color: #dc2626;
    border-color: #dc2626;

    .el-icon {
      color: #dc2626;
    }

    .dark & {
      color: #f87171;
      border-color: #f87171;

      .el-icon {
        color: #f87171;
      }
    }
  }

  &:hover {
    transform: translateY(-1px);
    opacity: 0.8;
  }

  span {
    font-weight: 700;
    letter-spacing: 0.3px;
  }
}

/* 活动列表 */
.activity-list {
  .empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 40px 20px;
    color: #4a4a4a;

    .el-icon {
      font-size: 48px;
      margin-bottom: 12px;
    }

    p {
      margin: 0;
      font-size: 14px;
    }
  }

  .activity-item {
    display: flex;
    align-items: flex-start;
    gap: 16px;
    padding: 16px 0;
    border-bottom: 1px solid #f3f4f6;

    &:last-child {
      border-bottom: none;
    }

    .activity-icon {
      width: 40px;
      height: 40px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 16px;
      color: white;
      flex-shrink: 0;

      &.activity-data_collection {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
      }

      &.activity-ai_generation {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
      }

      &.activity-publishing {
        background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
      }

      &.activity-config {
        background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
        color: #8b4513;
      }
    }

    .activity-content {
      flex: 1;

      .activity-title {
        margin: 0 0 4px 0;
        color: #1f2937;
        font-size: 14px;
        font-weight: 600;
      }

      .activity-desc {
        margin: 0 0 8px 0;
        color: #6b7280;
        font-size: 13px;
        line-height: 1.4;
        font-weight: 500;
      }

      .activity-time {
        margin: 0;
        color: #2d2d2d;
        font-size: 12px;
        font-weight: 500;
      }
    }

    .activity-status {
      padding: 4px 8px;
      border-radius: 12px;
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;

      &.success {
        background: #f0fdf4;
        color: #16a34a;
      }

      &.warning {
        background: #fffbeb;
        color: #d97706;
      }

      &.error {
        background: #fef2f2;
        color: #dc2626;
      }

      &.pending {
        background: #f0f9ff;
        color: #0ea5e9;
      }
    }
  }
}

/* 系统状态 */
.status-list {
  .status-item {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 16px 0;
    border-bottom: 1px solid #f3f4f6;

    &:last-child {
      border-bottom: none;
    }

    .status-info {
      display: flex;
      justify-content: space-between;
      align-items: center;

      .status-label {
        color: #0f0f0f;
        font-size: 14px;
        font-weight: 500;
      }

      .status-value {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 14px;
        font-weight: 600;

        &.online {
          color: #16a34a;
        }

        &.offline {
          color: #dc2626;
        }
      }
    }

    .status-detail {
      color: #1a1a1a;
      font-size: 12px;
      text-align: right;
      font-weight: 500;
    }
  }
}

// 响应式设计
@media (max-width: 1024px) {
  .content-section .content-row {
    grid-template-columns: 1fr;
  }
}

/* 响应式断点 - 内边距由父容器 .dashboard 统一控制 (Requirements 1.5, 2.3) */
@media (max-width: 768px) {
  .content-section {
    padding: 0;
  }
}

@media (max-width: 480px) {
  .content-section {
    padding: 0;
  }
}
</style>
