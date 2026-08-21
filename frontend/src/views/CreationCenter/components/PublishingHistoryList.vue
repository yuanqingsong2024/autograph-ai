<template>
  <section
    v-if="items.length > 0 || loading"
    class="publishing-history-section"
  >
    <div class="section-header">
      <span class="section-title">
        <el-icon><Clock /></el-icon>
        最近发布
        <el-tag
          v-if="total > maxDisplay"
          type="info"
          size="small"
          class="total-tag"
        >
          共 {{ total }} 条
        </el-tag>
      </span>
      <el-button text type="primary" size="small" @click="$emit('view-all')">
        查看全部
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </div>

    <div class="history-list-compact">
      <template v-if="loading && items.length === 0">
        <SkeletonCard
          v-for="index in maxDisplay"
          :key="`publish-history-skeleton-${index}`"
          :lines="2"
          :show-header="false"
        />
      </template>
      <template v-else>
        <div
          v-for="record in items"
          :key="record.id"
          class="history-item-compact"
        >
          <div class="history-item-main">
            <el-tooltip
              :content="record.title"
              placement="top"
              :show-after="500"
            >
              <span class="history-content">{{ record.title }}</span>
            </el-tooltip>
          </div>
          <div class="history-platforms">
            <el-tag
              v-for="platform in record.platforms"
              :key="platform.name"
              size="small"
              :type="platform.success ? 'success' : 'danger'"
            >
              {{ platformName(platform.name) }}
            </el-tag>
          </div>
          <span class="history-time">{{ record.time }}</span>
        </div>
      </template>
    </div>
  </section>
</template>

<script setup>
import { ArrowRight, Clock } from "@element-plus/icons-vue";
import SkeletonCard from "@/components/SkeletonCard.vue";

defineProps({
  items: { type: Array, default: () => [] },
  total: { type: Number, default: 0 },
  maxDisplay: { type: Number, default: 5 },
  loading: { type: Boolean, default: false },
  platformName: { type: Function, required: true },
});

defineEmits(["view-all"]);
</script>

<style scoped>
.publishing-history-section {
  width: 100%;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.section-title {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.total-tag {
  margin-left: 4px;
}

.history-list-compact {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 8px;
}

.history-item-compact {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 10px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}

.history-item-main {
  flex: 1;
  min-width: 0;
}

.history-content {
  display: block;
  overflow: hidden;
  color: var(--el-text-color-primary);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-platforms {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex-shrink: 0;
}

.history-time {
  flex-shrink: 0;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

@media (max-width: 640px) {
  .history-item-compact {
    align-items: flex-start;
    flex-direction: column;
  }

  .history-platforms,
  .history-time {
    width: 100%;
  }
}
</style>
