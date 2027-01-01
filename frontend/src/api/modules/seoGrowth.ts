/**
 * SEO 增长功能 API 模块
 *
 * 对应后端路由：
 * - /api/v1/geo-score/* - GEO Citability Score
 * - /api/v1/keywords/* - Quick-Win 关键词检测
 * - /api/v1/traffic/* - 流量波动预警
 * - /api/v1/chat/* - SEO AI 聊天
 * - /api/v1/mcp/* - MCP 兼容接口
 */
import { service } from "../client";

// ============================================================================
// GEO Citability Score
// ============================================================================

export interface GEOBreakdown {
  answerBlock: {
    score: number;
    definitionsFound: number;
    answerBlocksFound: number;
  };
  selfContainment: { score: number; pronounRatio: number };
  structure: { score: number; schemaTypes: string[] };
  statistics: { score: number; dataPoints: number };
  authority: { score: number; hasAuthor: boolean; isFresh: boolean };
}

export interface GEOScoreResult {
  url: string;
  score: number;
  grade: "A" | "B" | "C" | "D" | "F";
  breakdown: GEOBreakdown;
  suggestions: {
    category: string;
    priority: "high" | "medium" | "low";
    impact: number;
    /**
     * N-A：impact 的单位。后端 geo_score.py 固定返回 `"score_points"`
     * （impact 是「预估提升分数」0-10 分，非百分比；impact_note 要求「+{impact} 分」）。
     */
    impact_unit?: string;
    title: string;
    description: string;
    // 后端分析器返回可选优化示例（键：before/after，见 GEOSuggestion.example）
    example?: { before?: string; after?: string } | null;
  }[];
  /** N-A：响应级 impact 单位（同 suggestions[].impact_unit） */
  impact_unit?: string;
  /** N-A：后端给出的单位说明（如「impact 为预估提升分数…展示请用「+{impact} 分」」） */
  impact_note?: string;
  quotable_sentences: string[];
  word_count: number;
  analyzed_at: string;
  // F5: 评分历史
  run_id?: number;
  previous_run_id?: number;
}

// F5: 评分历史记录
export interface GEOCitabilityRun {
  id: number;
  input_type: "url" | "text";
  url: string | null;
  label: string | null;
  score: number;
  grade: string;
  dimensions: {
    answerBlock: number;
    selfContainment: number;
    structure: number;
    statistics: number;
    authority: number;
  };
  suggestion_titles: string[];
  word_count: number;
  analyzed_at: string;
}

// F5: 对比结果
export interface GEOCitabilityCompareResult {
  base: { id: number; score: number; analyzed_at: string };
  target: { id: number; score: number; analyzed_at: string };
  delta: {
    score: number;
    dimensions: {
      answerBlock: { base: number; target: number; delta: number };
      selfContainment: { base: number; target: number; delta: number };
      structure: { base: number; target: number; delta: number };
      statistics: { base: number; target: number; delta: number };
      authority: { base: number; target: number; delta: number };
    };
  };
  suggestions: {
    resolved: string[];
    new: string[];
    remaining: string[];
  };
  comparable: boolean;
  notes: string[];
}

export const geoScore = {
  /**
   * 分析 URL 的 GEO 可引用性评分
   * F5: 改为 JSON body 格式，支持 force_refresh 和 label
   */
  analyze: (payload: {
    url: string;
    force_refresh?: boolean;
    label?: string;
  }) =>
    service.post<{
      success: boolean;
      data: GEOScoreResult;
      cached?: boolean;
    }>("/geo-score/analyze", payload),

  /**
   * 直接分析内容文本的 GEO 评分
   */
  analyzeText: (payload: {
    content: string;
    url?: string;
    title?: string;
    author_name?: string;
    date_modified?: string;
    label?: string;
  }) =>
    service.post<{ success: boolean; data: GEOScoreResult }>(
      "/geo-score/analyze/text",
      payload,
    ),

  /**
   * 分析 Answer Block 质量
   */
  analyzeAnswerBlocks: (payload: {
    content: string;
    url?: string;
    title?: string;
  }) =>
    service.post<{
      success: boolean;
      data: {
        url: string;
        score: number;
        statistics: { total_blocks: number; avg_quality: number };
        blocks: {
          id: string;
          heading: string;
          content: string;
          quality: string;
          metrics: {
            word_count: number;
            has_definition: boolean;
            has_statistics: boolean;
            first_sentence_complete: boolean;
            readability_score: number;
            has_list: boolean;
            has_source: boolean;
          };
          issues: string[];
          suggestions: string[];
        }[];
        recommendations: {
          type: string;
          target_heading: string;
          priority: string;
          effort: string;
          description: string;
        }[];
      };
    }>("/geo-score/answer-blocks/analyze", payload),

  /**
   * 优化 Answer Block
   */
  optimizeBlock: (payload: {
    heading: string;
    current_content: string;
    target_word_count?: number;
  }) =>
    service.post<{
      success: boolean;
      data: {
        heading: string;
        current_word_count: number;
        target_word_count: number;
        gap: number;
        suggestions: { type: string; description: string; priority: string }[];
        expanded_content?: string;
      };
    }>("/geo-score/answer-blocks/optimize", payload),

  // F5: 评分历史
  /**
   * 获取评分历史列表
   * @param params url | label | content_hash (三选一)
   */
  history: (params: {
    url?: string;
    label?: string;
    content_hash?: string;
    limit?: number;
  }) =>
    service.get<{
      success: boolean;
      data: {
        items: GEOCitabilityRun[];
        total: number;
      };
    }>("/geo-score/history", { params }),

  /**
   * 对比两条评分记录
   */
  compare: (params: { base_run_id: number; target_run_id: number }) =>
    service.get<{
      success: boolean;
      data: GEOCitabilityCompareResult;
    }>("/geo-score/compare", { params }),

  /**
   * 删除评分记录
   */
  deleteRun: (runId: number) =>
    service.delete<{ success: boolean }>(`/geo-score/history/${runId}`),
};

