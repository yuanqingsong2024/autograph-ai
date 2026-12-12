import axios, { InternalAxiosRequestConfig } from "axios";
import { ElMessage } from "element-plus";
import { useUserStore } from "@/stores/user";
import { useAppStore } from "@/stores/app";
import router from "@/router";
import { showFriendlyError, getNoticeEpoch } from "@/utils/error-handler";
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

// 扩展 axios config 类型，添加 showLoading 与会话世代戳
interface CustomAxiosConfig extends InternalAxiosRequestConfig {
  showLoading?: boolean;
  /**
   * A-S4：发起请求时所在的「提示会话世代」。
   *
   * 缺陷现场：登录时仪表盘仍弹出上个会话的旧 Toast（约 15 秒后消失）。
   * 根因是响应拦截器对**每个**非 401 错误都 showFriendlyError，而旧会话发起的
   * 请求往往在登录完成后才失败返回 ⇒ 迟到的错误被渲染到新会话的页面上。
   * 只在「显示时」关闭已有提示挡不住这种情况（错误是**之后**才产生的），
   * 所以把发起时的世代记在 config 上，返回时若世代已变则整条提示都不再渲染。
   */
  noticeEpoch?: number;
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
    // A4：**显式写/删** Authorization，而不是「有 token 才设」。
    // axios.create() 会把 axios.defaults.headers.common 快照进实例 defaults，
    // 而 stores/auth.ts 会往这个全局默认值写 Authorization ⇒ 实例可能继承到一个
    // 陈旧 token ⇒ 未登录请求也带 token ⇒ 401 被误判成「会话过期」。
    // 显式删除把这条污染路径关死。
    applyAuthorizationHeader(config.headers, userStore.token);

    // A-S4：记下**发起时**的提示会话世代。响应回来时若世代已变（期间发生了
    // 登录/登出/换号），说明这条请求属于旧会话 ⇒ 其错误不得弹给新会话的用户。
    config.noticeEpoch = getNoticeEpoch();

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
      // A-S4：旧会话的业务失败同样不弹给新会话（与下方 error 分支同一判据）。
      const requestedEpoch = (response.config as CustomAxiosConfig | undefined)?.noticeEpoch;
      const isCurrentSession =
        requestedEpoch === undefined || requestedEpoch === getNoticeEpoch();
      if (isCurrentSession) {
        ElMessage.error(data.message || "请求失败");
      }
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
      // A4：区分「本来就没登录（请求没带 token）」与「会话确实过期（带了 token）」。
      // 前者不算过期 —— 不提示、不清 token、不跳转（否则未登录访客打开登录页
      // 会看到「登录状态已过期 / 已退出登录」两条假提示）。
      const decision = decideUnauthorized401({
        requestHadToken: requestCarriedToken(error.config),
      });

      if (decision === "not_authenticated") {
        // A4：**本来就没登录**。给错误打标记，让下游 catch 里的 showFriendlyError
        // 不要再把它渲染成「您的登录状态已过期」—— 那正是 A4 现场那句假提示。
        return Promise.reject(markUnauthenticatedError(error));
      }

      if (!isLoggingOut && !authErrorShown) {
        authErrorShown = true;
        isLoggingOut = true;

        // 过期提示改为**登录页常驻横幅**（登录页挂载时消费），不再用 5 秒消失的 toast。
        markSessionExpired();
        console.error("[AUTH_EXPIRED]", {
          url: error.config?.url,
          message: "登录状态已过期，请重新登录",
        });

        // 被动清 token（401 清理）不弹「已退出登录」，该提示只属于用户主动登出。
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
      // 会话确实过期：打标记，下游 showFriendlyError 据此**不再**重复弹过期 toast
      //（提示已由登录页常驻横幅承载）。
      return Promise.reject(markSessionExpiredError(error));
    }

    // 使用友好的错误处理
    // A-S4：旧会话发起、新会话才回来的错误**不弹**——这正是「登录时仪表盘
    // 仍弹出上个会话的旧 Toast」的现场（错误由旧会话的请求在登录后产生）。
    // 只在世代未变（请求属于当前会话）时才渲染提示。
    const requestedEpoch = (error.config as CustomAxiosConfig | undefined)?.noticeEpoch;
    if (requestedEpoch !== undefined && requestedEpoch !== getNoticeEpoch()) {
      return Promise.reject(error);
    }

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
