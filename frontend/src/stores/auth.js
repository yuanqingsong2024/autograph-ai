import { defineStore } from "pinia";
import { ref, computed } from "vue";
import axios from "axios";
import { ElMessage } from "element-plus";
import { apiConfig } from "@/config/api";

export const useAuthStore = defineStore("auth", () => {
  // 状态
  const user = ref(null);
  const token = ref(localStorage.getItem("auth_token") || null);
  const loading = ref(false);

  // 计算属性
  const isAuthenticated = computed(() => {
    return !!token.value && !!user.value;
  });

  const userAvatar = computed(() => {
    return user.value?.avatar || "/default-avatar.png";
  });

  const userName = computed(() => {
    return user.value?.name || "未知用户";
  });

  const userEmail = computed(() => {
    return user.value?.email || "";
  });

  // 设置axios默认headers
  const setAuthHeader = (authToken) => {
    if (authToken) {
      axios.defaults.headers.common["Authorization"] = `Bearer ${authToken}`;
    } else {
      delete axios.defaults.headers.common["Authorization"];
    }
  };

  // 初始化认证状态
  const initAuth = async () => {
    if (token.value) {
      setAuthHeader(token.value);
      await getCurrentUser();
    }
  };

  // 获取当前用户信息
  const getCurrentUser = async () => {
    try {
      loading.value = true;
      const response = await axios.get(
        `${apiConfig.user.getUserInfo}?token=${token.value}`,
      );
      user.value = response.data;
    } catch (error) {
      console.error("获取用户信息失败:", error);
      // 如果token无效，清除认证状态
      if (error.response?.status === 401) {
        logout();
      }
    } finally {
      loading.value = false;
    }
  };

  // 验证token
  const verifyToken = async (authToken) => {
    try {
      // 修改请求格式，直接发送token作为请求参数
      const response = await axios.post(
        `${apiConfig.auth.verifyToken}?token=${authToken}`,
      );
      return response.data.valid;
    } catch (error) {
      console.error("Token验证失败:", error);
      return false;
    }
  };

  // 设置认证信息
  const setAuth = async (authToken) => {
    try {
      // 验证token
      const isValid = await verifyToken(authToken);
      if (!isValid) {
        throw new Error("无效的认证令牌");
      }

      // 保存token
      token.value = authToken;
      localStorage.setItem("auth_token", authToken);
      setAuthHeader(authToken);

      // 获取用户信息
      await getCurrentUser();

      // ElMessage.success('登录成功！') // 移除重复的成功提示，让调用方处理
      return true;
    } catch (error) {
      console.error("设置认证信息失败:", error);
      // ElMessage.error('登录失败: ' + (error.message || '未知错误')) // 移除重复的错误提示，让调用方处理
      return false;
    }
  };

  // 登出
  const logout = () => {
    user.value = null;
    token.value = null;
    localStorage.removeItem("auth_token");
    setAuthHeader(null);
    ElMessage.success("已退出登录");
  };

  // GitHub登录
  const loginWithGitHub = async () => {
    try {
      loading.value = true;

      // 获取GitHub授权URL
      const response = await axios.get(apiConfig.auth.github.login);
      const { auth_url } = response.data;

      // 打开新窗口进行OAuth授权
      const popup = window.open(
        auth_url,
        "github-oauth",
        "width=600,height=700,scrollbars=yes,resizable=yes",
      );

      // 监听授权完成
      return new Promise((resolve, reject) => {
        const checkClosed = setInterval(() => {
          // 添加null检查，避免访问null对象的closed属性
          if (!popup || popup.closed) {
            clearInterval(checkClosed);
            loading.value = false;

            // 检查URL参数中是否有token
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

  // Google登录
  const loginWithGoogle = async () => {
    try {
      loading.value = true;

      // 获取Google授权URL
      const response = await axios.get(apiConfig.auth.google.login);
      const { auth_url } = response.data;

      // 打开新窗口进行OAuth授权
      const popup = window.open(
        auth_url,
        "google-oauth",
        "width=600,height=700,scrollbars=yes,resizable=yes",
      );

      // 监听授权完成
      return new Promise((resolve, reject) => {
        const checkClosed = setInterval(() => {
          // 添加null检查，避免访问null对象的closed属性
          if (!popup || popup.closed) {
            clearInterval(checkClosed);
            loading.value = false;

            // 检查URL参数中是否有token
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

  // 刷新用户信息
  const refreshUser = async () => {
    if (token.value) {
      await getCurrentUser();
    }
  };

  return {
    // 状态
    user,
    token,
    loading,

    // 计算属性
    isAuthenticated,
    userAvatar,
    userName,
    userEmail,

    // 方法
    initAuth,
    getCurrentUser,
    verifyToken,
    setAuth,
    logout,
    loginWithGitHub,
    loginWithGoogle,
    refreshUser,
  };
});
