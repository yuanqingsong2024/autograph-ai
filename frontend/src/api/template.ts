import request from "@/utils/request";

export const templateApi = {
  // 获取模板分类
  getCategories() {
    return request({
      url: "/api/templates/categories",
      method: "get",
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取模板列表
  getTemplates(params?: Record<string, unknown>) {
    return request({
      url: "/api/templates/list",
      method: "get",
      params,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取模板详情
  getTemplateDetail(templateId: string) {
    return request({
      url: `/api/templates/detail/${templateId}`,
      method: "get",
    } as unknown as Parameters<typeof request>[0]);
  },

  // 创建模板
  createTemplate(data: Record<string, unknown>) {
    return request({
      url: "/api/templates/create",
      method: "post",
      data,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 应用模板
  applyTemplate(data: Record<string, unknown>) {
    return request({
      url: "/api/templates/apply",
      method: "post",
      data,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 评分模板
  rateTemplate(data: Record<string, unknown>) {
    return request({
      url: "/api/templates/rate",
      method: "post",
      data,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 收藏/取消收藏模板
  toggleFavorite(templateId: string) {
    return request({
      url: `/api/templates/favorite/${templateId}`,
      method: "post",
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取收藏的模板
  getFavorites(params?: Record<string, unknown>) {
    return request({
      url: "/api/templates/favorites",
      method: "get",
      params,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取模板统计信息
  getStatistics(templateId: string) {
    return request({
      url: `/api/templates/statistics/${templateId}`,
      method: "get",
    } as unknown as Parameters<typeof request>[0]);
  },

  // 提取模板变量
  extractVariables(templateContent: string) {
    return request({
      url: "/api/templates/extract-variables",
      method: "get",
      params: {
        template_content: templateContent,
      },
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取推荐模板
  getFeaturedTemplates(limit = 10) {
    return request({
      url: "/api/templates/featured",
      method: "get",
      params: { limit },
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取热门模板
  getPopularTemplates(limit = 10) {
    return request({
      url: "/api/templates/popular",
      method: "get",
      params: { limit },
    } as unknown as Parameters<typeof request>[0]);
  },
};
