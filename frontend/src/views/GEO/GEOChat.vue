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
        <span class="status-text">{{
          isConnected ? "在线" : "连接中..."
        }}</span>
        <!-- N12：任何渲染/历史数据异常都能一键回到可用态，聊天页不再"卡死在白屏" -->
        <el-button size="small" text class="new-chat-btn" @click="startNewChat">
          新建对话
        </el-button>
      </div>
    </div>

    <!-- N12：消息渲染失败时给出可读原因 + 恢复出口，主区不整块空白 -->
    <el-alert
      v-if="renderError"
      class="chat-error-banner"
      type="error"
      :closable="false"
      show-icon
      data-testid="chat-error-banner"
    >
      <template #title>消息显示异常：{{ renderError }}</template>
      <div class="chat-error-actions">
        <el-button size="small" @click="startNewChat">新建对话</el-button>
        <el-button size="small" text @click="renderError = ''"
          >继续使用</el-button
        >
      </div>
    </el-alert>

    <!-- 消息列表 -->
    <div ref="messagesContainer" class="messages-container">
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
            <MarkdownRenderer
              v-if="msg.role === 'assistant'"
              :content="msg.content"
            />
            <div v-else class="user-text">{{ formatMessage(msg.content) }}</div>
          </div>

          <!-- 数据可视化 -->
          <div
            v-if="msg.visualization && msg.visualization.type"
            class="message-visualization"
          >
            <component
              :is="getChartComponent(msg.visualization.type)"
              :data="msg.visualization.data"
            />
          </div>

          <!-- 建议操作 -->
          <div
            v-if="msg.suggestions && msg.suggestions.length"
            class="message-suggestions"
          >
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
        @keydown.enter.ctrl="sendMessage()"
        @keydown.enter.shift="inputMessage += '\n'"
      />
      <el-button
        type="primary"
        :loading="isLoading"
        :disabled="!inputMessage.trim()"
        class="send-btn"
        @click="sendMessage()"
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
import { ref, nextTick, onMounted, onUnmounted } from "vue";
import { ElIcon } from "element-plus";
import {
  ChatDotRound,
  ChatLineRound,
  User,
  MagicStick,
  Promotion,
} from "@element-plus/icons-vue";
import MarkdownRenderer from "@/components/MarkdownRenderer.vue";
import BarChart from "@/components/charts/BarChart.vue";
import LineChart from "@/components/charts/LineChart.vue";
import RadarChart from "@/components/charts/RadarChart.vue";
import { seoChat } from "@/api/modules/seoGrowth";
import { extractApiErrorMessage } from "@/utils/api-error";
import { toDisplayText } from "./geoCopyLabels";

// 消息类型
interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: Date;
  visualization?: {
    type: "bar_chart" | "line_chart" | "radar_chart" | "table";
    data: any;
  };
  suggestions?: string[];
}

// C-S2：会话草稿持久化（sessionStorage），避免发送失败/刷新后消息丢失
const CHAT_STORAGE_KEY = "geo-chat-messages-v1";
const CHAT_CONV_KEY = "geo-chat-conversation-id";

/**
 * N12 根因兜底：sessionStorage 是**跨刷新存活**的用户数据。
 *
 * 修复前 content 只保证写入时是字符串（:261-264），但历史版本写进去的对象/数组
 * 会永久留在浏览器里：刷新后重新读取 ⇒ 渲染层拿到对象 ⇒ MarkdownRenderer 的
 * `text.replace(...)` 抛 TypeError ⇒ 整个主区白屏，且**再刷新依旧白屏**
 * （数据还在 storage 里，所以 20 秒后也没有「新建对话」与输入框）。
 *
 * 因此读取必须做一次归一化：content 一律转成可渲染字符串，脏条目直接丢弃，
 * 让页面在任何历史脏数据下都能重新进入。
 */
function normalizePersistedMessage(raw: unknown): ChatMessage | null {
  if (!raw || typeof raw !== "object") return null;
  const item = raw as Record<string, unknown>;
  const role =
    item.role === "assistant"
      ? "assistant"
      : item.role === "user"
        ? "user"
        : null;
  if (!role) return null;
  const content = toDisplayText(item.content);
  if (!content) return null;
  const createdAt = new Date(
    typeof item.createdAt === "string" || typeof item.createdAt === "number"
      ? item.createdAt
      : Date.now(),
  );
  return {
    id:
      typeof item.id === "string" && item.id
        ? item.id
        : `${role}-${Math.random().toString(36).slice(2)}`,
    role,
    content,
    createdAt: Number.isNaN(createdAt.getTime()) ? new Date() : createdAt,
  };
}

