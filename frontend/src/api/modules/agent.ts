/**
 * Agent 智能助手 API 模块
 * 基于架构文档的 API 设计
 */
import { service } from "../client"
import type {
  SendMessageRequest,
  ChatSession,
  AgentMessage,
  AgentCapability,
  SessionListResponse,
  MessageListResponse,
  SendMessageResponse,
  CapabilitiesResponse,
} from "@/components/Agent/agent-types"

// API 前缀
const AGENT_API_PREFIX = "/api/v1/agent"

// ============================================================================
// 会话管理
// ============================================================================

/**
 * 创建新的 Agent 会话
 */
export async function createSession(): Promise<ChatSession | null> {
  try {
    const response = await service.post(`${AGENT_API_PREFIX}/sessions`)
    return response.data?.data || null
  } catch (error) {
    console.error("[Agent API] createSession failed:", error)
    return null
  }
}

/**
 * 获取当前用户的会话列表
 */
export async function getSessionList(
  limit = 20,
  cursor?: string
): Promise<SessionListResponse> {
  try {
    const params: Record<string, unknown> = { limit }
    if (cursor) params.cursor = cursor

    const response = await service.get(`${AGENT_API_PREFIX}/sessions`, {
      params,
    })
    return response.data
  } catch (error) {
    console.error("[Agent API] getSessionList failed:", error)
    return {
      success: false,
      error: {
        code: "API_ERROR",
        message: "获取会话列表失败",
      },
    }
  }
}

/**
 * 获取会话详情
 */
export async function getSession(
  sessionId: string
): Promise<ChatSession | null> {
  try {
    const response = await service.get(
      `${AGENT_API_PREFIX}/sessions/${sessionId}`
    )
    return response.data?.data || null
  } catch (error) {
    console.error("[Agent API] getSession failed:", error)
    return null
  }
}

/**
 * 删除会话（归档）
 */
export async function deleteSession(sessionId: string): Promise<boolean> {
  try {
    await service.delete(`${AGENT_API_PREFIX}/sessions/${sessionId}`)
    return true
  } catch (error) {
    console.error("[Agent API] deleteSession failed:", error)
    return false
  }
}

// ============================================================================
// 消息管理
// ============================================================================

/**
 * 获取会话消息列表
 */
export async function getSessionMessages(
  sessionId: string,
  limit = 50,
  cursor?: string
): Promise<MessageListResponse> {
  try {
    const params: Record<string, unknown> = { limit }
    if (cursor) params.cursor = cursor

    const response = await service.get(
      `${AGENT_API_PREFIX}/sessions/${sessionId}/messages`,
      { params }
    )
    return response.data
  } catch (error) {
    console.error("[Agent API] getSessionMessages failed:", error)
    return {
      success: false,
      error: {
        code: "API_ERROR",
        message: "获取消息列表失败",
      },
    }
  }
}

/**
 * 发送消息
 */
export async function sendMessage(
  sessionId: string,
  request: SendMessageRequest
): Promise<SendMessageResponse> {
  try {
    const response = await service.post(
      `${AGENT_API_PREFIX}/sessions/${sessionId}/messages`,
      request
    )
    return response.data
  } catch (error: any) {
    console.error("[Agent API] sendMessage failed:", error)

    // 处理配额超限
    if (error.response?.status === 429) {
      return {
        success: false,
        error: {
          code: "AGENT_QUOTA_EXCEEDED",
          message:
            error.response?.data?.message || "AI 配额已用完，请稍后再试",
        },
      }
    }

    // 处理其他错误
    return {
      success: false,
      error: {
        code: error.response?.data?.code || "API_ERROR",
        message: error.response?.data?.message || "发送消息失败",
      },
    }
  }
}

/**
 * 确认执行待定动作
 */
export async function confirmAction(
  sessionId: string,
  messageId: string,
  toolId: string,
  confirmed: boolean
): Promise<{ success: boolean; error?: { code: string; message: string } }> {
  try {
    const response = await service.post(
      `${AGENT_API_PREFIX}/sessions/${sessionId}/confirmations`,
      {
        messageId,
        toolId,
        confirmed,
      }
    )
    return response.data
  } catch (error: any) {
    console.error("[Agent API] confirmAction failed:", error)
    return {
      success: false,
      error: {
        code: error.response?.data?.code || "API_ERROR",
        message: error.response?.data?.message || "确认动作失败",
      },
    }
  }
}

// ============================================================================
// 能力查询
// ============================================================================

/**
 * 获取 Agent 能力列表
 */
export async function getCapabilities(): Promise<CapabilitiesResponse> {
  try {
    const response = await service.get(`${AGENT_API_PREFIX}/capabilities`)
    return response.data
  } catch (error) {
    console.error("[Agent API] getCapabilities failed:", error)
    return {
      success: false,
      error: {
        code: "API_ERROR",
        message: "获取能力列表失败",
      },
    }
  }
}

// ============================================================================
// 聚合导出
// ============================================================================

export const agent = {
  createSession,
  getSessionList,
  getSession,
  deleteSession,
  getSessionMessages,
  sendMessage,
  confirmAction,
  getCapabilities,
}

// 类型导出
export type { ChatSession, AgentMessage, AgentCapability }
