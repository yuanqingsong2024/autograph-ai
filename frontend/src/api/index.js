import axios from "axios";
import { useUserStore } from "@/stores/user";
import { useAppStore } from "@/stores/app";
import router from "@/router";
import { apiConfig } from "@/config/api";
import { showFriendlyError } from "@/utils/error-handler";

// 全局认证状态管理
let isLoggingOut = false; // 防止重复登出
let authErrorShown = false; // 防止重复显示认证错误

// 创建axios实例
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

// 🎯 为AI生成创建专用的长超时实例
const aiService = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 120000, // 2分钟超时，适合AI生成
  headers: {
    "Content-Type": "application/json",
  },
});

// 为AI服务添加相同的拦截器
aiService.interceptors.request.use(
  (config) => {
    const userStore = useUserStore();
    const appStore = useAppStore();

    // 添加token
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`;
    }

    // 显示加载状态
    if (config.showLoading !== false) {
      appStore.setGlobalLoading(true);
    }

    // 更新用户最后活跃时间
    userStore.updateLastActiveTime();

    return config;
  },
  (error) => {
    const appStore = useAppStore();
    appStore.setGlobalLoading(false);
    console.error("AI服务请求错误:", error);
    return Promise.reject(error);
  },
);

aiService.interceptors.response.use(
  (response) => {
    const appStore = useAppStore();
    appStore.setGlobalLoading(false);

    const { data } = response;

    // 检查响应状态 - 不在这里显示错误消息，让组件自己处理
    if (data.success === false) {
      return Promise.reject(new Error(data.message || "请求失败"));
    }

    return data;
  },
  (error) => {
    const appStore = useAppStore();
    const userStore = useUserStore();
    appStore.setGlobalLoading(false);

    // 处理401认证失败
    if (error.response?.status === 401) {
      if (!isLoggingOut && !authErrorShown) {
        authErrorShown = true;
        isLoggingOut = true;

        showFriendlyError(error, {
          context: "AI服务",
          showActions: false,
        });

        userStore.logout().finally(() => {
          router.push("/login");
          setTimeout(() => {
            isLoggingOut = false;
            authErrorShown = false;
          }, 1000);
        });
      }
      return Promise.reject(error);
    }

    // 使用友好的错误处理
    showFriendlyError(error, {
      context: "AI服务",
      showActions: true,
    });

    console.error("AI服务响应错误:", error);
    return Promise.reject(error);
  },
);

// 请求拦截器
service.interceptors.request.use(
  (config) => {
    const userStore = useUserStore();
    const appStore = useAppStore();

    // 添加token
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`;
    }

    // 显示加载状态
    if (config.showLoading !== false) {
      appStore.setGlobalLoading(true);
    }

    // 更新用户最后活跃时间
    userStore.updateLastActiveTime();

    return config;
  },
  (error) => {
    const appStore = useAppStore();
    appStore.setGlobalLoading(false);
    console.error("请求错误:", error);
    return Promise.reject(error);
  },
);

// 响应拦截器
service.interceptors.response.use(
  (response) => {
    const appStore = useAppStore();
    appStore.setGlobalLoading(false);

    const { data } = response;

    // 检查响应状态 - 不在这里显示错误消息，让组件自己处理
    if (data.success === false) {
      return Promise.reject(new Error(data.message || "请求失败"));
    }

    return data;
  },
  (error) => {
    const appStore = useAppStore();
    const userStore = useUserStore();
    appStore.setGlobalLoading(false);

    // 处理401认证失败
    if (error.response?.status === 401) {
      if (!isLoggingOut && !authErrorShown) {
        authErrorShown = true;
        isLoggingOut = true;

        showFriendlyError(error, {
          context: "请求",
          showActions: false,
        });

        userStore.logout().finally(() => {
          router.push("/login");
          setTimeout(() => {
            isLoggingOut = false;
            authErrorShown = false;
          }, 1000);
        });
      }
      return Promise.reject(error);
    }

    // 使用友好的错误处理
    showFriendlyError(error, {
      context: "请求",
      showActions: true,
    });

    console.error("响应错误:", error);
    return Promise.reject(error);
  },
);

