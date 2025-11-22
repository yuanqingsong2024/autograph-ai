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

    <!-- 快速操作面板 - 可展开/收起 -->
    <QuickActionPanel
      v-if="showQuickActions"
      position="fixed"
      @action-click="handleQuickAction"
    />
    <!-- 页面标题 - 紧凑型设计 -->
    <div class="page-header page-header-compact">
      <!-- 背景装饰层 -->
      <div class="header-background">
        <div class="header-gradient"></div>
        <div class="header-pattern"></div>
      </div>

      <!-- 内容层 -->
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
              <div class="stat-value">{{ totalPublished }}</div>
              <div class="stat-label">已发布</div>
            </div>
          </div>

          <div class="stat-card stat-card-compact">
            <div class="stat-icon warning">
              <el-icon><Clock /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ pendingPublish }}</div>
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
              @click="publishContent"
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
        <el-form-item
          label="选择内容"
          prop="contentId"
          class="content-select-item"
        >
          <el-select
            v-model="publishForm.contentId"
            placeholder="请选择要发布的内容"
            class="content-select-narrow"
            @change="onContentSelect"
          >
            <el-option
              v-for="content in availableContents"
              :key="content.id"
              :label="content.title"
              :value="content.id"
            >
              <div class="content-option">
                <div class="content-title">{{ content.title }}</div>
                <div class="content-meta">
                  <el-tag size="small" type="info">{{
                    getContentTypeLabel(content.contentType)
                  }}</el-tag>
                  <el-tag size="small" type="success">{{
                    getPlatformLabel(content.platform)
                  }}</el-tag>
                  <span class="meta-text">{{ content.wordCount }}字</span>
                  <span class="meta-text">{{
                    formatDate(content.createdAt)
                  }}</span>
                </div>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="发布平台" prop="platforms">
          <el-checkbox-group v-model="publishForm.platforms">
            <el-row :gutter="20">
              <el-col
                v-for="platform in availablePlatforms"
                :key="platform.value"
                :span="8"
              >
                <el-checkbox
                  :label="platform.value"
                  :disabled="!platform.enabled"
                >
                  <div class="platform-option">
                    <el-icon class="platform-icon" :class="platform.iconClass">
                      <component :is="platform.icon" />
                    </el-icon>
                    <span>{{ platform.label }}</span>
                    <el-tag v-if="!platform.enabled" size="small" type="warning"
                      >未配置</el-tag
                    >
                  </div>
                </el-checkbox>
              </el-col>
            </el-row>
          </el-checkbox-group>
        </el-form-item>

        <el-form-item label="发布时间" prop="publishTime">
          <el-radio-group v-model="publishForm.publishType">
            <el-radio label="immediate">立即发布</el-radio>
            <el-radio label="scheduled">定时发布</el-radio>
          </el-radio-group>
          <el-date-picker
            v-if="publishForm.publishType === 'scheduled'"
            v-model="publishForm.publishTime"
            type="datetime"
            placeholder="选择发布时间"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="
              margin-left: 20px;
              min-width: 200px;
              max-width: 300px;
              flex: 1;
            "
          />
        </el-form-item>

        <el-form-item label="发布选项">
          <el-row :gutter="20">
            <el-col :span="8">
              <el-checkbox v-model="publishForm.autoOptimize"
                >自动优化内容</el-checkbox
              >
            </el-col>
            <el-col :span="8">
              <el-checkbox v-model="publishForm.addWatermark"
                >添加水印</el-checkbox
              >
            </el-col>
            <el-col :span="8">
              <el-checkbox v-model="publishForm.enableComments"
                >开启评论</el-checkbox
              >
            </el-col>
          </el-row>
        </el-form-item>

        <el-form-item label="发布备注">
          <el-input
            v-model="publishForm.notes"
            type="textarea"
            :rows="3"
            placeholder="添加发布备注（可选）"
          />
        </el-form-item>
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

      <!-- 批量选择器 -->
      <BatchSelector
        v-if="historyData.length > 0"
        :selected-count="selectedCount"
        :total-count="filteredHistory.length"
        :all-items="filteredHistory"
        @select-all="handleSelectAll"
        @clear-selection="handleClearSelection"
      />

      <div class="filter-bar">
        <el-row :gutter="20">
          <el-col :span="6">
            <el-select
              v-model="historyFilter.platform"
              placeholder="发布平台"
              clearable
            >
              <el-option label="全部" value="" />
              <el-option
                v-for="platform in availablePlatforms"
                :key="platform.value"
                :label="platform.label"
                :value="platform.value"
              />
            </el-select>
          </el-col>
          <el-col :span="6">
            <el-select
              v-model="historyFilter.status"
              placeholder="发布状态"
              clearable
            >
              <el-option label="全部" value="" />
              <el-option label="成功" value="success" />
              <el-option label="失败" value="failed" />
              <el-option label="进行中" value="pending" />
            </el-select>
          </el-col>
          <el-col :span="6">
            <el-date-picker
              v-model="historyFilter.dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
            />
          </el-col>
          <el-col :span="6">
            <el-button type="primary" @click="filterHistory">筛选</el-button>
            <el-button @click="resetFilter">重置</el-button>
          </el-col>
        </el-row>
      </div>

      <el-table
        ref="tableRef"
        v-loading="historyLoading"
        :data="filteredHistory"
        stripe
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column
          prop="title"
          label="内容标题"
          min-width="200"
          show-overflow-tooltip
        />
        <el-table-column prop="platform" label="发布平台" width="120">
          <template #default="{ row }">
            <div class="platform-cell">
              <el-icon class="platform-icon">
                <component :is="getPlatformIcon(row.platform)" />
              </el-icon>
              <span>{{ getPlatformLabel(row.platform) }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="publishTime" label="发布时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.publishTime) }}
          </template>
        </el-table-column>
        <el-table-column prop="views" label="阅读量" width="100">
          <template #default="{ row }">
            <span v-if="row.views !== null">{{ formatNumber(row.views) }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="likes" label="点赞数" width="100">
          <template #default="{ row }">
            <span v-if="row.likes !== null">{{ formatNumber(row.likes) }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewPublishDetail(row)"
              >详情</el-button
            >
            <el-button
              v-if="row.status === 'failed'"
              size="small"
              type="primary"
              @click="retryPublish(row)"
            >
              重试
            </el-button>
            <el-button
              v-if="row.status === 'success'"
              size="small"
              type="success"
              @click="viewOnPlatform(row)"
            >
              查看
            </el-button>
            <el-button
              size="small"
              type="danger"
              @click="deletePublishRecord(row)"
              >删除</el-button
            >
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.currentPage"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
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
            <el-tag :type="getStatusType(selectedRecord.status)">{{
              getStatusLabel(selectedRecord.status)
            }}</el-tag>
            <span class="meta-item"
              >平台: {{ getPlatformLabel(selectedRecord.platform) }}</span
            >
            <span class="meta-item"
              >时间: {{ formatDate(selectedRecord.publishTime) }}</span
            >
          </div>
        </div>

        <!-- 标签页 -->
        <el-tabs v-model="activeTab" class="detail-tabs">
          <!-- 基本信息标签页 -->
          <el-tab-pane label="基本信息" name="basic">
            <div class="detail-content">
              <el-descriptions title="发布信息" :column="2" border>
                <el-descriptions-item label="发布平台">{{
                  getPlatformLabel(selectedRecord.platform)
                }}</el-descriptions-item>
                <el-descriptions-item label="发布状态">
                  <el-tag :type="getStatusType(selectedRecord.status)">{{
                    getStatusLabel(selectedRecord.status)
                  }}</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="发布时间">{{
                  formatDate(selectedRecord.publishTime)
                }}</el-descriptions-item>
                <el-descriptions-item label="阅读量">{{
                  selectedRecord.views || "-"
                }}</el-descriptions-item>
                <el-descriptions-item label="点赞数">{{
                  selectedRecord.likes || "-"
                }}</el-descriptions-item>
                <el-descriptions-item label="评论数">{{
                  selectedRecord.comments || "-"
                }}</el-descriptions-item>
                <el-descriptions-item label="分享数">{{
                  selectedRecord.shares || "-"
                }}</el-descriptions-item>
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

          <!-- 版本历史标签页 -->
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

          <!-- 发布统计标签页 -->
          <el-tab-pane label="发布统计" name="stats">
            <div class="stats-tab">
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-statistic
                    title="总阅读量"
                    :value="selectedRecord.views || 0"
                  />
                </el-col>
                <el-col :span="12">
                  <el-statistic
                    title="总点赞数"
                    :value="selectedRecord.likes || 0"
                  />
                </el-col>
              </el-row>
              <el-row :gutter="20" style="margin-top: 20px">
                <el-col :span="12">
                  <el-statistic
                    title="总评论数"
                    :value="selectedRecord.comments || 0"
                  />
                </el-col>
                <el-col :span="12">
                  <el-statistic
                    title="总分享数"
                    :value="selectedRecord.shares || 0"
                  />
                </el-col>
              </el-row>
              <el-divider />
              <div class="engagement-rate">
                <h4>互动率</h4>
                <el-progress
                  :percentage="calculateEngagementRate(selectedRecord)"
                  :color="
                    getEngagementColor(calculateEngagementRate(selectedRecord))
                  "
                />
              </div>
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

    <!-- 完整内容预览对话框 -->
    <el-dialog
      v-model="contentPreviewDialogVisible"
      title="完整内容预览"
      width="80%"
      top="5vh"
      :close-on-click-modal="false"
    >
      <div v-if="fullContentData" class="full-content-preview">
        <div class="content-header">
          <h2>{{ fullContentData.title }}</h2>
          <div class="content-meta">
            <el-tag size="small">{{
              getContentTypeLabel(fullContentData.contentType)
            }}</el-tag>
            <el-tag size="small" type="success">{{
              getPlatformLabel(fullContentData.platform)
            }}</el-tag>
            <span class="meta-item">{{ fullContentData.wordCount }}字</span>
            <span class="meta-item"
              >质量评分: {{ fullContentData.qualityScore || "N/A" }}/100</span
            >
            <span class="meta-item">{{
              formatDate(fullContentData.createdAt)
            }}</span>
          </div>
        </div>

        <div class="content-body">
          <div class="content-text" v-html="fullContentData.content"></div>
        </div>

        <div
          v-if="fullContentData.tags && fullContentData.tags.length > 0"
          class="content-tags"
        >
          <h4>标签</h4>
          <el-tag
            v-for="tag in fullContentData.tags"
            :key="tag"
            class="tag-item"
          >
            {{ tag }}
          </el-tag>
        </div>

        <div v-if="fullContentData.summary" class="content-summary">
          <h4>摘要</h4>
          <p>{{ fullContentData.summary }}</p>
        </div>
      </div>

      <template #footer>
        <el-button @click="contentPreviewDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="editContent">编辑内容</el-button>
      </template>
    </el-dialog>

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
import { ref, reactive, computed, onMounted, onBeforeUnmount } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  Upload,
  Search,
  Refresh,
  SuccessFilled,
  Clock,
  Platform,
  Setting,
  Loading,
  Delete,
  Share,
  Download,
  Operation,
} from "@element-plus/icons-vue";
import { formatDate, formatNumber } from "@/utils";
import {
  handleApiError,
  showSuccess,
  showWarning,
} from "@/utils/error-handler";
import api from "@/api";
import { useBatchOperations } from "@/composables/useBatchOperations";
import QuickActionPanel from "@/components/QuickActionPanel/QuickActionPanel.vue";
import BatchSelector from "@/components/BatchOperations/BatchSelector.vue";
import BatchActionBar from "@/components/BatchOperations/BatchActionBar.vue";
import BatchConfirmDialog from "@/components/BatchOperations/BatchConfirmDialog.vue";
import VersionHistory from "@/components/VersionHistory.vue";

// 批量操作功能
const {
  selectedCount,
  hasSelection,
  selectItem,
  toggleItem,
  selectAll,
  clearSelection,
  batchDelete,
  batchPublish,
  executing: batchExecuting,
} = useBatchOperations("publishing");

// 快速操作面板状态
const showQuickActions = ref(false);

// 切换快速操作面板
const toggleQuickActions = () => {
  showQuickActions.value = !showQuickActions.value;
};

// 响应式数据
const publishing = ref(false);
const historyLoading = ref(false);
const detailDialogVisible = ref(false);
const selectedRecord = ref(null);
const searchKeyword = ref("");
const selectedContentPreview = ref(null); // 选中内容的预览数据
const contentPreviewDialogVisible = ref(false); // 完整内容预览对话框
const fullContentData = ref(null); // 完整内容数据
const tableRef = ref();
const selectedItems = ref([]);
const activeTab = ref("basic"); // 详情对话框的活动标签页

// 批量操作对话框
const confirmDialogVisible = ref(false);
const confirmTitle = ref("");
const confirmMessage = ref("");
const confirmDetails = ref([]);
const confirmType = ref("primary");
const currentBatchAction = ref("");

// 表单数据
const publishForm = reactive({
  contentId: "",
  platforms: [],
  publishType: "immediate",
  publishTime: "",
  autoOptimize: true,
  addWatermark: false,
  enableComments: true,
  notes: "",
});

// 表单验证规则
const publishRules = {
  contentId: [
    { required: true, message: "请选择要发布的内容", trigger: "change" },
  ],
  platforms: [{ required: true, message: "请选择发布平台", trigger: "change" }],
};

const publishFormRef = ref();

// 发布进度
const publishProgress = ref([]);

// 历史记录筛选
const historyFilter = reactive({
  platform: "",
  status: "",
  dateRange: null,
});

// 分页
const pagination = reactive({
  currentPage: 1,
  pageSize: 10,
  total: 0,
});

// 统计数据
const stats = reactive({
  todayPublished: 12,
  monthlyPublished: 156,
  successRate: 95.2,
  totalPublished: 1248,
});

// 头部统计数据
const totalPublished = computed(() => stats.totalPublished || 0);
const pendingPublish = computed(() => availableContents.value.length || 0);
const activePlatforms = computed(
  () => availablePlatforms.value.filter((p) => p.enabled).length || 0,
);

// 可用内容
const availableContents = ref([]);

// 可用平台
const availablePlatforms = ref([]);

// 发布历史数据
const historyData = ref([]);

// 计算属性
const filteredHistory = computed(() => {
  let filtered = historyData.value;

  if (searchKeyword.value) {
    filtered = filtered.filter((item) =>
      item.title.includes(searchKeyword.value),
    );
  }

  if (historyFilter.platform) {
    filtered = filtered.filter(
      (item) => item.platform === historyFilter.platform,
    );
  }

  if (historyFilter.status) {
    filtered = filtered.filter((item) => item.status === historyFilter.status);
  }

  if (historyFilter.dateRange && historyFilter.dateRange.length === 2) {
    const [startDate, endDate] = historyFilter.dateRange;
    filtered = filtered.filter((item) => {
      const itemDate = item.publishTime.split(" ")[0];
      return itemDate >= startDate && itemDate <= endDate;
    });
  }

  return filtered;
});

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

// 方法
const publishContent = async () => {
  try {
    await publishFormRef.value.validate();

    publishing.value = true;

    // 初始化发布进度
    publishProgress.value = publishForm.platforms.map((platform) => {
      const platformInfo = availablePlatforms.value.find(
        (p) => p.value === platform,
      );
      return {
        name: platform,
        label: platformInfo.label,
        icon: platformInfo.icon,
        progress: 0,
        status: "",
        message: "准备发布...",
      };
    });

    // 调用真实的发布API
    try {
      const response = await api.publishing.publish({
        content_id: publishForm.contentId,
        platforms: publishForm.platforms,
      });

      // 更新发布进度为成功
      publishProgress.value.forEach((platform) => {
        platform.progress = 100;
        platform.status = "success";
        platform.message = "发布成功";
      });

      ElMessage.success("发布成功！");

      // 刷新发布历史
      await refreshHistory();
    } catch (error) {
      // 更新发布进度为失败
      publishProgress.value.forEach((platform) => {
        platform.progress = 100;
        platform.status = "exception";
        platform.message = "发布失败";
      });

      handleApiError(error, "内容发布", publishContent);
    }
  } catch (error) {
    showWarning("请检查表单输入", [
      "确保所有必填字段已填写",
      "检查数据格式是否正确",
      "查看表单中的错误提示",
    ]);
  } finally {
    publishing.value = false;
    setTimeout(() => {
      publishProgress.value = [];
    }, 3000);
  }
};

const refreshHistory = async () => {
  try {
    historyLoading.value = true;

    const response = await api.publishing.getList({
      page: pagination.currentPage,
      size: pagination.pageSize,
    });

    historyData.value = response.data.items || [];
    pagination.total = response.data.total || 0;

    ElMessage.success("历史记录已刷新");
  } catch (error) {
    handleApiError(error, "刷新历史记录", refreshHistory);
  } finally {
    historyLoading.value = false;
  }
};

const filterHistory = () => {
  pagination.currentPage = 1;
  const filterCount = filteredHistory.value.length;
  showSuccess("筛选完成", [`找到 ${filterCount} 条符合条件的记录`]);
};

const resetFilter = () => {
  historyFilter.platform = "";
  historyFilter.status = "";
  historyFilter.dateRange = null;
  searchKeyword.value = "";
  pagination.currentPage = 1;
  showSuccess("筛选条件已重置", ["显示所有发布记录"]);
};

const viewPublishDetail = (record) => {
  selectedRecord.value = record;
  detailDialogVisible.value = true;
};

const retryPublish = async (record) => {
  try {
    await ElMessageBox.confirm("确定要重试发布此内容吗？", "确认操作", {
      type: "warning",
    });

    // 重试发布逻辑
    publishForm.contentId = record.contentId;
    publishForm.platforms = [record.platform];
    await publishContent();
  } catch {
    // 用户取消
  }
};

const viewOnPlatform = (record) => {
  if (record.platformUrl) {
    window.open(record.platformUrl, "_blank");
  } else {
    ElMessage.warning("暂无平台链接");
  }
};

const deletePublishRecord = async (record) => {
  try {
    await ElMessageBox.confirm("确定要删除此发布记录吗？", "确认删除", {
      type: "warning",
    });

    // 调用真实的删除API
    await api.publishing.deleteRecord(record.id);

    // 从本地数据中移除
    const index = historyData.value.findIndex((item) => item.id === record.id);
    if (index > -1) {
      historyData.value.splice(index, 1);
      pagination.total = Math.max(0, pagination.total - 1);
    }

    ElMessage.success("删除成功");
  } catch (error) {
    if (error !== "cancel") {
      handleApiError(error, "删除发布记录", () => deletePublishRecord(record));
    }
  }
};

// 辅助方法
const getPlatformLabel = (value) => {
  const platform = availablePlatforms.value.find((p) => p.value === value);
  return platform ? platform.label : value;
};

const getPlatformIcon = (value) => {
  const platform = availablePlatforms.value.find((p) => p.value === value);
  return platform ? platform.icon : "Platform";
};

const getContentTypeLabel = (value) => {
  const types = {
    article: "文章",
    social: "社交媒体",
    video: "视频脚本",
    product: "产品描述",
    news: "新闻",
    blog: "博客",
  };
  return types[value] || value;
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

// 内容选择和预览方法
const onContentSelect = async (contentId) => {
  if (!contentId) {
    selectedContentPreview.value = null;
    return;
  }

  try {
    // 从可用内容中找到选中的内容
    const content = availableContents.value.find((c) => c.id === contentId);
    if (content) {
      selectedContentPreview.value = content;
    }
  } catch (error) {
    handleApiError(error, "获取内容预览", () => onContentSelect(contentId));
  }
};

const truncateText = (text, maxLength = 200) => {
  if (!text) return "";
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + "...";
};

const viewFullContent = async () => {
  if (!selectedContentPreview.value) return;

  try {
    // 获取完整内容数据
    const response = await api.aiGeneration.getContent(
      selectedContentPreview.value.id,
    );
    fullContentData.value = response.data;
    contentPreviewDialogVisible.value = true;
  } catch (error) {
    handleApiError(error, "获取完整内容", () => viewFullContent(contentId));
  }
};

const editContent = () => {
  if (!selectedContentPreview.value) return;

  // 跳转到AI生成页面进行编辑
  this.$router.push({
    name: "AIGeneration",
    query: { editId: selectedContentPreview.value.id },
  });
};

const handleSizeChange = async (size) => {
  pagination.pageSize = size;
  pagination.currentPage = 1;
  await refreshHistory();
};

const handleCurrentChange = async (page) => {
  pagination.currentPage = page;
  await refreshHistory();
};

// 计算互动率
const calculateEngagementRate = (record) => {
  if (!record || !record.views || record.views === 0) {
    return 0;
  }
  const engagement =
    (record.likes || 0) + (record.comments || 0) + (record.shares || 0);
  return Math.round((engagement / record.views) * 100);
};

// 获取互动率颜色
const getEngagementColor = (rate) => {
  if (rate >= 10) return "#67c23a";
  if (rate >= 5) return "#e6a23c";
  return "#f56c6c";
};

// 快速操作处理
const handleQuickAction = (actionId) => {
  // 执行操作后自动收起面板
  showQuickActions.value = false;

  if (actionId === "new-publish") {
    // 可以添加显示发布对话框的逻辑
    ElMessage.info("快速发布功能");
  }
};

// 批量选择处理
const handleSelectAll = (items) => {
  tableRef.value?.toggleAllSelection();
  selectAll(items.map((item) => item.id));
};

const handleClearSelection = () => {
  tableRef.value?.clearSelection();
  clearSelection();
};

// 表格选择变化处理
const handleSelectionChange = (selection) => {
  selectedItems.value = selection;
  // 同步到批量操作store
  clearSelection();
  selection.forEach((item) => {
    selectItem(item.id);
  });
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
        // 从本地数据中移除已删除的项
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
    } else if (currentBatchAction.value === "retry") {
      await handleBatchRetry();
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

// 批量重试发布
const handleBatchRetry = async () => {
  try {
    ElMessage.info("正在重试发布...");

    // 筛选出失败的记录
    const failedItems = selectedItems.value.filter(
      (item) => item.status === "failed",
    );

    if (failedItems.length === 0) {
      ElMessage.warning("没有需要重试的失败记录");
      return;
    }

    // 调用批量发布API
    const platforms = failedItems.map((item) => item.platform);
    const result = await batchPublish(platforms);

    if (result.success) {
      // 更新本地数据状态
      const selectedIds = failedItems.map((item) => item.id);
      historyData.value.forEach((item) => {
        if (selectedIds.includes(item.id)) {
          item.status = "pending";
        }
      });

      ElMessage.success(`成功重试 ${failedItems.length} 条记录`);
      handleClearSelection();

      // 刷新数据
      await refreshHistory();
    }
  } catch (error) {
    handleApiError(error, "批量重试", handleBatchRetry);
  }
};

// 生命周期
onMounted(async () => {
  try {
    // 获取发布统计数据
    try {
      const statsResponse = await api.publishing.getStats();
      console.log("发布统计响应:", statsResponse);

      if (statsResponse?.data) {
        stats.todayPublished = statsResponse.data.todayPublished || 0;
        stats.monthlyPublished = statsResponse.data.monthlyPublished || 0;
        stats.successRate = statsResponse.data.successRate || 0;
        stats.totalPublished = statsResponse.data.totalPublished || 0;
      }
    } catch (error) {
      console.warn("获取发布统计失败:", error);
      // 保持默认值或设为0
      stats.todayPublished = 0;
      stats.monthlyPublished = 0;
      stats.successRate = 0;
      stats.totalPublished = 0;
    }

    // 获取可用内容
    try {
      const contentsResponse = await api.aiGeneration.getList({
        page: 1,
        size: 100,
      });
      availableContents.value = contentsResponse.data?.items || [];
    } catch (error) {
      console.error("获取可用内容失败:", error);
      availableContents.value = [];
    }

    // 获取可用平台
    try {
      const platformsResponse = await api.publishing.getPlatforms();
      availablePlatforms.value = platformsResponse.data || [];
    } catch (error) {
      console.error("获取可用平台失败:", error);
      availablePlatforms.value = [];
    }

    // 获取发布历史
    try {
      const historyResponse = await api.publishing.getList({
        page: pagination.currentPage,
        size: pagination.pageSize,
      });
      historyData.value = historyResponse.data?.items || [];
      pagination.total = historyResponse.data?.total || 0;
    } catch (error) {
      console.error("获取发布历史失败:", error);
      historyData.value = [];
      pagination.total = 0;
    }
  } catch (error) {
    handleApiError(error, "初始化数据", loadInitialData);
  }
});

// Cleanup on component unmount
onBeforeUnmount(() => {
  // Stop any ongoing publishing
  if (publishing.value) {
    publishing.value = false;
  }

  // Clear all reactive data to prevent memory leaks
  historyData.value = [];
  availableContents.value = [];
  availablePlatforms.value = [];
  selectedRecord.value = null;
  fullContentData.value = null;
  selectedItems.value = [];
  publishProgress.value = [];

  // Clear form data
  Object.keys(publishForm).forEach((key) => {
    if (Array.isArray(publishForm[key])) {
      publishForm[key] = [];
    } else if (typeof publishForm[key] === "boolean") {
      publishForm[key] = false;
    } else {
      publishForm[key] = "";
    }
  });

  // Reset flags
  historyLoading.value = false;

  // Close dialogs
  detailDialogVisible.value = false;
  contentPreviewDialogVisible.value = false;
  confirmDialogVisible.value = false;

  // Clear batch operations
  clearSelection();
});
</script>

<style scoped>
/* 导入布局增强样式 */
@import "@/styles/layout-enhancement.css";
@import "@/styles/card-enhancement.css";
@import "@/styles/form-enhancement.css";
@import "@/styles/content-display-enhancement.css";
@import "@/styles/history-enhancement.css";
@import "@/styles/animation-enhancement.css";
/* 导入发布表单标签深色主题优化样式 - 专门处理表单标签颜色 */
@import "@/styles/publishing-form-labels.css";

/* 浮动快速操作触发按钮 */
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

.quick-action-trigger:active {
  transform: scale(0.95);
}

/* 快速操作面板过渡动画 */
.slide-fade-enter-active,
.slide-fade-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.slide-fade-enter-from {
  transform: translateX(100%);
  opacity: 0;
}

.slide-fade-leave-to {
  transform: translateX(100%);
  opacity: 0;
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

  .dark & {
    background-color: #0f172a;
    color: #e2e8f0;
  }

  * {
    box-sizing: border-box;
  }
}

/* 响应式调整 */
@media (max-width: 768px) {
  .publishing {
    padding: 16px;
  }
}

.page-header {
  position: relative;
  margin-bottom: 24px;
  border-radius: 12px;
  overflow: hidden;
  min-height: 160px;
  box-shadow: 0 4px 20px rgba(102, 126, 234, 0.3);
}

/* 背景装饰层 */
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

/* 内容层 */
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

/* 统计数据卡片 */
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

/* 动画定义 */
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

/* 响应式设计 */
@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    align-items: flex-start;
    padding: 30px 20px;
  }

  .header-title {
    font-size: 24px;
  }

  .title-icon {
    font-size: 28px;
  }

  .header-subtitle {
    font-size: 14px;
  }

  .header-stats {
    width: 100%;
    flex-direction: column;
    gap: 12px;
  }

  .stat-card {
    width: 100%;
  }

  .page-header {
    min-height: auto;
  }
}

/* 现代化卡片样式 - 紧凑优化 */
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

  &::before {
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

  &:hover {
    box-shadow:
      0 8px 24px rgba(0, 0, 0, 0.08),
      0 4px 8px rgba(0, 0, 0, 0.04);
    transform: translateY(-2px);
    border-color: #d1d5db;

    &::before {
      opacity: 1;
      animation: shimmer 2s linear infinite;
    }
  }

  :deep(.el-card__header) {
    padding: 18px 24px;
    min-height: auto;
  }

  :deep(.el-card__body) {
    padding: 20px !important;
  }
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

  .header-left {
    display: flex;
    align-items: center;
    gap: 8px;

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

      &:hover {
        transform: translateY(-1px);
        box-shadow: 0 3px 10px rgba(102, 126, 234, 0.35);
      }
    }

    .header-title {
      font-size: 14px;
      font-weight: 700;
      letter-spacing: 0.1px;
      line-height: 1.2;
    }
  }

  .header-actions {
    display: flex;
    gap: 6px;
    align-items: center;

    .search-input {
      width: 220px;

      :deep(.el-input__wrapper) {
        border-radius: 16px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
        transition: all 0.3s ease;
        padding: 4px 12px;

        &:hover {
          box-shadow: 0 3px 10px rgba(0, 0, 0, 0.08);
        }

        .el-input__inner {
          font-size: 13px;
        }
      }
    }

    .el-button {
      padding: 5px 12px;
      font-size: 13px;
      height: 30px;
    }
  }
}

/* 表单优化 */
.publish-form {
  /* 第一个表单项增加上边距 */
  .content-select-item {
    margin-top: 20px !important;
  }

  /* 选择内容框宽度限制 */
  .content-select-narrow {
    width: 50% !important;
    max-width: 600px !important;
  }
}

:deep(.el-form) {
  .el-form-item {
    margin-bottom: 18px !important;

    &:last-child {
      margin-bottom: 0 !important;
    }
  }

  .el-form-item__label {
    padding-bottom: 8px !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    color: #374151 !important;
    line-height: 1.5 !important;
  }

  .el-input,
  .el-select,
  .el-date-picker {
    :deep(.el-input__wrapper) {
      padding: 10px 14px !important;
      border-radius: 8px !important;
    }
  }

  .el-textarea {
    :deep(.el-textarea__inner) {
      padding: 12px 14px !important;
      border-radius: 8px !important;
      line-height: 1.6 !important;
      min-height: 100px !important;
    }
  }

  .el-checkbox {
    margin-right: 0 !important;
    padding: 8px 12px !important;
    border-radius: 8px !important;
    transition: all 0.3s ease;

    &:hover {
      background-color: #f3f4f6;
    }

    :deep(.el-checkbox__label) {
      font-size: 14px;
      font-weight: 500;
      color: #374151;
      padding-left: 10px;
    }
  }

  .el-radio {
    margin-right: 20px !important;

    :deep(.el-radio__label) {
      font-size: 14px;
      font-weight: 500;
      color: #374151;
    }
  }
}

.content-option {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.content-title {
  font-weight: 500;
  color: var(--theme-text-primary);
  font-size: 14px;
}

.content-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.meta-text {
  font-size: 12px;
  color: var(--theme-text-tertiary);
}

/* 内容预览卡片样式 */
.content-preview-card {
  margin-top: 10px;
  border: 1px solid var(--theme-border-primary);
  background-color: var(--theme-bg-card);
}

.preview-header {
  margin-bottom: 15px;
}

.preview-header h4 {
  margin: 0 0 8px 0;
  color: var(--theme-text-primary);
  font-size: 16px;
  font-weight: 600;
}

.preview-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
  color: #606266;
}

.preview-content {
  margin-bottom: 15px;
}

.content-excerpt {
  padding: 12px;
  background: var(--theme-bg-secondary);
  border-radius: 6px;
  font-size: 14px;
  line-height: 1.6;
  color: var(--theme-text-secondary);
  margin-bottom: 10px;
}

.preview-tags {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.tags-label {
  font-size: 13px;
  color: #909399;
  font-weight: 500;
}

.tag-item {
  margin-right: 6px;
  margin-bottom: 4px;
}

.preview-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  padding-top: 10px;
  border-top: 1px solid var(--theme-border-secondary);
}

/* 完整内容预览对话框样式 */
.full-content-preview {
  max-height: 70vh;
  overflow-y: auto;
}

.full-content-preview .content-header {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid var(--theme-border-primary);
}

.full-content-preview .content-header h2 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 20px;
  font-weight: 600;
}

