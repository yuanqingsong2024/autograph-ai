<template>
  <section class="generation-history-section" :aria-label="ariaLabel">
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
      <el-button
        v-if="total > 0"
        text
        type="primary"
        size="small"
        @click="$emit('view-all')"
      >
        查看全部
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </div>

    <!-- 列表区必须始终存在：加载中骨架 / 有数据列表 / 空状态文案，三者之一 -->
    <div class="history-list-compact">
      <template v-if="loading && items.length === 0">
        <!-- 加载态文案：不依赖骨架灰底（.shimmer 来自全局 animations.css），
             保证任何时刻列表区都有可访问的可见内容，杜绝「只有标题、下方空白」（R4-1） -->
        <div class="history-loading" data-testid="history-loading">
          <el-icon class="is-loading"><Loading /></el-icon>
          <span class="history-loading__text">{{ loadingText }}</span>
        </div>
        <SkeletonCard
          v-for="index in maxDisplay"
          :key="`history-skeleton-${index}`"
          :lines="2"
          :show-header="false"
        />
      </template>
      <template v-else-if="items.length > 0">
        <div
          v-for="record in items.slice(0, maxDisplay)"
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
      <!-- 空状态：无数据且非加载中时必须显示文案，不得留白 -->
      <div v-else class="history-empty" data-testid="history-empty">
        <span class="history-empty__text">{{ emptyText }}</span>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ArrowRight, Clock, Loading } from "@element-plus/icons-vue";
import SkeletonCard from "@/components/SkeletonCard.vue";

defineProps({
  items: { type: Array, default: () => [] },
  total: { type: Number, default: 0 },
  maxDisplay: { type: Number, default: 5 },
  loading: { type: Boolean, default: false },
  emptyText: { type: String, default: "暂无生成记录" },
  ariaLabel: { type: String, default: "最近生成记录" },
  loadingText: { type: String, default: "正在加载生成记录..." },
  // 兼容保留：空状态不再隐藏整个区块，此 prop 仅作占位以避免调用方破坏性变更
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

/* 加载态：文案 + 骨架并存，文案不依赖骨架灰底即可见（R4-1） */
.history-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 48px;
  margin-top: 8px;
  padding: 12px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.history-loading__text {
  line-height: 1.5;
}

/* 空状态：明确文案，替代原来的隐藏留白 */
.history-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 72px;
  margin-top: 8px;
  padding: 16px 12px;
  border: 1px dashed var(--el-border-color-lighter);
  border-radius: 8px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  text-align: center;
}

.history-empty__text {
  line-height: 1.5;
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
  transition:
    background-color 0.2s ease,
    border-color 0.2s ease;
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
