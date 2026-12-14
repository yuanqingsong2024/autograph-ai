<template>
  <Teleport to="body">
    <Transition name="agent-panel">
      <div
        v-if="agentStore.visible"
        class="agent-panel"
        :class="{ 'dark-theme': isDarkTheme }"
        @keydown.esc="handleClose"
      >
        <!-- 头部 -->
        <div class="panel-header">
          <div class="header-left">
            <el-icon class="agent-icon"><MagicStick /></el-icon>
            <div class="header-info">
              <span class="agent-name">Agent 智能助手</span>
              <div class="agent-status">
                <span class="status-dot" :class="{ online: !agentStore.quotaExceeded }"></span>
                <span class="status-text">{{ agentStore.quotaExceeded ? '配额耗尽' : '在线' }}</span>
              </div>
            </div>
          </div>
          <div class="header-actions">
            <el-tooltip content="会话历史">
              <el-button text circle @click="showSessionDrawer = true">
                <el-icon><ChatLineRound /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="新建会话">
              <el-button text circle @click="handleNewSession">
                <el-icon><Plus /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="关闭">
              <el-button text circle @click="handleClose">
                <el-icon><Close /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>

        <!-- 当前页面上下文 -->
        <div class="route-context">
          <span class="context-label">当前页面：</span>
          <span class="context-value">{{ agentStore.currentPageName }}</span>
        </div>

        <!-- 配额警告 -->
        <div v-if="agentStore.quotaExceeded" class="quota-warning">
          <el-icon><Warning /></el-icon>
          <span>AI 配额已用完，请在设置中升级套餐</span>
        </div>

        <!-- 消息列表 -->
        <div class="messages-container" ref="messagesContainer">
          <!-- 空状态 -->
          <div v-if="agentStore.messages.length === 0" class="empty-state">
            <el-icon class="empty-icon"><ChatLineRound /></el-icon>
            <p>问我任何关于 SEO/GEO 的问题</p>
            <p class="empty-hint">例如："本周表现最好的关键词是什么？"</p>
          </div>

          <!-- 消息列表 -->
          <div
            v-for="msg in agentStore.messages"
            :key="msg.id"
            class="message"
            :class="msg.role"
          >
            <div class="message-avatar">
              <el-icon v-if="msg.role === 'user'"><User /></el-icon>
              <el-icon v-else><MagicStick /></el-icon>
            </div>
            <div class="message-content">
              <div class="message-bubble">
                <!-- Markdown 渲染 -->
                <MarkdownRenderer
                  v-if="msg.role === 'assistant' && msg.content"
                  :content="msg.content"
                />
                <!-- 用户消息 -->
                <div v-else v-html="formatUserMessage(msg.content)"></div>
              </div>

              <!-- 建议操作 -->
              <div
                v-if="msg.suggestions && msg.suggestions.length"
                class="suggestion-actions"
              >
                <span class="suggestions-label">建议操作：</span>
                <div class="suggestion-tags">
                  <el-tag
                    v-for="suggestion in msg.suggestions"
                    :key="suggestion.id"
                    size="small"
                    class="suggestion-tag"
                    @click="handleSuggestion(suggestion)"
                  >
                    {{ suggestion.label }}
                  </el-tag>
                </div>
              </div>
            </div>
            <div class="message-time">{{ formatTime(msg.createdAt) }}</div>
          </div>

          <!-- 打字指示器 -->
          <div v-if="agentStore.sending" class="message assistant typing">
            <div class="message-avatar">
              <el-icon><MagicStick /></el-icon>
            </div>
            <div class="message-content">
              <div class="message-bubble typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        </div>

        <!-- P1 二次确认卡片 -->
        <AgentConfirmationCard
          v-if="agentStore.pendingConfirmation"
          :confirmation="agentStore.pendingConfirmation"
          :loading="agentStore.confirming"
          class="confirmation-card-standalone"
          @confirm="handleConfirm"
          @cancel="handleCancel"
          @retry="handleRetry"
        />

        <!-- 确认错误提示 -->
        <div v-if="agentStore.confirmationError" class="confirmation-error">
          <el-icon><CircleClose /></el-icon>
          <span>{{ agentStore.confirmationError }}</span>
          <el-button size="small" text @click="handleRetryFromError">
            重试
          </el-button>
        </div>

        <!-- 快捷问题 -->
        <div v-if="agentStore.messages.length === 0" class="quick-questions">
          <el-button
            v-for="q in agentStore.quickQuestions"
            :key="q.label"
            size="small"
            class="quick-btn"
            :disabled="agentStore.sending || agentStore.quotaExceeded"
            @click="handleQuickQuestion(q.prompt)"
          >
            {{ q.label }}
          </el-button>
        </div>

        <!-- 输入区 -->
        <div class="input-area">
          <el-input
            v-model="inputMessage"
            type="textarea"
            :rows="2"
            :maxlength="1000"
            show-word-limit
            :placeholder="inputPlaceholder"
            :disabled="agentStore.sending || agentStore.quotaExceeded"
            resize="none"
            @keydown.enter.ctrl="handleSend"
            @keydown.enter.meta="handleSend"
          />
          <el-button
            type="primary"
            :loading="agentStore.sending"
            :disabled="!canSend"
            class="send-btn"
            @click="handleSend"
          >
            <el-icon><Promotion /></el-icon>
          </el-button>
        </div>

        <!-- 错误提示 -->
        <div v-if="agentStore.lastError" class="error-hint">
          <el-icon><CircleClose /></el-icon>
          <span>{{ agentStore.lastError }}</span>
        </div>

        <!-- 会话抽屉 -->
        <AgentSessionDrawer
          v-model:visible="showSessionDrawer"
          @select="handleSelectSession"
          @delete="handleDeleteSession"
        />
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
/**
 * Agent 右侧滑出面板
 * 宽度 380px，右侧固定定位
 */
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { storeToRefs } from 'pinia'
import {
  MagicStick,
  Close,
  Plus,
  ChatLineRound,
  User,
  Promotion,
  Warning,
  CircleClose,
} from '@element-plus/icons-vue'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'
import AgentSessionDrawer from './AgentSessionDrawer.vue'
import AgentConfirmationCard from './AgentConfirmationCard.vue'
import { useAgentStore } from '@/stores/agent'
import type { SuggestionAction } from './agent-types'

