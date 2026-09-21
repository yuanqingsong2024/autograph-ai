<template>
  <div class="geo-chat">
    <!-- 头部 -->
    <div class="chat-header">
      <div class="header-left">
        <el-icon class="header-icon"><ChatDotRound /></el-icon>
        <span class="header-title">GEO 智能助手</span>
      </div>
      <div class="header-right">
        <span class="status-indicator" :class="{ online: isConnected }"></span>
        <span class="status-text">{{ isConnected ? '在线' : '连接中...' }}</span>
      </div>
    </div>

    <!-- 消息列表 -->
    <div class="messages-container" ref="messagesContainer">
      <div v-if="messages.length === 0" class="empty-state">
        <el-icon class="empty-icon"><ChatLineRound /></el-icon>
        <p>问我任何关于 SEO/GEO 的问题</p>
        <p class="empty-hint">例如："本周表现最好的关键词是什么？"</p>
      </div>

      <div
        v-for="msg in messages"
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
            <MarkdownRenderer v-if="msg.role === 'assistant'" :content="msg.content" />
            <div v-else v-html="formatMessage(msg.content)"></div>
          </div>

          <!-- 数据可视化 -->
          <div v-if="msg.visualization && msg.visualization.type" class="message-visualization">
            <component
              :is="getChartComponent(msg.visualization.type)"
              :data="msg.visualization.data"
            />
          </div>

          <!-- 建议操作 -->
          <div v-if="msg.suggestions && msg.suggestions.length" class="message-suggestions">
            <span class="suggestions-label">建议操作：</span>
            <el-tag
              v-for="(suggestion, idx) in msg.suggestions"
              :key="idx"
              size="small"
              class="suggestion-tag"
              @click="handleSuggestion(suggestion)"
            >
              {{ suggestion }}
            </el-tag>
          </div>
        </div>
        <div class="message-time">{{ formatTime(msg.createdAt) }}</div>
      </div>

      <!-- 打字指示器 -->
      <div v-if="isTyping" class="message assistant typing">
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

    <!-- 快捷问题 -->
    <div class="quick-actions">
      <el-button
        v-for="action in quickActions"
        :key="action.label"
        size="small"
        class="quick-btn"
        @click="sendMessage(action.prompt)"
      >
        {{ action.label }}
      </el-button>
    </div>

    <!-- 输入区域 -->
    <div class="input-area">
      <el-input
        v-model="inputMessage"
        type="textarea"
        :rows="2"
        :placeholder="'问我任何关于 SEO/GEO 的问题... (Ctrl+Enter 发送)'"
        resize="none"
        @keydown.enter.ctrl="sendMessage"
        @keydown.enter.shift="inputMessage += '\n'"
      />
      <el-button
        type="primary"
        :loading="isLoading"
        :disabled="!inputMessage.trim()"
        class="send-btn"
        @click="sendMessage"
      >
        <el-icon><Promotion /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * GEO Chat 组件
 * 
 * 自然语言查询 SEO/GEO 数据的对话界面
 */
import { ref, nextTick, onMounted, onUnmounted, watch } from 'vue'
import { ElIcon } from 'element-plus'
import {
  ChatDotRound,
  ChatLineRound,
  User,
  MagicStick,
  Promotion
} from '@element-plus/icons-vue'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'
import BarChart from '@/components/charts/BarChart.vue'
import LineChart from '@/components/charts/LineChart.vue'
import RadarChart from '@/components/charts/RadarChart.vue'

// 消息类型
interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  createdAt: Date
  visualization?: {
    type: 'bar_chart' | 'line_chart' | 'radar_chart' | 'table'
    data: any
  }
  suggestions?: string[]
}

// Props
interface Props {
  orgId?: string
}

const props = withDefaults(defineProps<Props>(), {
  orgId: ''
})

// 状态
const messagesContainer = ref<HTMLElement>()
const inputMessage = ref('')
const isLoading = ref(false)
const isTyping = ref(false)
const isConnected = ref(false)
const messages = ref<ChatMessage[]>([])
const conversationId = ref<string>('')