.full-content-preview .content-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.full-content-preview .meta-item {
  font-size: 13px;
  color: #606266;
}

.full-content-preview .content-body {
  margin-bottom: 20px;
}

.full-content-preview .content-text {
  font-size: 14px;
  line-height: 1.8;
  color: #303133;
}

.full-content-preview .content-text :deep(h1),
.full-content-preview .content-text :deep(h2),
.full-content-preview .content-text :deep(h3) {
  margin: 20px 0 10px 0;
  color: #303133;
}

.full-content-preview .content-text :deep(p) {
  margin: 10px 0;
}

.full-content-preview .content-text :deep(ul),
.full-content-preview .content-text :deep(ol) {
  margin: 10px 0;
  padding-left: 20px;
}

.full-content-preview .content-tags,
.full-content-preview .content-summary {
  margin-bottom: 20px;
  padding: 15px;
  background: var(--theme-bg-secondary);
  border-radius: 8px;
}

.full-content-preview .content-tags h4,
.full-content-preview .content-summary h4 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 14px;
  font-weight: 600;
}

.full-content-preview .content-summary p {
  margin: 0;
  font-size: 14px;
  line-height: 1.6;
  color: #606266;
}

/* 统计卡片行 */
.stats-row {
  margin-bottom: 24px;

  .stat-card {
    border-radius: 12px;
    border: 1px solid #e5e7eb;
    transition: all 0.3s ease;

    &:hover {
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
      transform: translateY(-2px);
      border-color: #d1d5db;
    }

    :deep(.el-statistic__head) {
      font-size: 13px;
      font-weight: 600;
      color: #6b7280;
      margin-bottom: 8px;
    }

    :deep(.el-statistic__content) {
      font-size: 28px;
      font-weight: 700;
      color: #111827;
    }
  }
}

