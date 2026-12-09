/**
 * 品牌配置 API 客户端（设置页 · 品牌配置卡片）
 *
 * 对应后端 /api/v1/brands（backend/routers/brand.py）。
 * 与 brandProfiles.ts（/brand-profiles，版本化档案）**不是同一个资源**：
 * 设置页的「品牌名称 / 品牌网址」对应 brands 表的 name / domain 字段，
 * brand-profiles 的契约里没有 domain，无法承载品牌网址。
 */
import { request } from "@/api/client";
import type { ApiResponse } from "@/api/types";

/** 品牌条目（与后端 Brand.to_dict() 对齐，snake_case） */
export interface BrandItem {
  id: number;
  name: string;
  domain: string | null;
  logo_url: string | null;
  description: string | null;
  is_active: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export const brands = {
  /** 列出当前用户全部品牌 */
  list: () => request.get<ApiResponse<BrandItem[]>>("/brands"),

  /** 创建品牌（后端校验：name 不得为空） */
  create: (data: { name: string; domain?: string | null }) =>
    request.post<ApiResponse<BrandItem>>("/brands", data),

  /** 更新品牌（后端校验：name 不得为空） */
  update: (id: number | string, data: { name: string; domain?: string | null }) =>
    request.put<ApiResponse<BrandItem>>(`/brands/${id}`, data),

  /** 获取品牌详情 */
  get: (id: number | string) =>
    request.get<ApiResponse<BrandItem>>(`/brands/${id}`),
};
