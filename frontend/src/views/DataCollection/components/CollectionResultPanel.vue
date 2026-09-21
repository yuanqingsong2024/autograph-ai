<template>
  <el-card
    v-if="visible"
    class="collection-result-panel modern-card"
    shadow="hover"
  >
    <template #header>
      <div class="unified-card-header gradient-green">
        <h3 class="header-title">
          <el-icon><DocumentChecked /></el-icon>
          采集结果审核
          <el-tag type="success" size="small" style="margin-left: 12px">
            共 {{ results.length }} 条待审核
          </el-tag>
        </h3>
        <div class="header-actions">
          <el-button
            v-if="selectedIds.length > 0"
            type="primary"
            text
            @click="clearSelection"
          >
            取消选择
          </el-button>
        </div>
      </div>
    </template>

    <!-- 关键词搜索降级警告 - 需求 1.1, 1.2, 1.3 -->
    <div v-if="fallbackWarning" class="fallback-warning-prominent">
      <div class="fallback-warning-header">
        <el-icon class="warning-icon"><WarningFilled /></el-icon>
        <span class="warning-title">⚠️ 关键词搜索不可用</span>
      </div>
      <div class="fallback-warning-body">
        <div class="warning-platform-info">
          <el-tag type="danger" size="small" effect="dark">
            {{ platformName || "当前平台" }}
          </el-tag>
          <span class="warning-reason">{{ fallbackReason }}</span>
        </div>
        <p class="warning-message">{{ fallbackWarning }}</p>
        <div class="warning-notice">
          <el-icon><InfoFilled /></el-icon>
          <span>当前显示的是热门话题，非关键词搜索结果。</span>
        </div>
        <div class="warning-suggestion">
          <el-icon><Promotion /></el-icon>
          <span
            >建议尝试：<strong>微博、知乎、百度</strong>
            等支持关键词搜索的平台。</span
          >
        </div>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <el-skeleton :rows="3" animated />
    </div>

    <!-- 空状态 -->
    <div v-else-if="results.length === 0" class="empty-state">
      <el-empty description="暂无采集结果" :image-size="80" />
    </div>

    <!-- 结果列表 -->
    <template v-else>
      <!-- 全选操作栏 -->
      <div class="select-all-bar">
        <el-checkbox
          v-model="isAllSelected"
          :indeterminate="isIndeterminate"
          @change="handleSelectAll"
        >
          全选 ({{ selectedIds.length }}/{{ results.length }})
        </el-checkbox>
        <span class="select-hint">
          <el-icon><InfoFilled /></el-icon>
          选择要保留的内容，未选中的将被丢弃
        </span>
      </div>

      <!-- 结果项列表 -->
      <div class="result-list">
        <ResultItemCard
          v-for="item in results"
          :key="item.id"
          :item="item"
          :selected="selectedIds.includes(item.id)"
          :show-images="true"
          :search-keywords="searchKeywords"
          :is-fallback="!keywordSearchSupported"
          @select="handleItemSelect"
          @preview="handlePreview"
        />
      </div>

      <!-- 操作栏 - Requirements: 5.3, 5.4, 5.5 -->
      <div class="action-bar">
        <div class="action-left">
          <span class="selection-info">
            <el-icon><Select /></el-icon>
            已选择 <strong>{{ selectedIds.length }}</strong> 项
          </span>
        </div>
        <div class="action-right">
          <el-button
            type="danger"
            plain
            :disabled="loading"
            @click="handleDiscardAll"
          >
            <el-icon><Delete /></el-icon>
            丢弃全部
          </el-button>
          <el-button
            type="success"
            plain
            :disabled="selectedIds.length === 0 || loading"
            @click="handleRetainSelected"
          >
            <el-icon><Check /></el-icon>
            保留选中 ({{ selectedIds.length }})
          </el-button>
          <el-button
            type="primary"
            :disabled="results.length === 0 || loading"
            @click="handleRetainAll"
          >
            <el-icon><CircleCheck /></el-icon>
            保留全部
          </el-button>
        </div>
      </div>
    </template>
  </el-card>
</template>

<script setup>
/**
 * CollectionResultPanel - 采集结果审核面板组件
 *
 * 用于展示临时采集结果，支持选择性保留或丢弃
 *
 * Requirements: 1.2, 5.1, 5.2, 5.3, 5.4, 5.5
 */
