/**
 * GEO 工作流 API 模块
 *
 * 封装 采集 → 生成 → 采样 → 发布 的完整工作流接口。
 * 对应后端 backend/routers/geo_workflow.py。
 */
import { service } from "../client";

// ============================================================================
// 类型定义（与后端 Pydantic 模型保持一致）
// ============================================================================

/** 工作流配置 */
export interface GeoWorkflowConfig {
  generation_type?: string; // article | faq | product_comparison | video_script
  sampling_queries?: string[];
  sampling_brand_name?: string;
  publish_platforms?: string[];
  sampling_enabled?: boolean;
  publish_enabled?: boolean;
}

/** 执行完整工作流的参数 */
export interface ExecuteWorkflowParams {
  snapshot_id: number;
  question_ids: number[];
  input_params: Record<string, unknown>;
  config?: GeoWorkflowConfig;
}

/** 完整工作流执行结果 */
export interface WorkflowExecuteResult {
  status: string;
  content?: Record<string, unknown> | null;
  sampling_results: Array<Record<string, unknown>>;
  publish_results: Array<Record<string, unknown>>;
  errors: string[];
  started_at?: string | null;
  completed_at?: string | null;
}

/** 仅生成参数 */
export interface GenerateOnlyParams {
  snapshot_id: number;
  question_ids: number[] | string;
  generation_type?: string;
  entity?: string;
}

/** 仅生成结果 */
export interface GenerateOnlyResult {
  title?: string | null;
  content?: string | null;
  metadata?: Record<string, unknown> | null;
  structured_fields?: Record<string, unknown> | null;
}

/** 单条采样结果 */
export interface SamplingResult {
  query: string;
  answer: string;
  brand_mentioned: boolean;
  brand_rank?: number | null;
  has_citation: boolean;
  sources: unknown[];
  model: string;
}

/** 采样汇总 */
export interface SamplingSummary {
  total: number;
  brand_mentioned_count: number;
  citation_count: number;
}

/** 采样响应 */
export interface SampleOnlyResult {
  results: SamplingResult[];
  summary: SamplingSummary;
}

// ============================================================================
// API 函数
// ============================================================================

/** 执行 GEO 完整工作流：生成 → 采样 → 发布 */
export function executeWorkflow(params: ExecuteWorkflowParams) {
  return service.post("/geo-workflow/execute", params);
}

/** 仅执行内容生成（不采样不发布），用于快速预览 */
export function generateOnly(params: GenerateOnlyParams) {
  const questionIds = Array.isArray(params.question_ids)
    ? params.question_ids.join(",")
    : params.question_ids;
  return service.get("/geo-workflow/generate-only", {
    params: {
      snapshot_id: params.snapshot_id,
      question_ids: questionIds,
      generation_type: params.generation_type,
      entity: params.entity,
    },
  });
}

/** 仅执行采样检测（不生成不发布），检测品牌在 AI 搜索中的表现 */
export function sampleOnly(
  queries: string[],
  brandName: string,
  content?: string,
) {
  return service.post("/geo-workflow/sample-only", {
    queries,
    brand_name: brandName,
    content: content || undefined,
  });
}

/** 健康检查 */
export function workflowHealth() {
  return service.get("/geo-workflow/health");
}

// ============================================================================
// 聚合导出
// ============================================================================

export const geoWorkflow = {
  execute: executeWorkflow,
  generateOnly,
  sampleOnly,
  health: workflowHealth,
};
