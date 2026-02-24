<template>
  <div v-if="isOffline" class="offline-indicator">
    <!-- 离线状态指示器 -->
    <div class="offline-status">
      <div class="status-icon">
        <i class="el-icon-warning"></i>
      </div>
      <div class="status-content">
        <div class="status-title">离线状态</div>
        <div class="status-info">
          <span v-if="offlineDuration > 0" class="duration">
            已离线 {{ formatDuration(offlineDuration) }}
          </span>
          <span v-else class="message">网络连接已断开</span>
        </div>
      </div>
    </div>

    <!-- 操作队列信息 -->
    <div v-if="hasQueuedOperations" class="queue-info">
      <div class="queue-header">
        <span class="queue-label">待处理操作</span>
        <span class="queue-count">{{ queueSize }}</span>
      </div>
      <div class="queue-list">
        <div
          v-for="operation in operationQueue.slice(0, 3)"
          :key="operation.id"
          class="queue-item"
          :class="operation.status"
        >
          <span class="item-name">{{ operation.name }}</span>
          <span class="item-status">{{
            getStatusLabel(operation.status)
          }}</span>
        </div>
        <div v-if="queueSize > 3" class="queue-more">
          +{{ queueSize - 3 }} 个操作
        </div>
      </div>
    </div>

    <!-- 操作按钮 -->
    <div class="offline-actions">
      <button
        v-if="hasQueuedOperations"
        class="action-btn retry-btn"
        :disabled="isRetrying"
        @click="handleRetry"
      >
        <i class="el-icon-refresh"></i>
        {{ isRetrying ? "重试中..." : "立即重试" }}
      </button>
      <button
        v-if="hasQueuedOperations"
        class="action-btn clear-btn"
        @click="handleClear"
      >
        <i class="el-icon-delete"></i>
        清空队列
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useOfflineHandler } from "@/utils/offline-handler";

const {
  isOffline,
  offlineDuration,
  operationQueue,
  queueSize,
  hasQueuedOperations,
  retryQueuedOperations,
  clearQueue,
} = useOfflineHandler();

const isRetrying = ref(false);

/**
 * 格式化离线时长
 * @param {number} ms - 毫秒数
 * @returns {string} 格式化后的时间文本
 */
const formatDuration = (ms) => {
  if (!ms) return "0秒";

  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);

  if (hours > 0) {
    return `${hours}小时${minutes % 60}分钟`;
  } else if (minutes > 0) {
    return `${minutes}分钟${seconds % 60}秒`;
  } else {
    return `${seconds}秒`;
  }
};

/**
 * 获取操作状态标签
 * @param {string} status - 操作状态
 * @returns {string} 状态标签
 */
const getStatusLabel = (status) => {
  const labelMap = {
    pending: "待处理",
    retrying: "重试中",
    success: "成功",
    failed: "失败",
    cancelled: "已取消",
  };
  return labelMap[status] || status;
};

/**
 * 处理重试
 */
const handleRetry = async () => {
  try {
    isRetrying.value = true;
    await retryQueuedOperations();
  } catch (error) {
    ElMessage.error("重试失败：" + error.message);
  } finally {
    isRetrying.value = false;
  }
};

/**
 * 处理清空队列
 */
