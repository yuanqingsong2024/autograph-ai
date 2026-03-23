/**
 * API 基础设施 — Axios 实例 + 拦截器
 * 所有业务模块共享此基础层
 */
import axios from "axios";
import { useUserStore } from "@/stores/user";
import { useAppStore } from "@/stores/app";
import router from "@/router";
import { showFriendlyError } from "@/utils/error-handler";
import { createLogger } from "@/utils/logger";

const log = createLogger("API");

// 全局认证状态管理 — 防止401时重复登出和弹窗
let isLoggingOut = false;
let authErrorShown = false;

// ==================== 拦截器工厂函数 ====================

/**
 * 创建请求拦截器（service 和 aiService 共用）
 * @param {string} context - 日志上下文标识
 */
function createRequestInterceptor(context) {
  return [
    (config) => {
      const userStore = useUserStore();
      const appStore = useAppStore();

      if (userStore.token) {
        config.headers.Authorization = `Bearer ${userStore.token}`;
      }

      if (config.showLoading !== false) {
        appStore.setGlobalLoading(true);
      }

      userStore.updateLastActiveTime();
      return config;
    },
    (error) => {
      const appStore = useAppStore();
      appStore.setGlobalLoading(false);
      log.error(`${context}请求错误:`, error);
      return Promise.reject(error);
    },
  ];
}

/**
 * 创建响应拦截器（service 和 aiService 共用）
 * @param {string} context - 日志上下文标识
 */
function createResponseInterceptor(context) {
  return [
    (response) => {
      const appStore = useAppStore();
      appStore.setGlobalLoading(false);

      const { data } = response;

      // 业务层错误由调用方自行处理
      if (data.success === false) {
        return Promise.reject(new Error(data.message || "请求失败"));
      }

      return data;
    },
    (error) => {
      const appStore = useAppStore();
      const userStore = useUserStore();
      appStore.setGlobalLoading(false);

      // 401 认证失败 — 统一登出
      if (error.response?.status === 401) {
        if (!isLoggingOut && !authErrorShown) {
          authErrorShown = true;
          isLoggingOut = true;

          showFriendlyError(error, { context, showActions: false });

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

      showFriendlyError(error, { context, showActions: true });
      log.error(`${context}响应错误:`, error);
      return Promise.reject(error);
    },
  ];
}

// ==================== Axios 实例 ====================

export const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 30000,
  headers: { "Content-Type": "application/json" },
});

// AI 生成专用 — 长超时实例
export const aiService = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 120000,
  headers: { "Content-Type": "application/json" },
});

// 统一挂载拦截器
service.interceptors.request.use(...createRequestInterceptor("请求"));
service.interceptors.response.use(...createResponseInterceptor("请求"));
aiService.interceptors.request.use(...createRequestInterceptor("AI服务"));
aiService.interceptors.response.use(...createResponseInterceptor("AI服务"));

// 通用请求方法
export const request = {
  get: (url, config) => service.get(url, config),
  post: (url, data, config) => service.post(url, data, config),
  put: (url, data, config) => service.put(url, data, config),
  delete: (url, config) => service.delete(url, config),
  patch: (url, data, config) => service.patch(url, data, config),
};
