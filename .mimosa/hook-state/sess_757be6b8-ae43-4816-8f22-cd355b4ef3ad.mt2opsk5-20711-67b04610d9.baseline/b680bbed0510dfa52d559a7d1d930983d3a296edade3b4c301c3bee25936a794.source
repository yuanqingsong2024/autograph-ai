/**
 * API 基础设施 — Axios 实例 + 拦截器
 * 所有业务模块共享此基础层
 */
import axios, { type InternalAxiosRequestConfig, type AxiosResponse } from "axios";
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

function createRequestInterceptor(context: string) {
  const onRequest = (config: InternalAxiosRequestConfig): InternalAxiosRequestConfig => {
    const userStore = useUserStore();
    const appStore = useAppStore();
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`;
    }
    if (((config as unknown) as Record<string, unknown>).showLoading !== false) {
      appStore.setGlobalLoading(true);
    }
    userStore.updateLastActiveTime();
    return config;
  };

  const onRequestError = (err: unknown): Promise<never> => {
    const appStore = useAppStore();
    appStore.setGlobalLoading(false);
    log.error(`${context}请求错误:`, err);
    return Promise.reject(err);
  };

  return [onRequest, onRequestError];
}

function createResponseInterceptor(context: string) {
  const onResponse = (response: AxiosResponse): unknown => {
    const appStore = useAppStore();
    appStore.setGlobalLoading(false);
    const d = response.data as { success?: unknown; message?: unknown };
    if (d?.success === false) {
      return Promise.reject(new Error((d?.message as string) || "请求失败"));
    }
    return response.data;
  };

  const onResponseError = (err: unknown): Promise<never> => {
    const appStore = useAppStore();
    const userStore = useUserStore();
    appStore.setGlobalLoading(false);
    if ((err as { response?: { status?: number } })?.response?.status === 401) {
      if (!isLoggingOut && !authErrorShown) {
        authErrorShown = true;
        isLoggingOut = true;
        showFriendlyError(err as Error, { context, showActions: false });
        userStore.logout().finally(() => {
          router.push("/login");
          setTimeout(() => {
            isLoggingOut = false;
            authErrorShown = false;
          }, 1000);
        });
      }
      return Promise.reject(err);
    }
    showFriendlyError(err as Error, { context, showActions: true });
    log.error(`${context}响应错误:`, err);
    return Promise.reject(err);
  };

  return [onResponse, onResponseError];
}

// ==================== Axios 实例 ====================

export const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 30000,
  headers: { "Content-Type": "application/json" },
});

export const aiService = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 120000,
  headers: { "Content-Type": "application/json" },
});

service.interceptors.request.use(...createRequestInterceptor("请求"));
service.interceptors.response.use(
  (resp) => resp.data as any,
  (err) => Promise.reject(err) as any
);
aiService.interceptors.request.use(...createRequestInterceptor("AI服务"));
aiService.interceptors.response.use(
  (resp) => resp.data as any,
  (err) => Promise.reject(err) as any
);

// 通用请求方法
export const request = {
  get: (url: string, config?: InternalAxiosRequestConfig) => service.get(url, config),
  post: (url: string, data?: unknown, config?: InternalAxiosRequestConfig) => service.post(url, data, config),
  put: (url: string, data?: unknown, config?: InternalAxiosRequestConfig) => service.put(url, data, config),
  delete: (url: string, config?: InternalAxiosRequestConfig) => service.delete(url, config),
  patch: (url: string, data?: unknown, config?: InternalAxiosRequestConfig) => service.patch(url, data, config),
};
