<template>
  <el-card class="collection-history modern-card" shadow="hover">
    <template #header>
      <div class="card-header-enhanced">
        <div class="header-left">
          <div class="header-icon">
            <el-icon><List /></el-icon>
          </div>
          <div class="header-info">
            <h3 class="header-title">采集历史</h3>
            <p class="header-subtitle">共 {{ total }} 条记录</p>
          </div>
        </div>
        <div class="header-actions">
          <el-button :loading="loading" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新数据
          </el-button>
        </div>
      </div>
    </template>

    <!-- 筛选器 -->
    <div class="filters-enhanced">
      <el-row :gutter="16">
        <el-col :span="5">
          <el-select
            v-model="localFilters.platform"
            placeholder="选择平台"
            clearable
            @change="handleFilterChange"
          >
            <el-option label="全部平台" value="" />
            <el-option
              v-for="platform in availablePlatforms"
              :key="platform.value"
              :label="platform.label"
              :value="platform.value"
            />
          </el-select>
        </el-col>

        <el-col :span="5">
          <el-select
            v-model="localFilters.status"
            placeholder="选择状态"
            clearable
            @change="handleFilterChange"
          >
            <el-option label="全部状态" value="" />
            <el-option label="成功" value="success" />
            <el-option label="失败" value="failed" />
            <el-option label="进行中" value="running" />
          </el-select>
        </el-col>

        <el-col :span="10">
          <el-date-picker
            v-model="localFilters.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 100%"
            @change="handleFilterChange"
          />
        </el-col>

        <el-col :span="4">
          <el-button
            type="primary"
            :loading="loading"
            style="width: 100%"
            @click="handleSearch"
          >
            <el-icon><Search /></el-icon>
            查询
          </el-button>
        </el-col>
      </el-row>
    </div>

    <!-- 操作按钮区域 -->
    <div class="table-actions-enhanced">
      <div class="actions-left">
        <el-button
          type="danger"
          :disabled="selectedItems.length === 0"
          :loading="loading"
          @click="handleBatchDelete"
        >
          <el-icon><Delete /></el-icon>
          批量删除
          <span v-if="selectedItems.length > 0"
            >({{ selectedItems.length }})</span
          >
        </el-button>
      </div>
      <div class="actions-right">
        <span class="result-count">
          显示 {{ data.length }} / {{ total }} 条
        </span>
      </div>
    </div>

    <!-- 数据表格 -->
    <el-table
      v-loading="loading"
      :data="data"
      stripe
      style="width: 100%"
      :table-layout="'auto'"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="55" />

      <el-table-column prop="source" label="平台" width="70">
        <template #default="{ row }">
          <el-tag :type="getPlatformTagType(row.source)" size="small">
            {{ getPlatformLabel(row.source) }}
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column
        prop="title"
        label="标题"
        :min-width="120"
        show-overflow-tooltip
      />

      <el-table-column label="图片" width="80" align="center">
        <template #default="{ row }">
          <slot name="image" :row="row">
            <span v-if="hasImage(row)">📷</span>
            <span v-else>-</span>
          </slot>
        </template>
      </el-table-column>

      <el-table-column
        prop="content"
        label="内容预览"
        :min-width="180"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          <div class="content-preview">
            <div class="content-text">
              {{ getContentPreview(row.content) }}
            </div>
          </div>
        </template>
      </el-table-column>

      <el-table-column label="采集信息" width="160" align="center">
        <template #default="{ row }">
          <div class="collection-info-enhanced">
            <div class="info-row">
              <el-tag
                v-if="row.strategy"
                size="small"
                type="info"
                class="info-tag"
              >
                <el-icon><Operation /></el-icon>
                {{ getStrategyLabel(row.strategy) }}
              </el-tag>
              <el-tag
                v-if="row.ai_optimized"
                size="small"
                type="success"
                class="info-tag ai-tag"
              >
                <el-icon><MagicStick /></el-icon>
                AI优化
              </el-tag>
            </div>
            <div v-if="row.cost" class="cost-info-enhanced">
              <el-icon class="cost-icon"><Coin /></el-icon>
              <span class="cost-value">¥{{ row.cost.toFixed(4) }}</span>
            </div>
          </div>
        </template>
      </el-table-column>

      <el-table-column label="关键词" width="140" show-overflow-tooltip>
        <template #default="{ row }">
          <div
            v-if="row.keywords && row.keywords.length > 0"
            class="keywords-list-enhanced"
          >
            <el-tag
              v-for="keyword in row.keywords.slice(0, 3)"
              :key="`${row.id}-${keyword}`"
              size="small"
              effect="plain"
              class="keyword-tag-enhanced"
            >
              {{ keyword }}
            </el-tag>
            <el-tooltip
              v-if="row.keywords.length > 3"
              :content="row.keywords.slice(3).join(', ')"
              placement="top"
            >
              <span class="more-keywords-enhanced">
                +{{ row.keywords.length - 3 }}
              </span>
            </el-tooltip>
          </div>
          <span v-else class="no-data">-</span>
        </template>
      </el-table-column>

      <el-table-column label="摘要" width="200" show-overflow-tooltip>
        <template #default="{ row }">
          <div v-if="row.summary" class="summary-preview">
            <el-icon class="summary-icon"><Document /></el-icon>
            <span class="summary-text">{{ row.summary }}</span>
          </div>
          <span v-else class="no-data">-</span>
        </template>
      </el-table-column>

      <el-table-column prop="status" label="状态" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="getStatusTagType(row.status)" size="small">
            {{ getStatusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column prop="created_at" label="生成时间" width="140">
        <template #default="{ row }">
          {{ formatDate(row.created_at) }}
        </template>
      </el-table-column>

      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <div class="action-buttons">
            <div class="button-row">
              <el-button
                type="primary"
                size="small"
                class="action-btn"
                @click="handleView(row)"
              >
                <el-icon><View /></el-icon>
                查看
              </el-button>
              <el-button
                type="danger"
                size="small"
                class="action-btn"
                @click="handleDelete(row)"
              >
                <el-icon><Delete /></el-icon>
                删除
              </el-button>
            </div>
          </div>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination">
      <el-pagination
        v-model:current-page="localPagination.currentPage"
        v-model:page-size="localPagination.pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>
  </el-card>
</template>

<script setup>
/**
 * CollectionHistory - 数据采集历史列表组件
 *
 * @component
 * @example
 * <CollectionHistory
 *   :data="collectionData"
 *   :loading="loading"
 *   :total="total"
 *   :filters="filters"
 *   :pagination="pagination"
 *   :available-platforms="platforms"
 *   @refresh="handleRefresh"
 *   @search="handleSearch"
 *   @view="handleView"
 *   @delete="handleDelete"
 *   @batch-delete="handleBatchDelete"
 *   @filter-change="handleFilterChange"
 *   @page-change="handlePageChange"
 * />
 */

import { ref, computed, watch } from "vue";
import {
  List,
  Refresh,
  Search,
  Delete,
  View,
  Operation,
  MagicStick,
  Coin,
  Document,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 数据列表 */
  data: {
    type: Array,
    default: () => [],
  },
  /** 加载状态 */
  loading: {
    type: Boolean,
    default: false,
  },
  /** 总记录数 */
  total: {
    type: Number,
    default: 0,
  },
  /** 筛选条件 */
  filters: {
    type: Object,
    default: () => ({}),
  },
  /** 分页信息 */
  pagination: {
    type: Object,
    default: () => ({
      currentPage: 1,
      pageSize: 20,
    }),
  },
  /** 可用平台列表 */
  availablePlatforms: {
    type: Array,
    default: () => [],
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 刷新数据 */
  refresh: () => true,
  /** 搜索 */
  search: () => true,
  /** 查看详情 */
  view: (row) => true,
  /** 删除 */
  delete: (row) => true,
  /** 批量删除 */
  "batch-delete": (ids) => true,
  /** 筛选条件变化 */
  "filter-change": (filters) => true,
  /** 分页变化 */
  "page-change": (pagination) => true,
});

// 选中的项
const selectedItems = ref([]);

// 本地筛选条件（使用computed实现双向绑定）
const localFilters = computed({
  get: () => props.filters,
  set: (value) => emit("filter-change", value),
});

// 本地分页信息
const localPagination = computed({
  get: () => props.pagination,
  set: (value) => emit("page-change", value),
});

/**
 * 获取平台标签类型
 */
const getPlatformTagType = (platform) => {
  const typeMap = {
    weibo: "danger",
    zhihu: "primary",
    baidu: "success",
    toutiao: "warning",
  };
  return typeMap[platform] || "info";
};

/**
 * 获取平台标签
 */
const getPlatformLabel = (platformValue) => {
  if (!platformValue) return "未知平台";

  const platform = props.availablePlatforms.find(
    (p) => p.value === platformValue,
  );
  if (platform) return platform.label;

  const labelMap = {
    weibo: "微博",
    zhihu: "知乎",
    baidu: "百度",
    toutiao: "今日头条",
    douyin: "抖音",
    xiaohongshu: "小红书",
  };

  return labelMap[platformValue] || platformValue || "未知平台";
};

/**
 * 获取状态标签类型
 */
const getStatusTagType = (status) => {
  const typeMap = {
    completed: "success",
    success: "success",
    failed: "danger",
    error: "danger",
    running: "warning",
    processing: "warning",
    pending: "info",
  };
  return typeMap[status] || "info";
};

/**
 * 获取状态标签
 */
const getStatusLabel = (status) => {
  const labelMap = {
    completed: "已完成",
    success: "成功",
    failed: "失败",
    error: "错误",
    running: "进行中",
    processing: "处理中",
    pending: "待处理",
  };
  return labelMap[status] || status;
};

/**
 * 获取采集策略标签
 */
const getStrategyLabel = (strategy) => {
  const labels = {
    auto: "自动",
    api_only: "API",
    ai_only: "AI",
    hybrid: "混合",
  };
  return labels[strategy] || strategy;
};

/**
 * 判断是否有图片
 */
const hasImage = (row) => {
  return (
    (row.featured_image && row.featured_image.url) ||
    (row.images && row.images.length > 0)
  );
};

/**
 * 获取内容预览
 */
const getContentPreview = (content) => {
  if (!content) return "暂无内容";
  return content.length > 20 ? content.substring(0, 20) + "..." : content;
};

/**
 * 格式化日期
 */
const formatDate = (dateString) => {
  if (!dateString) return "-";
  const date = new Date(dateString);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
};

/**
 * 处理选择变化
 */
const handleSelectionChange = (selection) => {
  selectedItems.value = selection;
};

/**
 * 处理刷新
 */
const handleRefresh = () => {
  emit("refresh");
};

/**
 * 处理搜索
 */
const handleSearch = () => {
  emit("search");
};

/**
 * 处理查看
 */
const handleView = (row) => {
  emit("view", row);
};

/**
 * 处理删除
 */
const handleDelete = (row) => {
  emit("delete", row);
};

/**
 * 处理批量删除
 */
const handleBatchDelete = () => {
  const ids = selectedItems.value.map((item) => item.id);
  emit("batch-delete", ids);
};

/**
 * 处理筛选条件变化
 */
const handleFilterChange = () => {
  emit("filter-change", localFilters.value);
};

/**
 * 处理页面大小变化
 */
const handleSizeChange = (size) => {
  const newPagination = { ...localPagination.value, pageSize: size };
  emit("page-change", newPagination);
};

/**
 * 处理当前页变化
 */
const handleCurrentChange = (page) => {
  const newPagination = { ...localPagination.value, currentPage: page };
  emit("page-change", newPagination);
};
</script>

<style scoped>
.collection-history {
  margin-top: 20px;
}

.filters-enhanced {
  margin-bottom: 16px;
}

.table-actions-enhanced {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.actions-left {
  display: flex;
  gap: 8px;
}

.result-count {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.content-preview {
  padding: 4px 0;
}

.content-text {
  line-height: 1.5;
}

.collection-info-enhanced {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: center;
}

.info-row {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  justify-content: center;
}

.info-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.cost-info-enhanced {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.cost-icon {
  color: var(--el-color-warning);
}

.cost-value {
  font-weight: 600;
}

.keywords-list-enhanced {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

.keyword-tag-enhanced {
  font-size: 12px;
}

.more-keywords-enhanced {
  font-size: 12px;
  color: var(--el-color-primary);
  cursor: pointer;
}

.summary-preview {
  display: flex;
  align-items: center;
  gap: 4px;
}

.summary-icon {
  color: var(--el-color-info);
}

.summary-text {
  flex: 1;
}

.no-data {
  color: var(--el-text-color-placeholder);
}

.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.button-row {
  display: flex;
  gap: 4px;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}
</style>