// ============================================================================
// Quick-Win 关键词检测
// ============================================================================

export interface QuickWinOpportunity {
  keyword: string;
  current_position: number;
  impressions: number;
  ctr: number;
  potential_clicks: number;
  difficulty: "easy" | "medium" | "hard";
  suggested_action: string;
  related_content?: {
    url: string;
    title: string;
    optimization_score: number;
  };
}

export interface QuickWinSummary {
  total_keywords: number;
  quick_win_count: number;
  total_potential_clicks: number;
  average_position: number;
}

export interface QuickWinResult {
  summary: QuickWinSummary;
  opportunities: QuickWinOpportunity[];
}

export const keywordQuickWins = {
  /**
   * 获取 Quick-Win 关键词机会
   */
  analyze: (params?: {
    property?: string;
    days?: number;
    limit?: number;
    min_impressions?: number;
  }) =>
    service.get<{ success: boolean; data: QuickWinResult }>(
      "/keywords/quick-wins/analyze",
      { params },
    ),

  /**
   * 获取单个关键词的详细分析
   */
  getKeywordDetail: (keyword: string, property?: string) =>
    service.get<{
      success: boolean;
      data: {
        keyword: string;
        position_history: { date: string; position: number }[];
        competitors: { domain: string; position: number; title: string }[];
        optimization_tips: string[];
      };
    }>("/keywords/quick-wins/keyword", {
      params: { keyword, property },
    }),
};

// ============================================================================
// 流量波动预警
// ============================================================================

export interface TrafficAlert {
  id: string;
  type: "surge" | "drop" | "trend_change";
  severity: "info" | "warning" | "critical";
  property: string;
  metric: {
    name: "clicks" | "impressions" | "ctr" | "position";
    current: number;
    previous: number;
    change: number;
    change_absolute: number;
  };
  context: {
    period: string;
    compared_period: string;
    dimension?: string;
    dimension_value?: string;
  };
  possible_causes: string[];
  recommended_actions: { action: string; priority: string }[];
  status: "active" | "acknowledged" | "resolved";
  created_at: string;
}

export interface TrafficTrend {
  period: string;
  clicks: number;
  impressions: number;
  ctr: number;
  avg_position: number;
  change?: {
    clicks: number;
    impressions: number;
    ctr: number;
    position: number;
  };
}

export const trafficAlerts = {
  /**
   * 获取流量告警列表
   */
  getAlerts: (params?: {
    property?: string;
    status?: "active" | "acknowledged" | "resolved";
    severity?: string;
    limit?: number;
  }) =>
    service.get<{
      success: boolean;
      data: { alerts: TrafficAlert[]; total: number };
    }>("/traffic/alerts", { params }),

  /**
   * 更新告警状态
   */
  updateStatus: (
    alertId: string,
    status: "acknowledged" | "resolved",
    notes?: string,
  ) =>
    service.patch<{ success: boolean }>(`/traffic/alerts/${alertId}`, {
      status,
      notes,
    }),

  /**
   * 获取流量趋势
   */
  getTrends: (params?: {
    property?: string;
    period?: "day" | "week" | "month";
    compare?: "previous" | "year_ago";
    start_date?: string;
    end_date?: string;
  }) =>
    service.get<{
      success: boolean;
      data: {
        trends: TrafficTrend[];
        summary: {
          current: { clicks: number; impressions: number; ctr: number };
          previous: { clicks: number; impressions: number; ctr: number };
          changes: { clicks: number; impressions: number; ctr: number };
        };
      };
    }>("/traffic/trends", { params }),

  /**
   * 获取流量趋势摘要
   */
  getTrendsSummary: (property?: string) =>
    service.get<{
      success: boolean;
      data: {
        period: string;
        comparison_type: string;
        changes: {
          [key: string]: {
            current: number;
            previous: number;
            percent_change: number;
            trend: string;
          };
        };
        alert: TrafficAlert | null;
      };
    }>("/traffic/trends/summary", {
      params: { property },
    }),

  /**
   * 检测新告警
   */
  detectAlerts: (property?: string) =>
    service.post<{
      success: boolean;
      data: { alerts: TrafficAlert[]; detected: number };
    }>("/traffic/alerts/detect", { property }),
};

