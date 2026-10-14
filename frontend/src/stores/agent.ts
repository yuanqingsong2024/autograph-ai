/**
 * Agent 智能助手 Store
 * 管理全局面板状态、会话和消息
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type {
  ChatSession,
  AgentMessage,
  AgentRouteContext,
  QuickQuestion,
  AgentCapability,
  SendMessageRequest,
} from '@/components/Agent/agent-types'
import { agent } from '@/api/modules/agent'

export const useAgentStore = defineStore('agent', () => {
  // ==================== 面板状态 ====================
  const visible = ref(false)
  const loading = ref(false)
  const sending = ref(false)

  // ==================== 路由上下文 ====================
  const routeContext = ref<AgentRouteContext>({
    path: '/',
    name: undefined,
    title: undefined,
    module: 'other',
  })

  // ==================== 会话状态 ====================
  const activeSessionId = ref<string | null>(null)
  const sessions = ref<ChatSession[]>([])
  const messages = ref<AgentMessage[]>([])
  const currentSession = ref<ChatSession | null>(null)

  // ==================== 错误与配额 ====================
  const lastError = ref<string | null>(null)
  const quotaExceeded = ref(false)
  const quotaResetAt = ref<string | null>(null)
  const quotaRemaining = ref<number | null>(null)

  // ==================== 能力 ====================
  const capabilities = ref<AgentCapability[]>([])
  const missingConfigs = ref<string[]>([])

  // ==================== 待确认动作（P1 预留） ====================
  const pendingConfirmation = ref<{
    sessionId: string
    messageId: string
    toolId: string
    description: string
  } | null>(null)

  // ==================== 快捷问题 ====================
  const quickQuestions: QuickQuestion[] = [
    { label: '关键词表现', prompt: '最近我的关键词排名表现如何？' },
    { label: 'GEO 分数', prompt: '我的 GEO 优化评分是多少？' },
    { label: '内容建议', prompt: '给我一些内容创作建议' },
    { label: '竞品分析', prompt: '最近有哪些新的竞争对手？' },
  ]

  // ==================== 计算属性 ====================
  const hasActiveSession = computed(() => !!activeSessionId.value)
  const isPanelVisible = computed(() => visible.value)
  const hasError = computed(() => !!lastError.value)
  const hasQuota = computed(() => !quotaExceeded.value && quotaRemaining.value !== null)

  // 根据路由上下文获取页面名称
  const currentPageName = computed(() => {
    const moduleMap: Record<string, string> = {
      dashboard: '仪表盘',
      creation: '创作中心',
      seo: 'SEO 优化',
      geo: 'GEO 增长',
      settings: '设置',
      other: '其他页面',
    }
    return moduleMap[routeContext.value.module || 'other'] || '其他页面'
  })

  // ==================== 面板操作 ====================
  function showPanel() {
    visible.value = true
  }

  function hidePanel() {
    visible.value = false
  }

  function togglePanel() {
    visible.value = !visible.value
  }

  // ==================== 路由上下文更新 ====================
  function updateRouteContext(context: Partial<AgentRouteContext>) {
    routeContext.value = {
      ...routeContext.value,
      ...context,
    }
  }

  // ==================== 会话操作 ====================
  async function loadSessions() {
    loading.value = true
    try {
      const result = await agent.getSessionList(20)
      if (result.success && result.data) {
        sessions.value = result.data.sessions
      }
    } catch (error) {
      console.error('[Agent Store] loadSessions failed:', error)
    } finally {
      loading.value = false
    }
  }

  async function createNewSession() {
    loading.value = true
    try {
      const session = await agent.createSession()
      if (session) {
        sessions.value.unshift(session)
        activeSessionId.value = session.id
        currentSession.value = session
        messages.value = []
        return session
      }
    } catch (error) {
      console.error('[Agent Store] createNewSession failed:', error)
      lastError.value = '创建会话失败'
    } finally {
      loading.value = false
    }
    return null
  }

  async function switchSession(sessionId: string) {
    loading.value = true
    activeSessionId.value = sessionId

    try {
      const result = await agent.getSessionMessages(sessionId)
      if (result.success && result.data) {
        messages.value = result.data.messages
        currentSession.value = sessions.value.find((s) => s.id === sessionId) || null
      }
    } catch (error) {
      console.error('[Agent Store] switchSession failed:', error)
      lastError.value = '加载会话消息失败'
    } finally {
      loading.value = false
    }
  }

  async function deleteSession(sessionId: string) {
    try {
      const success = await agent.deleteSession(sessionId)
      if (success) {
        sessions.value = sessions.value.filter((s) => s.id !== sessionId)
        if (activeSessionId.value === sessionId) {
          // 切换到第一个会话或创建新会话
          if (sessions.value.length > 0) {
            await switchSession(sessions.value[0].id)
          } else {
            await createNewSession()
          }
        }
      }
    } catch (error) {
      console.error('[Agent Store] deleteSession failed:', error)
      lastError.value = '删除会话失败'
    }
  }

  // ==================== 消息操作 ====================
  async function sendMessage(content: string) {
    if (!activeSessionId.value || !content.trim()) return

    sending.value = true
    lastError.value = null

    // 构建请求
    const request: SendMessageRequest = {
      content: content.trim(),
      routePath: routeContext.value.path,
      routeName: routeContext.value.name,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    }

    try {
      const result = await agent.sendMessage(activeSessionId.value, request)

      if (result.success && result.data) {
        // 添加用户消息
        messages.value.push(result.data.userMessage)
        // 添加助手消息
        messages.value.push(result.data.assistantMessage)

        // 更新配额信息
        if (result.data.quota) {
          quotaRemaining.value = result.data.quota.remaining
          if (result.data.quota.remaining <= 0) {
            quotaExceeded.value = true
            quotaResetAt.value = result.data.quota.resetAt
          }
        }

        // 更新会话标题（如果是第一条消息）
        if (messages.value.length === 2) {
          const session = sessions.value.find((s) => s.id === activeSessionId.value)
          if (session) {
            session.title = content.trim().slice(0, 30) + (content.length > 30 ? '...' : '')
          }
        }

        return result.data
      } else if (result.error) {
        lastError.value = result.error.message

        // 检查是否是配额超限
        if (result.error.code === 'AGENT_QUOTA_EXCEEDED') {
          quotaExceeded.value = true
        }
      }
    } catch (error) {
      console.error('[Agent Store] sendMessage failed:', error)
      lastError.value = '发送消息失败'
    } finally {
      sending.value = false
    }

    return null
  }

  async function loadCapabilities() {
    try {
      const result = await agent.getCapabilities()
      if (result.success && result.data) {
        capabilities.value = result.data.capabilities
        missingConfigs.value = result.data.missingConfigs
      }
    } catch (error) {
      console.error('[Agent Store] loadCapabilities failed:', error)
    }
  }

  // ==================== 初始化 ====================
  async function initialize() {
    await loadSessions()

    // 如果有会话，加载最新的
    if (sessions.value.length > 0) {
      await switchSession(sessions.value[0].id)
    } else {
      // 创建新会话
      await createNewSession()
    }

    // 加载能力
    await loadCapabilities()
  }

  // ==================== 重置 ====================
  function reset() {
    visible.value = false
    loading.value = false
    sending.value = false
    activeSessionId.value = null
    sessions.value = []
    messages.value = []
    currentSession.value = null
    lastError.value = null
    quotaExceeded.value = false
    quotaResetAt.value = null
    pendingConfirmation.value = null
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
    pendingConfirmation,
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

    // 初始化与重置
    initialize,
    reset,
  }
})
