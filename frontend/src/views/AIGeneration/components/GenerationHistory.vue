<template>
  <el-card class="modern-card-compact theme-orange" shadow="hover">
    <template #header>
      <div class="unified-card-header gradient-info">
        <h3 class="header-title">
          <el-icon><Clock /></el-icon>
          生成历史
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
          <template v-if="!compact">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索历史记录"
              class="search-input"
              clearable
              style="width: 250px; margin-right: 12px"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </template>
          <el-button :loading="loading" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新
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
        <el-empty description="暂无生成记录" :image-size="60" />
      </div>

      <!-- 紧凑模式列表 -->
      <div v-else class="compact-list-wrapper">
        <div v-loading="loading" class="compact-items">
          <div
            v-for="item in compactData"
            :key="item.id"
            class="compact-item"
            @click="handleView(item)"
          >
            <div class="compact-item-left">
              <el-tag size="small" class="compact-type-tag">
                {{ getContentTypeLabel(item.contentType) }}
              </el-tag>
              <span class="compact-item-title">{{ item.title }}</span>
            </div>
            <div class="compact-item-right">
              <el-tag :type="getScoreType(item.qualityScore)" size="small">
                {{ item.qualityScore }}分
              </el-tag>
              <span class="compact-item-time">{{
                formatDate(item.createdAt)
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
      <div class="filter-bar">
        <el-row :gutter="20">
          <el-col :span="6">
            <el-select
              v-model="filter.contentType"
              placeholder="内容类型"
              clearable
            >
              <el-option label="全部" value="" />
              <el-option
                v-for="type in contentTypes"
                :key="type.value"
                :label="type.label"
                :value="type.value"
              />
            </el-select>
          </el-col>
          <el-col :span="6">
            <el-select
              v-model="filter.platform"
              placeholder="目标平台"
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
            <el-button type="primary" @click="handleFilter">筛选</el-button>
            <el-button @click="handleResetFilter">重置</el-button>
          </el-col>
        </el-row>
      </div>

      <!-- 骨架屏加载态 -->
      <SkeletonTable
        v-if="loading && paginatedData.length === 0"
        :rows="5"
        :columns="7"
        show-header
        :column-widths="['20%', '30%', '10%', '10%', '8%', '8%', '14%']"
      />

      <el-table
        v-if="!loading && paginatedData.length > 0"
        :data="paginatedData"
        stripe
        class="history-table"
      >
        <el-table-column
          prop="title"
          label="标题"
          min-width="140"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span class="title-text">{{ row.title || "未命名内容" }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="content"
          label="内容预览"
          min-width="220"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <div class="content-preview-cell">
              {{ truncateText(row.content?.replace(/<[^>]*>/g, "") || "", 80) }}
            </div>
          </template>
        </el-table-column>
        <el-table-column
          prop="contentType"
          label="类型"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag size="small" class="type-tag">
              {{ getContentTypeLabel(row.contentType) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="platform"
          label="平台"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag size="small" type="success" class="platform-tag">
              {{ getPlatformLabel(row.platform) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="wordCount"
          label="字数"
          width="80"
          align="center"
        >
          <template #default="{ row }">
            <span class="word-count">{{ row.wordCount || 0 }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="qualityScore"
          label="质量"
          width="80"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getScoreType(row.qualityScore)"
              size="small"
              class="score-tag"
            >
              {{ row.qualityScore || 0 }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="createdAt"
          label="生成时间"
          width="160"
          align="center"
        >
          <template #default="{ row }">
            <div class="time-cell">
              <el-icon class="time-icon"><Clock /></el-icon>
              <span class="time-text">{{ formatDateTime(row.createdAt) }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-tooltip content="查看详情" placement="top">
                <el-button
                  class="action-btn action-btn--view"
                  circle
                  size="small"
                  @click="handleView(row)"
                >
                  <el-icon><View /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="编辑内容" placement="top">
                <el-button
                  class="action-btn action-btn--edit"
                  circle
                  size="small"
                  @click="handleEdit(row)"
                >
                  <el-icon><Edit /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="重新生成" placement="top">
                <el-button
                  class="action-btn action-btn--regenerate"
                  circle
                  size="small"
                  @click="handleRegenerate(row)"
                >
                  <el-icon><Refresh /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="删除" placement="top">
                <el-button
                  class="action-btn action-btn--delete"
                  circle
                  size="small"
                  @click="handleDelete(row)"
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
          v-model:current-page="pagination.currentPage"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="filteredData.length"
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
 * GenerationHistory - AI内容生成历史记录组件
 * 
 * 优化内容：
 * - 使用骨架屏替代 loading
 * - 添加表格行 Stagger 动画
 * - 为按钮添加涟漪效果
 *
 * @component
 * @example
 * <GenerationHistory
 *   :history-data="historyData"
 *   :loading="loading"
 *   @view="handleView"
 *   @edit="handleEdit"
 *   @delete="handleDelete"
 * />
 */
import { ref, computed, onMounted, nextTick, watch } from "vue";
import { useRouter } from "vue-router";
import {
  Clock,
  Search,
  Refresh,
  View,
  Edit,
  Delete,
  ArrowRight,
} from "@element-plus/icons-vue";
import { formatDate } from "@/utils";
// 导入优化组件和 Hooks
import SkeletonTable from '@/components/SkeletonTable.vue';
import { applyStaggerAnimation } from '@/composables/useStaggerAnimation';
import { useRipple } from '@/composables/useRipple';

/**
 * 格式化完整日期时间 (YYYY-MM-DD HH:mm)
 */
const formatDateTime = (dateStr) => {
  if (!dateStr) return "-";
  const date = new Date(dateStr);
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  return `${year}-${month}-${day} ${hours}:${minutes}`;
};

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
  /** 内容类型选项 */
  contentTypes: {
    type: Array,
    default: () => [],
  },
  /** 平台选项 */
  platforms: {
    type: Array,
    default: () => [],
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
    default: "/ai-generation",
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
  /** 刷新历史记录 */
  refresh: () => true,
  /** 查看内容 */
  view: (content) => true,
  /** 编辑内容 */
  edit: (content) => true,
  /** 重新生成 */
  regenerate: (content) => true,
  /** 删除内容 */
  delete: (content) => true,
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

// 搜索关键词
const searchKeyword = ref("");

// 筛选条件
const filter = ref({
  contentType: "",
  platform: "",
  dateRange: null,
});

// 分页
const pagination = ref({
  currentPage: 1,
  pageSize: 10,
});

// 过滤后的数据
const filteredData = computed(() => {
  let filtered = props.historyData;

  // 搜索过滤
  if (searchKeyword.value) {
    filtered = filtered.filter(
      (item) =>
        item.title?.includes(searchKeyword.value) ||
        item.content?.includes(searchKeyword.value),
    );
  }

  // 内容类型过滤
  if (filter.value.contentType) {
    filtered = filtered.filter(
      (item) => item.contentType === filter.value.contentType,
    );
  }

  // 平台过滤
  if (filter.value.platform) {
    filtered = filtered.filter(
      (item) => item.platform === filter.value.platform,
    );
  }

  // 日期范围过滤
  if (filter.value.dateRange && filter.value.dateRange.length === 2) {
    const [startDate, endDate] = filter.value.dateRange;
    filtered = filtered.filter((item) => {
      const itemDate = item.createdAt?.split(" ")[0];
      return itemDate >= startDate && itemDate <= endDate;
    });
  }

  return filtered;
});

// 分页后的数据
const paginatedData = computed(() => {
  const start = (pagination.value.currentPage - 1) * pagination.value.pageSize;
  const end = start + pagination.value.pageSize;
  return filteredData.value.slice(start, end);
});

/**
 * 处理刷新
 */
const handleRefresh = () => {
  emit("refresh");
};

/**
 * 处理筛选
 */
const handleFilter = () => {
  pagination.value.currentPage = 1;
};

/**
 * 处理重置筛选
 */
const handleResetFilter = () => {
  filter.value.contentType = "";
  filter.value.platform = "";
  filter.value.dateRange = null;
  searchKeyword.value = "";
  pagination.value.currentPage = 1;
};

/**
 * 处理查看
 */
const handleView = (content) => {
  emit("view", content);
};

/**
 * 处理编辑
 */
const handleEdit = (content) => {
  emit("edit", content);
};

/**
 * 处理重新生成
 */
const handleRegenerate = (content) => {
  emit("regenerate", content);
};

/**
 * 处理删除
 */
const handleDelete = (content) => {
  emit("delete", content);
};

/**
 * 处理分页大小变化
 */
const handleSizeChange = () => {
  pagination.value.currentPage = 1;
};

/**
 * 处理当前页变化
 */
const handleCurrentChange = () => {
  // 页码已通过 v-model 更新
};

/**
 * 截断文本
 */
const truncateText = (text, maxLength) => {
  if (!text) return "";
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + "...";
};

/**
 * 获取内容类型标签
 */
const getContentTypeLabel = (value) => {
  const type = props.contentTypes.find((t) => t.value === value);
  return type ? type.label : value;
};

/**
 * 获取平台标签
 */
const getPlatformLabel = (value) => {
  const platform = props.platforms.find((p) => p.value === value);
  return platform ? platform.label : value;
};

/**
 * 获取评分类型
 */
const getScoreType = (score) => {
  if (score >= 90) return "success";
  if (score >= 70) return "warning";
  return "danger";
};

// ==================== 交互动效优化 ====================

// 使用涟漪效果
const { addRipple } = useRipple();

/**
 * 应用 Stagger 动画到表格行
 */
const applyTableStaggerAnimation = () => {
  nextTick(() => {
    if (paginatedData.value.length > 0 && !props.compact) {
      // 为表格行添加错峰动画
      applyStaggerAnimation('.history-table .el-table__row', {
        type: 'fade',
        delay: 0.03,
        maxItems: 15,
      });
    }
  });
};

/**
 * 为按钮添加涟漪效果
 */
const applyRippleEffects = () => {
  nextTick(() => {
    // 为所有按钮添加涟漪效果
    const buttons = document.querySelectorAll('.modern-card-compact .el-button');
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
  applyTableStaggerAnimation();
  applyRippleEffects();
});

// 监听数据变化，重新应用动画
watch(
  () => paginatedData.value,
  () => {
    applyTableStaggerAnimation();
  },
  { deep: false }
);

</script>

<style scoped>
.filter-bar {
  margin-bottom: 20px;
  padding: 16px 20px;
  background: var(--el-fill-color-lighter);
  border-radius: 12px;
  border: 1px solid var(--el-border-color-lighter);
}

.filter-bar :deep(.el-select),
.filter-bar :deep(.el-date-editor) {
  width: 100%;
}

.search-input {
  width: 250px;
  margin-right: 12px;
}

/* 表格整体样式 */
.history-table {
  border-radius: 12px;
  overflow: hidden;
}

:deep(.history-table) {
  --el-table-border-color: var(--el-border-color-lighter);
}

:deep(.history-table .el-table__header-wrapper) {
  border-radius: 12px 12px 0 0;
}

:deep(.history-table th.el-table__cell) {
  background: linear-gradient(
    135deg,
    var(--el-fill-color-light) 0%,
    var(--el-fill-color) 100%
  );
  font-weight: 600;
  font-size: 14px;
  color: var(--el-text-color-primary);
  padding: 14px 12px;
  border-bottom: 2px solid var(--el-border-color-light);
}

:deep(.history-table td.el-table__cell) {
  padding: 16px 12px;
}

:deep(.history-table .el-table__row) {
  transition: all 0.2s ease;
}

:deep(.history-table .el-table__row:hover > td) {
  background: var(--el-fill-color-lighter) !important;
}

/* 标题列 */
.title-text {
  font-weight: 500;
  color: var(--el-text-color-primary);
  font-size: 14px;
}

/* 内容预览 */
.content-preview-cell {
  line-height: 1.6;
  color: var(--el-text-color-regular);
  font-size: 13px;
}

/* 标签样式统一 */
.type-tag,
.platform-tag,
.score-tag {
  border-radius: 6px;
  font-weight: 500;
}

/* 字数显示 */
.word-count {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

/* 时间单元格 - 单行显示 */
.time-cell {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  white-space: nowrap;
}

.time-icon {
  font-size: 14px;
  color: var(--el-color-primary);
  flex-shrink: 0;
}

.time-text {
  font-size: 13px;
  color: var(--el-text-color-regular);
  font-family: "SF Mono", "Monaco", "Inconsolata", monospace;
}

/* 操作按钮 - 圆形图标按钮 */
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

/* 查看按钮 - 蓝色 */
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

/* 编辑按钮 - 绿色 */
.action-btn--edit {
  background: rgba(103, 194, 58, 0.1);
  color: var(--el-color-success);
}

.action-btn--edit:hover {
  background: var(--el-color-success);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(103, 194, 58, 0.35);
}

/* 重新生成按钮 - 橙色 */
.action-btn--regenerate {
  background: rgba(230, 162, 60, 0.1);
  color: var(--el-color-warning);
}

.action-btn--regenerate:hover {
  background: var(--el-color-warning);
  color: #fff;
  transform: scale(1.1);
  box-shadow: 0 4px 12px rgba(230, 162, 60, 0.35);
}

/* 删除按钮 - 红色 */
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

.pagination-wrapper {
  margin-top: 24px;
  padding-top: 16px;
  display: flex;
  justify-content: center;
  border-top: 1px solid var(--el-border-color-lighter);
}

/* 紧凑模式样式 */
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
  border-radius: 10px;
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
}

.compact-item-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  min-width: 0;
}

.compact-type-tag {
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

/* 暗色主题适配 */
.dark .filter-bar {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.08);
}

.dark :deep(.history-table th.el-table__cell) {
  background: linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.05) 0%,
    rgba(255, 255, 255, 0.02) 100%
  );
}

.dark .time-cell {
  background: rgba(255, 255, 255, 0.05);
}

.dark .action-btn--view {
  background: rgba(64, 158, 255, 0.15);
}

.dark .action-btn--edit {
  background: rgba(103, 194, 58, 0.15);
}

.dark .action-btn--regenerate {
  background: rgba(230, 162, 60, 0.15);
}

.dark .action-btn--delete {
  background: rgba(245, 108, 108, 0.15);
}

/* 响应式 */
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

  .action-buttons {
    gap: 6px;
  }

  .action-btn {
    width: 28px;
    height: 28px;
  }
}
</style>