/* 筛选栏 */
.filter-bar {
  background: #f9fafb !important;
  padding: 12px 16px !important;
  border-radius: 8px !important;
  margin-bottom: 12px !important;
  margin-top: -2px !important;
  border: 1px solid #e5e7eb;

  :deep(.el-row) {
    margin-bottom: 0 !important;
  }

  :deep(.el-col) {
    margin-bottom: 0 !important;
  }

  :deep(.el-select),
  :deep(.el-date-editor) {
    width: 100%;
  }
}

/* 分页 */
.pagination-wrapper {
  margin-top: 14px;
  padding: 14px 16px;
  text-align: center;
  border-radius: 0 0 12px 12px;
}

/* 表格优化 */
:deep(.el-table) {
  font-family:
    -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
    "Hiragino Sans GB", "Microsoft YaHei", sans-serif;

  th {
    font-weight: 600;
    letter-spacing: 0.3px;
    background-color: #f9fafb !important;
  }

  td {
    font-weight: 400;
    letter-spacing: 0.2px;
  }

  .platform-cell {
    display: flex;
    align-items: center;
    gap: 8px;

    .platform-icon {
      font-size: 16px;
      color: #667eea;
    }
  }
}

/* 进度内容 */
.progress-content {
  padding: 0;

  .platform-progress {
    margin-bottom: 16px;
    padding: 12px;
    background: #f9fafb;
    border-radius: 8px;

    &:last-child {
      margin-bottom: 0;
    }

    .platform-info {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;

      .platform-icon {
        font-size: 18px;
        color: #667eea;
      }

      .platform-name {
        font-size: 14px;
        font-weight: 600;
        color: #111827;
      }
    }

    .progress-text {
      margin-top: 6px;
      font-size: 12px;
      color: #6b7280;
    }
  }
}

