<template>
  <div class="content-table">
    <!-- 骨架屏加载态 -->
    <SkeletonTable
      v-if="loading"
      :rows="5"
      :columns="7"
      show-header
    />
    
    <el-table
      v-else
      :data="items"
      @selection-change="handleSelectionChange"
      @sort-change="handleSortChange"
      @row-contextmenu="handleRowContextMenu"
      row-class-name="table-row-stagger"
    >
      <el-table-column type="selection" width="50" />

      <el-table-column
        prop="title"
        label="标题"
        min-width="200"
        sortable="custom"
      >
        <template #default="{ row }">
          <div class="title-cell" @click="handleItemClick(row)">
            <span class="title-text">{{ row.title }}</span>
          </div>
        </template>
      </el-table-column>

      <el-table-column prop="type" label="类型" width="100" sortable="custom">
        <template #default="{ row }">
          <el-tag :type="getTypeTagType(row.type)" size="small">
            {{ getTypeLabel(row.type) }}
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column prop="platform" label="平台" width="100">
        <template #default="{ row }">
          {{ getPlatformLabel(row.platform) || "-" }}
        </template>
      </el-table-column>

      <el-table-column prop="source" label="来源" width="120">
        <template #default="{ row }">
          {{ row.source || "-" }}
        </template>
      </el-table-column>

      <el-table-column
        prop="createdAt"
        label="创建时间"
        width="160"
        sortable="custom"
      >
        <template #default="{ row }">
          {{ formatDate(row.createdAt) }}
        </template>
      </el-table-column>

      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusTagType(row.status)" size="small">
            {{ getStatusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-dropdown
            trigger="click"
            @command="(cmd) => handleAction(cmd, row)"
          >
            <el-button type="primary" link>
              操作
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">编辑</el-dropdown-item>
                <el-dropdown-item
                  v-if="row.type === 'collected'"
                  command="generate"
                >
                  生成内容
                </el-dropdown-item>
                <el-dropdown-item
                  v-if="row.type === 'generated'"
                  command="publish"
                >
                  发布
                </el-dropdown-item>
                <el-dropdown-item command="delete" divided
                  >删除</el-dropdown-item
                >
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
/**
 * ContentTable - 内容表格视图组件
 * 以表格形式展示内容列表，支持排序
 * 
 * 优化内容：
 * - 使用骨架屏替代 loading 属性
 * - 添加表格行的 Stagger 动画
 *
 * @component
 */
import { onMounted, nextTick, toRef } from 'vue'
import { ArrowDown } from "@element-plus/icons-vue"
import SkeletonTable from '@/components/SkeletonTable.vue'
import { applyStaggerAnimation } from '@/composables/useStaggerAnimation'

const props = defineProps({
  items: {
    type: Array,
    default: () => [],
  },
  selectedIds: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits([
  "select",
  "sort-change",
  "item-click",
  "item-action",
  "contextmenu",
])

// 应用 Stagger 动画到表格行
onMounted(() => {
  nextTick(() => {
    // 当数据加载完成后，为表格行添加动画
    if (props.items.length > 0) {
      applyStaggerAnimation('.el-table__row', {
        type: 'fade',
        delay: 0.03,
        maxItems: 15,
      })
    }
  })
})

/**
 * 获取类型标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 */
const getTypeTagType = (type) => {
  const types = {
    collected: "info",
    generated: "success",
    published: "warning",
  };
  return types[type] || "info";
};

/**
 * 获取类型标签
 */
const getTypeLabel = (type) => {
  const labels = {
    collected: "采集",
    generated: "生成",
    published: "已发布",
  };
  return labels[type] || type;
};

/**
 * 获取平台标签
 */
const getPlatformLabel = (platform) => {
  const labels = {
    weibo: "微博",
    zhihu: "知乎",
    douyin: "抖音",
  };
  return labels[platform] || platform;
};

/**
 * 获取状态标签类型
 */
const getStatusTagType = (status) => {
  const types = {
    active: "success",
    draft: "info",
    archived: "warning",
  };
  return types[status] || "info";
};

/**
 * 获取状态标签
 */
const getStatusLabel = (status) => {
  const labels = {
    active: "正常",
    draft: "草稿",
    archived: "已归档",
  };
  return labels[status] || status || "正常";
};

/**
 * 格式化日期
 */
const formatDate = (date) => {
  if (!date) return "-";
  const d = new Date(date);
  return d.toLocaleString("zh-CN", {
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
  emit(
    "select",
    selection.map((item) => item.selectionKey),
  );
};

/**
 * 处理排序变化
 */
const handleSortChange = ({ prop, order }) => {
  emit("sort-change", { prop, order });
};

/**
 * 处理内容项点击
 */
const handleItemClick = (item) => {
  emit("item-click", item);
};

/**
 * 处理操作
 */
const handleAction = (action, item) => {
  emit("item-action", action, item);
};

/**
 * 处理行右键菜单 (需求 4.3)
 */
const handleRowContextMenu = (row, column, event) => {
  event.preventDefault()
  emit("contextmenu", event, row)
}
</script>

<style lang="scss" scoped>
.content-table {
  :deep(.el-table) {
    --el-table-border-color: var(--el-border-color-lighter);
  }
  
  /* 表格行动画样式 */
  :deep(.el-table__row) {
    opacity: 0;
    transform: translateY(10px);
    
    &.stagger-item {
      opacity: 1;
      transform: translateY(0);
    }
  }
}

.title-cell {
  cursor: pointer;

  &:hover .title-text {
    color: var(--el-color-primary);
  }
}

.title-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color 0.2s;
}
</style>