// 快捷问题
const quickActions = [
  { label: '本周关键词表现', prompt: '本周表现最好的关键词是什么？' },
  { label: 'E-E-A-T 评估', prompt: '我的内容 E-E-A-T 评分如何？' },
  { label: 'GEO 分数', prompt: '我的 GEO 可引用性分数是多少？' },
  { label: '内容建议', prompt: '有哪些内容可以改进？' }
]

// 图表组件映射
const chartComponents: Record<string, any> = {
  bar_chart: BarChart,
  line_chart: LineChart,
  radar_chart: RadarChart
}

const getChartComponent = (type: string) => chartComponents[type] || null

// 格式化消息（支持简单的 Markdown 风格）
function formatMessage(content: string): string {
  return content
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/\n/g, '<br>')
}

// 格式化时间
function formatTime(date: Date): string {
  return new Date(date).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 发送消息
async function sendMessage(text?: string) {
  const message = text || inputMessage.value.trim()
  if (!message || isLoading.value) return

  inputMessage.value = ''
  
  // 添加用户消息
  const userMessage: ChatMessage = {
    id: `user-${Date.now()}`,
    role: 'user',
    content: message,
    createdAt: new Date()
  }
  messages.value.push(userMessage)
  
  // 滚动到底部
  await nextTick()
  scrollToBottom()

  // 模拟助手响应（实际应调用 API）
  isLoading.value = true
  isTyping.value = true

  try {
    // TODO: 调用后端 API
    // const response = await fetch('/api/seo-chat', {
    //   method: 'POST',
    //   body: JSON.stringify({
    //     org_id: props.orgId,
    //     message,
    //     conversation_id: conversationId.value
    //   })
    // })
    // const data = await response.json()

    // 模拟响应
    await new Promise(resolve => setTimeout(resolve, 1500))
    
    const assistantMessage: ChatMessage = {
      id: `assistant-${Date.now()}`,
      role: 'assistant',
      content: generateMockResponse(message),
      createdAt: new Date(),
      visualization: generateMockVisualization(message),
      suggestions: ['查看关键词详情', '生成优化建议']
    }
    messages.value.push(assistantMessage)
    conversationId.value = `conv-${Date.now()}`

  } catch (error) {
    console.error('发送消息失败:', error)
    const errorMessage: ChatMessage = {
      id: `error-${Date.now()}`,
      role: 'assistant',
      content: '抱歉，发生了错误。请稍后重试。',
      createdAt: new Date()
    }
    messages.value.push(errorMessage)
  } finally {
    isLoading.value = false
    isTyping.value = false
    await nextTick()
    scrollToBottom()
  }
}

// 模拟响应
function generateMockResponse(message: string): string {
  if (message.includes('关键词') || message.includes('keyword')) {
    return `根据最近 7 天的数据，**"SEO优化技巧"** 表现最好，获得了 **1,234** 次点击。\n\n以下是 Top 5 关键词：\n\n| 关键词 | 点击 | 展示 | CTR |\n|--------|------|------|-----|\n| SEO优化技巧 | 1,234 | 12,345 | 10.0% |\n| 内容营销策略 | 987 | 9,876 | 10.0% |\n| 关键词研究 | 876 | 8,765 | 10.0% |\n| 网站排名优化 | 765 | 7,654 | 10.0% |\n| 外链建设方法 | 654 | 6,543 | 10.0% |`
  }
  if (message.includes('E-E-A-T') || message.includes('权威')) {
    return `您的内容 E-E-A-T 评分如下：\n\n- **经验 (Experience)**: 75/100 - 建议添加更多实际操作经验分享\n- **专业性 (Expertise)**: 82/100 - 优秀！内容专业性强\n- **权威性 (Authoritativeness)**: 68/100 - 需要更多权威引用\n- **可信度 (Trustworthiness)**: 71/100 - 建议添加作者介绍和联系方式`
  }
  if (message.includes('GEO') || message.includes('分数') || message.includes('可引用')) {
    return `您的 GEO 可引用性评分为 **72/100**，属于中等水平。\n\n**主要优势：**\n- 内容结构清晰\n- 包含数据统计\n\n**需要改进：**\n- Answer Block 覆盖率较低\n- 缺乏 FAQ 结构化内容\n- 外部引用不够`
  }
  return `我已经收到您的问题：「${message}」\n\n作为 GEO 智能助手，我可以帮您：\n\n1. 分析关键词表现\n2. 评估 E-E-A-T 评分\n3. 提供 GEO 优化建议\n4. 追踪流量变化\n\n请告诉我您具体想了解什么？`
}

// 模拟可视化数据
function generateMockVisualization(message: string): ChatMessage['visualization'] {
  if (message.includes('关键词') || message.includes('keyword')) {
    return {
      type: 'bar_chart',
      data: {
        labels: ['SEO优化', '内容营销', '关键词研究', '网站优化', '外链建设'],
        values: [1234, 987, 876, 765, 654],
        title: 'Top 5 关键词点击量'
      }
    }
  }
  if (message.includes('E-E-A-T')) {
    return {
      type: 'radar_chart',
      data: {
        labels: ['经验', '专业性', '权威性', '可信度'],
        values: [75, 82, 68, 71],
        title: 'E-E-A-T 评分'
      }
    }
  }
  return undefined
}

// 处理建议点击
function handleSuggestion(suggestion: string) {
  sendMessage(suggestion)
}

// 滚动到底部
function scrollToBottom() {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 生命周期
onMounted(() => {
  isConnected.value = true
  scrollToBottom()
})

onUnmounted(() => {
  isConnected.value = false
})
</script>

<style scoped>
.geo-chat {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #f5f7fa;
  border-radius: var(--radius-sm, 8px);
  overflow: hidden;
}

/* 头部 */
.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  background: white;
  border-bottom: 1px solid #e4e7ed;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-icon {
  font-size: 20px;
  color: #6366f1;
}

.header-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 6px;
}

