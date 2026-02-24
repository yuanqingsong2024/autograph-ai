<template>
  <el-card class="recent-collection-card modern-card" shadow="hover">
    <template #header>
      <div class="unified-card-header gradient-cyan">
        <h3 class="header-title">
          <el-icon><Clock /></el-icon>
          最近采集
          <el-tag
            v-if="hasTempResults && tempResultsCount > 0"
            type="warning"
            size="small"
            style="margin-left: 12px"
          >
            {{ tempResultsCount }} 条待审核
          </el-tag>
          <el-tag
            v-else-if="displayTotalCount > 0"
            type="info"
            size="small"
            style="margin-left: 12px"
          >
            {{ displayTotalCount }} 条记录
          </el-tag>
        </h3>
        <div class="header-actions">
          <el-button
            v-if="showViewAllButton"
            type="primary"
            text
            @click="handleViewAll"
          >
            {{
              hasTempResults && tempResultsCount > 0 ? "查看待审核" : "查看全部"
            }}
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>
    </template>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <el-skeleton :rows="3" animated />
    </div>

    <!-- 空状态引导 - 需求 4.5 -->
    <div v-else-if="items.length === 0" class="empty-state">
      <div class="empty-icon">
        <el-icon><FolderOpened /></el-icon>
      </div>
      <h4 class="empty-title">还没有采集记录</h4>
      <p class="empty-description">
        开始您的第一次数据采集，探索各大平台的热门内容
      </p>
      <el-button type="primary" @click="$emit('start-collection')">
        <el-icon><VideoPlay /></el-icon>
        开始采集
      </el-button>
    </div>

    <!-- 紧凑卡片列表 - 需求 4.1, 4.2 -->
    <div v-else class="compact-card-list">
      <div
        v-for="item in displayedItems"
        :key="item.id"
        class="compact-card-item"
        :class="{ 'is-hovered': hoveredItemId === item.id }"
        @mouseenter="hoveredItemId = item.id"
        @mouseleave="hoveredItemId = null"
        @click="handleView(item)"
      >
        <!-- 左侧：平台图标和标题 -->
        <div class="item-main">
          <div class="item-platform">
            <span
              class="platform-icon"
              :style="{ color: getPlatformColor(item.source) }"
            >
              {{ getPlatformIcon(item.source) }}
            </span>
            <el-tag
              :type="getPlatformTagType(item.source)"
              size="small"
              class="platform-tag"
            >
              {{ getPlatformLabel(item.source) }}
            </el-tag>
          </div>
          <div class="item-title" :title="item.title">
            {{ truncateTitle(item.title) }}
          </div>
        </div>

        <!-- 右侧：时间、状态、操作 -->
        <div class="item-meta">
          <!-- 采集时间 -->
          <el-tooltip
            :content="formatFullDate(item.created_at)"
            placement="top"
          >
            <span class="item-time">
              <el-icon class="time-icon"><Clock /></el-icon>
              {{ formatRelativeTime(item.created_at) }}
            </span>
          </el-tooltip>

          <!-- 状态标签 -->
          <el-tag
            :type="getStatusTagType(item.status)"
            size="small"
            class="status-tag"
          >
            {{ getStatusLabel(item.status) }}
          </el-tag>

          <!-- 悬停时显示的快捷操作按钮 - 需求 4.4 -->
          <transition name="fade">
            <div v-if="hoveredItemId === item.id" class="quick-actions">
              <el-tooltip content="查看详情" placement="top">
                <el-button
                  type="primary"
                  size="small"
                  circle
                  @click.stop="handleView(item)"
                >
                  <el-icon><View /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="发送到AI生成" placement="top">
                <el-button
                  type="success"
                  size="small"
                  circle
                  @click.stop="handleSendToAI(item)"
                >
                  <el-icon><MagicStick /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="删除" placement="top">
                <el-button
                  type="danger"
                  size="small"
                  circle
                  @click.stop="handleDelete(item)"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
          </transition>
        </div>
      </div>

      <!-- 查看全部按钮 - 需求 2.3, 4.3 -->
      <div v-if="showViewAllButton" class="view-all-footer">
        <el-button
          type="primary"
          text
          class="view-all-btn"
          @click="handleViewAll"
        >
          {{ viewAllButtonText }}
          <el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { ref, computed } from "vue";
import {
  Clock,
  ArrowRight,
  FolderOpened,
  VideoPlay,
  View,
  MagicStick,
  Delete,
} from "@element-plus/icons-vue";