// Store
const agentStore = useAgentStore()
const { visible } = storeToRefs(agentStore)

// 状态
const inputMessage = ref('')
const showSessionDrawer = ref(false)
const messagesContainer = ref<HTMLElement | null>(null)

// 主题检测
const isDarkTheme = computed(() => {
  return document.documentElement.classList.contains('dark')
})

// 占位符
const inputPlaceholder = computed(() => {
  if (agentStore.quotaExceeded) {
    return 'AI 配额已用完，请升级套餐后继续...'
  }
  if (agentStore.sending) {
    return 'AI 正在思考...'
  }
  return '问我任何关于 SEO/GEO 的问题... (Ctrl+Enter 发送)'
})

// 能否发送
const canSend = computed(() => {
  return inputMessage.value.trim().length > 0 && !agentStore.sending && !agentStore.quotaExceeded
})

// 格式化用户消息
function formatUserMessage(content: string): string {
  // 转义 HTML
  return content
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

// 格式化时间
function formatTime(dateStr: string): string {
  const date = new Date(dateStr)
  return date.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

// 发送消息
async function handleSend() {
  if (!canSend.value) return
  const content = inputMessage.value.trim()
  inputMessage.value = ''
  await agentStore.sendMessage(content)
  scrollToBottom()
}

// 快捷问题
async function handleQuickQuestion(prompt: string) {
  inputMessage.value = prompt
  await handleSend()
}

// 处理建议操作
function handleSuggestion(suggestion: SuggestionAction) {
  if (suggestion.action === 'send_message') {
    agentStore.sendMessage(suggestion.payload.prompt as string)
  } else if (suggestion.action === 'navigate') {
    const path = suggestion.payload.path as string
    if (path) {
      window.location.href = path
    }
  }
}

// 新建会话
async function handleNewSession() {
  await agentStore.createNewSession()
}

// 选择会话
async function handleSelectSession(sessionId: string) {
  showSessionDrawer.value = false
  await agentStore.switchSession(sessionId)
  scrollToBottom()
}

// 删除会话
async function handleDeleteSession(sessionId: string) {
  await agentStore.deleteSession(sessionId)
}

// 关闭面板
function handleClose() {
  agentStore.hidePanel()
}

// ==================== P1 二次确认处理 ====================

/**
 * 确认执行操作
 */
async function handleConfirm(idempotencyKey: string) {
  const success = await agentStore.confirmAction(idempotencyKey)
  if (success) {
    scrollToBottom()
  }
}

/**
 * 取消操作
 */
async function handleCancel() {
  await agentStore.cancelConfirmation()
  scrollToBottom()
}

/**
 * 重新发起操作（过期后）
 */
function handleRetry() {
  agentStore.retryConfirmation()
}

/**
 * 从错误状态重试
 */
function handleRetryFromError() {
  // 使用缓存的幂等键重试
  agentStore.confirmAction()
}

// 滚动到底部
function scrollToBottom() {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

// 监听消息变化，自动滚动
watch(
  () => agentStore.messages.length,
  () => {
    scrollToBottom()
  }
)

// 键盘事件
function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && visible.value) {
    handleClose()
  }
}

// 初始化
onMounted(() => {
  document.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  document.removeEventListener('keydown', handleKeydown)
})
</script>

<style scoped>
/* 面板容器 */
.agent-panel {
  position: fixed;
  top: 0;
  right: 0;
  width: 380px;
  height: 100vh;
  background: #ffffff;
  border-left: 1px solid #dbe2ec;
  box-shadow: -8px 0 24px rgba(15, 23, 42, 0.12);
  z-index: 1999;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  /* FIX-R4：面板展开时浮球（z-index 2000）正压在面板右下角的输入区上，
     实测面板自己的 .send-btn 中心点被浮球覆盖 48.6% ⇒ 同样必须让出底部安全区。
     与页面外壳共用同一个令牌（--app-content-bottom-gutter），不另写 px。 */
  padding-bottom: var(--app-content-bottom-gutter, 88px);
}

/* 深色主题 */
.agent-panel.dark-theme {
  background: #1a2233;
  border-left-color: #2b3648;
}

/* 过渡动画 */
.agent-panel-enter-active,
.agent-panel-leave-active {
  transition: transform 0.22s ease;
}

.agent-panel-enter-from,
.agent-panel-leave-to {
  transform: translateX(100%);
}

/* 头部 */
.panel-header {
  height: 56px;
  padding: 0 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #dbe2ec;
  flex-shrink: 0;
}

.dark-theme .panel-header {
  border-bottom-color: #2b3648;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.agent-icon {
  width: 36px;
  height: 36px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 10px;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
}

.header-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.agent-name {
  font-size: 15px;
  font-weight: 600;
  color: #1f2937;
}

.dark-theme .agent-name {
  color: #e6edf3;
}

.agent-status {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #6b7280;
}

.dark-theme .agent-status {
  color: #8b949e;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #9ca3af;
}

.status-dot.online {
  background: #10b981;
}

.header-actions {
  display: flex;
  gap: 4px;
}

/* 路由上下文 */
.route-context {
  padding: 8px 16px;
  font-size: 12px;
  color: #6b7280;
  background: #f9fafb;
  border-bottom: 1px solid #dbe2ec;
}

.dark-theme .route-context {
  background: #0d1117;
  border-bottom-color: #2b3648;
  color: #8b949e;
}

.route-context .context-label {
  color: #9ca3af;
}

.route-context .context-value {
  color: #374151;
  font-weight: 500;
}

.dark-theme .route-context .context-value {
  color: #b1bac4;
}

/* 配额警告 */
.quota-warning {
  padding: 8px 16px;
  background: #fef3c7;
  color: #92400e;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid #fcd34d;
}

.dark-theme .quota-warning {
  background: #422006;
  color: #fcd34d;
  border-bottom-color: #713f12;
}

/* 消息容器 */
.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 空状态 */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  text-align: center;
  color: #6b7280;
}

