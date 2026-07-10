<template>
  <div class="skeleton-table" :class="{ animated }">
    <div v-if="showHeader" class="skeleton-table-header">
      <div
        v-for="col in columns"
        :key="col"
        class="skeleton-header-cell shimmer"
        :style="{ width: getColumnWidth(col) }"
      ></div>
    </div>
    <div class="skeleton-table-body">
      <div
        v-for="row in rows"
        :key="row"
        class="skeleton-table-row"
      >
        <div
          v-for="col in columns"
          :key="col"
          class="skeleton-body-cell shimmer"
          :style="{ width: getColumnWidth(col) }"
        ></div>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * SkeletonTable - 骨架屏表格组件
 * 
 * 用于表格数据加载时的占位显示
 * 
 * @component
 * @example
 * <SkeletonTable :rows="5" :columns="4" />
 */

const props = defineProps({
  // 表格行数
  rows: {
    type: Number,
    default: 5,
  },
  // 表格列数
  columns: {
    type: Number,
    default: 4,
  },
  // 是否显示表头
  showHeader: {
    type: Boolean,
    default: true,
  },
  // 是否启用动画
  animated: {
    type: Boolean,
    default: true,
  },
  // 列宽配置（数组，例如 ['20%', '30%', '25%', '25%']）
  columnWidths: {
    type: Array,
    default: null,
  },
})

// 获取列宽
const getColumnWidth = (colIndex) => {
  if (props.columnWidths && props.columnWidths[colIndex - 1]) {
    return props.columnWidths[colIndex - 1]
  }
  return `${100 / props.columns}%`
}
</script>

<style lang="scss" scoped>
.skeleton-table {
  width: 100%;
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--el-border-radius-base);
  overflow: hidden;
  background: var(--el-bg-color);
}

/* 表头 */
.skeleton-table-header {
  display: flex;
  padding: 12px;
  background: var(--el-fill-color-lighter);
  border-bottom: 1px solid var(--el-border-color-light);
  gap: 12px;
}

.skeleton-header-cell {
  height: 20px;
  border-radius: 4px;
}

/* 表体 */
.skeleton-table-body {
  display: flex;
  flex-direction: column;
}

.skeleton-table-row {
  display: flex;
  padding: 12px;
  gap: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  
  &:last-child {
    border-bottom: none;
  }
}

.skeleton-body-cell {
  height: 16px;
  border-radius: 4px;
}

/* 非动画模式 */
.skeleton-table:not(.animated) .shimmer {
  animation: none;
  background: var(--el-fill-color-light);
}
</style>
