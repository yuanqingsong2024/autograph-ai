<template>
  <el-card class="modern-card-compact theme-blue" shadow="hover">
    <template #header>
      <div class="unified-card-header gradient-info compact">
        <h3 class="header-title">
          <el-icon><Folder /></el-icon>
          数据源选择
          <el-tag
            v-if="modelValue.length > 0"
            type="success"
            size="small"
            style="margin-left: 12px"
          >
            已选择 {{ modelValue.length }} 个
          </el-tag>
        </h3>
        <div class="header-actions">
          <el-button
            :loading="loading"
            type="primary"
            size="small"
            @click="handleRefresh"
          >
            <el-icon><Refresh /></el-icon>
            刷新数据源
          </el-button>
        </div>
      </div>
    </template>

    <div class="data-source-selector">
      <el-select
        :model-value="modelValue"
        multiple
        placeholder="选择数据源"
        :loading="loading"
        collapse-tags
        collapse-tags-tooltip
        @update:model-value="handleSelectionChange"
      >
        <el-option
          v-for="data in dataSources"
          :key="data.id"
          :label="data.title"
          :value="data.id"
        >
          <div class="data-source-option">
            <div class="data-title">{{ data.title }}</div>
            <div class="data-meta">
              <el-tag size="small" type="info">{{ data.platform }}</el-tag>
              <span class="data-engagement">{{ data.engagement }}互动</span>
              <span class="data-time">{{ formatDate(data.collected_at) }}</span>
            </div>
          </div>
        </el-option>
      </el-select>
    </div>

    <div v-if="modelValue && modelValue.length > 0" class="selected-sources">
      <h4>已选择的数据源：</h4>
      <div class="source-preview">
        <el-card
          v-for="sourceId in modelValue"
          :key="sourceId"
          class="source-card"
          shadow="hover"
        >
          <template #header>
            <div class="source-header">
              <span>{{ getDataSourceById(sourceId)?.title }}</span>
              <el-button
                type="danger"
                size="small"
                circle
                @click="handleRemove(sourceId)"
              >
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </template>
          <div class="source-content">
            <p>
              {{ truncateText(getDataSourceById(sourceId)?.content, 200) }}
            </p>
            <div class="source-meta">
              <el-tag size="small">{{
                getDataSourceById(sourceId)?.platform
              }}</el-tag>
              <span>{{ getDataSourceById(sourceId)?.engagement }}互动</span>
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </el-card>
</template>

<script setup>
/**
 * DataSourceSelector - 数据源选择组件
 *
 * @component
 * @example
 * <DataSourceSelector
 *   v-model="selectedIds"
 *   :data-sources="sources"
 *   :loading="loading"
 *   @refresh="handleRefresh"
 * />
 */
import { Folder, Refresh, Close } from "@element-plus/icons-vue";
import { formatDate } from "@/utils";

/**
 * Props定义
 */
const props = defineProps({
  /** 选中的数据源ID数组 */
  modelValue: {
    type: Array,
    default: () => [],
  },
  /** 可用的数据源列表 */
  dataSources: {
    type: Array,
    default: () => [],
  },
  /** 加载状态 */
  loading: {
    type: Boolean,
    default: false,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新选中的数据源 */
  "update:modelValue": (value) => Array.isArray(value),
  /** 刷新数据源 */
  refresh: () => true,
  /** 移除数据源 */
  remove: (id) => true,
});

/**
 * 处理选择变化
 */
const handleSelectionChange = (value) => {
  emit("update:modelValue", value);
};

/**
 * 处理刷新
 */
const handleRefresh = () => {
  emit("refresh");
};

/**
 * 处理移除数据源
 */
const handleRemove = (sourceId) => {
  emit("remove", sourceId);
};

/**
 * 根据ID获取数据源
 */
const getDataSourceById = (id) => {
  return props.dataSources.find((source) => source.id === id);
};

/**
 * 截断文本
 */
const truncateText = (text, maxLength) => {
  if (!text) return "";
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + "...";
};
</script>

<style scoped>
.modern-card-compact {
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  overflow: hidden;
}

.modern-card-compact :deep(.el-card__header) {
  padding: 0;
  border-bottom: none;
}

.modern-card-compact :deep(.el-card__body) {
  padding: 24px;
}

.dark .modern-card-compact {
  background: #1e293b;
  border-color: #334155;
}

.data-source-selector {
  margin-bottom: 20px;
}

.data-source-selector :deep(.el-select) {
  width: 100%;
}

.data-source-option {
  padding: 8px 0;
}

.data-title {
  font-weight: 500;
  margin-bottom: 4px;
  color: var(--el-text-color-primary);
}

.data-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.data-engagement,
.data-time {
  display: inline-flex;
  align-items: center;
}

.selected-sources {
  margin-top: 20px;
}

.selected-sources h4 {
  margin-bottom: 12px;
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.source-preview {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
}

.source-card {
  transition: all 0.3s ease;
}

.source-card:hover {
  transform: translateY(-2px);
}

.source-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
}

.source-content p {
  margin: 0 0 12px 0;
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
}

.source-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
</style>