function loadPersistedMessages(): ChatMessage[] {
  try {
    const raw = sessionStorage.getItem(CHAT_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed
      .map(normalizePersistedMessage)
      .filter((m): m is ChatMessage => m !== null);
  } catch {
    // JSON 损坏 ⇒ 视为无历史，绝不让页面因为历史数据而白屏
    return [];
  }
}

function persistMessages(list: ChatMessage[]): void {
  try {
    // 只保留最近 50 条，避免 sessionStorage 溢出
    sessionStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(list.slice(-50)));
  } catch {
    // 存储失败不阻断对话
  }
}

// Props
interface Props {
  orgId?: string;
}

const props = withDefaults(defineProps<Props>(), {
  orgId: "",
});

// 状态
const messagesContainer = ref<HTMLElement>();
const inputMessage = ref("");
const isLoading = ref(false);
const isTyping = ref(false);
const isConnected = ref(false);
const messages = ref<ChatMessage[]>(loadPersistedMessages());

/**
 * N12：会话 ID 的读取也必须兜住。
 * `sessionStorage` 在隐私模式/存储配额耗尽时会**直接抛异常**，
 * 之前在 setup 顶层裸调用 ⇒ 组件 setup 抛错 ⇒ 主区永久空白
 * （刷新 20 秒也出不来「新建对话」和输入框，因为根本不是数据问题）。
 */
function readPersistedConversationId(): string {
  try {
    return sessionStorage.getItem(CHAT_CONV_KEY) || "";
  } catch {
    return "";
  }
}

const conversationId = ref<string>(readPersistedConversationId());

/**
 * N12：消息区渲染异常的唯一出口。
 * 之前聊天页「持续空白」的根因之一就是渲染抛错后没有任何兜底：
 * 整个 `.geo-chat` 主区被 Vue 的渲染错误清空，用户既看不到历史也看不到输入框。
 * 现在任何渲染/格式化异常都会落到这条可读横幅上，并且始终保留输入区。
 */
const renderError = ref("");

// 快捷问题
const quickActions = [
  { label: "本周关键词表现", prompt: "本周表现最好的关键词是什么？" },
  { label: "E-E-A-T 评估", prompt: "我的内容 E-E-A-T 评分如何？" },
  { label: "GEO 分数", prompt: "我的 GEO 可引用性分数是多少？" },
  { label: "内容建议", prompt: "有哪些内容可以改进？" },
];

// 图表组件映射
const chartComponents: Record<string, any> = {
  bar_chart: BarChart,
  line_chart: LineChart,
  radar_chart: RadarChart,
};

const getChartComponent = (type: string) => chartComponents[type] || null;

// 用户消息按原始文本显示，助手消息使用 MarkdownRenderer。
function formatMessage(content: string): string {
  // N12：历史脏数据里 content 可能是对象 ⇒ 直接 .replace 会抛错并白屏
  try {
    return toDisplayText(content);
  } catch (error: any) {
    // 兜底：宁可显示纯文本，也不让整块主区因一条脏消息消失
    renderError.value = error?.message || "消息内容无法渲染";
    return "";
  }
}

// 新建对话：清空历史与持久化（N12 的恢复出口）
function startNewChat() {
  messages.value = [];
  conversationId.value = "";
  inputMessage.value = "";
  renderError.value = "";
  isTyping.value = false;
  isLoading.value = false;
  try {
    sessionStorage.removeItem(CHAT_STORAGE_KEY);
    sessionStorage.removeItem(CHAT_CONV_KEY);
  } catch {
    // 存储不可用时仍允许在内存里开始新对话
  }
}

