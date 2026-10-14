<template>
  <el-drawer
    :model-value="visible"
    title="会话历史"
    direction="rtl"
    size="320px"
    :before-close="handleClose"
    @update:model-value="handleClose"
  >
    <template #header>
      <div class="drawer-header">
        <span class="drawer-title">会话历史</span>
        <el-button type="primary" size="small" @click="handleNewSession">
          <el-icon><Plus /></el-icon>
          新建会话
        </el-button>
      </div>
    </template>

    <div class="session-list">
      <!-- 空状态 -->
      <div v-if="agentStore.sessions.length === 0" class="empty-state">
        <el-icon class="empty-icon"><ChatLineRound /></el-icon>
        <p>还没有会话记录</p>
        <el-button type="primary" size="small" @click="handleNewSession">
          开始提问
        </el-button>
      </div>

      <!-- 会话列表 -->
      <div
        v-for="session in agentStore.sessions"
        :key="session.id"
        class="session-item"
        :class="{ active: session.id === agentStore.activeSessionId }"
        @click="handleSelectSession(session.id)"
      >
        <div class="session-info">
          <div class="session-title">{{ session.title || '新会话' }}</div>
          <div class="session-time">{{ formatTime(session.updatedAt) }}</div>
        </div>
        <el-dropdown trigger="click" @command="(cmd: string) => handleCommand(cmd, session.id)">
          <el-button text circle size="small" class="session-action">
            <el-icon><MoreFilled /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="delete">
                <el-icon><Delete /></el-icon>
                删除会话
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 删除确认 -->
    <el-dialog
      v-model="showDeleteConfirm"
      title="删除会话"
      width="300px"
      :close-on-click-modal="false"
    >
      <p>确定要删除这个会话吗？删除后将无法恢复。</p>
      <template #footer>
        <el-button @click="showDeleteConfirm = false">取消</el-button>
        <el-button type="danger" @click="confirmDelete">删除</el-button>
      </template>
    </el-dialog>
  </el-drawer>
</template>

<script setup lang="ts">
/**
 * Agent 会话历史抽屉
 */
import { ref } from 'vue'
import { Plus, ChatLineRound, MoreFilled, Delete } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'
import { useAgentStore } from '@/stores/agent'

// Props
interface Props {
  visible: boolean
}
defineProps<Props>()

// Emits
const emit = defineEmits<{
  'update:visible': [value: boolean]
  'select': [sessionId: string]
  'delete': [sessionId: string]
}>()

// Store
const agentStore = useAgentStore()

// 状态
const showDeleteConfirm = ref(false)
const pendingDeleteId = ref<string | null>(null)

// 格式化时间
function formatTime(dateStr: string): string {
  const date = new Date(dateStr)
  const now = new Date()
  const diff = now.getTime() - date.getTime()

  // 小于 1 分钟
  if (diff < 60 * 1000) {
    return '刚刚'
  }
  // 小于 1 小时
  if (diff < 60 * 60 * 1000) {
    return `${Math.floor(diff / (60 * 1000))} 分钟前`
  }
  // 小于 24 小时
  if (diff < 24 * 60 * 60 * 1000) {
    return `${Math.floor(diff / (60 * 60 * 1000))} 小时前`
  }
  // 小于 7 天
  if (diff < 7 * 24 * 60 * 60 * 1000) {
    return `${Math.floor(diff / (24 * 60 * 60 * 1000))} 天前`
  }

  return date.toLocaleDateString('zh-CN', {
    month: 'short',
    day: 'numeric',
  })
}

// 关闭
function handleClose() {
  emit('update:visible', false)
}

// 新建会话
async function handleNewSession() {
  await agentStore.createNewSession()
  handleClose()
}

// 选择会话
function handleSelectSession(sessionId: string) {
  emit('select', sessionId)
}

// 命令处理
function handleCommand(command: string, sessionId: string) {
  if (command === 'delete') {
    pendingDeleteId.value = sessionId
    showDeleteConfirm.value = true
  }
}

// 确认删除
async function confirmDelete() {
  if (pendingDeleteId.value) {
    emit('delete', pendingDeleteId.value)
    pendingDeleteId.value = null
  }
  showDeleteConfirm.value = false
}
</script>

<style scoped>
.drawer-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.drawer-title {
  font-size: 16px;
  font-weight: 600;
}

.session-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  text-align: center;
  color: #6b7280;
}

.empty-icon {
  font-size: 48px;
  color: #d1d5db;
  margin-bottom: 12px;
}

.empty-state p {
  margin: 8px 0 16px;
  font-size: 14px;
  color: #9ca3af;
}

.session-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s ease;
}

.session-item:hover {
  background: #f3f4f6;
}

.session-item.active {
  background: rgba(102, 126, 234, 0.1);
  border-left: 3px solid #667eea;
  padding-left: 9px;
}

.session-info {
  flex: 1;
  min-width: 0;
}

.session-title {
  font-size: 14px;
  font-weight: 500;
  color: #1f2937;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.session-item.active .session-title {
  color: #667eea;
}

.session-time {
  font-size: 12px;
  color: #9ca3af;
  margin-top: 2px;
}

.session-action {
  opacity: 0;
  transition: opacity 0.15s ease;
}

.session-item:hover .session-action {
  opacity: 1;
}

/* 深色主题 */
:deep(.dark) .session-item:hover {
  background: #2b3648;
}

:deep(.dark) .session-item.active {
  background: rgba(102, 126, 234, 0.15);
}

:deep(.dark) .session-title {
  color: #e6edf3;
}

:deep(.dark) .session-time {
  color: #8b949e;
}
</style>
