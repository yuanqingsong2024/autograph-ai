<template>
  <div class="publish-history">
    <!-- 紧凑模式头部 -->
    <div v-if="compact" class="compact-header">
      <div class="compact-header-left">
        <span class="compact-title">发布历史</span>
        <el-tag v-if="totalCount > 0" type="info" size="small">
          共 {{ totalCount }} 条记录
        </el-tag>
      </div>
      <el-button type="primary" text @click="handleViewAll">
        查看全部
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </div>

    <!-- 紧凑模式 -->
    <template v-if="compact">
      <!-- 紧凑模式空状态 -->
      <div v-if="!loading && compactData.length === 0" class="compact-empty-state">
        <el-empty description="暂无发布记录" :image-size="60" />
      </div>

      <!-- 紧凑模式列表 -->
      <div v-else class="compact-list-wrapper">
        <div v-loading="loading" class="compact-items">
          <div
            v-for="item in compactData"
            :key="item.id"
            class="compact-item"
            @click="$emit('view-detail', item)"
          >
            <div class="compact-item-left">
              <el-tag size="small" type="success" class="compact-platform-tag">
                {{ getPlatformLabel(item.platform) }}
              </el-tag>
              <span class="compact-item-title">{{ item.title }}</span>
            </div>
            <div class="compact-item-right">
              <el-tag :type="getStatusType(item.status)" size="small">
                {{ getStatusLabel(item.status) }}
              </el-tag>
              <span class="compact-item-time">{{ formatDate(item.publishTime) }}</span>
            </div>
          </div>
        </div>

        <!-- 查看更多按钮 -->
        <div v-if="hasMoreData" class="compact-footer">
          <el-button type="primary" text class="view-all-btn" @click="handleViewAll">
            查看全部 {{ totalCount }} 条记录
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>
    </template>

    <!-- 完整模式 -->
    <template v-else>
    <!-- 批量选择器 -->
    <BatchSelector
      v-if="historyData.length > 0"
      :selected-count="selectedCount"
      :total-count="filteredHistory.length"
      :all-items="filteredHistory"
      @select-all="handleSelectAll"
      @clear-selection="handleClearSelection"
    />

    <div class="filter-bar">
      <el-row :gutter="20">
        <el-col :span="6">
          <el-select v-model="filter.platform" placeholder="发布平台" clearable>
            <el-option label="全部" value="" />
            <el-option
              v-for="platform in platforms"
              :key="platform.value"
              :label="platform.label"
              :value="platform.value"
            />
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-select v-model="filter.status" placeholder="发布状态" clearable>
            <el-option label="全部" value="" />
            <el-option label="成功" value="success" />
            <el-option label="失败" value="failed" />
            <el-option label="进行中" value="pending" />
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-date-picker
            v-model="filter.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
          />
        </el-col>
        <el-col :span="6">
          <el-button type="primary" @click="applyFilter">筛选</el-button>
          <el-button @click="resetFilter">重置</el-button>
        </el-col>
      </el-row>
    </div>

    <el-table
      ref="tableRef"
      v-loading="loading"
      :data="filteredHistory"
      stripe
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="55" />
      <el-table-column
        prop="title"
        label="内容标题"
        min-width="200"
        show-overflow-tooltip
      />
      <el-table-column prop="platform" label="发布平台" width="120">
        <template #default="{ row }">
          <div class="platform-cell">
            <el-icon class="platform-icon">
              <component :is="getPlatformIcon(row.platform)" />
            </el-icon>
            <span>{{ getPlatformLabel(row.platform) }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)" size="small">
            {{ getStatusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="publishTime" label="发布时间" width="180">
        <template #default="{ row }">
          {{ formatDate(row.publishTime) }}
        </template>
      </el-table-column>
      <el-table-column prop="views" label="阅读量" width="100">
        <template #default="{ row }">
          <span v-if="row.views !== null">{{ formatNumber(row.views) }}</span>
          <span v-else class="text-muted">-</span>
        </template>
      </el-table-column>
      <el-table-column prop="likes" label="点赞数" width="100">
        <template #default="{ row }">
          <span v-if="row.likes !== null">{{ formatNumber(row.likes) }}</span>
          <span v-else class="text-muted">-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="$emit('view-detail', row)">
            详情
          </el-button>
          <el-button
            v-if="row.status === 'failed'"
            size="small"
            type="primary"
            @click="$emit('retry', row)"
          >
            重试
          </el-button>
          <el-button
            v-if="row.status === 'success'"
            size="small"
            type="success"
            @click="$emit('view-platform', row)"
          >
            查看
          </el-button>
          <el-button size="small" type="danger" @click="$emit('delete', row)">
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrapper">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>
    </template>
  </div>
</template>

<script setup>
/**
 * PublishHistory - 发布历史组件
 *
 * @component
 * @example
 * <PublishHistory
 *   :history-data="historyData"
 *   :loading="loading"
 *   :platforms="availablePlatforms"
 *   @refresh="handleRefresh"
 *   @view-detail="handleViewDetail"
 *   @retry="handleRetry"
 *   @delete="handleDelete"
 *   @view-platform="handleViewPlatform"
 * />
 */
import { ref, computed } from "vue";
import { useRouter } from "vue-router";
import { ArrowRight } from "@element-plus/icons-vue";
import { formatDate, formatNumber } from "@/utils";
import BatchSelector from "@/components/BatchOperations/BatchSelector.vue";

/**
 * @typedef {Object} HistoryRecord
 * @property {string} id - 记录ID
 * @property {string} title - 标题
 * @property {string} platform - 平台
 * @property {string} status - 状态
 * @property {string} publishTime - 发布时间
 * @property {number} views - 阅读量
 * @property {number} likes - 点赞数
 */

/**
 * Props定义
 */
const props = defineProps({
  /** 历史记录数据 */
  historyData: {
    type: Array,
    default: () => [],
  },
  /** 加载状态 */
  loading: {
    type: Boolean,
    default: false,
  },
  /** 可用平台列表 */
  platforms: {
    type: Array,
    default: () => [],
  },
  /** 选中数量 */
  selectedCount: {
    type: Number,
    default: 0,
  },
  /** 紧凑模式 - 默认显示5条记录 */
  compact: {
    type: Boolean,
    default: false,
  },
  /** 紧凑模式下默认显示条数 */
  compactLimit: {
    type: Number,
    default: 5,
  },
  /** 查看全部的跳转链接 */
  viewAllLink: {
    type: String,
    default: '/publishing',
  },
  /** 总记录数 */
  total: {
    type: Number,
    default: 0,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 刷新历史 */
  refresh: () => true,
  /** 查看详情 */
  "view-detail": (record) => true,
  /** 重试发布 */
  retry: (record) => true,
  /** 删除记录 */
  delete: (record) => true,
  /** 查看平台 */
  "view-platform": (record) => true,
  /** 选择变化 */
  "selection-change": (selection) => true,
  /** 全选 */
  "select-all": (items) => true,
  /** 清除选择 */
  "clear-selection": () => true,
  /** 分页变化 */
  "page-change": (page, size) => true,
  /** 查看全部（紧凑模式） */
  "view-all": () => true,
});

// 路由实例
const router = useRouter();

// 总记录数（优先使用props.total，否则使用historyData.length）
const totalCount = computed(() => {
  return props.total > 0 ? props.total : props.historyData.length;
});

// 紧凑模式下显示的数据
const compactData = computed(() => {
  if (!props.compact) return props.historyData;
  return props.historyData.slice(0, props.compactLimit);
});

// 是否有更多数据（紧凑模式）
const hasMoreData = computed(() => {
  return totalCount.value > props.compactLimit;
});

/**
 * 处理查看全部（紧凑模式）
 */
const handleViewAll = () => {
  emit("view-all");
  if (props.viewAllLink) {
    router.push(props.viewAllLink);
  }
};

// 表格引用
const tableRef = ref();

// 筛选条件
const filter = ref({
  platform: "",
  status: "",
  dateRange: null,
});

// 分页
const currentPage = ref(1);
const pageSize = ref(10);
const total = computed(() => filteredHistory.value.length);

// 计算过滤后的历史记录
const filteredHistory = computed(() => {
  let filtered = props.historyData;

  if (filter.value.platform) {
    filtered = filtered.filter(
      (item) => item.platform === filter.value.platform,
    );
  }

  if (filter.value.status) {
    filtered = filtered.filter((item) => item.status === filter.value.status);
  }

  if (filter.value.dateRange && filter.value.dateRange.length === 2) {
    const [startDate, endDate] = filter.value.dateRange;
    filtered = filtered.filter((item) => {
      const itemDate = item.publishTime.split(" ")[0];
      return itemDate >= startDate && itemDate <= endDate;
    });
  }

  return filtered;
});

// 应用筛选
const applyFilter = () => {
  currentPage.value = 1;
  emit("refresh");
};

// 重置筛选
const resetFilter = () => {
  filter.value = {
    platform: "",
    status: "",
    dateRange: null,
  };
  currentPage.value = 1;
  emit("refresh");
};

// 选择处理
const handleSelectionChange = (selection) => {
  emit("selection-change", selection);
};

const handleSelectAll = (items) => {
  tableRef.value?.toggleAllSelection();
  emit("select-all", items);
};

const handleClearSelection = () => {
  tableRef.value?.clearSelection();
  emit("clear-selection");
};

// 分页处理
const handleSizeChange = (size) => {
  pageSize.value = size;
  currentPage.value = 1;
  emit("page-change", currentPage.value, pageSize.value);
};

const handleCurrentChange = (page) => {
  currentPage.value = page;
  emit("page-change", currentPage.value, pageSize.value);
};

// 辅助方法
const getPlatformLabel = (value) => {
  const platform = props.platforms.find((p) => p.value === value);
  return platform ? platform.label : value;
};

const getPlatformIcon = (value) => {
  const platform = props.platforms.find((p) => p.value === value);
  return platform ? platform.icon : "Platform";
};

const getStatusType = (status) => {
  switch (status) {
    case "success":
      return "success";
    case "failed":
      return "danger";
    case "pending":
      return "warning";
    default:
      return "info";
  }
};

const getStatusLabel = (status) => {
  switch (status) {
    case "success":
      return "成功";
    case "failed":
      return "失败";
    case "pending":
      return "进行中";
    default:
      return "未知";
  }
};
</script>

<style scoped>
.publish-history {
  width: 100%;
}

.filter-bar {
  background: #f9fafb !important;
  padding: 12px 16px !important;
  border-radius: 8px !important;
  margin-bottom: 12px !important;
  margin-top: -2px !important;
  border: 1px solid #e5e7eb;
}

.dark .filter-bar {
  background: #1e293b !important;
  border-color: #334155;
}

:deep(.el-row) {
  margin-bottom: 0 !important;
}

:deep(.el-col) {
  margin-bottom: 0 !important;
}

:deep(.el-select),
:deep(.el-date-editor) {
  width: 100%;
}

.platform-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-icon {
  font-size: 16px;
  color: #667eea;
}

.text-muted {
  color: #909399;
}

.dark .text-muted {
  color: #64748b;
}

.pagination-wrapper {
  margin-top: 14px;
  padding: 14px 16px;
  text-align: center;
  border-radius: 0 0 12px 12px;
}

:deep(.el-table) {
  font-family:
    -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
    "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}

:deep(.el-table th) {
  font-weight: 600;
  letter-spacing: 0.3px;
  background-color: #f9fafb !important;
}

.dark :deep(.el-table th) {
  background-color: #1e293b !important;
}

:deep(.el-table td) {
  font-weight: 400;
  letter-spacing: 0.2px;
}

/* 紧凑模式样式 */
.compact-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.compact-header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.compact-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.compact-empty-state {
  padding: 24px 0;
  text-align: center;
}

.compact-list-wrapper {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.compact-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-height: 100px;
}

.compact-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  border: 1px solid transparent;
}

.compact-item:hover {
  background: var(--el-fill-color-light);
  border-color: var(--el-border-color);
  transform: translateX(4px);
}

.dark .compact-item {
  background: rgba(255, 255, 255, 0.03);
}

.dark .compact-item:hover {
  background: rgba(255, 255, 255, 0.06);
  border-color: var(--el-border-color);
}

.compact-item-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  min-width: 0;
}

.compact-platform-tag {
  flex-shrink: 0;
}

.compact-item-title {
  font-size: 14px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.compact-item-right {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.compact-item-time {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.compact-footer {
  margin-top: 8px;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
  text-align: center;
}

.view-all-btn {
  font-size: 14px;
  padding: 8px 16px;
}

.view-all-btn .el-icon {
  margin-left: 4px;
  transition: transform 0.2s ease;
}

.view-all-btn:hover .el-icon {
  transform: translateX(4px);
}

/* 紧凑模式响应式 */
@media (max-width: 768px) {
  .compact-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .compact-item-right {
    width: 100%;
    justify-content: space-between;
  }
}
</style>
