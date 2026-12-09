/**
 * 品牌档案 API 客户端
 *
 * 对应后端 /api/v1/brand-profiles 全部端点。
 * 统一使用 client.ts 的 service 实例（自动附带 JWT + 错误处理），
 * 响应经拦截器解包为 {success, message, data}，调用方取 .data。
 */
import { request } from "@/api/client";
import type { ApiResponse } from "@/api/types";

// ============================================================================
// 类型定义（与后端 Pydantic schema 保持一致，使用 snake_case）
// ============================================================================

/** 列表项 */
export interface BrandProfileListItem {
  id: number;
  name: string;
  status: string;
  current_version: number | null;
  created_at: string;
  updated_at: string;
}

/** 版本内容契约（brand_profile_versions 表对应） */
export interface BrandProfileContent {
  version_no: number;
  change_note: string;
  one_liner: string;
  what_it_does: string;
  category: string;
  business_model: string;
  target_audience: string;
  personas: string[];
  pain_points: string[];
  competitors: string[];
  differentiators: string[];
  objections: string[];
  customer_language: string[];
  brand_voice: Record<string, unknown>;
  proof_points: string[];
  goals: Record<string, unknown>;
  created_at: string;
}

/** 档案详情（含最新版本内容） */
export interface BrandProfileDetail {
  id: number;
  name: string;
  status: string;
  created_at: string;
  updated_at: string;
  content: BrandProfileContent | null;
}

/** 创建档案请求。
 *  D-G3：允许创建时一并携带初始内容，v1 即为真实资料，
 *  避免「create 空 v1 → 再 publish 补内容 → 凭空多出 v2」。 */
export interface BrandProfileCreateRequest {
  name?: string;
  organization_id?: number;
  change_note?: string;
  one_liner?: string;
  what_it_does?: string;
  category?: string;
  business_model?: string;
  target_audience?: string;
  personas?: string[];
  pain_points?: string[];
  competitors?: string[];
  differentiators?: string[];
  objections?: string[];
  customer_language?: string[];
  brand_voice?: Record<string, unknown>;
  proof_points?: string[];
  goals?: Record<string, unknown>;
}

/** 发布新版本请求 —— 仅白名单内字段会被持久化 */
export type BrandProfileVersionRequest = Partial<BrandProfileContent> & {
  change_note?: string;
  name?: string;
};

// ============================================================================
// API 函数
// ============================================================================

export const brandProfiles = {
  /** 列出当前用户全部品牌档案 */
  list: () =>
    request.get<ApiResponse<BrandProfileListItem[]>>("/brand-profiles"),

  /** 创建品牌档案（自动生成初始版本 v1，内容为空） */
  create: (data: BrandProfileCreateRequest) =>
    request.post<ApiResponse<BrandProfileDetail>>("/brand-profiles", data),

  /** 获取档案详情（含最新版本内容） */
  get: (id: number | string) =>
    request.get<ApiResponse<BrandProfileDetail>>(`/brand-profiles/${id}`),

  /** 获取全部历史版本（最新在前） */
  versions: (id: number | string) =>
    request.get<ApiResponse<BrandProfileContent[]>>(`/brand-profiles/${id}/versions`),

  /** 发布新版本 */
  publish: (id: number | string, data: BrandProfileVersionRequest) =>
    request.post<ApiResponse<BrandProfileDetail>>(`/brand-profiles/${id}/versions`, data),

  /** 归档品牌档案（软删除） */
  archive: (id: number | string) =>
    request.delete<ApiResponse<{ id: number }>>(`/brand-profiles/${id}`),

  /** 自动草拟（目前后端返回 501，仅供占位） */
  autoDraft: (id: number | string) =>
    request.post<ApiResponse<unknown>>(`/brand-profiles/${id}/auto-draft`, {}),
};