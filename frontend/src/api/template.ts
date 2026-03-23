import request from "@/utils/request";

export const templateApi = {
  // 获取模板分类
  getCategories() {
    return request({
      url: "/api/templates/categories",
      method: "get",
    });
  },

  // 获取模板列表
  getTemplates(params) {
    return request({
      url: "/api/templates/list",
      method: "get",
      params,
    });
  },

  // 获取模板详情
  getTemplateDetail(templateId) {
    return request({
      url: `/api/templates/detail/${templateId}`,
      method: "get",
    });
  },

  // 创建模板
  createTemplate(data) {
    return request({
      url: "/api/templates/create",
      method: "post",
      data,
    });
  },

  // 应用模板
  applyTemplate(data) {
    return request({
      url: "/api/templates/apply",
      method: "post",
      data,
    });
  },

  // 评分模板
  rateTemplate(data) {
    return request({
      url: "/api/templates/rate",
      method: "post",
      data,
    });
  },

  // 收藏/取消收藏模板
  toggleFavorite(templateId) {
    return request({
      url: `/api/templates/favorite/${templateId}`,
      method: "post",
    });
  },

  // 获取收藏的模板
  getFavorites(params) {
    return request({
      url: "/api/templates/favorites",
      method: "get",
      params,
    });
  },

  // 获取模板统计信息
  getStatistics(templateId) {
    return request({
      url: `/api/templates/statistics/${templateId}`,
      method: "get",
    });
  },

  // 提取模板变量
  extractVariables(templateContent) {
    return request({
      url: "/api/templates/extract-variables",
      method: "get",
      params: {
        template_content: templateContent,
      },
    });
  },

  // 获取推荐模板
  getFeaturedTemplates(limit = 10) {
    return request({
      url: "/api/templates/featured",
      method: "get",
      params: { limit },
    });
  },

  // 获取热门模板
  getPopularTemplates(limit = 10) {
    return request({
      url: "/api/templates/popular",
      method: "get",
      params: { limit },
    });
  },
};
