<template>
  <div
    class="publishing publishing-page page-background"
    data-page="publishing"
  >

    <div class="page-track">

    <!-- 统一容器包装 - Requirements 6.2, 3.3 -->
    <div class="publishing-container">
      <div class="main-content-area">
        <!-- 需求 8.3: 返回创作中心入口 -->
        <ReturnToCreationCenter
          v-if="fromCreationCenter"
          source-page="publishing"
          :result-data="{ publishedCount: stats.totalPublished }"
        />

        <!-- 使用 PageHeader 组件 - Requirements 3.3 -->
        <PageHeader
          title="内容发布"
          subtitle="将生成的内容发布到各大平台，扩大内容影响力"
          :icon="Upload"
          :stats="headerStats"
          :compact="true"
        />

        <!-- 发布配置 -->
        <el-card class="modern-card-compact theme-purple" shadow="hover">
          <template #header>
            <div class="unified-card-header gradient-purple compact">
              <h3 class="header-title">
                <el-icon><Setting /></el-icon>
                发布配置
              </h3>
              <div class="header-actions">
                <el-button
                  type="primary"
                  :loading="publishing"
                  @click="handlePublish"
                >
                  <el-icon><Upload /></el-icon>
                  {{ publishing ? "发布中..." : "开始发布" }}
                </el-button>
              </div>
            </div>
          </template>

          <el-form
            ref="publishFormRef"
            :model="publishForm"
            :rules="publishRules"
            label-width="120px"
            class="publish-form"
          >
            <ContentEditor
              v-model:content-id="publishForm.contentId"
              v-model:publish-type="publishForm.publishType"
              v-model:publish-time="publishForm.publishTime"
              v-model:auto-optimize="publishForm.autoOptimize"
              v-model:add-watermark="publishForm.addWatermark"
              v-model:enable-comments="publishForm.enableComments"
              v-model:notes="publishForm.notes"
              :available-contents="availableContents"
              @content-select="onContentSelect"
            />

            <PlatformSelector
              v-model="publishForm.platforms"
              :platforms="availablePlatforms"
            />
          </el-form>
        </el-card>

        <!-- 发布进度 -->
        <el-card
          v-if="publishing"
          class="modern-card-compact theme-pink"
          shadow="hover"
        >
          <template #header>
            <div class="unified-card-header gradient-info compact">
              <h3 class="header-title">
                <el-icon><Loading /></el-icon>
                发布进度
              </h3>
            </div>
          </template>
          <div class="progress-content">
            <div
              v-for="platform in publishProgress"
              :key="platform.name"
              class="platform-progress"
            >
              <div class="platform-info">
                <el-icon class="platform-icon">
                  <component :is="platform.icon" />
                </el-icon>
                <span class="platform-name">{{ platform.label }}</span>
              </div>
              <el-progress
                :percentage="platform.progress"
                :status="platform.status"
                :stroke-width="8"
              />
              <span class="progress-text">{{ platform.message }}</span>
            </div>
          </div>
        </el-card>

        <!-- 发布统计 -->
        <div class="stats-grid">
          <div class="stat-item-modern">
            <div class="stat-icon-wrapper gradient-blue">
              <el-icon><SuccessFilled /></el-icon>
            </div>
            <div class="stat-details">
              <div class="stat-number">{{ stats.todayPublished }}</div>
              <div class="stat-title">今日发布</div>
            </div>
          </div>
          <div class="stat-item-modern">
            <div class="stat-icon-wrapper gradient-purple">
              <el-icon><Clock /></el-icon>
            </div>
            <div class="stat-details">
              <div class="stat-number">{{ stats.monthlyPublished }}</div>
              <div class="stat-title">本月发布</div>
            </div>
          </div>
          <div class="stat-item-modern">
            <div class="stat-icon-wrapper gradient-green">
              <el-icon><Platform /></el-icon>
            </div>
            <div class="stat-details">
              <div class="stat-number">{{ stats.successRate }}%</div>
              <div class="stat-title">成功率</div>
            </div>
          </div>
          <div class="stat-item-modern">
            <div class="stat-icon-wrapper gradient-orange">
              <el-icon><Upload /></el-icon>
            </div>
            <div class="stat-details">
              <div class="stat-number">{{ stats.totalPublished }}</div>
              <div class="stat-title">总发布量</div>
            </div>
          </div>
        </div>

        <!-- 发布历史 -->
        <el-card class="modern-card-compact theme-orange" shadow="hover">
          <template #header>
            <div class="unified-card-header gradient-warning compact">
              <h3 class="header-title">
                <el-icon><Clock /></el-icon>
                发布历史
              </h3>
              <div class="header-actions">
                <el-button @click="refreshHistory">
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>
              </div>
            </div>
          </template>

          <PublishHistory
            :history-data="historyData"
            :loading="historyLoading"
            :platforms="availablePlatforms"
            :selected-count="selectedCount"
            @refresh="refreshHistory"
            @view-detail="viewPublishDetail"
            @retry="retryPublish"
            @delete="deletePublishRecord"
            @view-platform="viewOnPlatform"
            @selection-change="handleSelectionChange"
            @select-all="handleSelectAll"
            @clear-selection="handleClearSelection"
            @page-change="handlePageChange"
          />
        </el-card>

        <!-- 发布详情对话框 -->
        <el-dialog
          v-model="detailDialogVisible"
          title="发布详情"
          width="70%"
          top="5vh"
        >
          <div v-if="selectedRecord" class="publish-detail">
            <div class="detail-header">
              <h3>{{ selectedRecord.title }}</h3>
              <div class="detail-meta">
                <el-tag :type="getStatusType(selectedRecord.status)">
                  {{ getStatusLabel(selectedRecord.status) }}
                </el-tag>
                <span class="meta-item">
                  平台: {{ getPlatformLabel(selectedRecord.platform) }}
                </span>
                <span class="meta-item">
                  时间: {{ formatDate(selectedRecord.publishTime) }}
                </span>
              </div>
            </div>

            <el-tabs v-model="activeTab" class="detail-tabs">
              <el-tab-pane label="基本信息" name="basic">
                <div class="detail-content">
                  <el-descriptions title="发布信息" :column="2" border>
                    <el-descriptions-item label="发布平台">
                      {{ getPlatformLabel(selectedRecord.platform) }}
                    </el-descriptions-item>
                    <el-descriptions-item label="发布状态">
                      <el-tag :type="getStatusType(selectedRecord.status)">
                        {{ getStatusLabel(selectedRecord.status) }}
                      </el-tag>
                    </el-descriptions-item>
                    <el-descriptions-item label="发布时间">
                      {{ formatDate(selectedRecord.publishTime) }}
                    </el-descriptions-item>
                    <el-descriptions-item label="阅读量">
                      {{ selectedRecord.views || "-" }}
                    </el-descriptions-item>
                    <el-descriptions-item label="点赞数">
                      {{ selectedRecord.likes || "-" }}
                    </el-descriptions-item>
                    <el-descriptions-item label="评论数">
                      {{ selectedRecord.comments || "-" }}
                    </el-descriptions-item>
                  </el-descriptions>

                  <div v-if="selectedRecord.errorMessage" class="error-message">
                    <h4>错误信息:</h4>
                    <el-alert
                      :title="selectedRecord.errorMessage"
                      type="error"
                      show-icon
                      :closable="false"
                    />
                  </div>

                  <div v-if="selectedRecord.platformUrl" class="platform-link">
                    <h4>平台链接:</h4>
                    <el-link
                      :href="selectedRecord.platformUrl"
                      target="_blank"
                      type="primary"
                    >
                      {{ selectedRecord.platformUrl }}
                    </el-link>
                  </div>
                </div>
              </el-tab-pane>

              <el-tab-pane label="版本历史" name="versions">
                <div class="version-history-tab">
                  <VersionHistory
                    v-if="selectedRecord.contentId"
                    :content-id="selectedRecord.contentId"
                    :readonly="true"
                  />
                  <el-empty
                    v-else
                    description="无内容ID，无法查看版本历史"
                    :image-size="100"
                  />
                </div>
              </el-tab-pane>
            </el-tabs>
          </div>

          <template #footer>
            <el-button @click="detailDialogVisible = false">关闭</el-button>
            <el-button
              v-if="selectedRecord?.status === 'failed'"
              type="primary"
              @click="retryPublish(selectedRecord)"
            >
              重试发布
            </el-button>
            <el-button
              v-if="selectedRecord?.platformUrl"
              type="success"
              @click="viewOnPlatform(selectedRecord)"
            >
              查看原文
            </el-button>
          </template>
        </el-dialog>

        <!-- 内容预览对话框 -->
        <PublishPreview
          v-model:visible="contentPreviewDialogVisible"
          :content="fullContentData"
          @close="contentPreviewDialogVisible = false"
          @edit="editContent"
        />

        <!-- 批量操作栏 -->
        <BatchActionBar
          :selected-count="selectedCount"
          :actions="batchActions"
          :executing="batchExecuting"
          @action="handleBatchAction"
          @close="handleClearSelection"
        />

        <!-- 批量操作确认对话框 -->
        <BatchConfirmDialog
          v-model:visible="confirmDialogVisible"
          :title="confirmTitle"
          :message="confirmMessage"
          :details="confirmDetails"
          :confirm-type="confirmType"
          :show-warning="true"
          :loading="batchExecuting"
          @confirm="handleConfirmBatchAction"
          @cancel="handleCancelBatchAction"
        />
      </div>
    </div>

    <!-- 浮动快速操作触发按钮 -->
    <el-button
      class="quick-action-trigger"
      type="primary"
      size="large"
      circle
      @click="toggleQuickActions"
    >
      <el-icon><Operation /></el-icon>
    </el-button>

    <!-- 快速操作面板 -->
    <QuickActionPanel
      v-if="showQuickActions"
      position="fixed"
      @action-click="handleQuickAction"
    />
  
    </div>
