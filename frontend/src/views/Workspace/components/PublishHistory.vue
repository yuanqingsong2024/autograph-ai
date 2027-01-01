<template>
  <div class="publish-history">
    <el-card class="history-card">
      <template #header>
        <div class="card-header">
          <span>发布历史</span>
          <div class="header-actions">
            <el-button size="small" @click="loadHistory">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <!-- 加载状态 -->
      <el-skeleton :loading="loading" animated>
        <template #default>
          <!-- 历史列表 -->
          <div v-if="history.length" class="history-list">
            <div v-for="item in history" :key="item.id" class="history-item">
              <div class="item-main">
                <div class="item-platform">
                  <el-tag :type="getPlatformType(item.platform)" size="small">
                    {{ getPlatformLabel(item.platform) }}
                  </el-tag>
                </div>
                <div class="item-content">
                  <span class="item-title">{{ item.title || "无标题" }}</span>
                  <span class="item-preview">{{
                    truncateContent(item.content)
                  }}</span>
                </div>
              </div>

              <div class="item-meta">
                <div class="item-status">
                  <el-tag :type="getStatusType(item.status)" size="small">
                    {{ getStatusLabel(item.status) }}
                  </el-tag>
                </div>
                <span class="item-time">{{ formatTime(item.created_at) }}</span>
              </div>
            </div>
          </div>

          <!-- 空状态 -->
          <el-empty v-else description="暂无发布历史" :image-size="80" />
        </template>
      </el-skeleton>

      <!-- 分页 -->
      <div v-if="history.length" class="pagination-wrapper">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { Refresh } from "@element-plus/icons-vue";
import { getPublishHistory } from "@/api/modules/advancedPublishing";

interface PublishTask {
  id: string;
  platform: string;
  content: string;
  title?: string;
  status: string;
  created_at: string;
}

const loading = ref(false);
const history = ref<PublishTask[]>([]);
const currentPage = ref(1);
const pageSize = 10;
const total = ref(0);

const platformLabels: Record<string, string> = {
  weibo: "微博",
  zhihu: "知乎",
  xiaohongshu: "小红书",
  douyin: "抖音",
  wechat: "微信公众号",
};

const statusLabels: Record<string, string> = {
  pending: "待发布",
  success: "已发布",
  failed: "失败",
  partial: "部分成功",
  cancelled: "已取消",
};

function getPlatformLabel(platform: string): string {
  return platformLabels[platform] || platform;
}

function getPlatformType(platform: string): string {
  const types: Record<string, string> = {
    weibo: "warning",
    zhihu: "primary",
    xiaohongshu: "danger",
    douyin: "",
    wechat: "success",
  };
  return types[platform] || "info";
}

function getStatusLabel(status: string): string {
  return statusLabels[status] || status;
}

function getStatusType(status: string): string {
  const types: Record<string, string> = {
    pending: "info",
    success: "success",
    failed: "danger",
    partial: "warning",
    cancelled: "info",
  };
  return types[status] || "info";
}

function truncateContent(content: string, maxLength: number = 50): string {
  if (!content) return "";
  if (content.length <= maxLength) return content;
  return content.slice(0, maxLength) + "...";
}

function formatTime(timeStr: string): string {
  if (!timeStr) return "-";
  const date = new Date(timeStr);
  return date.toLocaleString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

async function loadHistory() {
  loading.value = true;
  try {
    const res = await getPublishHistory(pageSize);
    // A-S5/BE-7 情报：后端 BaseResponse 成功字段是 status（不是 code，code 是业务错误码）
    if (res.status === "success" || res.success) {
      history.value = res.data?.history || [];
      total.value = history.value.length;
    }
  } catch (error) {
    console.error("加载发布历史失败:", error);
    ElMessage.error("加载发布历史失败");
  } finally {
    loading.value = false;
  }
}

function handlePageChange(page: number) {
  currentPage.value = page;
  loadHistory();
}

onMounted(() => {
  loadHistory();
});
</script>

<style scoped>
.publish-history {
  width: 100%;
}

.history-card {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.history-item {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  transition: background 0.2s ease;
}

.history-item:hover {
  background: var(--el-fill-color);
}

.item-main {
  display: flex;
  gap: 12px;
  flex: 1;
  min-width: 0;
}

.item-platform {
  flex-shrink: 0;
}

.item-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.item-title {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.item-preview {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
  flex-shrink: 0;
}

.item-time {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
}
</style>
