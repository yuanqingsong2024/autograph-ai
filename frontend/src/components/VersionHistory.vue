<template>
  <div class="version-history">
    <el-card class="history-card">
      <template #header>
        <div class="unified-card-header gradient-cyan">
          <h3 class="header-title">
            <el-icon><Clock /></el-icon>
            版本历史
          </h3>
          <div class="header-actions">
            <el-button size="small" :loading="loading" @click="refreshHistory">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <div class="history-content">
        <!-- 版本列表 -->
        <el-timeline v-if="versions.length > 0">
          <el-timeline-item
            v-for="version in versions"
            :key="version.version"
            :timestamp="formatTime(version.created_at)"
            placement="top"
            :type="version.is_current ? 'primary' : 'info'"
          >
            <el-card
              class="version-item"
              :class="{ 'current-version': version.is_current }"
            >
              <div class="version-header">
                <div class="version-info">
                  <el-tag
                    :type="version.is_current ? 'success' : 'info'"
                    size="small"
                  >
                    版本 {{ version.version }}
                  </el-tag>
                  <el-tag
                    v-if="version.is_current"
                    type="success"
                    size="small"
                    effect="dark"
                  >
                    当前版本
                  </el-tag>
                  <el-tag
                    v-if="version.is_published"
                    type="warning"
                    size="small"
                  >
                    已发布
                  </el-tag>
                  <el-tag
                    :type="getChangeTypeColor(version.change_type)"
                    size="small"
                  >
                    {{ getChangeTypeLabel(version.change_type) }}
                  </el-tag>
                </div>
                <div class="version-actions">
                  <el-button-group size="small">
                    <el-button @click="viewVersion(version)">
                      <el-icon><View /></el-icon>
                      查看
                    </el-button>
                    <el-button
                      v-if="!version.is_current"
                      @click="compareVersion(version)"
                    >
                      <el-icon><DocumentCopy /></el-icon>
                      对比
                    </el-button>
                    <el-button
                      v-if="!version.is_current && !readonly"
                      type="warning"
                      @click="restoreVersion(version)"
                    >
                      <el-icon><RefreshLeft /></el-icon>
                      回滚
                    </el-button>
                  </el-button-group>
                </div>
              </div>

              <div class="version-content">
                <div class="version-title">{{ version.title }}</div>
                <div v-if="version.change_summary" class="version-summary">
                  <el-icon><EditPen /></el-icon>
                  {{ version.change_summary }}
                </div>
                <div
                  v-if="
                    version.changed_fields && version.changed_fields.length > 0
                  "
                  class="changed-fields"
                >
                  <span class="label">变更字段：</span>
                  <el-tag
                    v-for="field in version.changed_fields"
                    :key="field"
                    size="small"
                    effect="plain"
                  >
                    {{ field }}
                  </el-tag>
                </div>
                <div class="version-meta">
                  <span
                    ><el-icon><Document /></el-icon>
                    {{ version.word_count }} 字</span
                  >
                  <span
                    ><el-icon><User /></el-icon> 用户
                    {{ version.created_by }}</span
                  >
                </div>
              </div>
            </el-card>
          </el-timeline-item>
        </el-timeline>

        <!-- 空状态 -->
        <el-empty
          v-else-if="!loading"
          description="暂无版本历史"
          :image-size="100"
        />

        <!-- 加载状态 -->
        <div v-if="loading" class="loading-container">
          <el-skeleton :rows="3" animated />
        </div>

        <!-- 分页 -->
        <el-pagination
          v-if="total > limit"
          v-model:current-page="currentPage"
          v-model:page-size="limit"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          class="pagination"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- 版本详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="版本详情"
      width="70%"
      :close-on-click-modal="false"
    >
      <div v-if="selectedVersion" class="version-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="版本号">
            {{ selectedVersion.version }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatTime(selectedVersion.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="变更类型">
            <el-tag :type="getChangeTypeColor(selectedVersion.change_type)">
              {{ getChangeTypeLabel(selectedVersion.change_type) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="字数">
            {{ selectedVersion.word_count }}
          </el-descriptions-item>
          <el-descriptions-item label="标题" :span="2">
            {{ selectedVersion.title }}
          </el-descriptions-item>
          <el-descriptions-item
            v-if="selectedVersion.change_summary"
            label="变更说明"
            :span="2"
          >
            {{ selectedVersion.change_summary }}
          </el-descriptions-item>
        </el-descriptions>

        <el-divider />

        <div class="content-preview">
          <h4>内容预览</h4>
          <div class="content-text">{{ selectedVersion.content }}</div>
        </div>
      </div>
    </el-dialog>

    <!-- 版本对比对话框 -->
    <el-dialog
      v-model="compareDialogVisible"
      title="版本对比"
      width="80%"
      :close-on-click-modal="false"
    >
      <VersionCompare
        v-if="compareDialogVisible"
        :content-id="contentId"
        :version-from="compareVersionFrom"
        :version-to="compareVersionTo"
      />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, computed } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  Clock,
  Refresh,
  View,
  DocumentCopy,
  RefreshLeft,
  EditPen,
  Document,
  User,
} from "@element-plus/icons-vue";
import axios from "axios";
import VersionCompare from "./VersionCompare.vue";
import { handleApiError, showSuccess } from "@/utils/error-handler";

const props = defineProps({
  contentId: {
    type: Number,
    required: true,
  },
  readonly: {
    type: Boolean,
    default: false,
  },
});

const versions = ref([]);
const loading = ref(false);
const total = ref(0);
const currentPage = ref(1);
const limit = ref(20);

const detailDialogVisible = ref(false);
const selectedVersion = ref(null);

const compareDialogVisible = ref(false);
const compareVersionFrom = ref(null);
const compareVersionTo = ref(null);

// 获取版本历史
const fetchVersionHistory = async () => {
  loading.value = true;
  try {
    const offset = (currentPage.value - 1) * limit.value;
    const response = await axios.get(
      `/api/versions/history/${props.contentId}`,
      {
        params: { limit: limit.value, offset },
      },
    );

    if (response.data.success) {
      versions.value = response.data.data.versions;
      total.value = response.data.data.total;
    } else {
      throw new Error(response.data.message || "获取版本历史失败");
    }
  } catch (error) {
    handleApiError(error, "获取内容版本历史", fetchVersionHistory);
  } finally {
    loading.value = false;
  }
};

// 刷新历史
const refreshHistory = () => {
  currentPage.value = 1;
  fetchVersionHistory();
};

// 查看版本详情
const viewVersion = async (version) => {
  try {
    const response = await axios.get(
      `/api/versions/detail/${props.contentId}/${version.version}`,
    );

    if (response.data) {
      selectedVersion.value = response.data;
      detailDialogVisible.value = true;
    } else {
      throw new Error("版本详情数据为空");
    }
  } catch (error) {
    handleApiError(error, `查看版本 ${version.version} 的详情`, () =>
      viewVersion(version),
    );
  }
};

// 对比版本
const compareVersion = (version) => {
  const currentVersion = versions.value.find((v) => v.is_current);
  if (!currentVersion) {
    ElMessage.warning("未找到当前版本");
    return;
  }

  compareVersionFrom.value = version.version;
  compareVersionTo.value = currentVersion.version;
  compareDialogVisible.value = true;
};

// 回滚版本
const emit = defineEmits(["restored"]);

const restoreVersion = async (version) => {
  try {
    await ElMessageBox.confirm(
      `确定要回滚到版本 ${version.version} 吗？此操作将创建一个新版本。`,
      "确认版本回滚",
      {
        confirmButtonText: "确定回滚",
        cancelButtonText: "取消",
        type: "warning",
      },
    );

    const response = await axios.post("/api/versions/restore", {
      content_id: props.contentId,
      version: version.version,
    });

    if (response.data && response.data.success) {
      showSuccess(`版本 ${version.version} 回滚成功`);
      await fetchVersionHistory();

      // 发出恢复事件，传递恢复的版本数据
      if (response.data.data) {
        emit("restored", response.data.data);
      }
    } else {
      throw new Error(response.data?.message || "版本回滚失败");
    }
  } catch (error) {
    if (error !== "cancel") {
      handleApiError(error, `回滚到版本 ${version.version}`, () =>
        restoreVersion(version),
      );
    }
  }
};

// 分页处理
const handlePageChange = (page) => {
  currentPage.value = page;
  fetchVersionHistory();
};

const handleSizeChange = (size) => {
  limit.value = size;
  currentPage.value = 1;
  fetchVersionHistory();
};

// 格式化时间
const formatTime = (timeStr) => {
  const date = new Date(timeStr);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
};

// 获取变更类型颜色
const getChangeTypeColor = (type) => {
  const colors = {
    created: "success",
    edited: "primary",
    auto_saved: "info",
    restored: "warning",
  };
  return colors[type] || "info";
};

// 获取变更类型标签
const getChangeTypeLabel = (type) => {
  const labels = {
    created: "创建",
    edited: "编辑",
    auto_saved: "自动保存",
    restored: "回滚",
  };
  return labels[type] || type;
};

// Cleanup: Cancel pending requests
let abortController = null;

onMounted(() => {
  fetchVersionHistory();
});

onBeforeUnmount(() => {
  // Cancel any pending API requests
  if (abortController) {
    abortController.abort();
    abortController = null;
  }

  // Clear component references
  versions.value = [];
  selectedVersion.value = null;
  compareVersionFrom.value = null;
  compareVersionTo.value = null;
});

defineExpose({
  refreshHistory,
});
</script>

<style scoped lang="scss">
.version-history {
  .history-card {
    /* 统一卡片头部样式 */
    .unified-card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 16px 20px;
      margin: -20px -20px 20px -20px;
      background: white;
      border-bottom: 1px solid var(--el-border-color-lighter);

      &.gradient-cyan {
        background: linear-gradient(
          135deg,
          rgba(64, 158, 255, 0.05) 0%,
          rgba(64, 158, 255, 0.1) 100%
        );
      }

      .header-title {
        margin: 0;
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 16px;
        font-weight: 600;
        color: var(--el-text-color-primary);
      }

      .header-actions {
        display: flex;
        align-items: center;
        gap: 12px;
      }
    }

    .card-header {
      display: none; /* Hide original card-header if it exists, use unified one */

      .title {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 16px;
        font-weight: 600;
      }
    }
  }

  .history-content {
    .version-item {
      margin-bottom: 0;
      transition: all 0.3s;

      &:hover {
        box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
      }

      &.current-version {
        border-color: var(--el-color-success);
      }

      .version-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;

        .version-info {
          display: flex;
          gap: 8px;
          flex-wrap: wrap;
        }
      }

      .version-content {
        .version-title {
          font-size: 15px;
          font-weight: 500;
          margin-bottom: 8px;
          color: var(--el-text-color-primary);
        }

        .version-summary {
          display: flex;
          align-items: center;
          gap: 6px;
          font-size: 13px;
          color: var(--el-text-color-regular);
          margin-bottom: 8px;
        }

        .changed-fields {
          display: flex;
          align-items: center;
          gap: 6px;
          margin-bottom: 8px;
          font-size: 12px;

          .label {
            color: var(--el-text-color-secondary);
          }
        }

        .version-meta {
          display: flex;
          gap: 16px;
          font-size: 12px;
          color: var(--el-text-color-secondary);

          span {
            display: flex;
            align-items: center;
            gap: 4px;
          }
        }
      }
    }
  }

  .loading-container {
    padding: 20px;
  }

  .pagination {
    margin-top: 20px;
    display: flex;
    justify-content: center;
  }

  .version-detail {
    .content-preview {
      h4 {
        margin-bottom: 12px;
        color: var(--el-text-color-primary);
      }

      .content-text {
        padding: 16px;
        background-color: var(--el-fill-color-light);
        border-radius: 4px;
        white-space: pre-wrap;
        word-break: break-word;
        max-height: 400px;
        overflow-y: auto;
        line-height: 1.6;
      }
    }
  }
}
</style>
