<template>
  <div class="message-center">
    <!-- 页面标题 -->
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Bell /></el-icon>
        消息中心
      </h1>
      <div class="header-actions">
        <el-button
          :disabled="unreadCount === 0"
          type="primary"
          @click="markAllAsRead"
        >
          <el-icon><Check /></el-icon>
          全部已读
        </el-button>
        <el-button :loading="loading" @click="refreshMessages">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <!-- 消息统计 -->
    <div class="message-stats">
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon total">
                <el-icon><Message /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">{{ totalMessages }}</div>
                <div class="stat-label">总消息</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon unread">
                <el-icon><Bell /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number unread">{{ unreadCount }}</div>
                <div class="stat-label">未读</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon today">
                <el-icon><Calendar /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">{{ todayMessages }}</div>
                <div class="stat-label">今日</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon system">
                <el-icon><Setting /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-number">{{ systemMessages }}</div>
                <div class="stat-label">系统</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 消息筛选 -->
    <div class="message-filters">
      <el-card shadow="hover">
        <div class="filter-content">
          <div class="filter-tabs">
            <el-radio-group v-model="activeFilter" @change="filterMessages">
              <el-radio-button label="all">全部</el-radio-button>
              <el-radio-button label="unread">未读</el-radio-button>
              <el-radio-button label="system">系统</el-radio-button>
              <el-radio-button label="task">任务</el-radio-button>
              <el-radio-button label="error">错误</el-radio-button>
              <el-radio-button label="success">成功</el-radio-button>
            </el-radio-group>
          </div>

          <div class="filter-search">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索消息内容..."
              clearable
              @input="searchMessages"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 消息列表 -->
    <div class="message-list">
      <el-card shadow="hover">
        <div v-if="filteredMessages.length === 0" class="empty-state">
          <el-empty description="暂无消息">
            <el-button type="primary" @click="generateSampleMessages">
              生成示例消息
            </el-button>
          </el-empty>
        </div>

        <div v-else class="messages">
          <div
            v-for="message in paginatedMessages"
            :key="message.id"
            class="message-item"
            :class="{
              unread: !message.isRead,
              error: message.type === 'error',
              success: message.type === 'success',
            }"
            @click="markAsRead(message)"
          >
            <div
              class="message-icon"
              :class="getMessageIconClass(message.type)"
            >
              <el-icon>
                <Bell v-if="message.type === 'system'" />
                <Loading v-else-if="message.type === 'task'" />
                <Warning v-else-if="message.type === 'error'" />
                <SuccessFilled v-else-if="message.type === 'success'" />
                <InfoFilled v-else />
              </el-icon>
            </div>

            <div class="message-content">
              <div class="message-header">
                <h4 class="message-title">{{ message.title }}</h4>
                <span class="message-time">{{
                  formatRelativeTime(message.createdAt)
                }}</span>
              </div>
              <p class="message-body">{{ message.content }}</p>
              <div class="message-meta">
                <el-tag :type="getMessageTagType(message.type)" size="small">
                  {{ getMessageTypeText(message.type) }}
                </el-tag>
                <span v-if="message.source" class="message-source">{{
                  message.source
                }}</span>
              </div>
            </div>

            <div class="message-actions">
              <el-button
                v-if="!message.isRead"
                size="small"
                type="primary"
                @click.stop="markAsRead(message)"
              >
                标记已读
              </el-button>
              <el-button
                size="small"
                type="danger"
                @click.stop="deleteMessage(message)"
              >
                删除
              </el-button>
            </div>
          </div>
        </div>

        <!-- 分页 -->
        <div v-if="filteredMessages.length > pageSize" class="pagination">
          <el-pagination
            v-model:current-page="currentPage"
            :page-size="pageSize"
            :total="filteredMessages.length"
            layout="prev, pager, next, jumper, total"
            @current-change="handlePageChange"
          />
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  Bell,
  Check,
  Refresh,
  Search,
  Loading,
  Warning,
  SuccessFilled,
  InfoFilled,
  Message,
  Calendar,
  Setting,
} from "@element-plus/icons-vue";

// 响应式数据
const loading = ref(false);
const activeFilter = ref("all");
const searchKeyword = ref("");
const currentPage = ref(1);
const pageSize = ref(10);

// 消息数据
const messages = ref([]);

// 计算属性
const totalMessages = computed(() => messages.value.length);
const unreadCount = computed(
  () => messages.value.filter((m) => !m.isRead).length,
);
const todayMessages = computed(() => {
  const today = new Date().toDateString();
  return messages.value.filter(
    (m) => new Date(m.createdAt).toDateString() === today,
  ).length;
});
const systemMessages = computed(
  () => messages.value.filter((m) => m.type === "system").length,
);

