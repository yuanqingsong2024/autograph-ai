<template>
  <section class="activity-timeline" role="region" aria-label="活动时间线">
    <div
      v-if="loading"
      class="timeline-loading"
      role="status"
      aria-label="正在加载活动记录"
    >
      <!-- Skeleton with correct dimensions to prevent layout shift -->
      <div
        v-for="i in 5"
        :key="i"
        class="timeline-skeleton-item"
        style="min-height: 100px; margin-bottom: 24px"
      >
        <div
          class="skeleton-marker"
          style="width: 40px; height: 40px; border-radius: 50%"
        ></div>
        <div class="skeleton-content" style="flex: 1">
          <div
            class="skeleton-line"
            style="width: 60%; height: 16px; margin-bottom: 8px"
          ></div>
          <div
            class="skeleton-line"
            style="width: 40%; height: 14px; margin-bottom: 8px"
          ></div>
          <div class="skeleton-line" style="width: 80%; height: 14px"></div>
        </div>
      </div>
    </div>

    <div
      v-else-if="activities.length === 0"
      v-memo="[activities.length]"
      class="empty-state"
      role="status"
      aria-label="暂无活动记录"
    >
      <i class="el-icon-document-copy empty-icon" aria-hidden="true"></i>
      <p class="empty-text">暂无活动记录</p>
    </div>

    <!-- Use virtual scrolling for long lists (>20 items) -->
    <div v-else-if="sortedActivities.length > 20" class="timeline-list-virtual">
      <div v-bind="containerProps" class="virtual-container">
        <div v-bind="wrapperProps" class="virtual-wrapper">
          <div
            v-for="{ data: activity, index } in virtualList"
            :key="activity.id"
            v-memo="[activity.id, activity.timestamp]"
            class="timeline-item"
            :class="`activity-${activity.type}`"
            @click="handleActivityClick(activity)"
          >
            <div class="timeline-marker">
              <div
                class="marker-icon"
                :style="{ background: getActivityColor(activity.type) }"
              >
                <i :class="getActivityIcon(activity.type)"></i>
              </div>
              <div class="marker-line"></div>
            </div>

            <div class="timeline-content">
              <div class="activity-header">
                <h4 class="activity-title">{{ activity.title }}</h4>
                <span class="activity-time">{{
                  formatTime(activity.timestamp)
                }}</span>
              </div>
              <p class="activity-description">{{ activity.description }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Regular rendering for short lists -->
    <ol v-else class="timeline-list" role="list" aria-label="活动列表">
      <li
        v-for="(activity, index) in sortedActivities"
        :key="activity.id"
        v-memo="[activity.id, activity.timestamp]"
        class="timeline-item timeline-item-enter"
        :class="`activity-${activity.type}`"
        :style="{ animationDelay: `${index * 80}ms` }"
        role="listitem"
        tabindex="0"
        :aria-label="`${activity.title}, ${formatTime(activity.timestamp)}`"
        @click="handleActivityClick(activity)"
        @keydown.enter="handleActivityClick(activity)"
        @keydown.space.prevent="handleActivityClick(activity)"
      >
        <div class="timeline-marker" aria-hidden="true">
          <div
            class="marker-icon"
            :style="{ background: getActivityColor(activity.type) }"
          >
            <i :class="getActivityIcon(activity.type)"></i>
          </div>
          <div class="marker-line"></div>
        </div>

        <div class="timeline-content">
          <div class="activity-header">
            <h4 class="activity-title">{{ activity.title }}</h4>
            <time class="activity-time" :datetime="activity.timestamp">{{
              formatTime(activity.timestamp)
            }}</time>
          </div>
          <p class="activity-description">{{ activity.description }}</p>
        </div>
      </li>
    </ol>

    <div
      v-if="hasMore && !loading"
      v-memo="[hasMore, loading]"
      class="load-more"
    >
      <el-button text aria-label="加载更多活动记录" @click="$emit('load-more')">
        加载更多
      </el-button>
    </div>
  </section>
</template>

<script setup>
import { computed } from "vue";
import { useVirtualScroll } from "@/composables/useVirtualScroll";

const props = defineProps({
  activities: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
  hasMore: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(["activity-click", "load-more"]);

// Sort activities in reverse chronological order (newest first)
const sortedActivities = computed(() => {
  return [...props.activities].sort((a, b) => {
    const timeA = new Date(a.timestamp).getTime();
    const timeB = new Date(b.timestamp).getTime();

    // Primary sort: by timestamp (newest first)
    if (timeB !== timeA) {
      return timeB - timeA;
    }

    // Secondary sort: by ID for stable sorting when timestamps are equal
    return a.id < b.id ? -1 : 1;
  });
});

// Virtual scrolling for long lists
const { virtualList, containerProps, wrapperProps } = useVirtualScroll(
  sortedActivities,
  {
    itemHeight: 100, // Approximate height of each timeline item
    overscan: 5, // Render 5 extra items above and below viewport
  },
);

const getActivityIcon = (type) => {
  const icons = {
    create: "el-icon-document-add",
    publish: "el-icon-upload",
    collect: "el-icon-download",
    update: "el-icon-edit",
    delete: "el-icon-delete",
    login: "el-icon-user",
  };
  return icons[type] || "el-icon-info";
};

const getActivityColor = (type) => {
  const colors = {
    create: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    publish: "linear-gradient(135deg, #22c55e 0%, #16a34a 100%)",
    collect: "linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)",
    update: "linear-gradient(135deg, #f59e0b 0%, #d97706 100%)",
    delete: "linear-gradient(135deg, #ef4444 0%, #dc2626 100%)",
    login: "linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%)",
  };
  return colors[type] || "linear-gradient(135deg, #6b7280 0%, #4b5563 100%)";
};

const formatTime = (timestamp) => {
  if (!timestamp) return "";

  const now = new Date();
  const time = new Date(timestamp);
  const diff = now - time;

  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);

  if (minutes < 1) return "刚刚";
  if (minutes < 60) return `${minutes}分钟前`;
  if (hours < 24) return `${hours}小时前`;
  if (days < 7) return `${days}天前`;

  return time.toLocaleDateString("zh-CN");
};

const handleActivityClick = (activity) => {
  emit("activity-click", activity);
};
</script>

<style scoped>
/* profile.css is @deprecated/not imported; keep styles in this SFC. */

.activity-timeline {
  background: var(--surface-card);
  border-radius: var(--border-radius-xl, 12px);
  padding: var(--spacing-6, 24px);
  box-shadow: var(--shadow-card, 0 8px 32px rgba(0, 0, 0, 0.08));
}

.timeline-loading {
  padding: var(--spacing-4, 16px);
}

.timeline-skeleton-item {
  display: flex;
  gap: var(--spacing-4, 16px);
  align-items: flex-start;
}

.skeleton-marker {
  flex-shrink: 0;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

.skeleton-content {
  display: flex;
  flex-direction: column;
}

.skeleton-line {
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s ease-in-out infinite;
  border-radius: 4px;
}

@keyframes skeleton-loading {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

[data-theme="dark"] .skeleton-marker,
[data-theme="dark"] .skeleton-line {
  background: linear-gradient(90deg, #2a2a2a 25%, #3a3a3a 50%, #2a2a2a 75%);
  background-size: 200% 100%;
}

.empty-state {
  text-align: center;
  padding: var(--spacing-12, 48px) var(--spacing-6, 24px);
}

.empty-icon {
  font-size: 64px;
  color: var(--color-gray-300, #d1d5db);
  margin-bottom: var(--spacing-4, 16px);
}

.empty-text {
  font-size: var(--font-size-base, 16px);
  color: var(--color-gray-500, #6b7280);
  margin: 0;
}

.timeline-list {
  position: relative;
  list-style: none;
  padding: 0;
  margin: 0;
}

.timeline-list-virtual {
  position: relative;
}

.virtual-container {
  max-height: 600px;
  overflow-y: auto;
  overflow-x: hidden;
}

.virtual-wrapper {
  position: relative;
}

.timeline-item {
  display: flex;
  gap: var(--spacing-4, 16px);
  padding-bottom: var(--spacing-6, 24px);
  cursor: pointer;
  transition: all 0.2s ease;
}

.timeline-item:hover {
  transform: translateX(4px);
}

.timeline-item:last-child .marker-line {
  display: none;
}

.timeline-marker {
  position: relative;
  flex-shrink: 0;
}

.marker-icon {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 18px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.marker-line {
  position: absolute;
  left: 50%;
  top: 40px;
  transform: translateX(-50%);
  width: 2px;
  height: calc(100% + 24px);
  background: var(--color-gray-200, #e5e7eb);
}

.timeline-content {
  flex: 1;
  min-width: 0;
}

.activity-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--spacing-4, 16px);
  margin-bottom: var(--spacing-2, 8px);
}

.activity-title {
  font-size: var(--font-size-base, 16px);
  font-weight: var(--font-weight-semibold, 600);
  color: var(--color-gray-900, #111827);
  margin: 0;
}

.activity-time {
  font-size: var(--font-size-sm, 14px);
  color: var(--color-gray-500, #6b7280);
  white-space: nowrap;
}

.activity-description {
  font-size: var(--font-size-sm, 14px);
  color: var(--color-gray-600, #4b5563);
  margin: 0;
  line-height: 1.5;
}

.load-more {
  text-align: center;
  padding-top: var(--spacing-4, 16px);
  border-top: 1px solid var(--color-gray-200, #e5e7eb);
}

/* Responsive */
@media (max-width: 640px) {
  .activity-timeline {
    padding: var(--spacing-4, 16px);
  }

  .marker-icon {
    width: 32px;
    height: 32px;
    font-size: 16px;
  }

  .marker-line {
    top: 32px;
  }
}
</style>
