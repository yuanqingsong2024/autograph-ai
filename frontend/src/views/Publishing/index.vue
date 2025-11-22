<template>
  <div class="publishing publishing-page" data-page="publishing">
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

    <!-- 页面标题 -->
    <div class="page-header page-header-compact">
      <div class="header-background">
        <div class="header-gradient"></div>
        <div class="header-pattern"></div>
      </div>

      <div class="header-content header-content-compact">
        <div class="header-text header-text-compact">
          <h1 class="header-title header-title-compact">
            <el-icon class="title-icon title-icon-compact"><Upload /></el-icon>
            内容发布
          </h1>
          <p class="header-subtitle header-subtitle-compact">
            将生成的内容发布到各大平台，扩大内容影响力
          </p>
        </div>

        <!-- 统计数据卡片 -->
        <div class="header-stats header-stats-compact">
          <div class="stat-card stat-card-compact">
            <div class="stat-icon success">
              <el-icon><SuccessFilled /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.totalPublished }}</div>
              <div class="stat-label">已发布</div>
            </div>
          </div>

          <div class="stat-card stat-card-compact">
            <div class="stat-icon warning">
              <el-icon><Clock /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ availableContents.length }}</div>
              <div class="stat-label">待发布</div>
            </div>
          </div>

          <div class="stat-card stat-card-compact">
            <div class="stat-icon primary">
              <el-icon><Platform /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ activePlatforms }}</div>
              <div class="stat-label">活跃平台</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 发布配置 -->
    <el-card class="modern-card-compact theme-purple" shadow="hover">
      <template #header>
        <div class="card-header-compact">
          <div class="header-left">
            <div class="header-icon">
              <el-icon><Setting /></el-icon>
            </div>
            <div>
              <div class="header-title">发布配置</div>
            </div>
          </div>
          <div class="header-actions">
            <el-button
              type="primary"
              :loading="publishing"
              size="large"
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
        <div class="card-header-compact">
          <div class="header-left">
            <div class="header-icon">
              <el-icon><Loading /></el-icon>
            </div>
            <div>
              <div class="header-title">发布进度</div>
            </div>
          </div>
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
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <el-statistic title="今日发布" :value="stats.todayPublished" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <el-statistic title="本月发布" :value="stats.monthlyPublished" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <el-statistic title="成功率" :value="stats.successRate" suffix="%" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <el-statistic title="总发布量" :value="stats.totalPublished" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 发布历史 -->
    <el-card class="modern-card-compact theme-orange" shadow="hover">
      <template #header>
        <div class="card-header-compact">
          <div class="header-left">
            <div class="header-icon">
              <el-icon><Clock /></el-icon>
            </div>
            <div>
              <div class="header-title">发布历史</div>
            </div>
          </div>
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
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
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
import QuickActionPanel from "@/components/QuickActionPanel/QuickActionPanel.vue";
import BatchActionBar from "@/components/BatchOperations/BatchActionBar.vue";
import BatchConfirmDialog from "@/components/BatchOperations/BatchConfirmDialog.vue";
import VersionHistory from "@/components/VersionHistory.vue";
import PlatformSelector from "./components/PlatformSelector.vue";
import ContentEditor from "./components/ContentEditor.vue";
import PublishPreview from "./components/PublishPreview.vue";
import PublishHistory from "./components/PublishHistory.vue";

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
});

onBeforeUnmount(() => {
  cleanup();
  clearSelection();
});
</script>

<style scoped>
@import "@/styles/layout-enhancement.css";
@import "@/styles/card-enhancement.css";
@import "@/styles/form-enhancement.css";
@import "@/styles/content-display-enhancement.css";
@import "@/styles/history-enhancement.css";
@import "@/styles/animation-enhancement.css";
@import "@/styles/publishing-form-labels.css";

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

.publishing {
  padding: 0;
  width: 100%;
  max-width: 100%;
  margin: 0 auto;
  overflow-x: hidden;
  box-sizing: border-box;
  background-color: var(--theme-bg-primary);
  min-height: 100vh;
}