.status-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #909399;
}

.status-indicator.online {
  background: #10b981;
}

.status-text {
  font-size: 12px;
  color: #909399;
}

/* 消息列表 */
.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-hint {
  font-size: 12px;
  color: #c0c4cc;
}

/* 消息 */
.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.message.assistant .message-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.message-content {
  max-width: 70%;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: var(--radius-md, 12px);
  background: white;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  line-height: 1.6;
}

.message.user .message-bubble {
  background: #6366f1;
  color: white;
}

.message-time {
  font-size: 11px;
  color: #c0c4cc;
  margin-top: 4px;
}

.message.user .message-time {
  text-align: right;
}

/* 打字指示器 */
.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 16px 20px;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #909399;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-8px); }
}

/* 可视化 */
.message-visualization {
  margin-top: 12px;
  background: white;
  border-radius: var(--radius-sm, 8px);
  padding: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

/* 建议 */
.message-suggestions {
  margin-top: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.suggestions-label {
  font-size: 12px;
  color: #909399;
}

.suggestion-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.suggestion-tag:hover {
  transform: translateY(-2px);
}

/* 快捷问题 */
.quick-actions {
  display: flex;
  gap: 8px;
  padding: 12px 20px;
  background: white;
  border-top: 1px solid #e4e7ed;
  overflow-x: auto;
}

.quick-btn {
  flex-shrink: 0;
}

/* 输入区域 */
.input-area {
  display: flex;
  gap: 12px;
  padding: 16px 20px;
  background: white;
  border-top: 1px solid #e4e7ed;
}

.input-area :deep(.el-textarea__inner) {
  border-radius: var(--radius-sm, 8px);
}

.send-btn {
  flex-shrink: 0;
  width: 48px;
  height: 48px;
  padding: 0;
}
</style>