.dark-theme .empty-state {
  color: #8b949e;
}

.empty-icon {
  font-size: 48px;
  color: #d1d5db;
  margin-bottom: 16px;
}

.dark-theme .empty-icon {
  color: #4b5563;
}

.empty-state p {
  margin: 4px 0;
  font-size: 14px;
}

.empty-hint {
  color: #9ca3af;
  font-size: 13px;
}

/* 消息 */
.message {
  display: flex;
  gap: 10px;
  max-width: 100%;
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #f3f4f6;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.dark-theme .message-avatar {
  background: #2b3648;
}

.message.assistant .message-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.message-content {
  flex: 1;
  min-width: 0;
}

.message-bubble {
  background: #f3f4f6;
  border-radius: 12px;
  padding: 10px 14px;
  font-size: 14px;
  line-height: 1.6;
  color: #1f2937;
  word-break: break-word;
}

.dark-theme .message-bubble {
  background: #2b3648;
  color: #e6edf3;
}

.message.user .message-bubble {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.message-time {
  font-size: 11px;
  color: #9ca3af;
  margin-top: 4px;
  text-align: right;
}

.message.user .message-time {
  text-align: left;
}

/* 打字指示器 */
.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 12px 16px;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: #9ca3af;
  border-radius: 50%;
  animation: typing 1s ease-in-out infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%,
  60%,
  100% {
    transform: translateY(0);
  }
  30% {
    transform: translateY(-4px);
  }
}

