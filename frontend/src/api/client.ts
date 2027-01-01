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
import {
  applyAuthorizationHeader,
  decideUnauthorized401,
  markSessionExpired,
  markSessionExpiredError,
  markUnauthenticatedError,
  requestCarriedToken,
} from "@/utils/auth-expiry";
import { createLogger } from "@/utils/logger";

const log = createLogger("API");

// Opt-in for public forms carrying contact or question text: never log the
// Axios request configuration/body. Keep only the status for diagnostics.
function errorForLog(err: unknown): unknown {
  const error = err as {
    config?: { privateInput?: boolean };
    response?: { status?: number };
  };
  return error?.config?.privateInput === true
    ? { status: error.response?.status }
    : err;
}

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
    } else {
      // A4：无 token 时**显式删除** Authorization。
      // axios.create() 会把 axios.defaults.headers.common 快照进实例 defaults，
      // 而 stores/auth.ts 会往那个全局默认值写 Authorization ⇒ 实例可能继承到
      // 陈旧 token ⇒ 未登录请求也带 token ⇒ 401 被误判成「会话过期」。
      applyAuthorizationHeader(config.headers, null);
    }
    // API 请求使用各页面自己的局部 loading，避免后台刷新阻塞整个应用。
    userStore.updateLastActiveTime();
    return config;
  };

  const onRequestError = (err: unknown): Promise<never> => {
    const appStore = useAppStore();
    updateGlobalLoading(appStore, -1);
    log.error(`${context}请求错误:`, errorForLog(err));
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
      // A4：区分「本来就没登录（请求没带 token）」与「会话确实过期（带了 token）」。
      // 前者不提示、不清 token、不跳转。
      const decision = decideUnauthorized401({
        requestHadToken: requestCarriedToken(
          (err as { config?: { headers?: unknown } }).config,
        ),
      });

      if (decision === "not_authenticated") {
        // A4：打标记，让下游 showFriendlyError 不再渲染成「登录状态已过期」。
        return Promise.reject(markUnauthenticatedError(err));
      }

      if (!isLoggingOut && !authErrorShown) {
        authErrorShown = true;
        isLoggingOut = true;
        // 过期提示走登录页常驻横幅（不再用 5 秒消失的 toast）
        markSessionExpired();
        log.error("[AUTH_EXPIRED] 会话已过期，跳转登录页", {
          url: (err as { config?: { url?: string } }).config?.url,
        });
        // 被动清 token 不弹「已退出登录」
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
      // 会话确实过期：打标记，下游不再重复弹过期 toast（横幅已承载）。
      return Promise.reject(markSessionExpiredError(err));
    }

    // 可选静默：调用方显式传 { silent: true } 时**不弹全局错误提示**。
    // 用于「端点可能尚未部署」的探测型请求（如 /ai/config-readiness）——
    // 这类请求失败已由调用方在自己的 UI 上给出如实说明，再叠一层全局 Toast 就是噪声。
    // ⛔ 只跳过提示，错误照常 reject，调用方仍能感知失败（不掩盖错误）。
    if ((err as { config?: { silent?: boolean } })?.config?.silent === true) {
      log.error(`${context}响应错误（静默）:`, errorForLog(err));
      return Promise.reject(err);
    }

    showFriendlyError(err as Error, { context, showActions: true });
    log.error(`${context}响应错误:`, errorForLog(err));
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
