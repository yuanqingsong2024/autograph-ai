/** * CollectionHistoryTable - 采集历史数据表格组件 * *
提取自CollectionHistory的表格显示功能，职责单一 * * @component * @example *
<CollectionHistoryTable
  *
  :data="collectionData"
  *
  :loading="loading"
  *
  :total="total"
  *
  :pagination="pagination"
  *
  @view="handleView"
  *
  @delete="handleDelete"
  *
  @batch-delete="handleBatchDelete"
  *
  @page-change="handlePageChange"
  *
  @selection-change="handleSelectionChange"
  *
>
 *   <template #image="{ row }">
 *     <slot name="image" :row="row" />
 *   </template>
 * </CollectionHistoryTable>
*/

<template>
  <div class="collection-history-table">
    <!-- 批量操作栏 -->
    <div v-if="selectedRows.length > 0" class="batch-actions-bar">
      <span class="selection-info"> 已选择 {{ selectedRows.length }} 项 </span>
      <div class="batch-buttons">
        <el-button type="primary" size="small" @click="handleBatchExport">
          <el-icon><Download /></el-icon>
          导出
        </el-button>
        <el-button type="danger" size="small" @click="handleBatchDeleteConfirm">
          <el-icon><Delete /></el-icon>
          删除
        </el-button>
        <el-button size="small" @click="handleClearSelection">
          <el-icon><Close /></el-icon>
          取消选择
        </el-button>
      </div>
    </div>

    <!-- 数据表格 -->
    <el-table
      ref="tableRef"
      :data="data"
      :loading="loading"
      stripe
      highlight-current-row
      class="collection-table"
      @selection-change="handleSelectionChange"
      @row-click="handleRowClick"
    >
      <!-- 选择列 -->
      <el-table-column type="selection" width="50" />

      <!-- 序号列 -->
      <el-table-column type="index" label="序号" width="60" />

      <!-- 平台列 -->
      <el-table-column prop="source" label="平台" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="getPlatformTagType(row.source)">
            {{ getPlatformLabel(row.source) }}
          </el-tag>
        </template>
      </el-table-column>

      <!-- 标题列 -->
      <el-table-column
        prop="title"
        label="标题"
        min-width="200"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          <div class="title-cell">
            <span class="title-text">{{ row.title }}</span>
            <el-tag
              v-if="row.featured_image"
              type="success"
              size="small"
              class="image-tag"
            >
              有图
            </el-tag>
          </div>
        </template>
      </el-table-column>

      <!-- 作者列 -->
      <el-table-column
        prop="author"
        label="作者"
        width="120"
        show-overflow-tooltip
      />

      <!-- 采集时间列 -->
      <el-table-column
        prop="created_at"
        label="采集时间"
        width="160"
        align="center"
      >
        <template #default="{ row }">
          {{ formatDate(row.created_at) }}
        </template>
      </el-table-column>

      <!-- 图片列 -->
      <el-table-column label="图片" width="100" align="center">
        <template #default="{ row }">
          <slot name="image" :row="row" />
        </template>
      </el-table-column>

      <!-- 操作列 -->
      <el-table-column label="操作" width="150" align="center" fixed="right">
        <template #default="{ row }">
          <div class="action-buttons">
            <el-button
              link
              type="primary"
              size="small"
              @click.stop="handleView(row)"
            >
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button
              link
              type="danger"
              size="small"
              @click.stop="handleDeleteConfirm(row)"
            >
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-wrapper">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @current-change="handlePageChange"
        @size-change="handlePageSizeChange"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Download, Delete, Close, View } from "@element-plus/icons-vue";

const props = defineProps({
  data: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
  total: {
    type: Number,
    default: 0,
  },
  pagination: {
    type: Object,
    required: true,
  },
});

const emit = defineEmits({
  view: (row) => true,
  delete: (row) => true,
  "batch-delete": (ids) => true,
  "page-change": (page) => true,
  "selection-change": (rows) => true,
});

const tableRef = ref();
const selectedRows = ref([]);

const currentPage = computed({
  get: () => props.pagination.currentPage,
  set: (value) =>
    emit("page-change", { ...props.pagination, currentPage: value }),
});

const pageSize = computed({
  get: () => props.pagination.pageSize,
  set: (value) => emit("page-change", { ...props.pagination, pageSize: value }),
});

const getPlatformLabel = (platform) => {
  const labelMap = {
    weibo: "微博",
    zhihu: "知乎",
    baidu: "百度",
    toutiao: "今日头条",
    douyin: "抖音",
    xiaohongshu: "小红书",
    bilibili: "B站",
    kuaishou: "快手",
  };
  return labelMap[platform] || platform;
};

/**
 * 获取平台标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 */
const getPlatformTagType = (platform) => {
  const typeMap = {
    weibo: "danger",
    zhihu: "info",
    baidu: "info",
    toutiao: "warning",
    douyin: "success",
    xiaohongshu: "danger",
    bilibili: "info",
    kuaishou: "warning",
  };
  return typeMap[platform] || "info";
};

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

const handleSelectionChange = (rows) => {
  selectedRows.value = rows;
  emit("selection-change", rows);
};

const handleView = (row) => {
  emit("view", row);
};

const handleDeleteConfirm = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除数据 "${row.title}" 吗？`,
      "删除确认",
      {
        confirmButtonText: "确定",
        cancelButtonText: "取消",
        type: "warning",
      },
    );
    emit("delete", row);
  } catch {
    // 用户取消
  }
};

const handleBatchDeleteConfirm = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedRows.value.length} 项数据吗？`,
      "批量删除确认",
      {
        confirmButtonText: "确定",
        cancelButtonText: "取消",
        type: "warning",
      },
    );
    const ids = selectedRows.value.map((row) => row.id);
    emit("batch-delete", ids);
  } catch {
    // 用户取消
  }
};

const handleBatchExport = () => {
  ElMessage.info("导出功能开发中...");
};

const handleClearSelection = () => {
  tableRef.value.clearSelection();
};

const handleRowClick = (row) => {
  // 点击行时可以选中
};

const handlePageChange = (page) => {
  emit("page-change", { ...props.pagination, currentPage: page });
};

const handlePageSizeChange = (size) => {
  emit("page-change", { ...props.pagination, pageSize: size, currentPage: 1 });
};
</script>

<style scoped>
.collection-history-table {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.batch-actions-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
  border-left: 4px solid var(--el-color-primary);
  animation: slideDown 0.3s ease;
}

@keyframes slideDown {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.selection-info {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.batch-buttons {
  display: flex;
  gap: 8px;
}

.collection-table {
  border-radius: 6px;
  overflow: hidden;
}

.title-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.title-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.image-tag {
  flex-shrink: 0;
}

.action-buttons {
  display: flex;
  gap: 4px;
  justify-content: center;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  padding: 12px 0;
}

.dark .batch-actions-bar {
  background: rgba(255, 255, 255, 0.05);
}
</style>
