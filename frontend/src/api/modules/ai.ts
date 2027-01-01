/**
 * AI 相关 API 模块（AI 生成 + AI 模型管理）
 */
import { service, aiService } from "../client";

interface ListParams { page?: number; size?: number; keyword?: string }

export const aiGeneration = {
  health: () => service.get("/ai-generation/health"),

  generateTitle: (params: Record<string, unknown>) =>
    aiService.post("/ai-generation/generate-title", params),

  generateContent: (params: Record<string, unknown>) =>
    aiService.post("/ai-generation/generate-content", params),

  optimizeContent: (params: Record<string, unknown>) =>
    aiService.post("/ai-generation/optimize-content", params),

  generateImage: (params: Record<string, unknown>) =>
    aiService.post("/ai-generation/generate-image", params),

  generateImageAsync: (params: Record<string, unknown>) =>
    aiService.post("/ai-generation/generate-image/async", params),

  getTaskStatus: (taskId: string) =>
    aiService.get(`/ai-generation/task/${taskId}`),

  optimizePrompt: (params: Record<string, unknown>) =>
    aiService.post("/ai-generation/prompt/optimize", params),

  generateSummary: (params: Record<string, unknown>) =>
    aiService.post("/ai-generation/generate-summary", params),

  saveVersion: (id: string, params: Record<string, unknown>) =>
    service.post(`/ai-generation/content/${id}/versions`, params),

  getVersions: (id: string) =>
    service.get(`/ai-generation/content/${id}/versions`),

  getList: (params: ListParams) => service.get("/ai-generation/list", { params }),

  getDetail: (id: string) =>
    service.get(`/ai-generation/content/${parseInt(id, 10)}`),

  delete: (id: string) =>
    service.delete(`/ai-generation/content/${parseInt(id, 10)}`),

  getStyles: () => service.get("/ai-generation/config/styles"),
  getTypes: () => service.get("/ai-generation/config/types"),
};

export const aiModels = {
  getModels: () => service.get("/configs/ai/models"),

  /**
   * 生成链路前置配置就绪度（A-S3 契约，BE-R1 交付）。
   *
   * 结构化返回 ai / platforms / api_services 三段，每段带 missing[] 与 next_action，
   * 让前端直接渲染「缺什么、去哪配」，而不是从 0/0 反推含义。
   * 后端未部署该端点时由调用方降级到既有接口（不造假数据）。
   *
   * silent：端点未部署时返回 404，不该在每次进入创作中心时弹全局错误提示 ——
   * 调用方（useConfigIntegration）会自行给出「配置统计读取失败」的可见说明。
   */
  getConfigReadiness: () =>
    service.get("/ai/config-readiness", { silent: true }),

  getModelInfo: (modelName: string) =>
    service.get(`/configs/ai/models/${modelName}`),

  getModelApiKey: (modelName: string) =>
    service.get(`/configs/ai/models/${modelName}/api-key`),

  createModel: (params: Record<string, unknown>) =>
    service.post("/configs/ai/models", params),

  updateModel: (modelName: string, params: Record<string, unknown>) =>
    service.put(`/configs/ai/models/${modelName}`, params),

  deleteModel: (modelName: string) =>
    service.delete(`/configs/ai/models/${modelName}`),

  setDefaultModel: (modelName: string) =>
    service.post(`/configs/ai/models/${modelName}/set-default`),

  testModel: (modelName: string) =>
    service.post(`/configs/ai/models/${modelName}/test`),

  generateText: (params: Record<string, unknown>) =>
    aiService.post("/ai/generate", params),

  chatCompletion: (params: Record<string, unknown>) =>
    aiService.post("/ai/chat", params),

  getProviders: () => service.get("/ai/providers"),
  getUsageStats: () => service.get("/ai/usage/stats"),
  healthCheck: () => service.get("/ai/health"),
};
