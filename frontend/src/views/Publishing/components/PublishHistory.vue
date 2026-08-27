<template>
  <el-card class="publish-history modern-card" shadow="hover">
    <template #header>
      <div class="unified-card-header gradient-success">
        <h3 class="header-title">
          <el-icon><Promotion /></el-icon>
          发布历史
          <el-tag
            v-if="totalCount > 0"
            type="info"
            size="small"
            style="margin-left: 12px"
          >
            共 {{ totalCount }} 条记录
          </el-tag>
        </h3>
        <div class="header-actions">
          <el-button v-if="compact" type="primary" text @click="handleViewAll">
            查看全部
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>
    </template>

    <!-- 紧凑模式 -->
    <template v-if="compact">
      <!-- 紧凑模式空状态 -->
      <div
        v-if="!loading && compactData.length === 0"
        class="compact-empty-state"
      >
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
              <el-tag
                size="small"
                :type="getPlatformTagType(item.platform)"
                class="compact-platform-tag"
              >
                {{ getPlatformLabel(item.platform) }}
              </el-tag>
              <span class="compact-item-title">{{ item.title }}</span>
            </div>
            <div class="compact-item-right">
              <el-tag :type="getStatusType(item.status)" size="small">
                {{ getStatusLabel(item.status) }}
              </el-tag>
              <span class="compact-item-time">{{
                formatDate(item.publishTime)
              }}</span>
            </div>
          </div>
        </div>

        <!-- 查看更多按钮 -->
        <div v-if="hasMoreData" class="compact-footer">
          <el-button
            type="primary"
            text
            class="view-all-btn"
            @click="handleViewAll"
          >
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
            <el-select
              v-model="filter.platform"
              placeholder="发布平台"
              clearable
            >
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

      <!-- 骨架屏 -->
      <SkeletonTable
        v-if="loading && historyData.length === 0"
        :rows="8"
        :columns="7"
        show-header
        :column-widths="['5%', '25%', '15%', '10%', '15%', '10%', '20%']"
      />

      <!-- 表格 -->
      <el-table
        v-if="!loading || historyData.length > 0"
        ref="tableRef"
        v-loading="loading"
        :data="filteredHistory"
        stripe
        class="history-table"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column
          prop="title"
          label="内容标题"
          min-width="200"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span class="title-text">{{ row.title }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="platform"
          label="发布平台"
          width="140"
          align="center"
        >
          <template #default="{ row }">
            <el-tag :type="getPlatformTagType(row.platform)" size="small">
              <div class="platform-cell-content">
                <el-icon v-if="getPlatformIcon(row.platform) !== 'Platform'">
                  <component :is="getPlatformIcon(row.platform)" />
                </el-icon>
                <span>{{ getPlatformLabel(row.platform) }}</span>
              </div>
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag
              :type="getStatusType(row.status)"
              size="small"
              effect="light"
            >
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="publishTime"
          label="发布时间"
          width="180"
          align="center"
        >
          <template #default="{ row }">
            <div class="time-cell">
              <el-icon class="time-icon"><Clock /></el-icon>
              <span class="time-text">{{ formatDate(row.publishTime) }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="views" label="阅读量" width="100" align="center">
          <template #default="{ row }">
            <span v-if="row.views !== null" class="count-text">{{
              formatNumber(row.views)
            }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="likes" label="点赞数" width="100" align="center">
          <template #default="{ row }">
            <span v-if="row.likes !== null" class="count-text">{{
              formatNumber(row.likes)
            }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-tooltip content="查看详情" placement="top">
                <el-button
                  class="action-btn action-btn--view"
                  circle
                  size="small"
                  @click="$emit('view-detail', row)"
                >
                  <el-icon><View /></el-icon>
                </el-button>
              </el-tooltip>

              <el-tooltip
                v-if="row.status === 'failed'"
                content="重试发布"
                placement="top"
              >
                <el-button
                  class="action-btn action-btn--retry"
                  circle
                  size="small"
                  @click="$emit('retry', row)"
                >
                  <el-icon><Refresh /></el-icon>
                </el-button>
              </el-tooltip>

              <el-tooltip
                v-if="row.status === 'success'"
                content="查看原文"
                placement="top"
              >
                <el-button
                  class="action-btn action-btn--link"
                  circle
                  size="small"
                  @click="$emit('view-platform', row)"
                >
                  <el-icon><TopRight /></el-icon>
                </el-button>
              </el-tooltip>

              <el-tooltip content="删除记录" placement="top">
                <el-button
                  class="action-btn action-btn--delete"
                  circle
                  size="small"
                  @click="$emit('delete', row)"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="filteredTotal"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </template>
  </el-card>
</template>

<script setup>
/**
 * PublishHistory - 发布历史组件
 * 
 * 优化内容：
 * - 使用骨架屏替代空白加载态
 * - 为历史记录项添加 Stagger 渐入动画
 * - 为所有按钮添加涟漪效果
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
import { ref, computed, watch, onMounted, nextTick } from "vue";
import { useRouter } from "vue-router";
import {
  ArrowRight,
  Clock,
  Promotion,
  View,
  Refresh,
  TopRight,
  Delete,
} from "@element-plus/icons-vue";
import { formatDate, formatNumber } from "@/utils";
import BatchSelector from "@/components/BatchOperations/BatchSelector.vue";
import SkeletonTable from "@/components/SkeletonTable.vue";
import { applyStaggerAnimation } from "@/composables/useStaggerAnimation";
import { useRipple } from "@/composables/useRipple";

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
    default: "/publishing",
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
const filteredTotal = computed(() => filteredHistory.value.length);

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

const getPlatformTagType = (platform) => {
  const typeMap = {
    weibo: "danger",
    zhihu: "primary",
    toutiao: "warning",
    douyin: "info",
    xiaohongshu: "danger",
  };
  return typeMap[platform] || "info";
};

// ==================== 交互动效优化 ====================

// 使用涟漪效果
const { addRipple } = useRipple();

/**
 * 应用动画效果
 */
const applyAnimations = () => {
  nextTick(() => {
    if (!props.loading && props.historyData.length > 0) {
      // 为表格行添加 Stagger 动画
      applyStaggerAnimation('.history-table .el-table__row', {
        type: 'fade',
        delay: 0.03,
        maxItems: 15,
      });
    }

    // 为按钮添加涟漪效果
    const buttons = document.querySelectorAll('.publish-history .el-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
};

// 组件挂载时应用优化
onMounted(() => {
  applyAnimations();
});

// 监听数据变化
watch(
  () => [props.loading, props.historyData.length],
  () => {
    if (!props.loading) {
      applyAnimations();
    }
  }
);
</script>

<style scoped>
.publish-history {
  width: 100%;
}

/* 统一卡片头部样式 */
.unified-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  margin: -20px -20px 20px -20px;
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-subtle);
}

.gradient-success {
  background: linear-gradient(
    135deg,
    rgba(103, 194, 58, 0.05) 0%,
    rgba(103, 194, 58, 0.1) 100%
  );
}

.header-title {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

/* 筛选栏样式 */
.filter-bar {
  margin-bottom: 20px;
  padding: 16px 20px;
  background: var(--bg-glass-subtle) !important;
  border-radius: 12px !important;
  border: 1px solid var(--border-subtle) !important;
  backdrop-filter: blur(8px);
}

.filter-bar :deep(.el-select),
.filter-bar :deep(.el-date-editor) {
  width: 100%;
}

/* 表格样式 */
.history-table {
  border-radius: 12px;
  overflow: hidden;
  box-shadow: var(--shadow-sm);
}

:deep(.history-table .el-table__header-wrapper) {
  border-radius: 12px 12px 0 0;
}

:deep(.history-table th.el-table__cell) {
  background: var(--bg-surface-raised);
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary);
  padding: 14px 12px;
  border-bottom: 2px solid var(--border-subtle);
}

:deep(.history-table td.el-table__cell) {
  padding: 16px 12px;
  border-bottom-color: var(--border-subtle);
}

/* 平台列 */
.platform-cell-content {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

/* 时间列 */
.time-cell {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: var(--bg-surface-overlay);
  border-radius: 8px;
  white-space: nowrap;
  color: var(--text-secondary);
}

.time-icon {
  font-size: 14px;
  color: var(--color-primary);
}

.time-text {
  font-size: 13px;
  font-family: "SF Mono", "Monaco", "Inconsolata", monospace;
}

/* 数值列 */
.count-text {
  font-family: "SF Mono", "Monaco", "Inconsolata", monospace;
  font-weight: 500;
  color: var(--text-primary);
}

.text-muted {
  color: var(--text-tertiary);
}

/* 操作按钮 */
.action-buttons {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
}

.action-btn {
  width: 32px;
  height: 32px;
  border: none;
  transition: all 0.25s ease;
}

.action-btn .el-icon {
  font-size: 14px;
}

.action-btn--view {
  background: rgba(64, 158, 255, 0.1);
  color: var(--el-color-primary);
}

.action-btn--view:hover {
  background: var(--el-color-primary);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.35);
}

.action-btn--retry {
  background: rgba(230, 162, 60, 0.1);
  color: var(--el-color-warning);
}

.action-btn--retry:hover {
  background: var(--el-color-warning);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(230, 162, 60, 0.35);
}

.action-btn--link {
  background: rgba(103, 194, 58, 0.1);
  color: var(--el-color-success);
}

.action-btn--link:hover {
  background: var(--el-color-success);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(103, 194, 58, 0.35);
}

.action-btn--delete {
  background: rgba(245, 108, 108, 0.1);
  color: var(--el-color-danger);
}

.action-btn--delete:hover {
  background: var(--el-color-danger);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(245, 108, 108, 0.35);
}

/* 紧凑模式 */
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
  background: var(--bg-surface);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
  border: 1px solid transparent;
  box-shadow: var(--shadow-sm);
}

.compact-item:hover {
  background: var(--bg-surface-raised);
  border-color: var(--border-subtle);
  transform: translateX(4px);
  box-shadow: var(--shadow-md);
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
  color: var(--text-primary);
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
  color: var(--text-secondary);
}

.compact-footer {
  margin-top: 12px;
  text-align: center;
}

.view-all-btn {
  font-size: 13px;
}

.pagination-wrapper {
  margin-top: 24px;
  padding-top: 16px;
  display: flex;
  justify-content: center;
  border-top: 1px solid var(--el-border-color-lighter);
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