</div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from "vue";
import { useRoute } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Upload,
  Refresh,
  SuccessFilled,
  Clock,
  Platform,
  Setting,
  Loading,
  Delete,
  Operation,
} from "@element-plus/icons-vue";
import { formatDate } from "@/utils";
import { handleApiError, showSuccess } from "@/utils/error-handler";
import api from "@/api";
import { useBatchOperations } from "@/composables/useBatchOperations";
import { usePublishing } from "@/composables/usePublishing";
import { useRipple } from "@/composables/useRipple";

// 导入 workflow store - Requirements 2.1, 2.2, 2.3, 4.6
import { useWorkflowStore, DATA_CHANGE_EVENTS } from "@/stores/workflow";
import QuickActionPanel from "@/components/QuickActionPanel/QuickActionPanel.vue";
import BatchActionBar from "@/components/BatchOperations/BatchActionBar.vue";
import BatchConfirmDialog from "@/components/BatchOperations/BatchConfirmDialog.vue";
import VersionHistory from "@/components/VersionHistory.vue";
import PageHeader from "@/components/PageHeader.vue";
import PlatformSelector from "./components/PlatformSelector.vue";
import ContentEditor from "./components/ContentEditor.vue";
import PublishPreview from "./components/PublishPreview.vue";
import PublishHistory from "./components/PublishHistory.vue";
// 需求 8.3: 返回创作中心入口组件
import ReturnToCreationCenter from "@/components/ReturnToCreationCenter.vue";