/**
 * RecentCollectionCard - 最近采集卡片组件
 *
 * 紧凑的卡片式布局，用于显示最近的采集记录。
 * 每条记录显示：平台图标、标题、时间、状态、操作按钮
 * 支持悬停高亮和快捷操作
 *
 * Requirements: 4.1, 4.2, 4.3, 4.4, 4.5
 */
const props = defineProps({
  /** 采集记录列表 */
  items: {
    type: Array,
    default: () => [],
  },
  /** 最大显示数量，默认5 */
  maxItems: {
    type: Number,
    default: 5,
  },
  /** 加载状态 */
  loading: {
    type: Boolean,
    default: false,
  },
  /** 总记录数量（用于显示完整的总数） - 需求 2.3 */
  totalCount: {
    type: Number,
    default: 0,
  },
  /** 临时采集结果数量 - 需求 2.3: 当有临时结果时优先显示此数量 */
  tempResultsCount: {
    type: Number,
    default: 0,
  },
  /** 是否有临时结果待审核 - 需求 2.3: 用于显示"查看全部"按钮跳转到结果面板 */
  hasTempResults: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits([
  "view",
  "delete",
  "send-to-ai",
  "view-all",
  "start-collection",
  "view-temp-results",
]);

// 当前悬停的项目ID
const hoveredItemId = ref(null);

// 显示的项目（限制数量）
const displayedItems = computed(() => {
  return props.items.slice(0, props.maxItems);
});

// 显示的总数量 - 需求 2.3
// 优先使用临时结果数量（如果有），否则使用传入的 totalCount，最后使用 items.length
const displayTotalCount = computed(() => {
  // 需求 2.3: 当有临时结果时，显示 tempResultsCount 而非 pagination.total
  if (props.hasTempResults && props.tempResultsCount > 0) {
    return props.tempResultsCount;
  }
  return props.totalCount > 0 ? props.totalCount : props.items.length;
});

// 是否显示"查看全部"按钮 - 需求 2.3, 4.3
// 当总数量大于最大显示数量时显示，或者有临时结果待审核时显示
const showViewAllButton = computed(() => {
  // 需求 2.3: 有临时结果时显示"查看全部"按钮，跳转到结果面板
  if (props.hasTempResults && props.tempResultsCount > 0) {
    return true;
  }
  return displayTotalCount.value > props.maxItems;
});

// 查看全部按钮的文本 - 需求 2.3
const viewAllButtonText = computed(() => {
  if (props.hasTempResults && props.tempResultsCount > 0) {
    return `查看待审核结果 (${props.tempResultsCount} 条)`;
  }
  return `查看全部 ${displayTotalCount.value} 条记录`;
});

/**
 * 获取平台标签
 */
const getPlatformLabel = (platformValue) => {
  const labelMap = {
    weibo: "微博",
    zhihu: "知乎",
    baidu: "百度",
    toutiao: "今日头条",
    douyin: "抖音",
    xiaohongshu: "小红书",
    bilibili: "B站",
    kuaishou: "快手",
  };
  return labelMap[platformValue] || platformValue || "未知平台";
};

/**
 * 获取平台图标
 */
const getPlatformIcon = (platformValue) => {
  const iconMap = {
    weibo: "🔥",
    zhihu: "💡",
    baidu: "🔍",
    toutiao: "📰",
    douyin: "🎵",
    xiaohongshu: "📕",
    bilibili: "📺",
    kuaishou: "⚡",
  };
  return iconMap[platformValue] || "📱";
};

/**
 * 获取平台颜色
 */
const getPlatformColor = (platformValue) => {
  const colorMap = {
    weibo: "#ff8200",
    zhihu: "#0084ff",
    baidu: "#2932e1",
    toutiao: "#d9001b",
    douyin: "#000000",
    xiaohongshu: "#ff2442",
    bilibili: "#00a1d6",
    kuaishou: "#ff6600",
  };
  return colorMap[platformValue] || "#667eea";
};

/**
 * 获取平台标签类型
 */
const getPlatformTagType = (platform) => {
  const typeMap = {
    weibo: "warning",
    zhihu: "primary",
    baidu: "",
    toutiao: "danger",
    douyin: "info",
    xiaohongshu: "danger",
    bilibili: "primary",
    kuaishou: "warning",
  };
  return typeMap[platform] || "info";
};

/**
 * 获取状态标签类型
 */
const getStatusTagType = (status) => {
  const typeMap = {
    success: "success",
    failed: "danger",
    running: "warning",
  };
  return typeMap[status] || "info";
};

/**
 * 获取状态标签文本
 */
const getStatusLabel = (status) => {
  const labelMap = {
    success: "成功",
    failed: "失败",
    running: "进行中",
  };
  return labelMap[status] || status || "未知";
};

/**
 * 截断标题
 */
const truncateTitle = (title, maxLength = 30) => {
  if (!title) return "无标题";
  if (title.length <= maxLength) return title;
  return title.substring(0, maxLength) + "...";
};

/**
 * 格式化相对时间
 */
const formatRelativeTime = (dateStr) => {
  if (!dateStr) return "未知时间";

  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now - date;
  const diffSec = Math.floor(diffMs / 1000);
  const diffMin = Math.floor(diffSec / 60);
  const diffHour = Math.floor(diffMin / 60);
  const diffDay = Math.floor(diffHour / 24);

  if (diffSec < 60) return "刚刚";
  if (diffMin < 60) return `${diffMin}分钟前`;
  if (diffHour < 24) return `${diffHour}小时前`;
  if (diffDay < 7) return `${diffDay}天前`;

  return date.toLocaleDateString("zh-CN", { month: "short", day: "numeric" });
};

/**
 * 格式化完整日期
 */
const formatFullDate = (dateStr) => {
  if (!dateStr) return "未知时间";
  const date = new Date(dateStr);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
};

// 事件处理
const handleView = (item) => {
  emit("view", item);
};

const handleDelete = (item) => {
  emit("delete", item);
};

const handleSendToAI = (item) => {
  emit("send-to-ai", item);
};

const handleViewAll = () => {
  // 需求 2.3: 有临时结果时跳转到结果面板，否则跳转到历史列表
  if (props.hasTempResults && props.tempResultsCount > 0) {
    emit("view-temp-results");
  } else {
    emit("view-all");
  }
};
</script>

<style scoped>
.recent-collection-card {
  border-radius: var(--border-radius-large, 12px);
}

.recent-collection-card :deep(.el-card__body) {
  padding: 12px 16px;
}

/* 加载状态 */
.loading-state {
  padding: 16px 0;
}

/* 空状态 */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 32px 16px;
  text-align: center;
}

.empty-icon {
  font-size: 48px;
  color: var(--el-text-color-placeholder);
  margin-bottom: 12px;
}

.empty-title {
  margin: 0 0 8px 0;
  font-size: 16px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.empty-description {
  margin: 0 0 16px 0;
  font-size: 14px;
  color: var(--el-text-color-secondary);
  max-width: 280px;
}

/* 紧凑卡片列表 */
.compact-card-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* 紧凑卡片项 - 需求 4.1, 4.2 */
.compact-card-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  min-height: 48px;
}

.compact-card-item:hover,
.compact-card-item.is-hovered {
  background: var(--el-fill-color-light);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  transform: translateY(-1px);
}

/* 左侧主要内容 */
.item-main {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  min-width: 0;
  overflow: hidden;
}

.item-platform {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.platform-icon {
  font-size: 16px;
}

.platform-tag {
  font-size: 11px;
}

.item-title {
  flex: 1;
  font-size: 14px;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-weight: 500;
}

/* 右侧元信息 */
.item-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
  margin-left: 12px;
}

.item-time {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}

.time-icon {
  font-size: 12px;
}

.status-tag {
  font-size: 11px;
}

/* 快捷操作按钮 - 需求 4.4 */
.quick-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: 8px;
}

.quick-actions .el-button {
  width: 28px;
  height: 28px;
  padding: 0;
}

.quick-actions .el-button .el-icon {
  font-size: 14px;
}

/* 查看全部按钮 - 需求 4.3 */
.view-all-footer {
  display: flex;
  justify-content: center;
  padding-top: 12px;
  margin-top: 4px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.view-all-btn {
  font-size: 13px;
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 暗色主题适配 */
:root[data-theme="dark"] .recent-collection-card {
  .compact-card-item {
    background: var(--el-fill-color-darker);
  }

  .compact-card-item:hover,
  .compact-card-item.is-hovered {
    background: var(--el-fill-color-dark);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
  }

  .empty-icon {
    color: var(--el-text-color-placeholder);
  }
}

/* 响应式适配 */
@media (max-width: 768px) {
  .compact-card-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
    padding: 12px;
  }

  .item-meta {
    width: 100%;
    justify-content: space-between;
    margin-left: 0;
  }

  .quick-actions {
    margin-left: auto;
  }
}
</style>
