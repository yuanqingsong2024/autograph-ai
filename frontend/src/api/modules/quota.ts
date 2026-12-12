/**
 * 配额查询 API 模块
 *
 * 后端路由：GET /api/v1/quota/usage（backend/routers/quota.py）
 * 返回当前主体全部 QuotaFeature 的 used / limit / remaining / reset_at。
 *
 * 为什么要前端在点击前就查：B-S5 / B-G4 要求「禁用按钮旁有 inline 原因（可见文字）」，
 * 而 reset_at 只有 429 响应体里才带 ⇒ 若不预先拉一次，页面在额度用尽时只能把按钮
 * 摆成一个无原因的灰按钮，或等用户点下去才靠全局 Toast 告知。这里把配额前置，
 * 让禁用原因与重置时间在点击前就可见。
 *
 * 纯展示逻辑（格式化/判定/文案）在 @/utils/quota-display，本文件只负责取数。
 */
import { service } from "@/api/client";
import type { QuotaUsageItem } from "@/utils/quota-display";

/** 单个功能的配额使用情况（与后端 QuotaFeatureUsage 字段一一对应） */
export type QuotaFeatureUsage = QuotaUsageItem;

/** 配额使用情况响应（与后端 QuotaUsageResponse 字段一一对应） */
export interface QuotaUsageResponse {
  plan: string;
  subject: string;
  backend: string;
  features: QuotaFeatureUsage[];
}

/**
 * 拉取全部功能配额。
 *
 * 失败（网络错误 / 503 主体解析失败 / 响应结构不符）一律返回 null，
 * 由调用方降级为「不拦截」——配额只是增强提示，不能因为查不到配额就让
 * 主功能不可用（那会把「提示缺失」升级成「功能不可用」）。
 */
export async function fetchQuotaUsage(): Promise<QuotaUsageResponse | null> {
  try {
    const res: any = await service.get("/quota/usage");
    const features = res?.data?.features;
    if (!Array.isArray(features)) return null;
    return res.data as QuotaUsageResponse;
  } catch {
    return null;
  }
}
