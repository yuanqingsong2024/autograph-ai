import { defineStore } from "pinia";
import { ref, computed } from "vue";
import axios, { type AxiosError } from "axios";
import { ElMessage } from "element-plus";
import { apiConfig } from "@/config/api";
import { createLogger } from "@/utils/logger";
import Cookies from "js-cookie";
import { useUserStore } from "@/stores/user";
import { markSessionExpired } from "@/utils/auth-expiry";

const log = createLogger("auth");

// ==================== 类型定义 ====================

interface UserInfo {
    id: number;
    name: string;
    email: string;
    avatar?: string;
    role?: string;
    [key: string]: unknown;
}

// ==================== Store 定义 ====================

export const useAuthStore = defineStore("auth", () => {
    const user = ref<UserInfo | null>(null);
    const userStore = useUserStore();
    const token = ref<string | null>(Cookies.get("token") || localStorage.getItem("auth_token") || null);
    const loading = ref(false);

    // 计算属性
    const isAuthenticated = computed(() => !!token.value && !!user.value);
    const userAvatar = computed(() => user.value?.avatar || "/default-avatar.png");
    const userName = computed(() => user.value?.name || "未知用户");
    const userEmail = computed(() => user.value?.email || "");

    // 设置 axios 默认 headers
    const setAuthHeader = (authToken: string | null): void => {
        if (authToken) {
            axios.defaults.headers.common["Authorization"] = `Bearer ${authToken}`;
        } else {
            delete axios.defaults.headers.common["Authorization"];
        }
    };

    const initAuth = async (): Promise<void> => {
        if (token.value) {
            setAuthHeader(token.value);
            await getCurrentUser();
        }
    };

    const getCurrentUser = async (): Promise<void> => {
        try {
            loading.value = true;
            const response = await axios.get(apiConfig.user.getUserInfo, {
                headers: { Authorization: `Bearer ${token.value}` },
            });
            user.value = response.data?.data || response.data;
            if (token.value) {
                userStore.setToken(token.value);
                userStore.setUserInfo(user.value as UserInfo);
            }
        } catch (error) {
            log.error("获取用户信息失败:", error);
            if ((error as AxiosError).response?.status === 401) {
                // A4：带着 token 去取用户信息被拒 ⇒ 会话确实过期。
                // 标记过期提示（登录页常驻横幅消费），被动清理不弹「已退出登录」。
                markSessionExpired();
                logout();
            }
        } finally {
            loading.value = false;
        }
    };

    const verifyToken = async (authToken: string): Promise<boolean> => {
        try {
            const response = await axios.post(apiConfig.auth.verifyToken, { token: authToken });
            return Boolean(response.data?.data?.valid ?? response.data?.valid);
        } catch (error) {
            log.error("Token验证失败:", error);
            return false;
        }
    };

    const setAuth = async (authToken: string): Promise<boolean> => {
        try {
            const isValid = await verifyToken(authToken);
            if (!isValid) {
                throw new Error("无效的认证令牌");
            }

            token.value = authToken;
            localStorage.setItem("auth_token", authToken);
            Cookies.set("token", authToken, { expires: 7 });
            userStore.setToken(authToken);
            setAuthHeader(authToken);
            await getCurrentUser();
            return true;
        } catch (error) {
            log.error("设置认证信息失败:", error);
            return false;
        }
    };

    /**
     * 登出（清本地认证状态）。
     *
     * A4：本方法**默认不弹**「已退出登录」—— 它唯一被调用的地方是
     * `getCurrentUser()` 收到 401 后的**被动**清理（见下）。被动清理不是用户
     * 主动登出，弹「已退出登录」会让用户在会话过期时看到一句自相矛盾的提示。
     * 主动登出的提示在 `stores/user.ts` 的 `logout({ notify: true })`（Navbar 调用）。
     *
     * 同时必须清掉 **userStore** 的 token：`getCurrentUser()` 用的是裸 axios
     * （不走 api/client.ts 的拦截器），所以这条路径不会经过拦截器的清理逻辑。
     * 若只清本 store 的 token，用户 store 里仍留着一个失效 token ⇒
     * 之后所有业务请求都会带上它并 401，且前端会（正确地）判定为「会话过期」
     * 并反复弹过期提示 —— 用户已经登录成功了却一直被说「已过期」。
     */
    const logout = (options: { notify?: boolean } = {}): void => {
        user.value = null;
        token.value = null;
        localStorage.removeItem("auth_token");
        setAuthHeader(null);
        // 同步清理 user store 的认证状态（token + 用户信息 + cookie）
        userStore.setToken("");
        userStore.setUserInfo({
            id: null,
            username: "",
            email: "",
            avatar: "",
            role: "user",
            permissions: [],
        });
        if (options.notify) ElMessage.success("已退出登录");
    };

    const refreshUser = async (): Promise<void> => {
        if (token.value) {
            await getCurrentUser();
        }
    };

    return {
        user, token, loading,
        isAuthenticated, userAvatar, userName, userEmail,
        initAuth, getCurrentUser, verifyToken, setAuth,
        logout, refreshUser,
    };
});
