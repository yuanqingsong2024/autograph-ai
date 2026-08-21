<template>
  <section
    v-if="items.length > 0 || hasCurrentResult || loading"
    class="generation-history-section"
  >
    <div class="section-header">
      <span class="section-title">
        <el-icon><Clock /></el-icon>
        最近生成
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
          :key="`history-skeleton-${index}`"
          :lines="2"
          :show-header="false"
        />
      </template>
      <template v-else>
        <div
          v-for="record in items"
          :key="record.id"
          class="history-item-compact"
          @click="$emit('select', record)"
        >
          <div class="history-item-main">
            <el-tag size="small" :type="contentTypeTagType(record.type)">
              {{ contentTypeLabel(record.type) }}
            </el-tag>
            <span class="history-preview">{{ record.preview }}</span>
          </div>
          <div class="history-item-meta">
            <span v-if="record.wordCount" class="history-count">
              {{ record.wordCount }}字
            </span>
            <span class="history-time">{{ record.time }}</span>
          </div>
        </div>
      </template>
    </div>
  </section>
</template>

<script setup>
import { ArrowRight, Clock } from "@element-plus/icons-vue";
import SkeletonCard from "@/components/SkeletonCard.vue";

const props = defineProps({
  items: { type: Array, default: () => [] },
  total: { type: Number, default: 0 },
  maxDisplay: { type: Number, default: 5 },
  loading: { type: Boolean, default: false },
  hasCurrentResult: { type: Boolean, default: false },
  contentTypeLabel: { type: Function, required: true },
  contentTypeTagType: { type: Function, required: true },
});

defineEmits(["select", "view-all"]);
</script>

<style scoped>
.generation-history-section {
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
  justify-content: space-between;
  gap: 12px;
  padding: 8px 10px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  cursor: pointer;
  transition: background-color 0.2s ease, border-color 0.2s ease;
}

.history-item-compact:hover {
  background: var(--el-fill-color-light);
  border-color: var(--el-color-primary-light-5);
}

.history-item-main,
.history-item-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.history-preview {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--el-text-color-primary);
}

.history-item-meta {
  flex-shrink: 0;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

@media (max-width: 640px) {
  .history-item-compact {
    align-items: flex-start;
    flex-direction: column;
  }

  .history-item-meta {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>