const filteredMessages = computed(() => {
  let filtered = messages.value;

  // 按类型筛选
  if (activeFilter.value !== "all") {
    if (activeFilter.value === "unread") {
      filtered = filtered.filter((m) => !m.isRead);
    } else {
      filtered = filtered.filter((m) => m.type === activeFilter.value);
    }
  }

  // 按关键词搜索
  if (searchKeyword.value) {
    const keyword = searchKeyword.value.toLowerCase();
    filtered = filtered.filter(
      (m) =>
        m.title.toLowerCase().includes(keyword) ||
        m.content.toLowerCase().includes(keyword),
    );
  }

  return filtered.sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
});

const paginatedMessages = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value;
  const end = start + pageSize.value;
  return filteredMessages.value.slice(start, end);
});

// 方法
const loadMessages = async () => {
  try {
    loading.value = true;

    // 这里应该调用实际的API
    // const response = await api.messages.getList()
    // messages.value = response.data

    // 暂时使用本地存储的消息
    const savedMessages = localStorage.getItem("dashboard_messages");
    if (savedMessages) {
      messages.value = JSON.parse(savedMessages);
    } else {
      messages.value = [];
    }
  } catch (error) {
    console.error("加载消息失败:", error);
    ElMessage.error("加载消息失败");
  } finally {
    loading.value = false;
  }
};

const generateSampleMessages = () => {
  const sampleMessages = [
    {
      id: Date.now() + 1,
      type: "system",
      title: "系统启动成功",
      content: "Autograph.ai 系统已成功启动，所有服务运行正常。",
      source: "系统监控",
      isRead: false,
      createdAt: new Date().toISOString(),
    },
    {
      id: Date.now() + 2,
      type: "success",
      title: "数据采集完成",
      content: "成功采集了50条新的内容数据，数据质量良好。",
      source: "数据采集",
      isRead: false,
      createdAt: new Date(Date.now() - 5 * 60 * 1000).toISOString(),
    },
    {
      id: Date.now() + 3,
      type: "task",
      title: "AI内容生成中",
      content: "正在使用AI模型生成3篇文章，预计完成时间5分钟。",
      source: "AI生成",
      isRead: true,
      createdAt: new Date(Date.now() - 15 * 60 * 1000).toISOString(),
    },
    {
      id: Date.now() + 4,
      type: "success",
      title: "内容发布成功",
      content: "文章《AI技术发展趋势》已成功发布到微博平台。",
      source: "内容发布",
      isRead: false,
      createdAt: new Date(Date.now() - 30 * 60 * 1000).toISOString(),
    },
    {
      id: Date.now() + 5,
      type: "error",
      title: "平台连接失败",
      content: "微信平台API连接超时，请检查网络连接或API配置。",
      source: "平台配置",
      isRead: false,
      createdAt: new Date(Date.now() - 60 * 60 * 1000).toISOString(),
    },
  ];

  messages.value = sampleMessages;
  saveMessages();
  ElMessage.success("已生成示例消息");
};

const saveMessages = () => {
  localStorage.setItem("dashboard_messages", JSON.stringify(messages.value));
};

const refreshMessages = () => {
  loadMessages();
  ElMessage.success("消息已刷新");
};

const markAsRead = (message) => {
  if (!message.isRead) {
    message.isRead = true;
    saveMessages();
    ElMessage.success("已标记为已读");
  }
};

const markAllAsRead = async () => {
  try {
    await ElMessageBox.confirm("确定要将所有消息标记为已读吗？", "确认操作");

    messages.value.forEach((message) => {
      message.isRead = true;
    });

    saveMessages();
    ElMessage.success("所有消息已标记为已读");
  } catch {
    // 用户取消
  }
};

const deleteMessage = async (message) => {
  try {
    await ElMessageBox.confirm("确定要删除这条消息吗？", "确认删除");

    // 确保 ID 是数字类型进行比较
    const messageId =
      typeof message.id === "string" ? parseInt(message.id) : message.id;
    const index = messages.value.findIndex((m) => {
      const mId = typeof m.id === "string" ? parseInt(m.id) : m.id;
      return mId === messageId;
    });

    if (index > -1) {
      messages.value.splice(index, 1);
      saveMessages();
      ElMessage.success("消息已删除");
    } else {
      ElMessage.warning("未找到要删除的消息");
    }
  } catch {
    // 用户取消
  }
};

