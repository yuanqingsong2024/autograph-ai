/**
 * E-E-A-T 清单 API 模块
 * F1 E-E-A-T 真清单与 Dashboard 去假 [AG-OPT-004]
 */
import { service } from "../client";

/** E-E-A-T 元数据 */
export interface EEATMetadata {
  author?: string;
  author_bio?: string;
  publish_date?: string;
  update_date?: string;
  organization?: string;
  organization_info?: string;
}

/** E-E-A-T 证据 */
export interface EEATEvidence {
  type: string;
  text: string;
  position?: number;
}

/** E-E-A-T 维度结果 */
export interface EEATDimension {
  score: number;
  level: string;
  evidence: EEATEvidence[];
  suggestions: Array<{
    dimension: string;
    priority: string;
    title: string;
    action: string;
    example?: string;
  }>;
}

/** E-E-A-T 清单项 */
export interface EEATItem {
  key: string;
  dimension: string;
  label: string;
  kind: "auto" | "manual";
  sub_score: number | null;
  auto_status: "pass" | "fail" | "unknown";
  hint: string;
}

/** JSON-LD 机构信号（P1-7，仅展示，不参与评分） */
export interface JsonldOrgSignal {
  name?: string;
  url?: string;
  logo?: string;
  sameAs?: string[];
}

/** JSON-LD 作者信号（P1-7，仅展示，不参与评分） */
export interface JsonldPersonSignal {
  name?: string;
  url?: string;
  jobTitle?: string;
  sameAs?: string[];
  worksFor?: string;
}

/** JSON-LD 机构/作者信号提取结果 */
export interface JsonldSignals {
  status: "ok" | "not_found";
  reason?: string;
  organizations?: JsonldOrgSignal[];
  persons?: JsonldPersonSignal[];
}

/** E-E-A-T 分析结果 */
export interface EEATAnalysis {
  engine: string;
  engine_version: string;
  overall_score: number;
  grade: string;
  summary: string;
  dimensions: {
    experience: EEATDimension;
    expertise: EEATDimension;
    authoritativeness: EEATDimension;
    trustworthiness: EEATDimension;
  };
  items: EEATItem[];
  threshold: number;
  disclaimer: string;
  /** P1-7：页面 JSON-LD 机构/作者信号（仅展示，不影响分数） */
  jsonld_signals?: JsonldSignals;
}

/** 清单项状态 */
export interface EEATItemState {
  state: "todo" | "done" | "na";
  note?: string;
  updated_at?: string;
}

/** 保存的清单 */
export interface EEATChecklist {
  id: number;
  user_id: number;
  title?: string;
  url?: string;
  source: string;
  content_id?: number;
  overall_score?: number;
  experience_score?: number;
  expertise_score?: number;
  authoritativeness_score?: number;
  trustworthiness_score?: number;
  done_count: number;
  total_items: number;
  content?: string;
  metadata?: EEATMetadata;
  item_states?: Record<string, EEATItemState>;
  analyzed_at?: string;
  created_at?: string;
  updated_at?: string;
}

/** 分析请求参数 */
export interface AnalyzeParams {
  content: string;
  title?: string;
  url?: string;
  /** P1-7：可选粘贴的页面 HTML，用于解析 JSON-LD 机构/作者信号 */
  html?: string;
  metadata?: EEATMetadata;
}

/** 分析 E-E-A-T（只检测不落库） */
export async function analyzeEEAT(
  params: AnalyzeParams,
): Promise<EEATAnalysis> {
  const res = await service.post<{ success: boolean; data: EEATAnalysis }>(
    "/geo/eeat/analyze",
    params,
  );
  return res.data.data;
}

/** 创建清单 */
export async function createChecklist(
  params: AnalyzeParams & { source?: string; content_id?: number },
): Promise<{
  id: number;
  overall_score: number;
  done_count: number;
  total_items: number;
  updated_at: string;
}> {
  const res = await service.post<{ success: boolean; data: any }>(
    "/geo/eeat/checklists",
    params,
  );
  return res.data.data;
}

/** 列出清单 */
export async function listChecklists(params?: {
  page?: number;
  page_size?: number;
  q?: string;
}): Promise<{
  total: number;
  items: EEATChecklist[];
}> {
  const res = await service.get<{
    success: boolean;
    data: { total: number; items: EEATChecklist[] };
  }>("/geo/eeat/checklists", { params });
  return res.data.data;
}

/** 获取单个清单 */
export async function getChecklist(id: number): Promise<EEATChecklist> {
  const res = await service.get<{ success: boolean; data: EEATChecklist }>(
    `/geo/eeat/checklists/${id}`,
  );
  return res.data.data;
}

/** 更新清单 */
export async function updateChecklist(
  id: number,
  params: {
    title?: string;
    item_states?: Record<
      string,
      { state: "todo" | "done" | "na"; note?: string }
    >;
  },
): Promise<EEATChecklist> {
  const res = await service.patch<{ success: boolean; data: EEATChecklist }>(
    `/geo/eeat/checklists/${id}`,
    params,
  );
  return res.data.data;
}

/** 重新分析 */
export async function reanalyzeChecklist(
  id: number,
  params?: {
    content?: string;
    metadata?: EEATMetadata;
  },
): Promise<EEATChecklist> {
  const res = await service.post<{ success: boolean; data: EEATChecklist }>(
    `/geo/eeat/checklists/${id}/reanalyze`,
    params || {},
  );
  return res.data.data;
}

/** 删除清单 */
export async function deleteChecklist(id: number): Promise<void> {
  await service.delete(`/geo/eeat/checklists/${id}`);
}

/** 获取 Dashboard 摘要 */
export async function getEEATSummary(): Promise<{
  sample_count: number;
  avg: {
    experience: number;
    expertise: number;
    authoritativeness: number;
    trustworthiness: number;
  } | null;
  latest_updated_at: string | null;
}> {
  const res = await service.get<{
    success: boolean;
    data: {
      sample_count: number;
      avg: {
        experience: number;
        expertise: number;
        authoritativeness: number;
        trustworthiness: number;
      } | null;
      latest_updated_at: string | null;
    };
  }>("/geo/eeat/summary");
  return res.data.data;
}
