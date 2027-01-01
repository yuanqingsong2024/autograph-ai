<template>
  <div class="content-library page-background">
    <div class="page-track page-track--wide">
      <div class="content-library-container">
        <div class="main-content-area">
          <!-- 页面头部 -->
          <PageHeader
            title="内容库"
            subtitle="统一管理所有采集数据、生成内容和发布记录"
            :icon="FolderOpened"
            :stats="headerStats"
            :compact="true"
          />

          <!-- 筛选器 (需求 3.1, 3.2, 3.3) -->
          <ContentFilters
            v-model:filters="filters"
            @filter-change="handleFilterChange"
          />

          <!-- 批量操作栏 (需求 3.4) -->
          <BatchActions
            v-if="hasSelection"
            :selected-count="selectedIds.length"
            @delete="handleBatchDelete"
            @export="handleBatchExport"
            @move="handleBatchMove"
            @publish="handleBatchPublish"
            @clear="handleClearSelection"
          />

          <!-- 错误提示 -->
          <el-alert
            v-if="error"
            :title="error"
            type="error"
            show-icon
            closable
            class="error-alert"
            @close="error = null"
          />

          <!-- 视图切换和内容区域 (需求 9.1, 9.2) -->
          <div class="content-area">
            <div class="content-header">
              <span class="content-count">共 {{ totalCount }} 条内容</span>
              <div class="view-toggle">
                <el-tooltip content="网格视图" placement="top">
                  <el-button
                    :type="viewMode === 'grid' ? 'primary' : 'default'"
                    class="ripple-container"
                    @click="setViewMode('grid')"
                  >
                    <el-icon><Grid /></el-icon>
                  </el-button>
                </el-tooltip>
                <el-tooltip content="表格视图" placement="top">
                  <el-button
                    :type="viewMode === 'table' ? 'primary' : 'default'"
                    class="ripple-container"
                    @click="setViewMode('table')"
                  >
                    <el-icon><List /></el-icon>
                  </el-button>
                </el-tooltip>
              </div>
            </div>

            <!-- 网格视图 (需求 9.1, 9.3) -->
            <ContentGrid
              v-if="viewMode === 'grid'"
              :items="items"
              :selected-ids="selectedIds"
              :loading="loading"
              @select="handleSelect"
              @item-click="handleItemClick"
              @item-action="handleItemAction"
              @contextmenu="handleContentContextMenu"
            />

            <!-- 表格视图 (需求 9.4) -->
            <ContentTable
              v-else
              :items="items"
              :selected-ids="selectedIds"
              :loading="loading"
              @select="handleSelect"
              @sort-change="handleSortChange"
              @item-click="handleItemClick"
              @item-action="handleItemAction"
              @contextmenu="handleContentContextMenu"
            />

            <!-- 空状态（A-G8：唯一一套空状态，网格/表格内不再各自渲染，避免插画重复两次） -->
            <div v-if="!loading && items.length === 0" class="empty-state">
              <el-empty description="暂无内容">
                <el-button
                  type="primary"
                  class="ripple-container"
                  @click="goToCreationCenter"
                >
                  去创作中心
                </el-button>
              </el-empty>
            </div>

            <!-- 分页 -->
            <div v-if="totalCount > 0" class="pagination-wrapper">
              <el-pagination
                v-model:current-page="pagination.page"
                v-model:page-size="pagination.pageSize"
                :total="pagination.total"
                :page-sizes="[12, 24, 48, 96]"
                layout="total, sizes, prev, pager, next, jumper"
                background
                @size-change="handlePageSizeChange"
                @current-change="handlePageChange"
              />
            </div>
          </div>
        </div>
      </div>

      <!-- 右键菜单 (需求 4.3) -->
      <ContextMenu
        :visible="contextMenuVisible"
        :position="contextMenuPosition"
        :items="getContextMenuItems"
        @close="hideContextMenu"
      />
    </div>
  </div>
</template>

<script setup>
/**
 * ContentLibrary - 内容库主页面
 * 统一管理所有采集数据、生成内容和发布记录
 *
 * 需求: 3.1, 9.1, 9.2
 *
 * 优化内容：
 * - 添加按钮涟漪效果
 * - 子组件已优化骨架屏和 Stagger 动画
 *
 * @component
 */
import { appearance } from "@/composables/useExperience";
import { computed, onMounted, watch, defineAsyncComponent } from "vue";
import { useRoute, useRouter } from "vue-router";
import {
  FolderOpened,
  Grid,
  List,
  Refresh,
  Edit,
  Delete,
  MagicStick,
  Share,
} from "@element-plus/icons-vue";
import { ElMessage, ElMessageBox } from "element-plus";
import PageHeader from "@/components/PageHeader.vue";
import ContextMenu from "@/components/ContextMenu/ContextMenu.vue";
import { useContentLibrary } from "./composables/useContentLibrary";
import { useContextMenu } from "@/composables/useContextMenu";
import { useRipple } from "@/composables/useRipple";