import { ref, computed, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  DocumentChecked,
  InfoFilled,
  Select,
  Delete,
  Check,
  CircleCheck,
  WarningFilled,
  Promotion,
} from "@element-plus/icons-vue";
import ResultItemCard from "./ResultItemCard.vue";

const props = defineProps({
  /**
   * 采集结果列表
   */
  results: {
    type: Array,
    default: () => [],
  },
  /**
   * 加载状态
   */
  loading: {
    type: Boolean,
    default: false,
  },
  /**
   * 是否显示面板
   */
  visible: {
    type: Boolean,
    default: false,
  },
  /**
   * 关键词搜索降级警告信息 - 需求 1.2
   */
  fallbackWarning: {
    type: String,
    default: "",
  },
  /**
   * 是否支持关键词搜索 - 需求 1.2
   */
  keywordSearchSupported: {
    type: Boolean,
    default: true,
  },
  /**
   * 搜索使用的关键词 - 需求 1.3
   */
  searchKeywords: {
    type: Array,
    default: () => [],
  },
  /**
   * 平台名称 - 需求 1.2
   */
  platformName: {
    type: String,
    default: "",
  },
});

const emit = defineEmits([
  "retain", // 保留选中项
  "retain-all", // 保留全部
  "discard", // 丢弃全部
  "preview", // 预览单项
]);

// 选中的项目ID列表
const selectedIds = ref([]);

// 需求 1.2: 降级警告标题
const fallbackWarningTitle = computed(() => {
  if (!props.keywordSearchSupported) {
    return "当前平台不支持关键词搜索";
  }
  return "关键词搜索结果降级";
});

// 需求 1.2: 降级原因
const fallbackReason = computed(() => {
  if (!props.keywordSearchSupported) {
    return "不支持关键词搜索";
  }
  return "搜索结果已降级";
});

// 计算是否全选
const isAllSelected = computed({
  get: () => {
    return (
      props.results.length > 0 &&
      selectedIds.value.length === props.results.length
    );
  },
  set: (val) => {
    if (val) {
      selectedIds.value = props.results.map((item) => item.id);
    } else {
      selectedIds.value = [];
    }
  },
});

// 计算是否部分选中（用于显示不确定状态）
const isIndeterminate = computed(() => {
  return (
    selectedIds.value.length > 0 &&
    selectedIds.value.length < props.results.length
  );
});

// 监听结果变化，重置选择状态
watch(
  () => props.results,
  (newResults) => {
    // 默认全选所有结果
    if (newResults && newResults.length > 0) {
      selectedIds.value = newResults.map((item) => item.id);
    } else {
      selectedIds.value = [];
    }
  },
  { immediate: true },
);

/**
 * 处理全选/取消全选
 * @param {boolean} val - 是否全选
 */
const handleSelectAll = (val) => {
  if (val) {
    selectedIds.value = props.results.map((item) => item.id);
  } else {
    selectedIds.value = [];
  }
};

/**
 * 处理单项选择
 * @param {number} id - 项目ID
 */
const handleItemSelect = (id) => {
  const index = selectedIds.value.indexOf(id);
  if (index > -1) {
    selectedIds.value.splice(index, 1);
  } else {
    selectedIds.value.push(id);
  }
};

/**
 * 清除选择
 */
const clearSelection = () => {
  selectedIds.value = [];
};

/**
 * 处理预览
 * @param {Object} item - 要预览的项目
 */
const handlePreview = (item) => {
  emit("preview", item);
};

/**
 * 保留选中项 - Requirements: 5.3
 */
const handleRetainSelected = () => {
  if (selectedIds.value.length === 0) {
    ElMessage.warning("请先选择要保留的内容");
    return;
  }
  emit("retain", [...selectedIds.value]);
};

/**
 * 保留全部 - Requirements: 5.4
 */
const handleRetainAll = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要保留全部 ${props.results.length} 条采集结果吗？`,
      "保留确认",
      {
        confirmButtonText: "确定保留",
        cancelButtonText: "取消",
        type: "info",
      },
    );
    emit("retain-all");
  } catch {
    // 用户取消
  }
};

/**
 * 丢弃全部 - Requirements: 5.5
 */
const handleDiscardAll = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要丢弃全部 ${props.results.length} 条采集结果吗？此操作不可撤销。`,
      "丢弃确认",
      {
        confirmButtonText: "确定丢弃",
        cancelButtonText: "取消",
        type: "warning",
        confirmButtonClass: "el-button--danger",
      },
    );
    emit("discard");
  } catch {
    // 用户取消
  }
};