/* 按钮美化 */
:deep(.el-button--primary) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  font-weight: 600;
  letter-spacing: 0.5px;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

  &:hover {
    background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%);
    transform: translateY(-2px);
    box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);
  }

  &:active {
    transform: translateY(0);
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
  }
}

:deep(.el-button--success) {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
  border: none;
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(16, 185, 129, 0.3);

  &:hover {
    background: linear-gradient(135deg, #059669 0%, #047857 100%);
    transform: translateY(-2px);
    box-shadow: 0 4px 16px rgba(16, 185, 129, 0.4);
  }
}

:deep(.el-button--danger) {
  background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
  border: none;
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(239, 68, 68, 0.3);

  &:hover {
    background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
    transform: translateY(-2px);
    box-shadow: 0 4px 16px rgba(239, 68, 68, 0.4);
  }
}

/* 详情对话框标签页样式 */
.detail-tabs {
  margin-top: 20px;

  .version-history-tab {
    min-height: 400px;
    max-height: 500px;
    overflow-y: auto;
  }

  .stats-tab {
    padding: 20px;

    .engagement-rate {
      margin-top: 20px;

      h4 {
        margin-bottom: 12px;
        color: #303133;
        font-size: 14px;
        font-weight: 600;
      }
    }
  }
}

.error-message,
.platform-link {
  margin-top: 20px;

  h4 {
    margin-bottom: 10px;
    color: #303133;
    font-size: 14px;
    font-weight: 600;
  }
}

@media (max-width: 768px) {
  .publishing {
    padding: 16px;
  }

  .header-content {
    flex-direction: column;
    gap: 20px;
    text-align: center;
    padding: 20px 16px;
  }

  .header-title {
    font-size: 24px;
    justify-content: center;
  }

  .title-icon {
    font-size: 28px;
  }

  .header-subtitle {
    font-size: 14px;
  }

  .header-stats {
    justify-content: center;
    flex-wrap: wrap;
    gap: 12px;
    width: 100%;
  }

  .stat-card {
    min-width: 100px;
    padding: 12px 16px;
  }

  .platform-progress {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }

  .card-header-compact {
    flex-direction: column;
    gap: 12px;
    align-items: stretch;

    .header-left {
      justify-content: center;
    }

    .header-actions {
      justify-content: center;
      flex-wrap: wrap;

      .search-input {
        width: 100%;
        max-width: 280px;
      }
    }
  }

  .stats-row .el-col {
    margin-bottom: 10px;
  }

  .modern-card-compact {
    margin-bottom: 16px !important;
    border-radius: 12px;

    :deep(.el-card__header) {
      padding: 16px;
    }

    :deep(.el-card__body) {
      padding: 16px;
    }
  }
}

/* 深色主题文字颜色优化 */
.dark .el-form .el-form-item__label {
  color: #e5e7eb !important;
}

.dark .platform-option,
.dark .content-option {
  color: #e5e7eb !important;
}
</style>
