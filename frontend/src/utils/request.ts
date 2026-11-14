import axios, { InternalAxiosRequestConfig } from "axios";
import { ElMessage } from "element-plus";
import { useUserStore } from "@/stores/user";
import { useAppStore } from "@/stores/app";
import router from "@/router";
import { showFriendlyError } from "@/utils/error-handler";
import { buildLoginRedirectQuery } from "@/utils/navigation";

// 全局认证状态管理
let isLoggingOut = false;
let authErrorShown = false;

// 扩展 axios config 类型，添加 showLoading
interface CustomAxiosConfig extends InternalAxiosRequestConfig {
  showLoading?: boolean;
}

// 创建axios实例
// 注意：baseURL 约定为含 /api/v1 前缀（与 @/api/client.ts 保持一致），
// 各业务模块的 url 一律使用 /api/v1 之下的相对路径（如 /recommendations/trending）。
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

// 请求拦截器
service.interceptors.request.use(
  (config: CustomAxiosConfig) => {
    const userStore = useUserStore();
    const appStore = useAppStore();

    // 添加token
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`;
    }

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
      if (!isLoggingOut && !authErrorShown) {
        authErrorShown = true;
        isLoggingOut = true;

        showFriendlyError(error, {
          context: "请求",
          showActions: false,
        });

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
      return Promise.reject(error);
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
export default function request(config: CustomAxiosConfig) {
  return service(config);
}

// 同时导出service实例
export { service };
