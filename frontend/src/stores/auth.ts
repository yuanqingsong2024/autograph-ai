import { defineStore } from "pinia";
import { ref, computed } from "vue";
import axios, { type AxiosError } from "axios";
import { ElMessage } from "element-plus";
import { apiConfig } from "@/config/api";
import { createLogger } from "@/utils/logger";
import Cookies from "js-cookie";
import { useUserStore } from "@/stores/user";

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

    const logout = (): void => {
        user.value = null;
        token.value = null;
        localStorage.removeItem("auth_token");
        setAuthHeader(null);
        ElMessage.success("已退出登录");
    };

    // OAuth 登录通用逻辑
    const _oauthLogin = async (
        provider: string,
        loginUrl: string,
    ): Promise<boolean> => {
        try {
            loading.value = true;
            const response = await axios.get(loginUrl);
            const { auth_url } = response.data;

            const popup = window.open(
                auth_url,
                `${provider}-oauth`,
                "width=600,height=700,scrollbars=yes,resizable=yes",
            );

            return new Promise((resolve, reject) => {
                const checkClosed = setInterval(() => {
                    if (!popup || popup.closed) {
                        clearInterval(checkClosed);
                        loading.value = false;

                        const urlParams = new URLSearchParams(window.location.search);
                        const authToken = urlParams.get("token");

                        if (authToken) {
                            setAuth(authToken).then(resolve).catch(reject);
                        } else {
                            reject(new Error("未获取到认证令牌"));
                        }
                    }
                }, 1000);
            });
        } catch (error) {
            loading.value = false;
            throw error;
        }
    };

    const loginWithGitHub = (): Promise<boolean> =>
        _oauthLogin("github", apiConfig.auth.github.login);

    const loginWithGoogle = (): Promise<boolean> =>
        _oauthLogin("google", apiConfig.auth.google.login);

    const refreshUser = async (): Promise<void> => {
        if (token.value) {
            await getCurrentUser();
        }
    };

    return {
        user, token, loading,
        isAuthenticated, userAvatar, userName, userEmail,
        initAuth, getCurrentUser, verifyToken, setAuth,
        logout, loginWithGitHub, loginWithGoogle, refreshUser,
    };
});