/* 建议操作 */
.suggestion-actions {
  margin-top: 8px;
}

.suggestions-label {
  font-size: 12px;
  color: #6b7280;
  margin-bottom: 6px;
  display: block;
}

.dark-theme .suggestions-label {
  color: #8b949e;
}

.suggestion-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.suggestion-tag {
  height: 28px;
  padding: 4px 10px;
  border-radius: 14px;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  border: 1px solid #dbe2ec;
  background: transparent;
  color: #4b5563;
  transition: all 0.15s ease;
}

.dark-theme .suggestion-tag {
  border-color: #374151;
  color: #9ca3af;
}

.suggestion-tag:hover {
  background: rgba(102, 126, 234, 0.1);
  border-color: #667eea;
  color: #667eea;
}

/* 快捷问题 */
.quick-questions {
  padding: 12px 16px;
  border-top: 1px solid #dbe2ec;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.dark-theme .quick-questions {
  border-top-color: #2b3648;
}

.quick-btn {
  font-size: 12px;
  padding: 4px 10px;
  height: 28px;
  border-radius: 14px;
  border-color: #dbe2ec;
  color: #4b5563;
}

.dark-theme .quick-btn {
  border-color: #374151;
  color: #9ca3af;
}

.quick-btn:hover {
  background: rgba(102, 126, 234, 0.1);
  border-color: #667eea;
  color: #667eea;
}

/* 输入区 */
.input-area {
  padding: 12px 16px;
  border-top: 1px solid #dbe2ec;
  display: flex;
  gap: 8px;
  align-items: flex-end;
  background: #ffffff;
  flex-shrink: 0;
}

.dark-theme .input-area {
  border-top-color: #2b3648;
  background: #1a2233;
}

.input-area :deep(.el-textarea__inner) {
  border-radius: 8px;
  font-size: 14px;
  min-height: 72px !important;
  max-height: 140px;
}

.send-btn {
  width: 36px;
  height: 36px;
  padding: 0;
  border-radius: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  flex-shrink: 0;
}

.send-btn:hover:not(:disabled) {
  background: linear-gradient(135deg, #5a6fd6 0%, #6a4190 100%);
}

/* P1 二次确认卡片 */
.confirmation-card-standalone {
  margin: 12px 16px;
  flex-shrink: 0;
}

/* 确认错误提示 */
.confirmation-error {
  padding: 8px 16px;
  background: #fef2f2;
  color: #dc2626;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  border-top: 1px solid #fecaca;
  flex-shrink: 0;
}

.dark-theme .confirmation-error {
  background: #450a0a;
  color: #fca5a5;
  border-top-color: #7f1d1d;
}

/* 错误提示 */
.error-hint {
  padding: 8px 16px;
  background: #fef2f2;
  color: #dc2626;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  border-top: 1px solid #fecaca;
  flex-shrink: 0;
}

.dark-theme .error-hint {
  background: #450a0a;
  color: #fca5a5;
  border-top-color: #7f1d1d;
}

/* 响应式 */
@media (max-width: 768px) {
  .agent-panel {
    width: min(380px, calc(100vw - 24px));
  }
}
</style>
