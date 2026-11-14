/**
 * API 基础设施 — Axios 实例 + 拦截器
 * 所有业务模块共享此基础层
 */
import axios, {
  type InternalAxiosRequestConfig,
  type AxiosResponse,
} from "axios";
import { useUserStore } from "@/stores/user";
import { useAppStore } from "@/stores/app";
import router from "@/router";
import { showFriendlyError } from "@/utils/error-handler";
import { buildLoginRedirectQuery } from "@/utils/navigation";
import { createLogger } from "@/utils/logger";

const log = createLogger("API");

// 全局认证状态管理 — 防止401时重复登出和弹窗
let isLoggingOut = false;
let authErrorShown = false;
let activeRequests = 0;

function updateGlobalLoading(
  appStore: ReturnType<typeof useAppStore>,
  delta: number,
): void {
  activeRequests = Math.max(0, activeRequests + delta);
  appStore.setGlobalLoading(activeRequests > 0);
}

// ==================== 拦截器工厂函数 ====================

function createRequestInterceptor(context: string) {
  const onRequest = (
    config: InternalAxiosRequestConfig,
  ): InternalAxiosRequestConfig => {
    const userStore = useUserStore();
    const appStore = useAppStore();
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`;
    }
    // API 请求使用各页面自己的局部 loading，避免后台刷新阻塞整个应用。
    userStore.updateLastActiveTime();
    return config;
  };

  const onRequestError = (err: unknown): Promise<never> => {
    const appStore = useAppStore();
    updateGlobalLoading(appStore, -1);
    log.error(`${context}请求错误:`, err);
    return Promise.reject(err);
  };

  return [onRequest, onRequestError];
}

function createResponseInterceptor(context: string) {
  const onResponse = (response: AxiosResponse): any => {
    const appStore = useAppStore();
    updateGlobalLoading(appStore, -1);
    const d = response.data as { success?: unknown; message?: unknown };
    if (d?.success === false) {
      return Promise.reject(new Error((d?.message as string) || "请求失败"));
    }
    return response.data;
  };

  const onResponseError = (err: unknown): Promise<never> => {
    const appStore = useAppStore();
    const userStore = useUserStore();
    updateGlobalLoading(appStore, -1);
    if ((err as { response?: { status?: number } })?.response?.status === 401) {
      if (!isLoggingOut && !authErrorShown) {
        authErrorShown = true;
        isLoggingOut = true;
        showFriendlyError(err as Error, { context, showActions: false });
        userStore.logout().finally(() => {
          router.push({
            path: "/login",
            query: buildLoginRedirectQuery(router.currentRoute.value),
          });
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

type ApiService = {
  get<T = any>(url: string, config?: any): Promise<any>;
  post<T = any>(url: string, data?: any, config?: any): Promise<any>;
  put<T = any>(url: string, data?: any, config?: any): Promise<any>;
  delete<T = any>(url: string, config?: any): Promise<any>;
  patch<T = any>(url: string, data?: any, config?: any): Promise<any>;
  interceptors: typeof axios.interceptors;
};

export const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 30000,
  headers: { "Content-Type": "application/json" },
}) as ApiService;

export const aiService = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 120000,
  headers: { "Content-Type": "application/json" },
}) as ApiService;

service.interceptors.request.use(...createRequestInterceptor("请求"));
service.interceptors.response.use(...createResponseInterceptor("请求"));
aiService.interceptors.request.use(...createRequestInterceptor("AI服务"));
aiService.interceptors.response.use(...createResponseInterceptor("AI服务"));

// 通用请求方法（带泛型签名，调用方可传类型参数）
// config 类型与 ApiService 一致（any），兼容 params/headers 传参
export const request = {
  get: <T = unknown>(url: string, config?: any) => service.get<T>(url, config),
  post: <T = unknown>(url: string, data?: unknown, config?: any) =>
    service.post<T>(url, data, config),
  put: <T = unknown>(url: string, data?: unknown, config?: any) =>
    service.put<T>(url, data, config),
  delete: <T = unknown>(url: string, config?: any) =>
    service.delete<T>(url, config),
  patch: <T = unknown>(url: string, data?: unknown, config?: any) =>
    service.patch<T>(url, data, config),
};
