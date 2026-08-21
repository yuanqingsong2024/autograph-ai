// API配置文件 - 统一管理所有接口地址
// 根据环境变量或默认值设置API基础地址

// 获取环境变量中的API基础地址
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8888";

// 构建API路径的辅助函数
const buildApiPath = (path: string) => {
  if (import.meta.env.DEV) {
    // 开发环境：直接使用/api路径，由Vite代理处理
    return `/api${path}`;
  } else {
    // 生产环境：使用完整的基础URL + 路径
    // 注意：API_BASE_URL 可能已经包含 /api，所以不重复添加
    const baseUrl = API_BASE_URL.endsWith("/api")
      ? API_BASE_URL
      : `${API_BASE_URL}/api`;
    return `${baseUrl}${path}`;
  }
};

// API配置对象
export const apiConfig = {
  // 基础地址
  baseURL: API_BASE_URL,

  // 认证相关接口
  auth: {
    base: API_BASE_URL, // 添加基础地址
    login: buildApiPath("/auth/login"),
    register: buildApiPath("/auth/register"),
    logout: buildApiPath("/auth/logout"),
    verifyToken: buildApiPath("/auth/verify-token"),
    refreshToken: buildApiPath("/auth/refresh-token"),

    // OAuth相关
    github: {
      login: buildApiPath("/auth/github/login"),
      callback: buildApiPath("/auth/callback/github"),
    },
    google: {
      login: buildApiPath("/auth/google/login"),
      callback: buildApiPath("/auth/callback/google"),
    },
  },

  // 用户相关接口
  user: {
    profile: buildApiPath("/user/profile"),
    updateProfile: buildApiPath("/user/profile"),
    changePassword: buildApiPath("/user/change-password"),
    getUserInfo: buildApiPath("/auth/user"),
  },

  // 数据采集相关接口
  dataCollection: {
    list: buildApiPath("/data-collection"),
    create: buildApiPath("/data-collection"),
    update: buildApiPath("/data-collection"),
    delete: buildApiPath("/data-collection"),
    export: buildApiPath("/data-collection/export"),
  },

  // AI生成相关接口
  aiGeneration: {
    generate: buildApiPath("/ai-generation/generate"),
    templates: buildApiPath("/ai-generation/templates"),
    history: buildApiPath("/ai-generation/history"),
  },

  // 发布相关接口
  publishing: {
    platforms: buildApiPath("/publishing/platforms"),
    publish: buildApiPath("/publishing/publish"),
    schedule: buildApiPath("/publishing/schedule"),
    history: buildApiPath("/publishing/history"),
  },

  // 配置相关接口
  config: {
    get: (type: string) => buildApiPath(`/configs/${type}`),
    save: (type: string, data: unknown) => buildApiPath(`/configs/${type}`),
    test: (type: string, data: unknown) => buildApiPath(`/configs/${type}/test`),
    delete: (type: string, key: string) => buildApiPath(`/configs/${type}/${key}`),
    getAll: buildApiPath("/configs"),
    backup: buildApiPath("/configs/backup"),
    restore: (backupId: string) => buildApiPath(`/configs/restore/${backupId}`),
  },

  // 系统相关接口
  system: {
    health: buildApiPath("/health"),
    version: buildApiPath("/version"),
    stats: buildApiPath("/stats"),
  },

  // 文件存储相关接口
  file: {
    upload: buildApiPath("/file/upload"),
    uploadMultiple: buildApiPath("/file/upload-multiple"),
    download: buildApiPath("/file/download"),
    delete: buildApiPath("/file/delete"),
    list: buildApiPath("/file/list"),
    info: buildApiPath("/file/info"),
    presignedUrl: buildApiPath("/file/presigned-url"),
  },

  // 统计分析相关接口
  statistics: {
    content: buildApiPath("/statistics/content"),
    growth: buildApiPath("/statistics/growth-stats"),
    overview: buildApiPath("/statistics/overview"),
    user: buildApiPath("/statistics/user"),
  },
};

// 导出默认配置
export default apiConfig;

// 便捷方法：获取完整的API地址
export const getApiUrl = (path: string) => {
  // 如果path已经是完整URL，直接返回
  if (path.startsWith("http://") || path.startsWith("https://")) {
    return path;
  }

  // 如果path以/api开头，直接拼接baseURL
  if (path.startsWith("/api")) {
    return `${API_BASE_URL}${path}`;
  }

  // 否则添加/api前缀
  return `${API_BASE_URL}/api${path.startsWith("/") ? path : "/" + path}`;
};

// 便捷方法：创建axios实例时使用的配置
export const createAxiosConfig = () => {
  return {
    baseURL: API_BASE_URL,
    timeout: 10000,
    headers: {
      "Content-Type": "application/json",
    },
  };
};