.dark .publishing {
  background-color: #0f172a;
  color: #e2e8f0;
}

.page-header {
  position: relative;
  margin-bottom: 24px;
  border-radius: 12px;
  overflow: hidden;
  min-height: 160px;
  box-shadow: 0 4px 20px rgba(102, 126, 234, 0.3);
}

.header-background {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 0;
}

.header-gradient {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.header-pattern {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image:
    radial-gradient(
      circle at 20% 50%,
      rgba(255, 255, 255, 0.1) 0%,
      transparent 50%
    ),
    radial-gradient(
      circle at 80% 80%,
      rgba(255, 255, 255, 0.1) 0%,
      transparent 50%
    );
  opacity: 0.6;
}

.header-content {
  position: relative;
  z-index: 1;
  padding: 30px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 32px;
}

.header-text {
  flex: 1;
}

.header-title {
  margin: 0 0 10px 0;
  color: white;
  font-size: 28px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 12px;
  animation: fadeInUp 0.6s ease-out;
}

.title-icon {
  font-size: 32px;
  animation: bounceIn 0.8s ease-out;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.2));
}

.header-subtitle {
  margin: 0;
  color: rgba(255, 255, 255, 0.9);
  font-size: 15px;
  line-height: 1.5;
  animation: fadeInUp 0.6s ease-out 0.2s both;
  opacity: 0.9;
}

.header-stats {
  display: flex;
  gap: 16px;
  animation: fadeInUp 0.6s ease-out 0.4s both;
}

.stat-card {
  background: rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.3);
  border-radius: 12px;
  padding: 16px 20px;
  min-width: 120px;
  display: flex;
  align-items: center;
  gap: 14px;
  transition: all 0.3s ease;
}

.stat-card:hover {
  background: rgba(255, 255, 255, 0.25);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
}

.stat-icon.success {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
  color: white;
}

.stat-icon.warning {
  background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
  color: white;
}

.stat-icon.primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: white;
  line-height: 1;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.9);
  line-height: 1;
  font-weight: 500;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes bounceIn {
  0% {
    opacity: 0;
    transform: scale(0.3);
  }
  50% {
    opacity: 1;
    transform: scale(1.05);
  }
  70% {
    transform: scale(0.9);
  }
  100% {
    transform: scale(1);
  }
}

.modern-card-compact {
  margin-bottom: 24px !important;
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  overflow: hidden;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow:
    0 2px 8px rgba(0, 0, 0, 0.04),
    0 1px 2px rgba(0, 0, 0, 0.06);
  position: relative;
}

.modern-card-compact::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, #667eea 0%, #764ba2 50%, #667eea 100%);
  background-size: 200% 100%;
  opacity: 0;
  transition: opacity 0.3s ease;
}

.modern-card-compact:hover {
  box-shadow:
    0 8px 24px rgba(0, 0, 0, 0.08),
    0 4px 8px rgba(0, 0, 0, 0.04);
  transform: translateY(-2px);
  border-color: #d1d5db;
}

.modern-card-compact:hover::before {
  opacity: 1;
  animation: shimmer 2s linear infinite;
}

@keyframes shimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

.card-header-compact {
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: 36px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-icon {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 7px;
  box-shadow: 0 2px 6px rgba(102, 126, 234, 0.25);
  transition: all 0.3s ease;
  flex-shrink: 0;
}

.header-title {
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 0.1px;
  line-height: 1.2;
}

.header-actions {
  display: flex;
  gap: 6px;
  align-items: center;
}

.stats-row {
  margin-bottom: 24px;
}

.stats-row .stat-card {
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  transition: all 0.3s ease;
}

.stats-row .stat-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  transform: translateY(-2px);
  border-color: #d1d5db;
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

@media (max-width: 768px) {
  .publishing {
    padding: 16px;
  }

  .header-content {
    flex-direction: column;
    align-items: flex-start;
    padding: 30px 20px;
  }

  .header-title {
    font-size: 24px;
  }

  .header-stats {
    width: 100%;
    flex-direction: column;
    gap: 12px;
  }

  .stat-card {
    width: 100%;
  }
}
</style>
