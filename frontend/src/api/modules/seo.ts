/**
 * SEO 相关 API 模块（内容分析 + 内容优化 + 历史 + 配额）
 *
 * 后端路由：/api/v1/content-optimization/*（经 APIVersionCompatMiddleware
 * 将前端 /api/content-optimization/* 307 重定向到 /api/v1/...）
 */
import { service, aiService } from "../client";

export const seo = {
  // 综合分析（纯本地计算，不调用 AI，但文本可能较长，用 aiService 长超时更稳）
  analyze: (params: any) =>
    aiService.post("/api/content-optimization/analyze", params),

  // AI 优化（调用大模型，长超时）
  optimize: (params: any) =>
    aiService.post("/api/content-optimization/optimize", params),

  // 优化历史列表
  getHistory: (params: any) =>
    service.get("/api/content-optimization/history", { params }),

  // 优化历史详情
  getHistoryDetail: (id: any) =>
    service.get(`/api/content-optimization/history/${parseInt(id)}`),

  // 删除历史
  deleteHistory: (id: any) =>
    service.delete(`/api/content-optimization/history/${parseInt(id)}`),

  // SEO 按次配额 + token/cost 配额快照
  getQuota: () => service.get("/api/content-optimization/quota"),

  // ===== 管理员端点 =====
  // 列出所有用户及其 SEO 配额（分页）
  adminListUsers: (params: any) =>
    service.get("/api/content-optimization/admin/users", { params }),

  // 设置指定用户套餐
  adminSetUserPlan: (userId: any, params: any) =>
    service.put(`/api/content-optimization/admin/users/${parseInt(userId)}/plan`, params),
};