// 懒加载子组件
const ContentFilters = defineAsyncComponent(
  () => import("./components/ContentFilters.vue"),
);
const ContentGrid = defineAsyncComponent(
  () => import("./components/ContentGrid.vue"),
);
const ContentTable = defineAsyncComponent(
  () => import("./components/ContentTable.vue"),
);
const BatchActions = defineAsyncComponent(
  () => import("./components/BatchActions.vue"),
);

const route = useRoute();
const router = useRouter();

// 使用内容库 composable (需求 3.1, 3.2, 3.3, 3.4)
const {
  items,
  filters,
  viewMode,
  selectedIds,
  pagination,
  loading,
  error,
  totalCount,
  hasSelection,
  setViewMode,
  setFilters,
  loadItems,
  selectItem,
  getSelectedItems,
  clearSelection,
  deleteItems,
  exportItems,
  refresh,
} = useContentLibrary();

// 使用右键菜单 composable (需求 4.3)
const {
  visible: contextMenuVisible,
  position: contextMenuPosition,
  targetData: contextMenuTarget,
  show: showContextMenu,
  hide: hideContextMenu,
} = useContextMenu();

// 使用涟漪效果
const { addRipple } = useRipple();

// 页面挂载时为按钮添加涟漪效果
onMounted(() => {
  // 为所有按钮添加涟漪容器类和点击事件
  const buttons = document.querySelectorAll(".ripple-container");
  buttons.forEach((button) => {
    button.addEventListener("click", addRipple);
  });
});

/**
 * 获取右键菜单项 (需求 4.3)
 */
const getContextMenuItems = computed(() => {
  const item = contextMenuTarget.value;
  if (!item) return [];

  const menuItems = [
    {
      key: "edit",
      label: "编辑",
      icon: Edit,
      handler: () => handleItemAction("edit", item),
    },
  ];

  // 根据类型添加特定操作
  if (item.type === "collected") {
    menuItems.push({
      key: "generate",
      label: "生成内容",
      icon: MagicStick,
      handler: () => handleItemAction("generate", item),
    });
  }

  if (item.type === "generated") {
    menuItems.push({
      key: "publish",
      label: "发布",
      icon: Share,
      handler: () => handleItemAction("publish", item),
    });
  }

  menuItems.push({ divider: true });

  menuItems.push({
    key: "delete",
    label: "删除",
    icon: Delete,
    danger: true,
    handler: () => handleItemAction("delete", item),
  });

  return menuItems;
});

// 页面头部统计
const headerStats = computed(() => [
  {
    value: "刷新",
    label: "更新数据",
    icon: Refresh,
    type: "primary",
    clickable: true,
    loading: loading.value,
    onClick: () => refresh(),
  },
]);

// 监听路由参数，支持从其他页面跳转时带筛选条件
watch(
  () => route.query,
  (query) => {
    if (query.type) {
      setFilters({ type: query.type });
      loadItems();
    }
  },
  { immediate: true },
);

/**
 * 处理筛选变化 (需求 3.2)
 */
const handleFilterChange = (newFilters) => {
  setFilters(newFilters);
  loadItems();
};

/**
 * 处理选择
 */
const handleSelect = (ids) => {
  // 支持数组或单个ID
  if (Array.isArray(ids)) {
    selectedIds.value = ids;
  } else {
    const { id, selected } = ids;
    selectItem(id, selected);
  }
};

/**
 * 处理清除选择
 */
const handleClearSelection = () => {
  clearSelection();
};

/**
 * 处理内容项点击
 */
const handleItemClick = (item) => {
  // 根据类型跳转到对应的详情或编辑页面
  switch (item.type) {
    case "collected":
      router.push({
        path: "/creation-center",
        query: { tab: "collection", viewId: item.id },
      });
      break;
    case "generated":
      router.push({
        path: "/creation-center",
        query: { tab: "generation", viewId: item.id },
      });
      break;
    case "published":
      router.push({
        path: "/creation-center",
        query: { tab: "publishing", viewId: item.id },
      });
      break;
  }
};

/**
 * 处理内容项操作
 */
const handleItemAction = (action, item) => {
  switch (action) {
    case "edit":
      handleItemClick(item);
      break;
    case "delete":
      handleDeleteItem(item);
      break;
    case "generate":
      router.push({
        path: "/creation-center",
        query: { tab: "generation", sourceId: item.id },
      });
      break;
    case "publish":
      router.push({
        path: "/creation-center",
        query: { tab: "publishing", contentId: item.id },
      });
      break;
  }
};

