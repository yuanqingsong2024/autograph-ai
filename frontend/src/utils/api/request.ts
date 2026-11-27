import axios from "axios";
import { ElMessage } from "element-plus";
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

// 全局认证状态管理
let isLoggingOut = false;
let authErrorShown = false;

// 创建axios实例
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

// 请求拦截器
service.interceptors.request.use(
  (config) => {
    const userStore = useUserStore();
    const appStore = useAppStore();

    // 添加token
    // A4：显式写/删 Authorization（原因见 utils/request.ts 同处注释：
    // axios.create() 会快照 axios.defaults.headers.common，可能继承到陈旧 token）。
    applyAuthorizationHeader(config.headers, userStore.token);

    // API 请求使用页面级 loading，不阻塞整个应用。

    // 更新用户最后活跃时间
    userStore.updateLastActiveTime();

    return config;
  },
  (error) => {
    const appStore = useAppStore();
    appStore.setGlobalLoading(false);
    return Promise.reject(error);
  },
);

// 响应拦截器
service.interceptors.response.use(
  (response) => {
    const appStore = useAppStore();
    appStore.setGlobalLoading(false);

    const { data } = response;

    // 检查响应状态 - 支持两种格式：success 字段或 code 字段
    // success === false 表示失败
    // code !== 200 表示失败
    if (
      data.success === false ||
      (data.code !== undefined && data.code !== 200)
    ) {
      ElMessage.error(data.message || "请求失败");
      return Promise.reject(new Error(data.message || "请求失败"));
    }

    // 统一返回格式：如果有 code 字段，转换为 success 格式
    if (data.code !== undefined) {
      return {
        success: data.code === 200,
        message: data.message,
        data: data.data,
      };
    }

    return data;
  },
  (error) => {
    const appStore = useAppStore();
    const userStore = useUserStore();
    appStore.setGlobalLoading(false);

    // 处理401认证失败
    if (error.response?.status === 401) {
      // A4：只有**请求本身带了 token** 才是「会话过期」；没带 token 属于「本来就没登录」，
      // 不提示、不清 token、不跳转。
      const decision = decideUnauthorized401({
        requestHadToken: requestCarriedToken(error.config),
      });

      if (decision === "not_authenticated") {
        // A4：打标记，让下游 showFriendlyError 不再渲染成「登录状态已过期」。
        return Promise.reject(markUnauthenticatedError(error));
      }

      if (!isLoggingOut && !authErrorShown) {
        authErrorShown = true;
        isLoggingOut = true;

        // 过期提示走登录页常驻横幅（不再用 5 秒消失的 toast）
        markSessionExpired();
        console.error("[AUTH_EXPIRED]", {
          url: error.config?.url,
          message: "登录状态已过期，请重新登录",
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
      return Promise.reject(markSessionExpiredError(error));
    }

    // 使用友好的错误处理
    showFriendlyError(error, {
      context: "请求",
      showActions: true,
    });

    return Promise.reject(error);
  },
);

// 导出request函数，支持对象配置方式
export default function request(config: unknown) {
  return service(config as unknown as Parameters<typeof service>[0]);
}

// 同时导出service实例
export { service };
