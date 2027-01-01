<template>
  <div class="message-center page-background">
    <div class="page-track page-track--wide">
      <!-- 页面标题 -->
      <div class="page-title-bar">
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
        <el-row :gutter="4">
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
                'type-system': message.type === 'system',
                'type-task': message.type === 'task',
                'type-error': message.type === 'error',
                'type-success': message.type === 'success',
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
  </div>
</template>

<script setup lang="ts">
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
import { useMessages } from "./Messages/useMessages";

const {
  loading,
  activeFilter,
  searchKeyword,
  currentPage,
  pageSize,
  totalMessages,
  unreadCount,
  todayMessages,
  systemMessages,
  filteredMessages,
  paginatedMessages,
  refreshMessages,
  markAsRead,
  markAllAsRead,
  deleteMessage,
  generateSampleMessages,
  filterMessages,
  searchMessages,
  handlePageChange,
  formatRelativeTime,
  getMessageIconClass,
  getMessageTagType,
  getMessageTypeText,
} = useMessages();
</script>

<style lang="scss" scoped>
.message-center {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  padding: 0;
}

.page-title-bar {
  width: 100%;
  max-width: none;
  box-sizing: border-box;
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 0 0 24px 0;

  .page-title {
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 28px;
    font-weight: 700;
    color: var(--text-ink, var(--el-text-color-primary));
    margin: 0;
  }

  .header-actions {
    display: flex;
    gap: 12px;
  }
}

.message-stats {
  margin-bottom: 16px;

  :deep(.el-row) {
    display: flex;
    gap: 8px;
  }

  :deep(.el-col) {
    flex: 1;
  }

  .stat-card {
    :deep(.el-card__body) {
      padding: 12px 10px;
    }

    .stat-content {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 0;
    }

    .stat-icon {
      width: 36px;
      height: 36px;
      border-radius: var(--radius-sm, 8px);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 16px;
      color: white;
      flex-shrink: 0;

      &.total {
        background: linear-gradient(
          135deg,
          var(--action-primary) 0%,
          var(--action-primary-active) 100%
        );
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
      min-width: 0;

      .stat-number {
        font-size: 18px;
        font-weight: 700;
        color: var(--text-ink, var(--el-text-color-primary));
        line-height: 1;
        margin-bottom: 2px;

        &.unread {
          color: var(--color-danger);
        }
      }

      .stat-label {
        font-size: 11px;
        color: var(--text-secondary, var(--el-text-color-regular));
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
      /* N19：卡片一律「浅底 + 彩色边框/图标」，禁止饱和全底色填充。
         border-left 常驻 4px（默认透明）以保持各类型卡片内容对齐。 */
      border-left: 4px solid transparent;
      border-bottom: 1px solid var(--el-border-color-light);
      background-color: var(--surface-card, var(--el-bg-color));
      border-radius: var(--radius-sm, 8px);
      margin-bottom: 12px;
      cursor: pointer;
      transition:
        background-color 0.2s ease,
        border-color 0.2s ease;

      &:hover {
        background-color: var(--el-fill-color-light);
      }

      &:last-child {
        border-bottom: none;
        margin-bottom: 0;
      }

      /* 未读：浅主色底 + 主色左边框（不是饱和实色块） */
      &.unread {
        background-color: var(--el-color-primary-light-9);
        border-left-color: var(--action-primary);

        .message-title {
          font-weight: 700;
        }
      }

      /* 各类型：浅色底 + 同色系左边框，颜色全部走设计令牌 */
      &.type-system {
        background-color: var(--el-color-info-light-9);
        border-left-color: var(--el-color-info);
      }

      &.type-task {
        background-color: var(--el-color-warning-light-9);
        border-left-color: var(--el-color-warning);
      }

      &.type-error {
        background-color: var(--el-color-danger-light-9);
        border-left-color: var(--color-danger, var(--el-color-danger));
      }

      &.type-success {
        background-color: var(--el-color-success-light-9);
        border-left-color: var(--color-success, var(--el-color-success));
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

      /* N19：图标颜色与卡片类型边框同源，浅底彩图标（不叠加饱和底色） */
      &.icon-system {
        background: var(--el-color-info-light-9);
        color: var(--el-color-info);
      }

      &.icon-task {
        background: var(--el-color-warning-light-9);
        color: var(--el-color-warning);
      }

      &.icon-error {
        background: var(--el-color-danger-light-9);
        color: var(--color-danger, var(--el-color-danger));
      }

      &.icon-success {
        background: var(--el-color-success-light-9);
        color: var(--color-success, var(--el-color-success));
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
          color: var(--text-ink, var(--el-text-color-primary));
          margin: 0;
        }

        .message-time {
          font-size: 12px;
          color: var(--text-muted, var(--el-text-color-secondary));
        }
      }

      .message-body {
        font-size: 14px;
        color: var(--text-secondary, var(--el-text-color-regular));
        line-height: 1.6;
        margin: 0 0 12px 0;
      }

      .message-meta {
        display: flex;
        align-items: center;
        gap: 12px;

        .message-source {
          font-size: 12px;
          color: var(--text-muted, var(--el-text-color-secondary));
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
  .page-title-bar {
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