const filterMessages = () => {
  currentPage.value = 1;
};

const searchMessages = () => {
  currentPage.value = 1;
};

const handlePageChange = (page) => {
  currentPage.value = page;
};

// 工具方法
const formatRelativeTime = (dateString) => {
  const date = new Date(dateString);
  const now = new Date();
  const diff = now - date;
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);

  if (days > 0) return `${days}天前`;
  if (hours > 0) return `${hours}小时前`;
  if (minutes > 0) return `${minutes}分钟前`;
  return "刚刚";
};

const getMessageIconClass = (type) => {
  const classMap = {
    system: "icon-system",
    task: "icon-task",
    error: "icon-error",
    success: "icon-success",
  };
  return classMap[type] || "icon-default";
};

const getMessageTagType = (type) => {
  const typeMap = {
    system: "info",
    task: "warning",
    error: "danger",
    success: "success",
  };
  return typeMap[type] || "info";
};

const getMessageTypeText = (type) => {
  const textMap = {
    system: "系统",
    task: "任务",
    error: "错误",
    success: "成功",
  };
  return textMap[type] || "未知";
};

onMounted(() => {
  loadMessages();
});
</script>

<style lang="scss" scoped>
.message-center {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;

  .page-title {
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 28px;
    font-weight: 700;
    color: #303133;
    margin: 0;
  }

  .header-actions {
    display: flex;
    gap: 12px;
  }
}

.message-stats {
  margin-bottom: 24px;

  .stat-card {
    .stat-content {
      display: flex;
      align-items: center;
      gap: 16px;
      padding: 10px 0;
    }

    .stat-icon {
      width: 50px;
      height: 50px;
      border-radius: 12px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 20px;
      color: white;

      &.total {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      }

      &.unread {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
      }

      &.today {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
      }

      &.system {
        background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
      }
    }

    .stat-info {
      .stat-number {
        font-size: 24px;
        font-weight: 700;
        color: #303133;
        line-height: 1;
        margin-bottom: 4px;

        &.unread {
          color: #f56c6c;
        }
      }

      .stat-label {
        font-size: 14px;
        color: #606266;
      }
    }
  }
}

.message-filters {
  margin-bottom: 24px;

  .filter-content {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 20px;

    .filter-search {
      width: 300px;
    }
  }
}

.message-list {
  .empty-state {
    padding: 60px 0;
  }

  .messages {
    .message-item {
      display: flex;
      align-items: flex-start;
      gap: 16px;
      padding: 20px;
      border-bottom: 1px solid #ebeef5;
      cursor: pointer;
      transition: all 0.3s ease;

      &:hover {
        background-color: #f5f7fa;
      }

      &.unread {
        background-color: #f0f9ff;
        border-left: 4px solid #409eff;
      }

      &.error {
        border-left: 4px solid #f56c6c;
      }

      &.success {
        border-left: 4px solid #67c23a;
      }

      &:last-child {
        border-bottom: none;
      }
    }

    .message-icon {
      width: 44px;
      height: 44px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 18px;
      flex-shrink: 0;

      &.icon-system {
        background: #e1f3d8;
        color: #67c23a;
      }

      &.icon-task {
        background: #fdf6ec;
        color: #e6a23c;
      }

      &.icon-error {
        background: #fef0f0;
        color: #f56c6c;
      }

      &.icon-success {
        background: #f0f9ff;
        color: #409eff;
      }
    }

    .message-content {
      flex: 1;

      .message-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 8px;

        .message-title {
          font-size: 16px;
          font-weight: 600;
          color: #303133;
          margin: 0;
        }

        .message-time {
          font-size: 12px;
          color: #909399;
        }
      }

      .message-body {
        font-size: 14px;
        color: #606266;
        line-height: 1.6;
        margin: 0 0 12px 0;
      }

      .message-meta {
        display: flex;
        align-items: center;
        gap: 12px;

        .message-source {
          font-size: 12px;
          color: #909399;
        }
      }
    }

    .message-actions {
      display: flex;
      flex-direction: column;
      gap: 8px;
      flex-shrink: 0;
    }
  }

  .pagination {
    display: flex;
    justify-content: center;
    margin-top: 24px;
  }
}

@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    gap: 16px;
    align-items: flex-start;
  }

  .filter-content {
    flex-direction: column;
    gap: 16px;
    align-items: flex-start;

    .filter-search {
      width: 100%;
    }
  }

  .message-item {
    flex-direction: column;
    gap: 12px;

    .message-actions {
      flex-direction: row;
      align-self: flex-end;
    }
  }
}
</style>
