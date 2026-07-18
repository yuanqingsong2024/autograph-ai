import request from "@/utils/request";

export const recommendationApi = {
  // 获取个性化推荐主题
  getRecommendedTopics(params?: Record<string, unknown>) {
    return request({
      url: "/api/recommendations/topics",
      method: "get",
      params,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取热点话题
  getTrendingTopics(params?: Record<string, unknown>) {
    return request({
      url: "/api/recommendations/trending",
      method: "get",
      params,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取用户画像
  getUserProfile() {
    return request({
      url: "/api/recommendations/profile",
      method: "get",
    } as unknown as Parameters<typeof request>[0]);
  },

  // 更新用户画像
  updateUserProfile() {
    return request({
      url: "/api/recommendations/profile/update",
      method: "post",
    } as unknown as Parameters<typeof request>[0]);
  },

  // 记录推荐反馈
  recordFeedback(data: Record<string, unknown>) {
    return request({
      url: "/api/recommendations/feedback",
      method: "post",
      data,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 记录话题使用
  recordTopicUsage(data: Record<string, unknown>) {
    return request({
      url: "/api/recommendations/topic/usage",
      method: "post",
      data,
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取话题分类
  getCategories() {
    return request({
      url: "/api/recommendations/categories",
      method: "get",
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取话题建议
  getTopicSuggestions(keyword: string, limit = 5) {
    return request({
      url: "/api/recommendations/suggestions",
      method: "get",
      params: { keyword, limit },
    } as unknown as Parameters<typeof request>[0]);
  },

  // 手动更新热点话题
  updateTrendingTopics() {
    return request({
      url: "/api/recommendations/trending/update",
      method: "post",
    } as unknown as Parameters<typeof request>[0]);
  },

  // 获取推荐统计
  getStatistics() {
    return request({
      url: "/api/recommendations/statistics",
      method: "get",
    } as unknown as Parameters<typeof request>[0]);
  },
};
