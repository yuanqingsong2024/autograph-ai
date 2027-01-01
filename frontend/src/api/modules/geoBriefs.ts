/**
 * GEO Brief API 模块
 *
 * 后端路由：/api/v1/geo/briefs
 */
import { service } from "../client";

// Brief 问题项
export interface BriefQuestion {
  id: string;
  text: string;
  // 后端 source 为自由 str；枚举列出已知值。ai_inferred = AI 推测追问（未经搜索数据验证）。
  source: "keyword_expand" | "manual" | "question_set" | "ai_inferred";
  notes?: string;
  order: number;
}

// Brief 对象
export interface GeoBrief {
  id: number;
  title: string;
  seed_keyword: string;
  target_platform: string | null;
  status: "draft" | "ready" | "used";
  questions: BriefQuestion[];
  guidelines: string[];
  notes: string | null;
  question_source_meta: Record<string, any> | null;
  question_set_id: number | null;
  last_generated_content_id: number | null;
  created_at: string;
  updated_at: string;
}

// Brief 列表项（不含 notes 大字段）
export interface GeoBriefSummary {
  id: number;
  title: string;
  seed_keyword: string;
  target_platform: string | null;
  status: "draft" | "ready" | "used";
  question_count: number;
  updated_at: string;
}

// 创建 Brief 请求
export interface CreateBriefRequest {
  title: string;
  seed_keyword: string;
  target_platform?: string;
  questions: Omit<BriefQuestion, "id">[];
  guidelines?: string[];
  notes?: string;
}

// 更新 Brief 请求
export interface UpdateBriefRequest {
  title?: string;
  seed_keyword?: string;
  target_platform?: string | null;
  status?: "draft" | "ready" | "used";
  questions?: BriefQuestion[];
  guidelines?: string[];
  notes?: string;
  if_updated_at?: string;
}

// 列表查询参数
export interface ListBriefsParams {
  page?: number;
  page_size?: number;
  q?: string;
  status?: "draft" | "ready" | "used";
}

// 生成 Seed（送给创作中心）
export interface GenerationSeed {
  suggestedTitle: string;
  summary: string;
  keywords: string[];
  geoSuggestions: string[];
  additionalRequirements: string;
  briefId: number;
  sourceTopic: {
    type: "geo_brief";
    id: number;
    title: string;
  };
}

export const geoBriefs = {
  // 创建 Brief
  create: (data: CreateBriefRequest) => service.post("/geo/briefs", data),

  // 列表
  list: (params?: ListBriefsParams) => service.get("/geo/briefs", { params }),

  // 详情
  get: (id: number) => service.get(`/geo/briefs/${id}`),

  // 更新
  update: (id: number, data: UpdateBriefRequest) =>
    service.patch(`/geo/briefs/${id}`, data),

  // 删除
  delete: (id: number) => service.delete(`/geo/briefs/${id}`),

  // 导出 Markdown
  export: (id: number) =>
    service.get(`/geo/briefs/${id}/export`, { responseType: "blob" }),

  // 生成 Seed（转创作中心）
  generateSeed: (id: number) =>
    service.post<GenerationSeed>(`/geo/briefs/${id}/generation-seed`),
};