// 使用发布逻辑composable
const {
  publishForm,
  publishing,
  publishProgress,
  historyData,
  historyLoading,
  availableContents,
  availablePlatforms,
  stats,
  pagination,
  publishContent,
  refreshHistory,
  retryPublish,
  deleteRecord,
  loadInitialData,
  cleanup,
} = usePublishing();

// 批量操作功能
const {
  selectedCount,
  hasSelection,
  selectItem,
  selectAll,
  clearSelection,
  batchDelete,
  executing: batchExecuting,
} = useBatchOperations("publishing");

// 使用 workflow store - Requirements 2.1, 2.2, 2.3, 4.6
const workflowStore = useWorkflowStore();
const route = useRoute();

// 事件订阅取消函数
let unsubscribePublishingUpdate = null;

// 是否从创作中心跳转过来 - Requirements 2.3, 4.6
const fromCreationCenter = computed(
  () => route.query.from === "creation-center",
);

// 快速操作面板状态
const showQuickActions = ref(false);

// 对话框状态
const detailDialogVisible = ref(false);
const contentPreviewDialogVisible = ref(false);
const confirmDialogVisible = ref(false);

// 选中的记录
const selectedRecord = ref(null);
const fullContentData = ref(null);
const selectedItems = ref([]);

// 详情对话框标签页
const activeTab = ref("basic");