// 暴露方法供父组件调用
defineExpose({
  selectedIds,
  clearSelection,
});
</script>

<style scoped>
.collection-result-panel {
  margin-bottom: 20px;
}

.loading-state {
  padding: 20px;
}

.empty-state {
  padding: 40px 20px;
  text-align: center;
}

/* 全选操作栏 */
.select-all-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  margin-bottom: 16px;
}

.select-hint {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

/* 结果列表 */
.result-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 500px;
  overflow-y: auto;
  padding-right: 8px;
}

/* 操作栏 */
.action-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  margin-top: 16px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-light);
}

.action-left {
  display: flex;
  align-items: center;
}

.selection-info {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: var(--el-text-color-regular);
}

.selection-info strong {
  color: var(--el-color-primary);
  font-size: 16px;
}

.action-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* 暗色主题适配 */
:deep(.dark) .select-all-bar,
.dark .select-all-bar {
  background: var(--el-fill-color-darker);
}

:deep(.dark) .action-bar,
.dark .action-bar {
  background: var(--el-fill-color-dark);
  border-color: var(--el-border-color-darker);
}

/* 关键词搜索降级警告样式 - 需求 1.1, 1.2, 1.3 */
.fallback-warning-prominent {
  margin-bottom: 20px;
  padding: 16px 20px;
  background: linear-gradient(135deg, #fff5f5 0%, #fff0f0 100%);
  border: 2px solid #ef4444;
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(245, 108, 108, 0.15);
}

.fallback-warning-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.fallback-warning-header .warning-icon {
  font-size: 24px;
  color: #ef4444;
}

.fallback-warning-header .warning-title {
  font-size: 18px;
  font-weight: 600;
  color: #c45656;
}

.fallback-warning-body {
  padding-left: 34px;
}

.warning-platform-info {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.warning-reason {
  font-size: 14px;
  color: #909399;
}

.warning-message {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: var(--el-text-color-regular);
  line-height: 1.6;
}

.warning-notice {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-bottom: 8px;
  padding: 10px 12px;
  background: rgba(245, 108, 108, 0.08);
  border-radius: 6px;
  font-size: 13px;
  color: #c45656;
}

.warning-notice .el-icon {
  margin-top: 2px;
  flex-shrink: 0;
}

.warning-suggestion {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 10px 12px;
  background: rgba(64, 158, 255, 0.08);
  border-radius: 6px;
  font-size: 13px;
  color: #667eea;
}

.warning-suggestion .el-icon {
  margin-top: 2px;
  flex-shrink: 0;
  color: #667eea;
}

.warning-suggestion strong {
  color: #337ecc;
}

/* 暗色主题适配 - 降级警告 */
:deep(.dark) .fallback-warning-prominent,
.dark .fallback-warning-prominent {
  background: linear-gradient(
    135deg,
    rgba(245, 108, 108, 0.15) 0%,
    rgba(245, 108, 108, 0.1) 100%
  );
  border-color: rgba(245, 108, 108, 0.6);
}

:deep(.dark) .fallback-warning-header .warning-title,
.dark .fallback-warning-header .warning-title {
  color: #f89898;
}

:deep(.dark) .warning-notice,
.dark .warning-notice {
  background: rgba(245, 108, 108, 0.12);
  color: #f89898;
}

:deep(.dark) .warning-suggestion,
.dark .warning-suggestion {
  background: rgba(64, 158, 255, 0.12);
  color: #79bbff;
}

:deep(.dark) .warning-suggestion strong,
.dark .warning-suggestion strong {
  color: #a0cfff;
}

.fallback-warning-alert {
  margin-bottom: 16px;
}

.fallback-warning-content {
  margin-top: 8px;
}

.fallback-warning-message {
  margin: 0 0 8px 0;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.fallback-warning-hint {
  display: flex;
  align-items: flex-start;
  gap: 4px;
  margin: 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.fallback-warning-hint .el-icon {
  margin-top: 2px;
  flex-shrink: 0;
}

/* 响应式布局 */
@media (max-width: 768px) {
  .select-all-bar {
    flex-direction: column;
    gap: 8px;
    align-items: flex-start;
  }

  .action-bar {
    flex-direction: column;
    gap: 12px;
  }

  .action-right {
    width: 100%;
    flex-wrap: wrap;
    justify-content: flex-end;
  }
}
</style>