// 格式化时间
function formatTime(date: Date): string {
  return new Date(date).toLocaleTimeString("zh-CN", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

// 发送消息
// C-S2：模板上的 `@keydown.enter.ctrl` / `@click` 必须写成 `sendMessage()`（带括号）。
// 若写成 `sendMessage`（无括号），Vue 会把 KeyboardEvent / MouseEvent 当作第一个
// 参数 `text` 传入 ⇒ `text` 恒为事件对象（truthy）⇒ 请求体的 message 变成对象 ⇒
// 后端 422「message 字段类型错误」。⛔ 不得改回无括号写法。
// 这里的入参防御是第二道防线：即便将来别处再漏写括号，也绝不会把事件对象发给后端。
async function sendMessage(text?: string) {
  // 非字符串入参一律视为「未传文本」：事件对象 / null / undefined 都不得进入请求体
  const explicitText = typeof text === "string" ? text : "";
  const message = explicitText || inputMessage.value.trim();
  if (!message || isLoading.value) return;

  // C-S2：先记住用户这次输入，失败时原样还回输入框（不再「一发失败就没了」）
  const pendingInput = inputMessage.value;
  inputMessage.value = "";

  // 添加用户消息
  const userMessage: ChatMessage = {
    id: `user-${Date.now()}`,
    role: "user",
    content: message,
    createdAt: new Date(),
  };
  messages.value.push(userMessage);
  persistMessages(messages.value);

  // 滚动到底部
  await nextTick();
  scrollToBottom();

  isLoading.value = true;
  isTyping.value = true;
  isConnected.value = true;

  try {
    const data = await seoChat.send(
      message,
      props.orgId || "",
      conversationId.value,
    );
    const payload = (data as any)?.data ?? data;
    if (!payload || (payload.content === undefined && !payload.id)) {
      throw new Error(
        (data as any)?.error || (data as any)?.message || "聊天服务无有效响应",
      );
    }

    const assistantMessage: ChatMessage = {
      id: payload.id || `assistant-${Date.now()}`,
      role: "assistant",
      // C-S2：content 必须是字符串，非字符串（对象/数组）时序列化，避免渲染层抛错导致主区变空白
      content:
        typeof payload.content === "string"
          ? payload.content
          : payload.content == null
            ? ""
            : JSON.stringify(payload.content),
      createdAt: payload.created_at ? new Date(payload.created_at) : new Date(),
      visualization: undefined,
      suggestions: undefined,
    };
    const attachments = payload.attachments || [];
    const viz = attachments.find(
      (a: any) =>
        a?.type === "visualization" || String(a?.type || "").includes("chart"),
    );
    if (viz?.data) {
      assistantMessage.visualization = {
        type: viz.data.type || viz.type || "bar_chart",
        data: viz.data.data || viz.data,
      };
    }
    messages.value.push(assistantMessage);
    persistMessages(messages.value);
    if (payload.conversation_id) {
      conversationId.value = payload.conversation_id;
      sessionStorage.setItem(CHAT_CONV_KEY, payload.conversation_id);
    } else if (!conversationId.value) {
      conversationId.value = payload.id || `conv-${Date.now()}`;
      sessionStorage.setItem(CHAT_CONV_KEY, conversationId.value);
    }
  } catch (error: any) {
    console.error("发送消息失败:", error);
    isConnected.value = false;
    // C-S2：失败必须给可读原因，且不得清空主内容区/丢消息
    const errText = extractApiErrorMessage(
      error,
      "聊天服务暂时不可用，请稍后重试。",
    );
    const errorMessage: ChatMessage = {
      id: `error-${Date.now()}`,
      role: "assistant",
      content: `抱歉，无法获取回复：${errText}`,
      createdAt: new Date(),
    };
    messages.value.push(errorMessage);
    persistMessages(messages.value);
    // C-S2：把用户这次输入原样还回输入框，失败后可一键重发
    if (pendingInput) inputMessage.value = pendingInput;
    renderError.value = errText;
    scrollToBottom();
  } finally {
    isLoading.value = false;
    isTyping.value = false;
    await nextTick();
    scrollToBottom();
  }
}

// 处理建议点击
function handleSuggestion(suggestion: string) {
  sendMessage(suggestion);
}

// 滚动到底部
function scrollToBottom() {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight;
  }
}

// 生命周期
onMounted(() => {
  isConnected.value = true;
  scrollToBottom();
});

onUnmounted(() => {
  isConnected.value = false;
});
</script>

<style scoped>
/* Full-height chat shell is an intentional page-track exception; colors use theme tokens. */
.geo-chat {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--surface-page);
  border-radius: var(--radius-sm, 8px);
  overflow: hidden;
}

/* 头部 */
.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  background: var(--surface-card);
  border-bottom: 1px solid var(--border-default);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-icon {
  font-size: 20px;
  color: var(--action-primary);
}

.header-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-strong);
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
  background: var(--text-muted);
}

.status-indicator.online {
  background: var(--status-success);
}

.status-text {
  font-size: 12px;
  color: var(--text-muted);
}

/* 消息列表 */
.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

/* N12：渲染异常横幅固定在消息区上方，不挤压输入区，也不吞掉历史消息 */
.chat-error-banner {
  margin: 12px 20px 0;
}

.chat-error-actions {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

.new-chat-btn {
  margin-left: 8px;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--text-muted);
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-hint {
  font-size: 12px;
  color: var(--text-placeholder);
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
  background: var(--border-default);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.message.assistant .message-avatar {
  background: linear-gradient(
    135deg,
    var(--action-primary) 0%,
    var(--action-primary-active) 100%
  );
  color: var(--text-inverse);
}

.user-text {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.message-content {
  max-width: 70%;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: var(--radius-md, 12px);
  background: var(--surface-card);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  line-height: 1.6;
}

.message.user .message-bubble {
  background: var(--action-primary);
  color: var(--text-inverse);
}

.message-time {
  font-size: 11px;
  color: var(--text-placeholder);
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
  background: var(--text-muted);
  animation: typing 1.4s infinite;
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
    transform: translateY(-8px);
  }
}

/* 可视化 */
.message-visualization {
  margin-top: 12px;
  background: var(--surface-card);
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
  color: var(--text-muted);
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
  background: var(--surface-card);
  border-top: 1px solid var(--border-default);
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
  background: var(--surface-card);
  border-top: 1px solid var(--border-default);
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