// ============================================================================
// SEO AI 聊天
// ============================================================================

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  attachments: { type: string; data: any }[];
  created_at: string;
}

export const seoChat = {
  /**
   * 发送消息
   */
  send: (
    message: string,
    propertyUrl: string = "",
    conversationId: string = "",
  ) =>
    service.post<{
      success: boolean;
      data: ChatMessage & { conversation_id?: string };
    }>("/chat/message", {
      message,
      property_url: propertyUrl,
      conversation_id: conversationId || undefined,
    }),

  /**
   * 批量发送消息
   */
  batchSend: (messages: { message: string; property_url: string }[]) =>
    service.post<{
      success: boolean;
      data: { messages: ChatMessage[]; count: number };
    }>("/chat/batch", messages),

  /**
   * 获取示例问题
   */
  getExamples: () =>
    service.get<{
      success: boolean;
      data: {
        data_query: string[];
        trend_analysis: string[];
        optimization: string[];
        reporting: string[];
      };
    }>("/chat/examples"),

  /**
   * 获取机器人能力
   */
  getCapabilities: () =>
    service.get<{
      success: boolean;
      data: {
        [key: string]: {
          name: string;
          description: string;
          examples: string[];
        };
      };
    }>("/chat/capabilities"),
};

// ============================================================================
// MCP 兼容接口
// ============================================================================

export interface MCPTool {
  name: string;
  description: string;
  inputSchema: {
    type: string;
    properties: Record<string, any>;
    required?: string[];
  };
}

export const mcpCompatible = {
  /**
   * 列出可用的 MCP 工具
   */
  listTools: () =>
    service.get<{
      success: boolean;
      data: { tools: MCPTool[]; count: number };
    }>("/mcp/tools"),

  /**
   * 调用 MCP 工具
   */
  callTool: (method: string, params?: Record<string, any>) =>
    service.post<{
      jsonrpc: string;
      id?: string;
      result?: any;
      error?: { code: number; message: string };
    }>("/mcp/tools/call", {
      jsonrpc: "2.0",
      method,
      params,
    }),

  /**
   * 直接调用 SEO 性能接口
   */
  seoPerformance: (params: {
    site_url: string;
    start_date: string;
    end_date: string;
    dimensions?: string;
    row_limit?: number;
  }) =>
    service.post<{
      success: boolean;
      data: {
        property: string;
        dateRange: { start: string; end: string };
        summary: {
          clicks: number;
          impressions: number;
          ctr: number;
          avgPosition: number;
        };
        rows: any[];
      };
    }>("/mcp/tools/seo_performance", null, { params }),

  /**
   * 直接调用 SEO 机会接口
   */
  seoOpportunities: (params: {
    site_url: string;
    days?: number;
    limit?: number;
  }) =>
    service.post<{
      success: boolean;
      data: {
        property: string;
        period: string;
        totalOpportunities: number;
        totalPotentialClicks: number;
        opportunities: QuickWinOpportunity[];
      };
    }>("/mcp/tools/seo_opportunities", null, { params }),

  /**
   * 直接调用 GEO 评分接口
   */
  seoGeoScore: (url: string) =>
    service.post<{
      success: boolean;
      data: {
        url: string;
        score: number;
        grade: string;
        breakdown: GEOBreakdown;
      };
    }>("/mcp/tools/seo_geo_score", null, { params: { url } }),

  /**
   * 直接调用 SEO 聊天接口
   */
  seoChat: (siteUrl: string, message: string) =>
    service.post<{
      success: boolean;
      data: {
        content: string;
        attachments: any[];
        createdAt: string;
      };
    }>("/mcp/tools/seo_chat", null, { params: { site_url: siteUrl, message } }),

  /**
   * 获取 MCP 配置
   */
  getConfig: () =>
    service.get<{
      success: boolean;
      data: {
        name: string;
        description: string;
        serverUrl: string;
        auth: string;
        tools: string[];
        configExamples: { curl: string; python: string };
      };
    }>("/mcp/config"),
};
