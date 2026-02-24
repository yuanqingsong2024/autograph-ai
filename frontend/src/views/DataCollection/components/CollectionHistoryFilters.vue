/** * CollectionHistoryFilters - 采集历史筛选器组件 * *
提取自CollectionHistory的筛选功能，职责单一 * * @component * @example *
<CollectionHistoryFilters
  *
  v-model="filters"
  *
  :available-platforms="platforms"
  *
  :loading="loading"
  *
  @filter-change="handleFilterChange"
  *
  @refresh="handleRefresh"
  *
/>
*/

<template>
  <div class="filters-enhanced">
    <el-row :gutter="12">
      <!-- 平台筛选器 -->
      <el-col :xs="24" :sm="12" :md="6" :lg="5">
        <el-select
          v-model="localFilters.platform"
          placeholder="选择平台"
          clearable
          filterable
          @change="handleInstantFilter"
        >
          <el-option label="全部平台" value="">
            <span class="filter-option">
              <el-icon><Grid /></el-icon>
              <span>全部平台</span>
            </span>
          </el-option>
          <el-option
            v-for="platform in availablePlatforms"
            :key="platform.value"
            :label="platform.label"
            :value="platform.value"
          >
            <span class="filter-option">
              <span class="platform-icon" :style="{ color: platform.color }"
                >●</span
              >
              <span>{{ platform.label }}</span>
              <el-tag
                v-if="platform.badge"
                :type="platform.badgeType"
                size="small"
                class="platform-badge"
              >
                {{ platform.badge }}
              </el-tag>
            </span>
          </el-option>
        </el-select>
      </el-col>

      <!-- 状态筛选器 -->
      <el-col :xs="24" :sm="12" :md="6" :lg="4">
        <el-select
          v-model="localFilters.status"
          placeholder="选择状态"
          clearable
          @change="handleInstantFilter"
        >
          <el-option label="全部状态" value="">
            <span class="filter-option">
              <el-icon><Filter /></el-icon>
              <span>全部状态</span>
            </span>
          </el-option>
          <el-option label="成功" value="success">
            <span class="filter-option">
              <el-icon class="status-icon success"><CircleCheck /></el-icon>
              <span>成功</span>
            </span>
          </el-option>
          <el-option label="失败" value="failed">
            <span class="filter-option">
              <el-icon class="status-icon failed"><CircleClose /></el-icon>
              <span>失败</span>
            </span>
          </el-option>
          <el-option label="进行中" value="running">
            <span class="filter-option">
              <el-icon class="status-icon running"><Loading /></el-icon>
              <span>进行中</span>
            </span>
          </el-option>
        </el-select>
      </el-col>

      <!-- 日期范围选择 -->
      <el-col :xs="24" :sm="24" :md="12" :lg="8">
        <el-date-picker
          v-model="localFilters.dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          style="width: 100%"
          :shortcuts="dateShortcuts"
          @change="handleInstantFilter"
        />
      </el-col>

      <!-- 搜索框 -->
      <el-col :xs="24" :sm="24" :md="12" :lg="7">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索标题、作者、URL..."
          clearable
          @input="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </el-col>

      <!-- 操作按钮 -->
      <el-col :xs="24" :sm="24" :md="24" :lg="auto">
        <div class="filter-actions">
          <el-button :loading="loading" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
          <el-button @click="handleResetFilters">
            <el-icon><Delete /></el-icon>
            重置
          </el-button>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, watch } from "vue";
import {
  Grid,
  Filter,
  CircleCheck,
  CircleClose,
  Loading,
  Search,
  Refresh,
  Delete,
} from "@element-plus/icons-vue";

const props = defineProps({
  modelValue: {
    type: Object,
    required: true,
  },
  availablePlatforms: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits({
  "update:modelValue": (value) => true,
  "filter-change": (filters) => true,
  search: (keyword) => true,
  refresh: () => true,
});

const searchKeyword = ref("");

const localFilters = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});

const dateShortcuts = [
  {
    text: "最近一周",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 7);
      return [start, end];
    },
  },
  {
    text: "最近一个月",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 30);
      return [start, end];
    },
  },
  {
    text: "最近三个月",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 90);
      return [start, end];
    },
  },
];

const handleInstantFilter = () => {
  emit("filter-change", localFilters.value);
};

const handleSearch = () => {
  emit("search", searchKeyword.value);
};

const handleRefresh = () => {
  emit("refresh");
};

const handleResetFilters = () => {
  localFilters.value = {
    platform: "",
    status: "",
    dateRange: null,
  };
  searchKeyword.value = "";
  emit("filter-change", localFilters.value);
};
</script>

<style scoped>
.filters-enhanced {
  padding: 12px 0;
  margin-bottom: 0;
  border-bottom: 1px solid var(--el-border-color);
}

.filter-option {
  display: flex;
  align-items: center;
  gap: 6px;
}

.platform-icon {
  font-size: 12px;
  font-weight: bold;
}

.platform-badge {
  margin-left: auto;
}

.status-icon {
  font-size: 14px;
}

.status-icon.success {
  color: var(--el-color-success);
}

.status-icon.failed {
  color: var(--el-color-danger);
}

.status-icon.running {
  color: var(--el-color-warning);
}

.filter-actions {
  display: flex;
  gap: 6px;
}

@media (max-width: 768px) {
  .filter-actions {
    width: 100%;
  }

  .filter-actions :deep(.el-button) {
    flex: 1;
  }
}
</style>
