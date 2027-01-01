/**
 * Agent 智能助手类型定义
 * 基于架构文档 agent-types.ts
 */

// 会话
export interface ChatSession {
  id: string;
  userId: number;
  organizationId?: number;
  title: string;
  scope: "global_agent";
  status: "active" | "archived" | "deleted";
  routeContext: Record<string, unknown>;
  messageCount: number;
  lastMessageAt?: string;
  createdAt: string;
  updatedAt: string;
}

// 消息角色
export type MessageRole = "user" | "assistant" | "system" | "tool";

// 消息类型
export type MessageType = "text" | "tool_call" | "tool_result" | "error";

// 消息状态
export type MessageStatus = "pending" | "completed" | "failed";

// 消息附件
export interface MessageAttachment {
  type: "chart" | "image" | "link";
  data: Record<string, unknown>;
}

// 建议操作
export interface SuggestionAction {
  id: string;
  label: string;
  action: "send_message" | "navigate" | "confirm";
  payload: Record<string, unknown>;
}

// 引用来源
export interface Citation {
  sourceType: string;
  sourceId?: string;
  label: string;
  href?: string;
}

// 工具调用
export interface ToolCall {
  id: string;
  name: string;
  input: Record<string, unknown>;
  result?: unknown;
  status: "pending" | "completed" | "failed";
}

// 消息
export interface AgentMessage {
  id: string;
  sessionId: string;
  role: MessageRole;
  content: string;
  messageType: MessageType;
  intent?: string;
  model?: string;
  provider?: string;
  toolCalls: ToolCall[];
  attachments: MessageAttachment[];
  suggestions: SuggestionAction[];
  citations: Citation[];
  promptTokens?: number;
  completionTokens?: number;
  status: MessageStatus;
  errorCode?: string;
  createdAt: string;
}

// 路由上下文
export interface AgentRouteContext {
  path: string;
  name?: string;
  title?: string;
  module?: "dashboard" | "creation" | "seo" | "geo" | "settings" | "other";
}

// 请求
export interface SendMessageRequest {
  content: string;
  routePath?: string;
  routeName?: string;
  routeQuery?: Record<string, string>;
  propertyUrl?: string;
  timezone?: string;
  clientMessageId?: string;
}

// 路由信息
export interface IntentRoute {
  intent: string;
  confidence: number;
  requiresClarification: boolean;
  requiresConfirmation?: boolean;
}

// 配额信息
export interface QuotaInfo {
  feature: "agent_chat";
  remaining: number;
  resetAt: string;
}

// 发送消息响应
export interface SendMessageResponse {
  success: boolean;
  data?: {
    sessionId: string;
    userMessage: AgentMessage;
    assistantMessage: AgentMessage;
    route: IntentRoute;
    quota?: QuotaInfo;
  };
  error?: {
    code: string;
    message: string;
  };
}

// 会话列表响应
export interface SessionListResponse {
  success: boolean;
  data?: {
    sessions: ChatSession[];
    total: number;
    hasMore: boolean;
  };
  error?: {
    code: string;
    message: string;
  };
}

// 消息列表响应
export interface MessageListResponse {
  success: boolean;
  data?: {
    messages: AgentMessage[];
    hasMore: boolean;
  };
  error?: {
    code: string;
    message: string;
  };
}

// 能力
export interface AgentCapability {
  id: string;
  name: string;
  description: string;
  category: "navigation" | "seo" | "geo" | "content" | "citation" | "schema";
  readOnly: boolean;
  available: boolean;
}

// 能力列表响应
export interface CapabilitiesResponse {
  success: boolean;
  data?: {
    capabilities: AgentCapability[];
    missingConfigs: string[];
  };
  error?: {
    code: string;
    message: string;
  };
}

// 错误码
export const AgentErrorCodes = {
  UNAVAILABLE: "AGENT_UNAVAILABLE",
  QUOTA_EXCEEDED: "AGENT_QUOTA_EXCEEDED",
  SESSION_NOT_FOUND: "AGENT_SESSION_NOT_FOUND",
  INTENT_UNCLEAR: "AGENT_INTENT_UNCLEAR",
  TOOL_NOT_ALLOWED: "AGENT_TOOL_NOT_ALLOWED",
  CONFIRMATION_REQUIRED: "AGENT_CONFIRMATION_REQUIRED",
  CONFIRMATION_EXPIRED: "AGENT_CONFIRMATION_EXPIRED",
  CONFIRMATION_CONFLICT: "AGENT_CONFIRMATION_CONFLICT",
  DUPLICATE_REQUEST: "AGENT_DUPLICATE_REQUEST",
  INPUT_TOO_LONG: "AGENT_INPUT_TOO_LONG",
} as const;

export type AgentErrorCode =
  (typeof AgentErrorCodes)[keyof typeof AgentErrorCodes];

// 风险等级
export type RiskLevel = "medium" | "high" | "critical";

// 确认状态
export type ConfirmationStatus =
  "pending" | "confirming" | "confirmed" | "cancelled" | "expired" | "failed";

// 待确认项
export interface PendingConfirmation {
  id: string; // confirmation_id
  sessionId: string; // 会话 ID
  messageId: string; // 关联消息 ID
  toolId: string; // 工具 ID
  toolName: string; // 工具名称
  description: string; // 操作描述
  params: Record<string, unknown>; // 参数摘要
  riskLevel: RiskLevel; // 风险等级
  expiresAt: number; // 过期时间戳（毫秒）
  inputHash: string; // 输入哈希
  createdAt: string; // 创建时间
}

// 确认请求
export interface ConfirmationRequest {
  confirmationId: string;
  action: "confirm" | "cancel";
  idempotencyKey: string;
}

// 确认响应
export interface ConfirmationResponse {
  success: boolean;
  data?: {
    status: ConfirmationStatus;
    result?: Record<string, unknown>;
  };
  error?: {
    code: string;
    message: string;
  };
}

// 确认结果消息（展示用）
export interface ConfirmationResultMessage {
  type:
    "confirmation_success" | "confirmation_failed" | "confirmation_cancelled";
  toolName: string;
  result?: Record<string, unknown>;
  error?: {
    code: string;
    message: string;
    canRetry: boolean;
  };
}

// 部分成功（content.publish）
export interface PartialSuccess {
  platform: string;
  status: "success" | "failed";
  message?: string;
}

// 面板状态
export interface AgentPanelState {
  visible: boolean;
  loading: boolean;
  sending: boolean;
  error: string | null;
  quotaExceeded: boolean;
  quotaResetAt?: string;
}

// 快捷问题
export interface QuickQuestion {
  label: string;
  prompt: string;
}