// 批量操作对话框
const confirmTitle = ref("");
const confirmMessage = ref("");
const confirmDetails = ref([]);
const confirmType = ref("primary");
const currentBatchAction = ref("");

// 表单引用
const publishFormRef = ref();

// 表单验证规则
const publishRules = {
  contentId: [
    { required: true, message: "请选择要发布的内容", trigger: "change" },
  ],
  platforms: [{ required: true, message: "请选择发布平台", trigger: "change" }],
};

// 批量操作配置
const batchActions = [
  {
    id: "delete",
    label: "批量删除",
    icon: Delete,
    type: "danger",
    disabled: false,
  },
  {
    id: "retry",
    label: "批量重试",
    icon: Refresh,
    type: "warning",
  },
];

// 计算属性
const activePlatforms = computed(
  () => availablePlatforms.value.filter((p) => p.enabled).length || 0,
);

// PageHeader 统计数据 - Requirements 3.3
const headerStats = computed(() => [
  {
    value: stats.totalPublished,
    label: "已发布",
    icon: SuccessFilled,
    type: "success",
  },
  {
    value: availableContents.value.length,
    label: "待发布",
    icon: Clock,
    type: "warning",
  },
  {
    value: activePlatforms.value,
    label: "活跃平台",
    icon: Platform,
    type: "primary",
  },
]);

// 切换快速操作面板
const toggleQuickActions = () => {
  showQuickActions.value = !showQuickActions.value;
};

// 快速操作处理
const handleQuickAction = (actionId) => {
  showQuickActions.value = false;
  if (actionId === "new-publish") {
    ElMessage.info("快速发布功能");
  }
};

// 发布处理
const handlePublish = async () => {
  await publishContent(publishFormRef.value);
};

// 内容选择处理
const onContentSelect = async (contentId) => {
  if (!contentId) return;

  try {
    const response = await api.aiGeneration.getContent(contentId);
    fullContentData.value = response.data;
  } catch (error) {
    handleApiError(error, "获取内容预览");
  }
};

// 查看发布详情
const viewPublishDetail = (record) => {
  selectedRecord.value = record;
  detailDialogVisible.value = true;
};

// 查看平台
const viewOnPlatform = (record) => {
  if (record.platformUrl) {
    window.open(record.platformUrl, "_blank");
  } else {
    ElMessage.warning("暂无平台链接");
  }
};

// 删除发布记录
const deletePublishRecord = async (record) => {
  const success = await deleteRecord(record);
  if (success) {
    await refreshHistory();
  }
};

// 编辑内容
const editContent = () => {
  if (!fullContentData.value) return;
  // 跳转到AI生成页面进行编辑
  // router.push({ name: 'AIGeneration', query: { editId: fullContentData.value.id } })
};

// 批量选择处理
const handleSelectAll = (items) => {
  selectAll(items.map((item) => item.id));
};

const handleClearSelection = () => {
  clearSelection();
};

// 表格选择变化处理
const handleSelectionChange = (selection) => {
  selectedItems.value = selection;
  clearSelection();
  selection.forEach((item) => {
    selectItem(item.id);
  });
};

// 分页处理
const handlePageChange = (page, size) => {
  pagination.currentPage = page;
  pagination.pageSize = size;
  refreshHistory();
};

// 批量操作处理
const handleBatchAction = async (actionId) => {
  if (!hasSelection.value) {
    ElMessage.warning("请先选择要操作的项目");
    return;
  }

  currentBatchAction.value = actionId;

  if (actionId === "delete") {
    confirmTitle.value = "批量删除确认";
    confirmMessage.value = `确定要删除选中的 ${selectedCount.value} 条发布记录吗?`;
    confirmDetails.value = [
      "此操作不可撤销",
      "删除后记录将无法恢复",
      "请确认您的选择",
    ];
    confirmType.value = "danger";
    confirmDialogVisible.value = true;
  } else if (actionId === "retry") {
    confirmTitle.value = "批量重试确认";
    confirmMessage.value = `确定要重试选中的 ${selectedCount.value} 条失败记录吗?`;
    confirmDetails.value = ["将重新发布失败的内容", "成功的记录不会受影响"];
    confirmType.value = "warning";
    confirmDialogVisible.value = true;
  }
};

