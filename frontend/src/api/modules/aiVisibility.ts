/**
 * AI 可见度追踪（AI Visibility Tracking）API 模块
 *
 * 对应后端 /api/v1/geo-promotion/ai-trackers 全部 P0 端点（V-01～V-10）。
 * 字段与 backend/schemas/geo_ai_visibility.py 保持一致（snake_case）。
 *
 * 错误处理说明：
 * - 本模块使用独立 axios 实例（不挂全局错误弹窗拦截器），
 *   错误由页面按区块呈现（错误卡 + 重试 / 表单内联错误），与设计稿一致。
 * - 后端错误体有两种形态，统一走 parseApiError 归一：
 *   ① 标准体：{ success:false, message, data:null, error_code:"GEO_..." }
 *   ② FastAPI 默认校验体：{ detail: [{ msg, ... }] }（兜底）
 */
import axios, { type InternalAxiosRequestConfig } from "axios";
import { useUserStore } from "@/stores/user";
import router from "@/router";

const baseURL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

/** AI Visibility 专用实例：只带 token 与信封解包，不做全局错误提示（由页面控制） */
export const aiVisibilityService = axios.create({
  baseURL,
  timeout: 30000,
  headers: { "Content-Type": "application/json" },
});

aiVisibilityService.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const userStore = useUserStore();
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`;
    }
    return config;
  },
);

aiVisibilityService.interceptors.response.use(
  (response) => {
    const d = response.data as { success?: boolean } | undefined;
    if (d && d.success === false) {
      return Promise.reject(response);
    }
    return response.data;
  },
  (error: unknown) => {
    const status = (error as { response?: { status?: number } })?.response
      ?.status;
    if (status === 401) {
      void router.push({
        path: "/login",
        query: { redirect: router.currentRoute.value.fullPath },
      });
    }
    return Promise.reject(error);
  },
);

/** 归一后的 API 错误信息（兼容标准体与 FastAPI 默认体） */
export interface ApiErrorPayload {
  status: number | null;
  errorCode: string | null;
  message: string;
}

/** 先取 error_code，取不到再退化到 detail[0].msg / message（编排方契约补充要求） */
export function parseApiError(err: unknown): ApiErrorPayload {
  const e = (err ?? {}) as {
    response?: { status?: number; data?: unknown };
    message?: string;
  };
  const status = e.response?.status ?? null;
  const data = e.response?.data;
  let errorCode: string | null = null;
  let message = "";
  if (data && typeof data === "object") {
    const record = data as Record<string, unknown>;
    errorCode =
      typeof record.error_code === "string" ? record.error_code : null;
    const detail = record.detail;
    if (Array.isArray(detail)) {
      message = (detail as Array<{ msg?: string }>)
        .map((d) => d?.msg ?? "")
        .filter(Boolean)
        .join("；");
    } else if (typeof detail === "string") {
      message = detail;
    } else if (typeof record.message === "string") {
      message = record.message;
    }
  }
  if (!message && typeof e.message === "string") {
    message = e.message;
  }
  return { status, errorCode, message };
}

// ============================================================================
// 类型（对齐 backend/schemas/geo_ai_visibility.py）
// ============================================================================

export interface BaseResponse<T = unknown> {
  success: boolean;
  message: string;
  data: T | null;
  error_code?: string | null;
  request_id?: string | null;
}

export interface AITracker {
  id: number;
  campaign_id: number;
  brand_profile_id: number;
  name: string;
  engines: string[];
  location_code: number | null;
  language_code: string | null;
  schedule_interval: string;
  enabled: boolean;
  next_run_at: string | null;
  last_run_id: number | null;
  last_skip_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface TrackerPrompt {
  id: number;
  question_id: number;
  text: string;
  topic: string;
  branded: boolean;
  paused: boolean;
  archived: boolean;
}

export interface TrackerBrand {
  name: string;
  domain: string | null;
  own: boolean;
  aliases: string[];
  website_url: string | null;
}

export interface TrackerRecentRun {
  id: number;
  status: string;
  trigger: string;
  expected: number;
  completed: number;
  failed: number;
  pending: number;
  created_at: string;
}

export interface TrackerDetail {
  configured: boolean;
  tracker: AITracker;
  topics: string[];
  prompts: TrackerPrompt[];
  brands: TrackerBrand[];
  engines: string[];
  recent_runs: TrackerRecentRun[];
}

export interface TrackerRow {
  id: number;
  status: string;
  trigger: string;
  expected: number;
  completed: number;
  failed: number;
  pending: number;
  created_at: string;
}

export interface BrandMentionRow {
  name: string;
  domain: string | null;
  own: boolean;
  mentioned: boolean;
  cited: boolean;
  first_mention_offset: number | null;
  verification: string;
}

export interface ObservationRow {
  id: number;
  run_id: number;
  prompt_id: number;
  prompt: string;
  topic: string;
  branded: boolean;
  engine: string;
  status: string;
  answer_status: string | null;
  brands: BrandMentionRow[];
  citation_count: number;
  collected_at: string | null;
  error: string | null;
}

export interface Coverage {
  expected: number;
  completed: number;
  no_answer: number;
  failed: number;
  pending: number;
}

export interface BrandSummary {
  name: string;
  domain: string | null;
  own: boolean;
  answers: number;
  mentions: number;
  citations: number;
  position_total: number;
  position_count: number;
}

export interface ResultsData {
  rows: ObservationRow[];
  coverage: Coverage;
  summaries: BrandSummary[];
}

export interface AnswerSpan {
  start: number;
  end: number;
}

/** evidence 附件信息：V-08 契约当前不含此字段；后端补齐后前端自动启用下载 */
export interface AnswerEvidenceRef {
  id?: number;
  evidence_type?: string;
  size_bytes?: number;
  mime_type?: string;
  download_url?: string | null;
}

export interface AnswerData {
  observation: ObservationRow;
  answer_text: string;
  sources: SourceRow[];
  brand_mentions_spans: AnswerSpan[];
  /** 预留：后端 V-08 补充证据附件信息后启用下载（当前缺，见交接文档） */
  evidence?: AnswerEvidenceRef[] | null;
}

export interface SourceRow {
  id: number;
  url: string;
  domain: string;
  title: string | null;
  position: number | null;
  ownership: string;
  /** 按域名分组时的收录计数（后端返回行数即合并数） */
  count?: number;
}

export interface TrendCoverage {
  runs: number;
  expected: number;
  answered: number;
  no_answer: number;
  failed: number;
}

export interface TrendMetric {
  current: number | null;
  previous: number | null;
  change: number | null;
  matched_cells: number;
  current_cells: number;
  previous_cells: number;
}

export interface TrendRunPoint {
  run_id: number;
  created_at: string;
  /** 采集供应商（P1-5-BE 回填；历史空行可能缺省 ⇒ 可选） */
  provider?: string | null;
  /** 采集模型（P1-5-BE 回填；用于相邻 run 模型变化标注） */
  model?: string | null;
  mention_rate: number | null;
  citation_rate: number | null;
  coverage: TrendCoverage;
}

export type TrendComparison =
  "comparable" | "incomplete" | "scope_changed" | "no_previous" | "no_data";

export interface TrendData {
  days: number;
  comparison: TrendComparison;
  current: {
    start: string;
    end: string;
    coverage: TrendCoverage;
  } | null;
  previous: {
    start: string;
    end: string;
    coverage: TrendCoverage;
  } | null;
  mentions: TrendMetric;
  citations: TrendMetric;
  engines: Array<{
    engine: string;
    mentions: TrendMetric;
    citations: TrendMetric;
  }>;
  runs: TrendRunPoint[];
}

// ============================================================================
// 创建 / 编辑入参
// ============================================================================

export interface AITrackerCreatePayload {
  campaign_id: number;
  brand_profile_id?: number | null;
  name: string;
  question_set_id: number;
  engines?: string[];
  schedule_interval?: "daily" | "weekly" | "monthly";
}

export interface AITrackerPatchPayload {
  enabled?: boolean;
  engines?: string[];
  schedule_interval?: "daily" | "weekly" | "monthly";
}

export interface PromptPatchItem {
  question_id: number;
  topic?: string | null;
  paused?: boolean;
  archived?: boolean;
}

export interface AITrackerFullPatchPayload extends AITrackerPatchPayload {
  prompt_patches?: PromptPatchItem[];
}

// ============================================================================
// API 函数
// ============================================================================

/** V-01 创建追踪器（Idempotency-Key 必须 ASCII：用 crypto.randomUUID） */
export async function createTracker(
  payload: AITrackerCreatePayload,
  idempotencyKey: string,
): Promise<{ tracker: AITracker; created: number }> {
  const res = (await aiVisibilityService.post<
    BaseResponse<{ tracker: AITracker; created: number }>
  >("/geo-promotion/ai-trackers", payload, {
    headers: { "Idempotency-Key": idempotencyKey },
  })) as unknown as BaseResponse<{ tracker: AITracker; created: number }>;
  return res.data as { tracker: AITracker; created: number };
}

/** V-02 追踪器列表 */
export async function listTrackers(params?: {
  campaign_id?: number;
  limit?: number;
  offset?: number;
}): Promise<{
  trackers: AITracker[];
  total: number;
  limit: number;
  offset: number;
}> {
  const res = (await aiVisibilityService.get<
    BaseResponse<{
      trackers: AITracker[];
      total: number;
      limit: number;
      offset: number;
    }>
  >("/geo-promotion/ai-trackers", { params })) as unknown as BaseResponse<{
    trackers: AITracker[];
    total: number;
    limit: number;
    offset: number;
  }>;
  return res.data as {
    trackers: AITracker[];
    total: number;
    limit: number;
    offset: number;
  };
}

/** V-03 追踪器详情 */
export async function getTrackerDetail(
  trackerId: number,
): Promise<TrackerDetail> {
  const res = (await aiVisibilityService.get<BaseResponse<TrackerDetail>>(
    `/geo-promotion/ai-trackers/${trackerId}`,
  )) as unknown as BaseResponse<TrackerDetail>;
  return res.data as TrackerDetail;
}

/** V-04 更新追踪器（enabled / engines / schedule_interval / prompt_patches） */
export async function patchTracker(
  trackerId: number,
  payload: AITrackerFullPatchPayload,
): Promise<{ tracker: AITracker; updated: number; skipped: number }> {
  const res = (await aiVisibilityService.patch<
    BaseResponse<{ tracker: AITracker; updated: number; skipped: number }>
  >(
    `/geo-promotion/ai-trackers/${trackerId}`,
    payload,
  )) as unknown as BaseResponse<{
    tracker: AITracker;
    updated: number;
    skipped: number;
  }>;
  return res.data as { tracker: AITracker; updated: number; skipped: number };
}

/** V-05 手动运行（purpose=ad_hoc） */
export async function createRun(
  trackerId: number,
): Promise<{
  run: {
    id: number;
    status: string;
    purpose: string;
    total_count: number;
    created_at: string;
  };
}> {
  const res = (await aiVisibilityService.post<
    BaseResponse<{
      run: {
        id: number;
        status: string;
        purpose: string;
        total_count: number;
        created_at: string;
      };
    }>
  >(`/geo-promotion/ai-trackers/${trackerId}/runs`, {
    purpose: "ad_hoc",
  })) as unknown as BaseResponse<{
    run: {
      id: number;
      status: string;
      purpose: string;
      total_count: number;
      created_at: string;
    };
  }>;
  return res.data as {
    run: {
      id: number;
      status: string;
      purpose: string;
      total_count: number;
      created_at: string;
    };
  };
}

/** V-06 运行列表 */
export async function listRuns(
  trackerId: number,
  params?: { limit?: number; offset?: number },
): Promise<{
  runs: TrackerRow[];
  total: number;
  limit: number;
  offset: number;
}> {
  const res = (await aiVisibilityService.get<
    BaseResponse<{
      runs: TrackerRow[];
      total: number;
      limit: number;
      offset: number;
    }>
  >(`/geo-promotion/ai-trackers/${trackerId}/runs`, {
    params,
  })) as unknown as BaseResponse<{
    runs: TrackerRow[];
    total: number;
    limit: number;
    offset: number;
  }>;
  return res.data as {
    runs: TrackerRow[];
    total: number;
    limit: number;
    offset: number;
  };
}

/** V-07 行级结果 + coverage + summaries */
export async function getResults(
  trackerId: number,
  runId: number,
  params?: {
    engine?: string;
    topic?: string;
    brand_scope?: "all" | "neutral" | "branded";
  },
): Promise<ResultsData> {
  const res = (await aiVisibilityService.get<BaseResponse<ResultsData>>(
    `/geo-promotion/ai-trackers/${trackerId}/runs/${runId}/results`,
    { params },
  )) as unknown as BaseResponse<ResultsData>;
  return res.data as ResultsData;
}

/** V-08 答案回看 */
export async function getAnswer(
  trackerId: number,
  runId: number,
  observationId: number,
): Promise<AnswerData> {
  const res = (await aiVisibilityService.get<BaseResponse<AnswerData>>(
    `/geo-promotion/ai-trackers/${trackerId}/runs/${runId}/answers/${observationId}`,
  )) as unknown as BaseResponse<AnswerData>;
  return res.data as AnswerData;
}

/** V-09 来源列表 */
export async function getSources(
  trackerId: number,
  runId: number,
  params?: {
    group_by?: "url" | "domain";
    ownership?: "all" | "own" | "competitor" | "other";
  },
): Promise<{ rows: SourceRow[]; total: number }> {
  const res = (await aiVisibilityService.get<
    BaseResponse<{ rows: SourceRow[]; total: number }>
  >(`/geo-promotion/ai-trackers/${trackerId}/runs/${runId}/sources`, {
    params,
  })) as unknown as BaseResponse<{ rows: SourceRow[]; total: number }>;
  return res.data as { rows: SourceRow[]; total: number };
}

/** V-10 趋势 */
export async function getTrend(
  trackerId: number,
  params?: { days?: 7 | 28 | 90 },
): Promise<TrendData> {
  const res = (await aiVisibilityService.get<BaseResponse<TrendData>>(
    `/geo-promotion/ai-trackers/${trackerId}/trend`,
    { params },
  )) as unknown as BaseResponse<TrendData>;
  return res.data as TrendData;
}

/** 证据下载地址（现有采样接口）——后端 V-08 补齐 evidence 信息后可搭桥 */
export async function getEvidenceDownloadUrl(
  evidenceId: number,
): Promise<{ download_url: string; expires_in: number }> {
  const res = (await aiVisibilityService.get<
    BaseResponse<{ download_url: string; expires_in: number }>
  >(
    `/geo-promotion/sampling/evidence/${evidenceId}/download`,
  )) as unknown as BaseResponse<{ download_url: string; expires_in: number }>;
  return res.data as { download_url: string; expires_in: number };
}

/** 生成 ASCII 幂等键（禁止把中文名称拼进幂等键，后端要求 ASCII） */
export function newIdempotencyKey(): string {
  if (
    typeof crypto !== "undefined" &&
    typeof crypto.randomUUID === "function"
  ) {
    return crypto.randomUUID();
  }
  const hex =
    new Date().getTime().toString(16) + Math.random().toString(16).slice(2);
  return `aiv-${hex}`;
}

export const aiVisibilityApi = {
  createTracker,
  listTrackers,
  getTrackerDetail,
  patchTracker,
  createRun,
  listRuns,
  getResults,
  getAnswer,
  getSources,
  getTrend,
  getEvidenceDownloadUrl,
  newIdempotencyKey,
};
