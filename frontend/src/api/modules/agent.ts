/**
 * Agent 智能助手 API 模块
 * 基于架构文档的 API 设计
 */
import { service } from "../client";
import type {
  SendMessageRequest,
  ChatSession,
  AgentMessage,
  AgentCapability,
  SessionListResponse,
  MessageListResponse,
  SendMessageResponse,
  CapabilitiesResponse,
  PendingConfirmation,
  ConfirmationRequest,
  ConfirmationResponse,
} from "@/components/Agent/agent-types";

// API 前缀
const AGENT_API_PREFIX = "/api/v1/agent";

// ============================================================================
// 会话管理
// ============================================================================

/**
 * 创建新的 Agent 会话
 */
export async function createSession(): Promise<ChatSession | null> {
  try {
    const response = await service.post(`${AGENT_API_PREFIX}/sessions`);
    return response.data?.data || null;
  } catch (error) {
    console.error("[Agent API] createSession failed:", error);
    return null;
  }
}

/**
 * 获取当前用户的会话列表
 */
export async function getSessionList(
  limit = 20,
  cursor?: string,
): Promise<SessionListResponse> {
  try {
    const params: Record<string, unknown> = { limit };
    if (cursor) params.cursor = cursor;

    const response = await service.get(`${AGENT_API_PREFIX}/sessions`, {
      params,
    });
    return response.data;
  } catch (error) {
    console.error("[Agent API] getSessionList failed:", error);
    return {
      success: false,
      error: {
        code: "API_ERROR",
        message: "获取会话列表失败",
      },
    };
  }
}

/**
 * 获取会话详情
 */
export async function getSession(
  sessionId: string,
): Promise<ChatSession | null> {
  try {
    const response = await service.get(
      `${AGENT_API_PREFIX}/sessions/${sessionId}`,
    );
    return response.data?.data || null;
  } catch (error) {
    console.error("[Agent API] getSession failed:", error);
    return null;
  }
}

/**
 * 删除会话（归档）
 */
export async function deleteSession(sessionId: string): Promise<boolean> {
  try {
    await service.delete(`${AGENT_API_PREFIX}/sessions/${sessionId}`);
    return true;
  } catch (error) {
    console.error("[Agent API] deleteSession failed:", error);
    return false;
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
  cursor?: string,
): Promise<MessageListResponse> {
  try {
    const params: Record<string, unknown> = { limit };
    if (cursor) params.cursor = cursor;

    const response = await service.get(
      `${AGENT_API_PREFIX}/sessions/${sessionId}/messages`,
      { params },
    );
    return response.data;
  } catch (error) {
    console.error("[Agent API] getSessionMessages failed:", error);
    return {
      success: false,
      error: {
        code: "API_ERROR",
        message: "获取消息列表失败",
      },
    };
  }
}

/**
 * 发送消息
 */
export async function sendMessage(
  sessionId: string,
  request: SendMessageRequest,
): Promise<SendMessageResponse> {
  try {
    const response = await service.post(
      `${AGENT_API_PREFIX}/sessions/${sessionId}/messages`,
      request,
    );
    return response.data;
  } catch (error: any) {
    console.error("[Agent API] sendMessage failed:", error);

    // 处理配额超限
    if (error.response?.status === 429) {
      return {
        success: false,
        error: {
          code: "AGENT_QUOTA_EXCEEDED",
          message: error.response?.data?.message || "AI 配额已用完，请稍后再试",
        },
      };
    }

    // 处理其他错误
    return {
      success: false,
      error: {
        code: error.response?.data?.code || "API_ERROR",
        message: error.response?.data?.message || "发送消息失败",
      },
    };
  }
}

/**
 * 确认执行待定动作
 */
export async function confirmAction(
  sessionId: string,
  messageId: string,
  toolId: string,
  confirmed: boolean,
): Promise<{ success: boolean; error?: { code: string; message: string } }> {
  try {
    const response = await service.post(
      `${AGENT_API_PREFIX}/sessions/${sessionId}/confirmations`,
      {
        messageId,
        toolId,
        confirmed,
      },
    );
    return response.data;
  } catch (error: any) {
    console.error("[Agent API] confirmAction failed:", error);
    return {
      success: false,
      error: {
        code: error.response?.data?.code || "API_ERROR",
        message: error.response?.data?.message || "确认动作失败",
      },
    };
  }
}

// ============================================================================
// 确认操作（P1）
// ============================================================================

/**
 * 获取待确认项列表
 */
export async function getPendingConfirmations(sessionId: string): Promise<{
  success: boolean;
  data?: PendingConfirmation[];
  error?: { code: string; message: string };
}> {
  try {
    const response = await service.get(
      `${AGENT_API_PREFIX}/sessions/${sessionId}/confirmations/pending`,
    );
    return {
      success: true,
      data: response.data?.data || [],
    };
  } catch (error: any) {
    console.error("[Agent API] getPendingConfirmations failed:", error);
    return {
      success: false,
      error: {
        code: error.response?.data?.code || "API_ERROR",
        message: error.response?.data?.message || "获取待确认项失败",
      },
    };
  }
}

/**
 * 提交确认（执行/取消）
 */
export async function submitConfirmation(
  sessionId: string,
  request: ConfirmationRequest,
): Promise<ConfirmationResponse> {
  try {
    const response = await service.post(
      `${AGENT_API_PREFIX}/sessions/${sessionId}/confirmations`,
      request,
    );
    return response.data;
  } catch (error: any) {
    console.error("[Agent API] submitConfirmation failed:", error);

    // 处理确认相关错误码
    if (error.response?.status === 409) {
      const code = error.response?.data?.code;
      let message = error.response?.data?.message || "确认失败";

      switch (code) {
        case "AGENT_CONFIRMATION_EXPIRED":
          message = "确认已过期，请重新发起";
          break;
        case "AGENT_CONFIRMATION_CONFLICT":
          message = "确认状态冲突，请刷新后重试";
          break;
        case "AGENT_DUPLICATE_REQUEST":
          // 幂等返回，视为成功
          return {
            success: true,
            data: {
              status: "confirmed",
              result: error.response?.data?.result,
            },
          };
        case "AGENT_CONFIRMATION_REQUIRED":
          message = "该操作需要确认";
          break;
      }

      return {
        success: false,
        error: {
          code,
          message,
        },
      };
    }

    return {
      success: false,
      error: {
        code: error.response?.data?.code || "API_ERROR",
        message: error.response?.data?.message || "提交确认失败",
      },
    };
  }
}

/**
 * 生成幂等键
 */
export function generateIdempotencyKey(): string {
  return `${Date.now()}-${Math.random().toString(36).substring(2, 15)}`;
}

// ============================================================================
// 能力查询
// ============================================================================

/**
 * 获取 Agent 能力列表
 */
export async function getCapabilities(): Promise<CapabilitiesResponse> {
  try {
    const response = await service.get(`${AGENT_API_PREFIX}/capabilities`);
    return response.data;
  } catch (error) {
    console.error("[Agent API] getCapabilities failed:", error);
    return {
      success: false,
      error: {
        code: "API_ERROR",
        message: "获取能力列表失败",
      },
    };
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
  getPendingConfirmations,
  submitConfirmation,
  generateIdempotencyKey,
  getCapabilities,
};

// 类型导出
export type { ChatSession, AgentMessage, AgentCapability };