// 确认批量操作
const handleConfirmBatchAction = async () => {
  try {
    if (currentBatchAction.value === "delete") {
      const result = await batchDelete();
      if (result.success) {
        const selectedIds = Array.from(
          selectedItems.value.map((item) => item.id),
        );
        const deletedCount = selectedIds.length;
        historyData.value = historyData.value.filter(
          (item) => !selectedIds.includes(item.id),
        );
        pagination.total = Math.max(0, pagination.total - deletedCount);
        handleClearSelection();
        showSuccess(`批量删除成功`, [`已删除 ${deletedCount} 条发布记录`]);
      }
    }
    confirmDialogVisible.value = false;
  } catch (error) {
    handleApiError(error, "批量操作");
  }
};

// 取消批量操作
const handleCancelBatchAction = () => {
  confirmDialogVisible.value = false;
  currentBatchAction.value = "";
};

// 辅助方法
const getPlatformLabel = (value) => {
  const platform = availablePlatforms.value.find((p) => p.value === value);
  return platform ? platform.label : value;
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

const getStatusLabel = (status) => {
  switch (status) {
    case "success":
      return "成功";
    case "failed":
      return "失败";
    case "pending":
      return "进行中";
    default:
      return "未知";
  }
};

// 生命周期
onMounted(async () => {
  await loadInitialData();

  // Requirements 2.1, 2.2: 订阅数据变更事件，实现与创作中心的数据同步
  unsubscribePublishingUpdate = workflowStore.subscribeToDataChange(
    DATA_CHANGE_EVENTS.PUBLISHING_COMPLETE,
    (event) => {
      // 当创作中心完成发布时，刷新独立页面的数据
      refreshHistory();
    },
  );

  // Requirements 2.3, 4.6: 应用从创作中心传递的导航上下文
  if (fromCreationCenter.value && workflowStore.hasNavigationContext()) {
    workflowStore.applyNavigationContext("publishing");

    // 获取传递的上下文数据
    const navContext = workflowStore.getNavigationContext();
    if (navContext.context?.form) {
      // 应用表单数据
      Object.assign(publishForm.value, navContext.context.form);
    }

    // 显示来源提示
    ElMessage.info("已从创作中心继承工作上下文");
  }

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll('.publishing .el-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
});

onBeforeUnmount(() => {
  cleanup();
  clearSelection();

  // 取消事件订阅
  if (unsubscribePublishingUpdate) {
    unsubscribePublishingUpdate();
  }
});
</script>

<style scoped>
/**
 * Publishing Page Styles
 * 使用统一页面布局系统 - Requirements 1.2, 6.2
 * 
 * 布局结构:
 * .publishing.page-background
 * └── .publishing-container (统一容器)
 *     └── .main-content-area (flex + gap 布局)
 *         ├── PageHeader
 *         ├── 发布配置卡片
 *         ├── 发布进度卡片
 *         ├── 统计网格
 *         └── 发布历史卡片
 */

/* 使用统一的区域间距，与整体布局保持一致 */
.main-content-area {
  gap: var(--section-gap, 8px) !important;
}

/* 移除卡片的下边距，由 gap 统一控制间距 */
.modern-card-compact {
  margin-bottom: 0 !important;
}

/* 移除统计网格的下边距，由 gap 统一控制间距 */
.stats-grid {
  margin-bottom: 0 !important;
}

/* 移除 PageHeader 的下边距，由 gap 统一控制间距 */
:deep(.page-header),
:deep(.page-header-compact) {
  margin-bottom: 0 !important;
}

/* 快速操作触发按钮 */
.quick-action-trigger {
  position: fixed;
  right: 24px;
  bottom: 24px;
  width: 56px;
  height: 56px;
  z-index: 999;
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.4);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.quick-action-trigger:hover {
  transform: scale(1.1);
  box-shadow: 0 6px 16px rgba(139, 92, 246, 0.6);
}

/* 页面根容器 - 背景由 page-background.css 统一管理 */
.publishing {
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  min-height: 100vh;
  position: relative;
}

.publishing * {
  box-sizing: border-box;
}

.publishing > * {
  position: relative;
  z-index: 1;
}

/* 深色主题文字颜色 */
.dark .publishing {
  color: #e2e8f0;
}

/* 统一容器样式 - Requirements 1.1, 1.2, 6.2 */
/* 容器样式由 unified-page-layout.css 提供 */
/* .publishing-container 和 .main-content-area 使用统一的 CSS 变量 */

/* 卡片样式 - 移除 margin，使用 gap 布局 */
.modern-card-compact {
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  overflow: hidden;
  /* margin 已移除，由 main-content-area 的 gap 处理间距 */
}

.modern-card-compact :deep(.el-card__header) {
  padding: 0;
  border-bottom: none;
}

.modern-card-compact :deep(.el-card__body) {
  padding: 24px;
}

.dark .modern-card-compact {
  background: #1e293b;
  border-color: #334155;
}

/* 统计网格 - 移除 margin，使用 gap 布局 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  /* margin 已移除，由 main-content-area 的 gap 处理间距 */
}

.stat-item-modern {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  background: linear-gradient(135deg, #ffffff 0%, #fafbfc 100%);
  border: 1px solid #e8eaed;
  border-radius: 14px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  cursor: pointer;
  position: relative;
  overflow: hidden;
}

.stat-item-modern::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.03) 0%,
    rgba(118, 75, 162, 0.03) 100%
  );
  opacity: 0;
  transition: opacity 0.3s ease;
}