// API方法
const api = {
  // 数据采集相关
  dataCollection: {
    // 健康检查
    health: () => service.get("/api/data-collection/health"),

    // 批量删除
    batchDelete: (ids) =>
      service.delete("/api/data-collection/batch-delete", { data: { ids } }),

    // 执行数据采集
    collect: (params) => {
      // 转换前端参数格式为后端期望的格式
      // keywords 支持字符串或数组格式
      let keywordsArray = [];
      if (params.keywords) {
        if (Array.isArray(params.keywords)) {
          keywordsArray = params.keywords.filter((k) => k && k.trim());
        } else if (typeof params.keywords === "string") {
          keywordsArray = params.keywords
            .split(/[,，\s]+/)
            .map((k) => k.trim())
            .filter((k) => k);
        }
      }

      const backendParams = {
        platforms: params.platforms || ["weibo"], // 支持多平台
        keywords: keywordsArray,
        max_count: params.max_count || params.count || 10, // 默认采集10条
        date_range: params.date_range || params.dateRange || null,
        source_type: params.source_type || "auto", // 采集方式：api/crawler/ai/auto
        use_ai_optimization: params.use_ai_optimization || false,
        strategy: params.strategy || "auto",
      };
      console.log("API层接收参数:", params);
      console.log("API层转换后参数:", backendParams);
      return service.post("/api/data-collection/collect", backendParams);
    },

    // 获取采集数据列表
    getList: (params) => service.get("/api/data-collection/list", { params }),

    // 获取数据详情
    getDetail: (id) => service.get(`/api/data-collection/${parseInt(id)}`),

    // 删除数据
    delete: (id) => service.delete(`/api/data-collection/${parseInt(id)}`),

    // 下载数据
    download: (id) =>
      service.get(`/api/data-collection/${parseInt(id)}/download`, {
        responseType: "blob",
      }),

    // 从自定义URL采集
    collectFromUrl: (params) =>
      service.post("/api/data-collection/custom-url", params),

    // 获取支持的平台
    getPlatforms: () => service.get("/api/data-collection/platforms/list"),

    // 获取采集服务状态
    getServicesStatus: () =>
      service.get("/api/data-collection/services/status"),

    // 成本预估
    estimateCost: (params) =>
      service.post("/api/data-collection/cost-estimate", params),

    // 获取用户采集偏好
    getPreferences: () => service.get("/api/data-collection/preferences"),

    // 保存用户采集偏好
    savePreferences: (params) =>
      service.post("/api/data-collection/preferences", params),

    // 保留采集结果 - 需求 5.3, 5.4
    retain: (params) =>
      service.post("/api/data-collection/retain", {
        session_id: params.sessionId || params.session_id,
        item_ids: params.itemIds || params.item_ids || null,
        retain_all: params.retainAll || params.retain_all || false,
      }),

    // 丢弃临时结果 - 需求 5.5
    discardTemp: (sessionId) =>
      service.delete(`/api/data-collection/temp/${sessionId}`),

    // 获取临时结果列表
    getTempResults: (sessionId) =>
      service.get(`/api/data-collection/temp/${sessionId}`),
  },

  // 通知消息相关
  notification: {
    // 获取当前用户的通知消息列表
    getList: (params) => service.get("/api/notification/list", { params }),

    // 获取通知消息详情
    getDetail: (id) => service.get(`/api/notification/${parseInt(id)}`),

    // 标记消息为已读
    markAsRead: (id) => service.put(`/api/notification/${parseInt(id)}/read`),

    // 标记所有消息为已读
    markAllAsRead: () => service.put("/api/notification/read-all"),

    // 清空所有通知
    clearAll: () => service.delete("/api/notification/clear-all"),

    // 删除消息
    delete: (id) => service.delete(`/api/notification/${parseInt(id)}`),

    // 创建通知(系统内部使用)
    create: (data) => service.post("/api/notification/create", data),
  },

  // 用户统计数据相关
  statistics: {
    // 获取用户数据统计
    getUserStats: () => service.get("/api/statistics/user"),
    // 获取增长率统计
    getGrowthStats: () => service.get("/api/statistics/growth"),
  },

  // AI生成相关
  aiGeneration: {
    // 健康检查
    health: () => service.get("/api/ai-generation/health"),

    // 生成标题
    generateTitle: (params) =>
      aiService.post("/api/ai-generation/generate-title", params),

    // 🎯 关键修复：生成内容使用长超时服务
    generateContent: (params) =>
      aiService.post("/api/ai-generation/generate-content", params),

    // 优化内容
    optimizeContent: (params) =>
      aiService.post("/api/ai-generation/optimize-content", params),

    // 生成摘要
    generateSummary: (params) =>
      aiService.post("/api/ai-generation/generate-summary", params),

    // 获取生成内容列表
    getList: (params) => service.get("/api/ai-generation/list", { params }),

    // 获取内容详情
    getDetail: (id) => service.get(`/api/ai-generation/${parseInt(id)}`),

    // 删除内容
    delete: (id) => service.delete(`/api/ai-generation/${parseInt(id)}`),

    // 获取写作风格
    getStyles: () => service.get("/api/ai-generation/config/styles"),

    // 获取内容类型
    getTypes: () => service.get("/api/ai-generation/config/types"),
  },

  // 内容发布相关
  publishing: {
    // 健康检查
    health: () => service.get("/api/publishing/health"),

    // 发布内容
    publish: (params) => service.post("/api/publishing/publish", params),

    // 批量发布
    batchPublish: (params) =>
      service.post("/api/publishing/batch-publish", params),

    // 获取发布记录列表
    getList: (params) => service.get("/api/publishing/list", { params }),

    // 获取发布记录详情
    getDetail: (id) => service.get(`/api/publishing/${parseInt(id)}`),

    // 删除发布记录
    delete: (id) => service.delete(`/api/publishing/delete/${parseInt(id)}`),

    // 删除发布记录（别名方法）
    deleteRecord: (id) =>
      service.delete(`/api/publishing/delete/${parseInt(id)}`),

    // 获取支持的平台
    getPlatforms: () => service.get("/api/publishing/platforms/list"),

    // 获取发布统计
    getStats: () => service.get("/api/publishing/stats/overview"),
  },

  // 系统配置相关
  config: {
    // 健康检查
    health: () => service.get("/api/configs/health"),

    // 获取配置列表
    getList: (params) => service.get("/api/configs", { params }),

    // 获取指定类型的配置
    get: (configType) => service.get(`/api/configs/${configType}`),

    // 创建/更新配置
    save: (params) => service.post("/api/configs", params),

    // 按类型保存配置
    saveByType: (configType, params) =>
      service.post(`/api/configs/saveByType/${configType}`, params),

    // 测试配置
    test: (configType) => (params) =>
      service.post(`/api/configs/test/${configType}`, params),

    // 删除配置
    delete: (configType) => service.delete(`/api/configs/${configType}`),

    // 获取系统信息
    getSystemInfo: () => service.get("/api/configs/system-info"),

    // 获取数据库统计
    getDbStats: () => service.get("/api/configs/db-stats"),

    // 获取配置类型
    getTypes: () => service.get("/api/configs/types"),

    // 备份配置
    backup: () => service.post("/api/configs/backup"),

    // 恢复配置
    restore: (params) => service.post("/api/configs/restore", params),

    // 获取版本信息
    getVersion: () => service.get("/api/configs/version"),
  },

  // AI模型相关
  aiModels: {
    // 获取所有可用模型
    getModels: () => service.get("/api/configs/ai/models"),

    // 获取指定模型信息
    getModelInfo: (modelName) =>
      service.get(`/api/configs/ai/models/${modelName}`),

    // 获取模型的API密钥（解密后）- 用于编辑时查看已保存的密钥
    getModelApiKey: (modelName) =>
      service.get(`/api/configs/ai/models/${modelName}/api-key`),

    // 创建AI模型配置
    createModel: (params) => service.post("/api/configs/ai/models", params),

    // 更新AI模型配置
    updateModel: (modelName, params) =>
      service.put(`/api/configs/ai/models/${modelName}`, params),

    // 删除AI模型配置
    deleteModel: (modelName) =>
      service.delete(`/api/configs/ai/models/${modelName}`),

    // 设置默认模型
    setDefaultModel: (modelName) =>
      service.post(`/api/configs/ai/models/${modelName}/set-default`),

    // 测试模型连接
    testModel: (modelName) =>
      service.post(`/api/configs/ai/models/${modelName}/test`),

    // 生成文本
    generateText: (params) => aiService.post("/api/ai/generate", params),

    // 对话生成
    chatCompletion: (params) => aiService.post("/api/ai/chat", params),

    // 获取提供商列表
    getProviders: () => service.get("/api/ai/providers"),

    // 获取使用统计
    getUsageStats: () => service.get("/api/ai/usage/stats"),

    // 健康检查
    healthCheck: () => service.get("/api/ai/health"),
  },

  // 用户相关
  user: {
    // 登录
    login: (params) => service.post("/api/auth/login", params),

    // 登出
    logout: () => service.post("/api/auth/logout"),

    // 获取用户信息
    getInfo: () => service.get("/api/auth/user-info"),

    // 更新用户信息
    updateInfo: (params) => service.put("/api/auth/user-info", params),

    // 修改密码
    changePassword: (params) =>
      service.post("/api/auth/change-password", params),

    // 验证token
    verifyToken: () => service.get("/api/auth/verify-token"),

    // ===== 用户资料 API (对应 user_profile.py) =====

    // 获取用户完整资料
    getProfile: () => service.get("/api/user/profile"),

    // 更新用户资料
    updateProfile: (params) => service.put("/api/user/profile", params),

    // 获取用户统计数据
    getStatistics: () => service.get("/api/user/statistics"),

    // 获取用户活动记录
    getActivities: (params) => service.get("/api/user/activities", { params }),

    // 获取用户偏好设置
    getPreferences: () => service.get("/api/user/preferences"),

    // 更新用户偏好设置
    updatePreferences: (params) => service.put("/api/user/preferences", params),

    // 上传头像
    uploadAvatar: (file, onProgress) => {
      const formData = new FormData();
      formData.append("avatar", file);
      return service.post("/api/user/avatar", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (progressEvent) => {
          if (onProgress && progressEvent.total) {
            const progress = Math.round(
              (progressEvent.loaded * 100) / progressEvent.total,
            );
            onProgress(progress);
          }
        },
      });
    },
  },

  // 批量操作相关
  batch: {
    // 健康检查
    health: () => service.get("/api/batch/health"),

    // 批量删除
    delete: (params) => service.post("/api/batch/delete", params),

    // 批量发布
    publish: (params) => service.post("/api/batch/publish", params),

    // 批量更新
    update: (params) => service.post("/api/batch/update", params),

    // 验证批量操作
    validate: (params) => service.post("/api/batch/validate", params),

    // 获取支持的操作
    getOperations: () => service.get("/api/batch/operations"),
  },

  // 排序相关
  sort: {
    // 更新排序
    updateOrder: (module, items) =>
      service.put(`/api/${module}/order`, { items }),

    // 获取排序
    getOrder: (module) => service.get(`/api/${module}/order`),

    // 重置排序
    resetOrder: (module) => service.post(`/api/${module}/order/reset`),
  },

  // 成本统计相关
  cost: {
    // 获取成本汇总
    getSummary: (params) => service.get("/api/cost-stats/summary", { params }),

    // 获取成本趋势
    getTrend: (params) => service.get("/api/cost-stats/trend", { params }),

    // 生成成本报告
    getReport: (params) => service.get("/api/cost-stats/report", { params }),

    // 获取成本告警
    getAlerts: () => service.get("/api/cost-stats/alerts"),

    // 获取告警配置
    getAlertConfig: () => service.get("/api/cost-stats/alert-config"),

    // 更新告警配置
    updateAlertConfig: (params) =>
      service.post("/api/cost-stats/alert-config", params),

    // 估算成本
    estimateCost: (params) =>
      service.get("/api/cost-stats/estimate", { params }),

    // 记录成本（内部使用）
    recordCost: (params) => service.post("/api/cost-stats/record", params),

    // 清空成本记录（测试用）
    clearRecords: () => service.delete("/api/cost-stats/records"),
  },

  // 版本控制相关
  versions: {
    // 获取版本历史
    getHistory: (contentId, params) =>
      service.get(`/api/versions/history/${contentId}`, { params }),

    // 获取版本详情
    getDetail: (contentId, version) =>
      service.get(`/api/versions/detail/${contentId}/${version}`),

    // 对比版本
    compare: (contentId, params) =>
      service.get(`/api/versions/compare/${contentId}`, { params }),

    // 恢复版本
    restore: (params) => service.post("/api/versions/restore", params),

    // 创建版本
    create: (params) => service.post("/api/versions/create", params),
  },

  // 热门话题相关
  trending: {
    // 获取热门话题
    getTopics: (params) => service.get("/api/trending/topics", { params }),

    // 获取支持的平台
    getPlatforms: () => service.get("/api/trending/platforms"),

    // 强制刷新
    refresh: (platform) =>
      service.post("/api/trending/refresh", null, { params: { platform } }),
  },

  // 模板系统相关
  templates: {
    // 获取模板分类
    getCategories: () => service.get("/api/templates/categories"),

    // 获取模板列表
    getList: (params) => service.get("/api/templates/list", { params }),

    // 获取模板详情
    getDetail: (templateId) =>
      service.get(`/api/templates/detail/${templateId}`),

    // 创建模板
    create: (params) => service.post("/api/templates/create", params),

    // 更新模板
    update: (templateId, params) =>
      service.put(`/api/templates/${templateId}`, params),

    // 删除模板
    delete: (templateId) => service.delete(`/api/templates/${templateId}`),

    // 应用模板
    apply: (params) => service.post("/api/templates/apply", params),

    // 评分模板
    rate: (params) => service.post("/api/templates/rate", params),

    // 收藏/取消收藏模板
    toggleFavorite: (templateId) =>
      service.post(`/api/templates/favorite/${templateId}`),

    // 获取收藏的模板
    getFavorites: (params) =>
      service.get("/api/templates/favorites", { params }),

    // 获取推荐模板
    getFeatured: (limit = 10) =>
      service.get("/api/templates/featured", { params: { limit } }),

    // 获取热门模板
    getPopular: (limit = 10) =>
      service.get("/api/templates/popular", { params: { limit } }),
  },
};