const handleClear = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要清空 ${queueSize.value} 个待处理的操作吗？`,
      "清空队列确认",
      {
        confirmButtonText: "确定",
        cancelButtonText: "取消",
        type: "warning",
      },
    );
    clearQueue();
    ElMessage.success("队列已清空");
  } catch (error) {
    if (error !== "cancel") {
      ElMessage.error("清空队列失败");
    }
  }
};
</script>

<style scoped>
.offline-indicator {
  position: fixed;
  bottom: 20px;
  right: 20px;
  width: 320px;
  background: white;
  border: 1px solid #f5222d;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  z-index: 1000;
  animation: slideIn 0.3s ease-out;
}

@keyframes slideIn {
  from {
    transform: translateX(400px);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

/* 深色主题 */
:global(.dark) .offline-indicator {
  background: #1f2937;
  border-color: #ff4444;
}

.offline-status {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
}

:global(.dark) .offline-status {
  border-bottom-color: #374151;
}

.status-icon {
  font-size: 20px;
  color: #f5222d;
  margin-right: 12px;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.6;
  }
}

.status-content {
  flex: 1;
}

.status-title {
  font-weight: 600;
  font-size: 14px;
  color: #262626;
  margin-bottom: 4px;
}

:global(.dark) .status-title {
  color: #f3f4f6;
}

.status-info {
  font-size: 12px;
  color: #8c8c8c;
  display: flex;
  align-items: center;
  gap: 8px;
}

:global(.dark) .status-info {
  color: #d1d5db;
}

.duration {
  font-weight: 500;
}

.message {
  font-style: italic;
}

/* 队列信息 */
.queue-info {
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
}

:global(.dark) .queue-info {
  border-bottom-color: #374151;
}

.queue-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.queue-label {
  font-size: 12px;
  font-weight: 600;
  color: #262626;
  text-transform: uppercase;
}

:global(.dark) .queue-label {
  color: #e5e7eb;
}

.queue-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  background: #f5222d;
  color: white;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
}

.queue-list {
  max-height: 120px;
  overflow-y: auto;
}

.queue-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 8px;
  margin-bottom: 4px;
  background: #fafafa;
  border-radius: 4px;
  font-size: 12px;
  transition: all 0.3s ease;
}

:global(.dark) .queue-item {
  background: #374151;
}

.queue-item.pending {
  border-left: 3px solid #faad14;
}

.queue-item.retrying {
  border-left: 3px solid #1890ff;
  animation: shimmer 1.5s infinite;
}

@keyframes shimmer {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.7;
  }
}

.queue-item.success {
  border-left: 3px solid #52c41a;
  background: #f6ffed;
}

:global(.dark) .queue-item.success {
  background: #1f3a1f;
}

.queue-item.failed {
  border-left: 3px solid #f5222d;
  background: #fff1f0;
}

:global(.dark) .queue-item.failed {
  background: #3a1f1f;
}

.item-name {
  flex: 1;
  color: #262626;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

:global(.dark) .item-name {
  color: #e5e7eb;
}

.item-status {
  margin-left: 8px;
  padding: 2px 6px;
  background: white;
  border-radius: 3px;
  font-size: 11px;
  color: #666;
  white-space: nowrap;
}

:global(.dark) .item-status {
  background: #4b5563;
  color: #d1d5db;
}

.queue-more {
  padding: 6px 8px;
  font-size: 12px;
  color: #8c8c8c;
  text-align: center;
  font-style: italic;
}

:global(.dark) .queue-more {
  color: #9ca3af;
}

/* 操作按钮 */
.offline-actions {
  display: flex;
  gap: 8px;
  padding: 12px 16px;
}

.action-btn {
  flex: 1;
  padding: 8px 12px;
  border: none;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.action-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.retry-btn {
  background: #1890ff;
  color: white;
}

.retry-btn:hover:not(:disabled) {
  background: #0050b3;
  box-shadow: 0 2px 8px rgba(24, 144, 255, 0.3);
}

.clear-btn {
  background: #f5f5f5;
  color: #262626;
  border: 1px solid #d9d9d9;
}

:global(.dark) .clear-btn {
  background: #374151;
  color: #e5e7eb;
  border-color: #4b5563;
}

.clear-btn:hover:not(:disabled) {
  background: #e6e6e6;
  border-color: #b3b3b3;
}

:global(.dark) .clear-btn:hover:not(:disabled) {
  background: #4b5563;
  border-color: #6b7280;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .offline-indicator {
    width: calc(100% - 40px);
    bottom: 10px;
    right: 10px;
    left: 10px;
  }

  .offline-actions {
    flex-direction: column;
  }
}
</style>