/**
 * 处理删除单个项目
 */
const handleDeleteItem = async (item) => {
  try {
    await ElMessageBox.confirm(`确定要删除"${item.title}"吗？`, "确认删除", {
      type: "warning",
    });
    await deleteItems([item.selectionKey]);
    ElMessage.success("删除成功");
  } catch (err) {
    if (err !== "cancel" && err !== "close")
      ElMessage.error("未能确认全部删除，请刷新核对");
  }
};

/**
 * 处理批量删除 (需求 3.4)
 */
const handleBatchDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedIds.value.length} 条内容吗？`,
      "确认删除",
      { type: "warning" },
    );
    await deleteItems(selectedIds.value);
    clearSelection();
    ElMessage.success("删除成功");
  } catch (err) {
    if (err !== "cancel" && err !== "close")
      ElMessage.error("未能确认全部删除，请刷新核对");
  }
};

/**
 * 处理批量导出 (需求 3.4)
 */
const handleBatchExport = async () => {
  try {
    await exportItems(selectedIds.value);
    ElMessage.success("导出成功");
  } catch (err) {
    ElMessage.error("导出失败: " + (err.message || "未知错误"));
  }
};

/**
 * 处理批量移动到生成 (需求 3.4)
 */
const selectionFor = (type) => {
  const rows = getSelectedItems();
  if (!rows.length || rows.some((row) => row.type !== type)) {
    ElMessage.warning(
      type === "collected" ? "请只选择采集记录" : "请只选择生成内容",
    );
    return null;
  }
  return rows.map((row) => row.id).join(",");
};
const handleBatchMove = () => {
  const sourceIds = selectionFor("collected");
  if (!sourceIds) return;
  router.push({
    path: "/creation-center",
    query: { tab: "generation", sourceIds },
  });
};

/**
 * 处理批量发布 (需求 3.4)
 */
const handleBatchPublish = () => {
  const contentIds = selectionFor("generated");
  if (!contentIds) return;
  // 跳转到发布页面，并带上选中的ID
  router.push({
    path: "/publishing",
    query: { contentIds },
  });
};

/**
 * 处理排序变化
 */
const handleSortChange = ({ prop, order }) => {
  setFilters({
    sortBy: prop,
    sortOrder: order === "ascending" ? "asc" : "desc",
  });
  loadItems();
};

/**
 * 处理页码变化
 */
const handlePageChange = (page) => {
  pagination.value.page = page;
  loadItems();
};

/**
 * 处理每页数量变化
 */
const handlePageSizeChange = (size) => {
  pagination.value.pageSize = size;
  pagination.value.page = 1;
  loadItems();
};

/**
 * 跳转到创作中心
 */
const goToCreationCenter = () => {
  router.push("/creation-center");
};

/**
 * 处理内容项右键菜单 (需求 4.3)
 */
const handleContentContextMenu = (event, item) => {
  showContextMenu(event, null, item);
};

watch(
  () => [appearance.value.library_view, appearance.value.library_sort],
  ([mode, sort], previous) => {
    if (!previous || previous[0] !== mode) viewMode.value = mode;
    if (!previous || previous[1] !== sort) {
      filters.value.sortBy = sort === "title" ? "title" : "createdAt";
      filters.value.sortOrder = sort === "recent" ? "desc" : "asc";
      pagination.value.page = 1;
      if (previous) loadItems();
    }
  },
  { immediate: true },
);
onMounted(() => {
  if (!route.query.type) loadItems();
});
</script>

<style lang="scss" scoped>
.content-library {
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  min-height: 100vh;
  position: relative;

  * {
    box-sizing: border-box;
  }

  > * {
    position: relative;
    z-index: 1;
  }
}

.main-content-area {
  max-width: none;
  margin-left: 0;
  margin-right: 0;
  padding-left: 0;
  padding-right: 0;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: var(--section-gap, 12px);
  width: 100%;
}

.error-alert {
  margin-bottom: 12px;
}

.content-area {
  background: var(--el-bg-color);
  border-radius: var(--radius-sm, 8px);
  padding: 16px;

  .dark & {
    background: rgba(31, 41, 55, 0.6);
  }
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.content-count {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.view-toggle {
  display: flex;
  gap: 4px;

  .el-button {
    padding: 8px 12px;
  }
}

.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 300px;
  padding: 40px 20px;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
}

/* 深色主题 */
.dark .content-library {
  color: var(--el-text-color-secondary);
}

/* 响应式布局 */
@media (max-width: 768px) {
  .content-header {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }

  .pagination-wrapper {
    :deep(.el-pagination) {
      flex-wrap: wrap;
      justify-content: center;
    }
  }
}
</style>
