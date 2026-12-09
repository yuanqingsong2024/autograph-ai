<template>
  <div class="content-filters">
    <div class="filters-row">
      <!-- 类型筛选（A-G8：补常驻标签，不再只靠 placeholder） -->
      <div class="filter-field">
        <span class="filter-label">内容类型</span>
        <el-select
          v-model="localFilters.type"
          placeholder="全部类型"
          clearable
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option label="全部" value="all" />
          <el-option label="采集数据" value="collected" />
          <el-option label="生成内容" value="generated" />
          <el-option label="已发布" value="published" />
        </el-select>
      </div>

      <!-- 平台筛选（A-G8：补常驻标签） -->
      <div class="filter-field">
        <span class="filter-label">平台</span>
        <el-select
          v-model="localFilters.platform"
          placeholder="全部平台"
          clearable
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option label="全部平台" value="" />
          <el-option label="微博" value="weibo" />
          <el-option label="知乎" value="zhihu" />
          <el-option label="抖音" value="douyin" />
        </el-select>
      </div>

      <!-- 日期范围（A-G8：补起止标签，原先只有「至」无起止说明） -->
      <div class="filter-field">
        <span class="filter-label">日期范围</span>
        <el-date-picker
          v-model="localFilters.dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          class="filter-date"
          @change="handleFilterChange"
        />
      </div>

      <!-- 搜索框 -->
      <el-input
        v-model="localFilters.search"
        placeholder="搜索标题、内容、标签..."
        clearable
        class="filter-search"
        @input="handleSearchInput"
        @clear="handleFilterChange"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>

      <!-- 重置按钮 -->
      <el-button @click="handleReset">
        <el-icon><RefreshRight /></el-icon>
        重置
      </el-button>
    </div>
  </div>
</template>

<script setup>
/**
 * ContentFilters - 内容筛选器组件
 * 支持类型、平台、日期范围和搜索筛选
 *
 * @component
 */
import { ref, watch } from "vue";
import { Search, RefreshRight } from "@element-plus/icons-vue";
import { useDebounceFn } from "@vueuse/core";

const props = defineProps({
  filters: {
    type: Object,
    default: () => ({
      type: "all",
      platform: "",
      dateRange: null,
      search: "",
    }),
  },
});

const emit = defineEmits(["update:filters", "filter-change"]);

// 本地筛选状态
const localFilters = ref({ ...props.filters });

// 监听外部筛选变化
watch(
  () => props.filters,
  (newFilters) => {
    localFilters.value = { ...newFilters };
  },
  { deep: true },
);

/**
 * 处理筛选变化
 */
const handleFilterChange = () => {
  emit("update:filters", { ...localFilters.value });
  emit("filter-change", { ...localFilters.value });
};

/**
 * 处理搜索输入（防抖）
 */
const handleSearchInput = useDebounceFn(() => {
  handleFilterChange();
}, 300);

/**
 * 重置筛选
 */
const handleReset = () => {
  localFilters.value = {
    type: "all",
    platform: "",
    dateRange: null,
    search: "",
  };
  handleFilterChange();
};
</script>

<style lang="scss" scoped>
.content-filters {
  background: var(--el-bg-color);
  border-radius: 8px;
  padding: 16px;

  .dark & {
    background: rgba(31, 41, 55, 0.6);
  }
}

.filters-row {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

.filter-select {
  width: 140px;
}

/* A-G8：筛选字段带常驻标签的布局 */
.filter-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.filter-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.4;
}

.filter-date {
  width: 260px;
}

.filter-search {
  flex: 1;
  min-width: 200px;
}

/* 响应式 */
@media (max-width: 768px) {
  .filters-row {
    flex-direction: column;
    align-items: stretch;
  }

  .filter-select,
  .filter-date,
  .filter-search {
    width: 100%;
  }
}
</style>
