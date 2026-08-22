<script setup>
defineProps({
  expanded: { type: [String, Array], default: "history" },
  historyLoading: Boolean,
  historyItems: { type: Array, default: () => [] },
  displayedHistoryItems: { type: Array, default: () => [] },
  historyCount: { type: Number, default: 0 },
  maxHistoryDisplay: { type: Number, default: 5 },
  getPlatformTagType: { type: Function, required: true },
  getPlatformLabel: { type: Function, required: true },
});

defineEmits(["update:expanded", "select", "view-all"]);
</script>

<template>
  <el-collapse
    :model-value="expanded"
    class="history-collapse"
    @update:model-value="$emit('update:expanded', $event)"
  >
    <el-collapse-item name="history">
      <template #title>
        <span class="history-title">
          <el-icon><Clock /></el-icon>
          采集历史
          <el-badge :value="historyCount" :max="99" class="history-badge" type="info" />
        </span>
      </template>
      <div v-if="historyLoading" class="history-list">
        <SkeletonCard
          v-for="i in 5"
          :key="`history-skeleton-${i}`"
          :lines="2"
          :show-header="false"
        />
      </div>
      <div v-else-if="historyItems.length > 0" class="history-list">
        <div
          v-for="record in displayedHistoryItems"
          :key="record.id"
          class="history-item"
          @click="$emit('select', record)"
        >
          <div class="history-item-main">
            <el-tag size="small" :type="getPlatformTagType(record.platform)">
              {{ getPlatformLabel(record.platform) }}
            </el-tag>
            <span class="history-keyword">{{ record.keyword }}</span>
          </div>
          <div class="history-item-meta">
            <span class="history-count">{{ record.count }}条</span>
            <span class="history-time">{{ record.time }}</span>
          </div>
        </div>
        <div v-if="historyCount > maxHistoryDisplay" class="history-more">
          <el-button text type="primary" @click="$emit('view-all')">
            查看全部 {{ historyCount }} 条记录
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>
      <el-empty v-else description="暂无采集历史" :image-size="60" />
    </el-collapse-item>
  </el-collapse>
</template>
