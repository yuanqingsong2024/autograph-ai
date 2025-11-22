<template>
  <el-card class="modern-card-compact theme-orange" shadow="hover">
    <template #header>
      <div class="card-header-compact">
        <div class="header-left">
          <div class="header-icon">
            <el-icon><Clock /></el-icon>
          </div>
          <div>
            <div class="header-title">生成历史</div>
          </div>
          <el-tag v-if="historyData.length > 0" type="info" size="small">
            共 {{ historyData.length }} 条记录
          </el-tag>
        </div>
        <div class="header-actions">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索历史记录"
            class="search-input"
            clearable
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-button
            :loading="loading"
            type="primary"
            plain
            @click="handleRefresh"
          >
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </div>
    </template>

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
          <el-select v-model="filter.platform" placeholder="目标平台" clearable>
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

    <el-table
      v-loading="loading"
      :data="paginatedData"
      stripe
      :table-layout="'auto'"
    >
      <el-table-column
        prop="title"
        label="标题"
        :min-width="120"
        show-overflow-tooltip
      />
      <el-table-column
        prop="content"
        label="内容预览"
        :min-width="200"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          <div class="content-preview-cell">
            {{ truncateText(row.content?.replace(/<[^>]*>/g, "") || "", 100) }}
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="contentType" label="类型" width="90">
        <template #default="{ row }">
          <el-tag size="small">{{
            getContentTypeLabel(row.contentType)
          }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="platform" label="平台" width="90">
        <template #default="{ row }">
          <el-tag size="small" type="success">{{
            getPlatformLabel(row.platform)
          }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column
        prop="wordCount"
        label="字数"
        width="70"
        align="center"
      />
      <el-table-column
        prop="qualityScore"
        label="质量"
        width="70"
        align="center"
      >
        <template #default="{ row }">
          <el-tag :type="getScoreType(row.qualityScore)" size="small">
            {{ row.qualityScore }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="createdAt" label="生成时间" width="160">
        <template #default="{ row }">
          {{ formatDate(row.createdAt) }}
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
                type="success"
                size="small"
                class="action-btn"
                @click="handleEdit(row)"
              >
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
            </div>
            <div class="button-row">
              <el-button
                type="warning"
                size="small"
                class="action-btn"
                @click="handleRegenerate(row)"
              >
                <el-icon><Refresh /></el-icon>
                重新生成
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
  </el-card>
</template>

<script setup>
/**
 * GenerationHistory - AI内容生成历史记录组件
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
import { ref, computed } from "vue";
import {
  Clock,
  Search,
  Refresh,
  View,
  Edit,
  Delete,
} from "@element-plus/icons-vue";
import { formatDate } from "@/utils";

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
});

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
</script>

<style scoped>
.filter-bar {
  margin-bottom: 20px;
}

.filter-bar :deep(.el-select),
.filter-bar :deep(.el-date-editor) {
  width: 100%;
}

.search-input {
  width: 250px;
  margin-right: 12px;
}

.content-preview-cell {
  line-height: 1.5;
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

.action-btn {
  flex: 1;
  min-width: 0;
  padding: 4px 8px;
}

.action-btn :deep(.el-icon) {
  margin-right: 2px;
}

.pagination-wrapper {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}
</style>