.stat-item-modern:hover {
  transform: translateY(-3px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.12);
  border-color: #d1d9e6;
}

.stat-item-modern:hover::before {
  opacity: 1;
}

.stat-icon-wrapper {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  color: white;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  position: relative;
  z-index: 1;
}

.gradient-blue {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.gradient-purple {
  background: linear-gradient(135deg, #a855f7 0%, #ec4899 100%);
}

.gradient-green {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
}

.gradient-orange {
  background: linear-gradient(135deg, #f59e0b 0%, #ef4444 100%);
}

.stat-details {
  flex: 1;
  min-width: 0;
  position: relative;
  z-index: 1;
}

.stat-number {
  font-size: 26px;
  font-weight: 700;
  color: #1f2937;
  line-height: 1.2;
  margin-bottom: 4px;
}

.stat-title {
  font-size: 12px;
  font-weight: 500;
  color: #6b7280;
  letter-spacing: 0.3px;
  text-transform: uppercase;
}

/* 深色主题 */
.dark .stat-item-modern {
  background: linear-gradient(135deg, #1f2937 0%, #111827 100%);
  border-color: #374151;
}

.dark .stat-item-modern::before {
  background: linear-gradient(
    135deg,
    rgba(139, 92, 246, 0.05) 0%,
    rgba(167, 139, 250, 0.05) 100%
  );
}

.dark .stat-item-modern:hover {
  box-shadow: 0 6px 20px rgba(139, 92, 246, 0.2);
  border-color: #4b5563;
}

.dark .stat-number {
  color: #f9fafb;
}

.dark .stat-title {
  color: #9ca3af;
}

.progress-content {
  padding: 0;
}

.platform-progress {
  margin-bottom: 16px;
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
}

.dark .platform-progress {
  background: #1e293b;
}

.platform-info {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.platform-icon {
  font-size: 18px;
  color: #667eea;
}

.platform-name {
  font-weight: 600;
  color: #374151;
}

.dark .platform-name {
  color: #e2e8f0;
}

.progress-text {
  font-size: 12px;
  color: #6b7280;
  margin-top: 4px;
  display: block;
}

.dark .progress-text {
  color: #94a3b8;
}

.publish-detail {
  max-height: 70vh;
  overflow-y: auto;
}

.detail-header {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid var(--theme-border-primary);
}

.detail-header h3 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 18px;
  font-weight: 600;
}

.dark .detail-header h3 {
  color: #e2e8f0;
}

.detail-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.meta-item {
  font-size: 13px;
  color: #606266;
}

.dark .meta-item {
  color: #94a3b8;
}

.error-message,
.platform-link {
  margin-top: 20px;
}

.error-message h4,
.platform-link h4 {
  margin: 0 0 10px 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.dark .error-message h4,
.dark .platform-link h4 {
  color: #e2e8f0;
}

/* 响应式布局 - 间距由 unified-page-layout.css 的 CSS 变量控制 */
@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
    gap: 8px;
  }

  .stat-item-modern {
    padding: 16px 18px;
  }

  .stat-icon-wrapper {
    width: 42px;
    height: 42px;
    font-size: 20px;
  }

  .stat-number {
    font-size: 22px;
  }
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
