/**
 * Agent 智能助手 Store
 * 管理全局面板状态、会话和消息
 */
import { defineStore } from "pinia";
import { ref, computed } from "vue";
import type {
  ChatSession,
  AgentMessage,
  AgentRouteContext,
  QuickQuestion,
  AgentCapability,
  SendMessageRequest,
  PendingConfirmation,
} from "@/components/Agent/agent-types";
import { agent } from "@/api/modules/agent";

export const useAgentStore = defineStore("agent", () => {
  // ==================== 面板状态 ====================
  const visible = ref(false);
  const loading = ref(false);
  const sending = ref(false);

  // ==================== 路由上下文 ====================
  const routeContext = ref<AgentRouteContext>({
    path: "/",
    name: undefined,
    title: undefined,
    module: "other",
  });

  // ==================== 会话状态 ====================
  const activeSessionId = ref<string | null>(null);
  const sessions = ref<ChatSession[]>([]);
  const messages = ref<AgentMessage[]>([]);
  const currentSession = ref<ChatSession | null>(null);

  // ==================== 错误与配额 ====================
  const lastError = ref<string | null>(null);
  const quotaExceeded = ref(false);
  const quotaResetAt = ref<string | null>(null);
  const quotaRemaining = ref<number | null>(null);

  // ==================== 能力 ====================
  const capabilities = ref<AgentCapability[]>([]);
  const missingConfigs = ref<string[]>([]);

  // ==================== 待确认动作（P1） ====================
  const pendingConfirmation = ref<PendingConfirmation | null>(null);
  const confirming = ref(false); // 确认中状态
  const confirmationError = ref<string | null>(null);
  // 幂等键缓存（用于重试）
  const currentIdempotencyKey = ref<string | null>(null);

  // ==================== 快捷问题 ====================
  const quickQuestions: QuickQuestion[] = [
    { label: "关键词表现", prompt: "最近我的关键词排名表现如何？" },
    { label: "GEO 分数", prompt: "我的 GEO 优化评分是多少？" },
    { label: "内容建议", prompt: "给我一些内容创作建议" },
    { label: "竞品分析", prompt: "最近有哪些新的竞争对手？" },
  ];

  // ==================== 计算属性 ====================
  const hasActiveSession = computed(() => !!activeSessionId.value);
  const isPanelVisible = computed(() => visible.value);
  const hasError = computed(() => !!lastError.value);
  const hasQuota = computed(
    () => !quotaExceeded.value && quotaRemaining.value !== null,
  );

  // 根据路由上下文获取页面名称
  const currentPageName = computed(() => {
    const moduleMap: Record<string, string> = {
      dashboard: "仪表盘",
      creation: "创作中心",
      seo: "SEO 优化",
      geo: "GEO 增长",
      settings: "设置",
      other: "其他页面",
    };
    return moduleMap[routeContext.value.module || "other"] || "其他页面";
  });

  // ==================== 面板操作 ====================
  function showPanel() {
    visible.value = true;
  }

  function hidePanel() {
    visible.value = false;
  }

  function togglePanel() {
    visible.value = !visible.value;
  }

  // ==================== 路由上下文更新 ====================
  function updateRouteContext(context: Partial<AgentRouteContext>) {
    routeContext.value = {
      ...routeContext.value,
      ...context,
    };
  }

  // ==================== 会话操作 ====================
  async function loadSessions() {
    loading.value = true;
    try {
      const result = await agent.getSessionList(20);
      if (result.success && result.data) {
        sessions.value = result.data.sessions;
      }
    } catch (error) {
      console.error("[Agent Store] loadSessions failed:", error);
    } finally {
      loading.value = false;
    }
  }

  async function createNewSession() {
    loading.value = true;
    try {
      const session = await agent.createSession();
      if (session) {
        sessions.value.unshift(session);
        activeSessionId.value = session.id;
        currentSession.value = session;
        messages.value = [];
        return session;
      }
    } catch (error) {
      console.error("[Agent Store] createNewSession failed:", error);
      lastError.value = "创建会话失败";
    } finally {
      loading.value = false;
    }
    return null;
  }

  async function switchSession(sessionId: string) {
    loading.value = true;
    activeSessionId.value = sessionId;

    try {
      const result = await agent.getSessionMessages(sessionId);
      if (result.success && result.data) {
        messages.value = result.data.messages;
        currentSession.value =
          sessions.value.find((s) => s.id === sessionId) || null;
      }
    } catch (error) {
      console.error("[Agent Store] switchSession failed:", error);
      lastError.value = "加载会话消息失败";
    } finally {
      loading.value = false;
    }
  }

  async function deleteSession(sessionId: string) {
    try {
      const success = await agent.deleteSession(sessionId);
      if (success) {
        sessions.value = sessions.value.filter((s) => s.id !== sessionId);
        if (activeSessionId.value === sessionId) {
          // 切换到第一个会话或创建新会话
          if (sessions.value.length > 0) {
            await switchSession(sessions.value[0].id);
          } else {
            await createNewSession();
          }
        }
      }
    } catch (error) {
      console.error("[Agent Store] deleteSession failed:", error);
      lastError.value = "删除会话失败";
    }
  }

  // ==================== 消息操作 ====================
  async function sendMessage(content: string) {
    if (!activeSessionId.value || !content.trim()) return;

    sending.value = true;
    lastError.value = null;

    // 构建请求
    const request: SendMessageRequest = {
      content: content.trim(),
      routePath: routeContext.value.path,
      routeName: routeContext.value.name,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    };

    try {
      const result = await agent.sendMessage(activeSessionId.value, request);

      if (result.success && result.data) {
        // 添加用户消息
        messages.value.push(result.data.userMessage);
        // 添加助手消息
        messages.value.push(result.data.assistantMessage);

        // 检查是否需要确认（确认消息在消息列表中，通过 type 判断）
        // 后端返回的确认消息会触发 pendingConfirmation 状态更新

        // 更新配额信息
        if (result.data.quota) {
          quotaRemaining.value = result.data.quota.remaining;
          if (result.data.quota.remaining <= 0) {
            quotaExceeded.value = true;
            quotaResetAt.value = result.data.quota.resetAt;
          }
        }

        // 更新会话标题（如果是第一条消息）
        if (messages.value.length === 2) {
          const session = sessions.value.find(
            (s) => s.id === activeSessionId.value,
          );
          if (session) {
            session.title =
              content.trim().slice(0, 30) + (content.length > 30 ? "..." : "");
          }
        }

        return result.data;
      } else if (result.error) {
        lastError.value = result.error.message;

        // 检查是否是配额超限
        if (result.error.code === "AGENT_QUOTA_EXCEEDED") {
          quotaExceeded.value = true;
        }
      }
    } catch (error) {
      console.error("[Agent Store] sendMessage failed:", error);
      lastError.value = "发送消息失败";
    } finally {
      sending.value = false;
    }

    return null;
  }

  // ==================== P1 确认操作 ====================

  /**
   * 加载待确认项（进入会话时调用）
   */
  async function loadPendingConfirmations() {
    if (!activeSessionId.value) return;

    try {
      const result = await agent.getPendingConfirmations(activeSessionId.value);
      if (result.success && result.data && result.data.length > 0) {
        // 取最新的待确认项
        const latest = result.data.sort(
          (a, b) =>
            new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime(),
        )[0];
        pendingConfirmation.value = latest;
      } else {
        pendingConfirmation.value = null;
      }
    } catch (error) {
      console.error("[Agent Store] loadPendingConfirmations failed:", error);
    }
  }

  /**
   * 设置待确认项（从消息中解析）
   */
  function setPendingConfirmation(confirmation: PendingConfirmation | null) {
    pendingConfirmation.value = confirmation;
    confirmationError.value = null;
  }

  /**
   * 确认执行操作
   */
  async function confirmAction(idempotencyKey?: string) {
    if (!activeSessionId.value || !pendingConfirmation.value) return false;

    confirming.value = true;
    confirmationError.value = null;

    // 生成或复用幂等键
    const key =
      idempotencyKey ||
      currentIdempotencyKey.value ||
      agent.generateIdempotencyKey();
    currentIdempotencyKey.value = key;

    try {
      const result = await agent.submitConfirmation(activeSessionId.value, {
        confirmationId: pendingConfirmation.value.id,
        action: "confirm",
        idempotencyKey: key,
      });

      if (result.success && result.data) {
        // 确认成功，移除待确认状态
        pendingConfirmation.value = null;
        currentIdempotencyKey.value = null;

        // 添加结果消息
        if (result.data.result) {
          const resultMessage: AgentMessage = {
            id: `confirmation-result-${Date.now()}`,
            sessionId: activeSessionId.value,
            role: "assistant",
            content: formatConfirmationResult(result.data.result),
            messageType: "text",
            toolCalls: [],
            attachments: [],
            suggestions: [],
            citations: [],
            status: "completed",
            createdAt: new Date().toISOString(),
          };
          messages.value.push(resultMessage);
        }

        return true;
      } else if (result.error) {
        confirmationError.value = result.error.message;

        // 检查是否是过期错误
        if (result.error.code === "AGENT_CONFIRMATION_EXPIRED") {
          pendingConfirmation.value = null;
        }

        return false;
      }
    } catch (error) {
      console.error("[Agent Store] confirmAction failed:", error);
      confirmationError.value = "确认执行失败";
      return false;
    } finally {
      confirming.value = false;
    }

    return false;
  }

  /**
   * 取消操作
   */
  async function cancelConfirmation() {
    if (!activeSessionId.value || !pendingConfirmation.value) return false;

    confirming.value = true;

    try {
      const result = await agent.submitConfirmation(activeSessionId.value, {
        confirmationId: pendingConfirmation.value.id,
        action: "cancel",
        idempotencyKey: agent.generateIdempotencyKey(),
      });

      if (result.success) {
        // 取消成功，移除待确认状态
        pendingConfirmation.value = null;
        currentIdempotencyKey.value = null;

        // 添加取消消息
        const cancelMessage: AgentMessage = {
          id: `cancelled-${Date.now()}`,
          sessionId: activeSessionId.value,
          role: "assistant",
          content: "操作已取消",
          messageType: "text",
          toolCalls: [],
          attachments: [],
          suggestions: [],
          citations: [],
          status: "completed",
          createdAt: new Date().toISOString(),
        };
        messages.value.push(cancelMessage);

        return true;
      }
    } catch (error) {
      console.error("[Agent Store] cancelConfirmation failed:", error);
      confirmationError.value = "取消操作失败";
    } finally {
      confirming.value = false;
    }

    return false;
  }

  /**
   * 重新发起操作（过期后）
   */
  function retryConfirmation() {
    // 清除过期状态，等待用户重新触发
    pendingConfirmation.value = null;
    confirmationError.value = null;
    currentIdempotencyKey.value = null;
  }

  /**
   * 格式化确认结果
   */
  function formatConfirmationResult(result: Record<string, unknown>): string {
    // 根据结果类型格式化显示
    if (result.success) {
      return "操作执行成功";
    } else if (result.partialSuccess) {
      const partial = result.partialSuccess as Array<{
        platform: string;
        status: string;
        message?: string;
      }>;
      const successCount = partial.filter((p) => p.status === "success").length;
      return `部分成功：${successCount}/${partial.length} 个平台发布成功`;
    } else if (result.error) {
      return `执行失败：${result.error}`;
    }
    return "操作完成";
  }

  async function loadCapabilities() {
    try {
      const result = await agent.getCapabilities();
      if (result.success && result.data) {
        capabilities.value = result.data.capabilities;
        missingConfigs.value = result.data.missingConfigs;
      }
    } catch (error) {
      console.error("[Agent Store] loadCapabilities failed:", error);
    }
  }

  // ==================== 初始化 ====================
  async function initialize() {
    await loadSessions();

    // 如果有会话，加载最新的
    if (sessions.value.length > 0) {
      await switchSession(sessions.value[0].id);
    } else {
      // 创建新会话
      await createNewSession();
    }

    // 加载能力
    await loadCapabilities();
  }

  // ==================== 重置 ====================
  function reset() {
    visible.value = false;
    loading.value = false;
    sending.value = false;
    activeSessionId.value = null;
    sessions.value = [];
    messages.value = [];
    currentSession.value = null;
    lastError.value = null;
    quotaExceeded.value = false;
    quotaResetAt.value = null;
    pendingConfirmation.value = null;
    confirming.value = false;
    confirmationError.value = null;
    currentIdempotencyKey.value = null;
  }

  return {
    // 状态
    visible,
    loading,
    sending,
    routeContext,
    activeSessionId,
    sessions,
    messages,
    currentSession,
    lastError,
    quotaExceeded,
    quotaResetAt,
    quotaRemaining,
    capabilities,
    missingConfigs,
    // P1 确认状态
    pendingConfirmation,
    confirming,
    confirmationError,
    currentIdempotencyKey,
    quickQuestions,

    // 计算属性
    hasActiveSession,
    isPanelVisible,
    hasError,
    hasQuota,
    currentPageName,

    // 面板操作
    showPanel,
    hidePanel,
    togglePanel,

    // 路由上下文
    updateRouteContext,

    // 会话操作
    loadSessions,
    createNewSession,
    switchSession,
    deleteSession,

    // 消息操作
    sendMessage,
    loadCapabilities,

    // P1 确认操作
    loadPendingConfirmations,
    setPendingConfirmation,
    confirmAction,
    cancelConfirmation,
    retryConfirmation,

    // 初始化与重置
    initialize,
    reset,
  };
});