// 导出api对象作为默认导出
export default api;

// 同时也导出service供其他地方使用
export { service };

// 导出常用方法
export const request = {
  get: (url, config) => service.get(url, config),
  post: (url, data, config) => service.post(url, data, config),
  put: (url, data, config) => service.put(url, data, config),
  delete: (url, config) => service.delete(url, config),
  patch: (url, data, config) => service.patch(url, data, config),
};

// 文件上传方法
export const uploadFile = (file, folder = null, onProgress) => {
  const formData = new FormData();
  formData.append("file", file);
  if (folder) {
    formData.append("folder", folder);
  }

  return service.post(apiConfig.file.upload, formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total,
        );
        onProgress(progress);
      }
    },
  });
};

// 批量文件上传方法
export const uploadMultipleFiles = (files, folder = null, onProgress) => {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append("files", file);
  });
  if (folder) {
    formData.append("folder", folder);
  }

  return service.post(apiConfig.file.uploadMultiple, formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total,
        );
        onProgress(progress);
      }
    },
  });
};

// 下载文件方法
export const downloadFile = (objectName, filename) => {
  return service
    .get(`${apiConfig.file.download}/${objectName}`, {
      responseType: "blob",
    })
    .then((response) => {
      const blob = new Blob([response.data]);
      const downloadUrl = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = downloadUrl;
      link.download = filename || objectName.split("/").pop() || "download";
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(downloadUrl);
    });
};

// 删除文件方法
export const deleteFile = (objectName) => {
  return service.delete(`${apiConfig.file.delete}/${objectName}`);
};

// 获取文件列表方法
export const getFileList = (prefix = "", limit = 100, offset = 0) => {
  return service.get(apiConfig.file.list, {
    params: { prefix, limit, offset },
  });
};

// 获取文件信息方法
export const getFileInfo = (objectName) => {
  return service.get(`${apiConfig.file.info}/${objectName}`);
};

// 生成预签名URL方法
export const generatePresignedUrl = (objectName, expires = 3600) => {
  return service.get(`${apiConfig.file.presignedUrl}/${objectName}`, {
    params: { expires },
  });
};
