import { defineStore } from "pinia";
import { ref, computed, nextTick } from "vue";
import Cookies from "js-cookie";
import { ElMessage } from "element-plus";
import axios, { type AxiosError } from "axios";
import { apiConfig } from "@/config/api";
import { createLogger } from "@/utils/logger";
import { resolveLoginErrorMessage } from "@/utils/auth-feedback";
import { markSessionExpired } from "@/utils/auth-expiry";
const log = createLogger("user");

// ==================== 类型定义 ====================

/** 用户角色 */
type UserRole = "admin" | "user" | string;

/** 用户信息 */
interface UserInfo {
  id: string | number | null;
  username: string;
  email: string;
  avatar: string;
  role: UserRole;
  permissions: string[];
  [key: string]: unknown;
}

/** 登录凭据 */
interface LoginCredentials {
  username: string;
  password: string;
  rememberMe?: boolean;
  [key: string]: unknown;
}

/** 注册凭据 */
interface RegisterCredentials {
  username: string;
  email: string;
  password: string;
  confirmPassword: string;
  [key: string]: unknown;
}

/** 修改密码数据 */
interface PasswordData {
  currentPassword: string;
  newPassword: string;
  [key: string]: unknown;
}

/** 登出选项 */
interface LogoutOptions {
  /** 是否弹「已退出登录」提示（仅用户主动登出时为 true） */
  notify?: boolean;
}

/** 操作结果 */
interface OperationResult<T = unknown> {
  success: boolean;
  message?: string;
  error?: string;
  data?: T;
  [key: string]: unknown;
}

/** 带 HTTP 响应的错误（axios 错误形状） */
interface HttpError {
  response?: {
    data?: { detail?: string; message?: string; success?: boolean };
    status?: number;
  };
  request?: unknown;
  message: string;
}

export const useUserStore = defineStore("user", () => {
  // 状态
  const token = ref(Cookies.get("token") || "");

  // 尝试从localStorage恢复用户信息（需要先有token才能确定用户ID）
  let savedUserInfo: Partial<UserInfo> = {};
  if (token.value) {
    try {
      // 先尝试解析token获取用户ID（简单解析，不验证签名）
      const tokenParts = token.value.split(".");
      if (tokenParts.length === 3) {
        const payload = JSON.parse(atob(tokenParts[1])) as { sub?: string };
        const userId = payload.sub;

        if (userId) {
          const userKey = `userInfo_${userId}`;
          const saved = localStorage.getItem(userKey);
          if (saved) {
            savedUserInfo = JSON.parse(saved) as Partial<UserInfo>;
          }
        }
      }
    } catch (error) {
      log.error("解析token或恢复用户信息失败:", error);
    }
  }

  const userInfo = ref<UserInfo>({
    id: savedUserInfo.id || null,
    username: savedUserInfo.username || "",
    email: savedUserInfo.email || "",
    avatar: savedUserInfo.avatar || "",
    role: savedUserInfo.role || "user",
    permissions: savedUserInfo.permissions || [],
  });

  const loginTime = ref(Cookies.get("loginTime") || "");
  const lastActiveTime = ref(Date.now());

  // 初始化时如果有token，尝试恢复用户状态
  const initializeUser = async (): Promise<OperationResult> => {
    if (token.value) {
      const result = await checkUserStatus();
      return result;
    } else {
      return { success: false, message: "没有token" };
    }
  };

  // 同步检查用户状态（不调用API，仅基于本地数据）
  const checkUserStatusSync = (): boolean => {
    // 修复：如果有token，认为已登录（不强制要求userInfo.id）
    // 因为登录成功后token会立即设置，但userInfo可能有延迟
    const hasValidToken = !!token.value;

    // 如果有token就认为已登录，userInfo可以后续异步获取
    return hasValidToken;
  };

  // 计算属性
  const isLoggedIn = computed(() => !!token.value);
  const isAdmin = computed(() => userInfo.value.role === "admin");
  const hasPermission = computed(() => (permission: string): boolean => {
    return userInfo.value.permissions.includes(permission);
  });

  // 方法
  const setToken = (newToken: string): void => {
    token.value = newToken;
    if (newToken) {
      Cookies.set("token", newToken, { expires: 7 }); // 7天过期
    } else {
      Cookies.remove("token");
    }
  };

  const setUserInfo = (info: Partial<UserInfo>): void => {
    userInfo.value = { ...userInfo.value, ...info };

    // 同时保存到localStorage作为备份，使用用户ID作为键的一部分
    if (info && info.id) {
      const userKey = `userInfo_${info.id}`;
      localStorage.setItem(userKey, JSON.stringify(userInfo.value));

      // 清除其他用户的数据
      clearOtherUsersData(info.id);
    }
  };

  // 清除其他用户的localStorage数据
  const clearOtherUsersData = (currentUserId: string | number): void => {
    try {
      const keysToRemove: string[] = [];
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (
          key &&
          key.startsWith("userInfo_") &&
          key !== `userInfo_${currentUserId}`
        ) {
          keysToRemove.push(key);
        }
        if (
          key &&
          key.startsWith("userData_") &&
          key !== `userData_${currentUserId}`
        ) {
          keysToRemove.push(key);
        }
      }

      keysToRemove.forEach((key) => {
        localStorage.removeItem(key);
      });
    } catch (error) {
      log.error("清除其他用户数据失败:", error);
    }
  };

  // 获取用户专属的localStorage键
  const getUserStorageKey = (
    key: string,
    userId: string | number | null = null,
  ): string => {
    const id = userId || userInfo.value?.id;
    return id ? `${key}_${id}` : key;
  };

  // 保存用户专属数据到localStorage
  const saveUserData = (key: string, data: unknown): boolean => {
    if (!userInfo.value?.id) return false;

    try {
      const userKey = getUserStorageKey(key, userInfo.value.id);
      localStorage.setItem(userKey, JSON.stringify(data));
      return true;
    } catch (error) {
      log.error("保存用户数据失败:", error);
      return false;
    }
  };

  // 获取用户专属数据
  const getUserData = (key: string): unknown => {
    if (!userInfo.value?.id) return null;

    try {
      const userKey = getUserStorageKey(key, userInfo.value.id);
      const data = localStorage.getItem(userKey);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      log.error("获取用户数据失败:", error);
      return null;
    }
  };

  // 清除用户专属数据
  const clearUserData = (key: string | null = null): void => {
    if (!userInfo.value?.id) return;

    try {
      if (key) {
        // 清除指定键的数据
        const userKey = getUserStorageKey(key, userInfo.value.id);
        localStorage.removeItem(userKey);
      } else {
        // 清除当前用户的所有数据
        const userId = userInfo.value.id;
        const keysToRemove: string[] = [];

        for (let i = 0; i < localStorage.length; i++) {
          const storageKey = localStorage.key(i);
          if (storageKey && storageKey.endsWith(`_${userId}`)) {
            keysToRemove.push(storageKey);
          }
        }

        keysToRemove.forEach((storageKey) => {
          localStorage.removeItem(storageKey);
        });
      }
    } catch (error) {
      log.error("清除用户数据失败:", error);
    }
  };

  const setLoginTime = (time: string): void => {
    loginTime.value = time;
    Cookies.set("loginTime", time, { expires: 7 });
  };

  const updateLastActiveTime = (): void => {
    lastActiveTime.value = Date.now();
  };

  // 登录
  const login = async (credentials: LoginCredentials): Promise<OperationResult> => {
    try {
      // 调用后端登录API
      const response = await axios.post(apiConfig.auth.login, {
        username: credentials.username,
        password: credentials.password,
        remember_me: credentials.rememberMe || false,
      });

      const { access_token, user } = response.data as {
        access_token: string;
        user?: UserInfo;
      };

      // 先保存token，再保存用户信息
      setToken(access_token);

      // 确保用户信息包含必要字段
      if (user && user.id) {
        setUserInfo(user);
      } else {
        throw new Error("用户信息格式错误");
      }

      setLoginTime(new Date().toISOString());
      updateLastActiveTime();

      return { success: true, data: response.data };
    } catch (error) {
      log.error("登录失败:", error);
      const err = error as HttpError;

      // 登录失败时清除可能的部分状态
      setToken("");
      setUserInfo({
        id: null,
        username: "",
        email: "",
        avatar: "",
        role: "user",
        permissions: [],
      });

      // 处理不同类型的错误
      // 401 一律用通用文案「用户名或密码错误」，不区分「账号不存在」与「密码错误」
      // （后端两者返回同一句；前端再按 detail/message 细分会引入账号枚举风险）。
      const errorMessage = resolveLoginErrorMessage(err as HttpError);

      // 抛出错误让调用方处理
      throw new Error(errorMessage);
    }
  };

  // 注册
  const register = async (
    credentials: RegisterCredentials,
  ): Promise<OperationResult> => {
    try {
      const response = await axios.post(apiConfig.auth.register, {
        username: credentials.username,
        email: credentials.email,
        password: credentials.password,
        confirm_password: credentials.confirmPassword,
      });

      return { success: true, data: response.data };
    } catch (error) {
      log.error("注册失败:", error);
      const err = error as HttpError;
      const errorMessage =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        err.message ||
        "注册失败，请重试";
      throw new Error(errorMessage);
    }
  };

  // 登出
  /**
   * @param options.notify 是否弹「已退出登录」。
   *   默认 **false** —— 只有用户**主动**点「退出登录」才提示（Navbar 传 notify:true）。
   *   被动清 token（401 拦截器判定会话过期后清理）不弹，
   *   否则未登录/会话过期场景会凭空出现「已退出登录」（A4）。
   */
  const logout = async (options: LogoutOptions = {}): Promise<OperationResult> => {
    const { notify = false } = options;
    try {
      // 这里可以调用登出API
      // await api.logout()

      // 清除当前用户的所有数据
      if (userInfo.value?.id) {
        clearUserData(); // 清除当前用户的所有localStorage数据
      }

      // 清除本地数据
      setToken("");
      setUserInfo({
        id: null,
        username: "",
        email: "",
        avatar: "",
        role: "user",
        permissions: [],
      });

      Cookies.remove("loginTime");

      if (notify) ElMessage.success("已退出登录");
      return { success: true };
    } catch (error) {
      const err = error as HttpError;
      log.error("登出失败:", error);
      // 即使API调用失败，也要清除本地数据
      if (userInfo.value?.id) {
        clearUserData();
      }
      setToken("");
      setUserInfo({
        id: null,
        username: "",
        email: "",
        avatar: "",
        role: "user",
        permissions: [],
      });
      return { success: false, error: err.message };
    }
  };

  // 检查用户状态
  const checkUserStatus = async (): Promise<OperationResult> => {
    if (!token.value) {
      return { success: false, message: "未登录" };
    }

    try {
      // 调用后端验证token的API
      const response = await axios.get(apiConfig.auth.verifyToken, {
        headers: {
          Authorization: `Bearer ${token.value}`,
        },
      });

      const data = (response.data?.data || response.data) as { user?: UserInfo };

      // Token有效，更新用户信息和最后活跃时间
      if (data.user) {
        setUserInfo(data.user);
      }
      updateLastActiveTime();
      return { success: true, message: "用户状态正常" };
    } catch (error) {
      const err = error as HttpError;
      log.error("检查用户状态失败:", error);

      // 如果token无效或过期，清除登录状态
      if (
        err.response &&
        (err.response.status === 401 || err.response.status === 403)
      ) {
        // A4：这是**确实带着 token 去验证、结果被拒** ⇒ 会话真的过期/失效。
        // 标记过期提示（登录页常驻横幅消费），但**不弹**「已退出登录」
        //（被动清理不是用户主动登出）。
        markSessionExpired();
        await logout();
        return { success: false, message: "Token已过期或无效" };
      }

      // 其他错误，暂时保持登录状态
      return { success: false, error: err.message };
    }
  };

  // 更新用户信息
  const updateUserInfo = async (
    newInfo: Partial<UserInfo>,
  ): Promise<OperationResult> => {
    try {
      // 这里应该调用更新用户信息的API
      // const response = await api.updateUserInfo(newInfo)

      // 模拟更新成功
      setUserInfo(newInfo);
      ElMessage.success("用户信息更新成功");
      return { success: true, data: userInfo.value };
    } catch (error) {
      const err = error as HttpError;
      log.error("更新用户信息失败:", error);
      ElMessage.error("更新用户信息失败");
      return { success: false, error: err.message };
    }
  };

  // 修改密码
  const changePassword = async (
    passwordData: PasswordData,
  ): Promise<OperationResult> => {
    try {
      // 调用修改密码的API
      const response = await axios.post(
        `${apiConfig.baseURL}/auth/change-password`,
        {
          current_password: passwordData.currentPassword,
          new_password: passwordData.newPassword,
        },
        {
          headers: {
            Authorization: `Bearer ${token.value}`,
          },
        },
      );

      const data = response.data as { success?: boolean; message?: string };
      if (data && data.success) {
        ElMessage.success("密码修改成功");
        return { success: true };
      } else {
        throw new Error(data?.message || "修改密码失败");
      }
    } catch (error) {
      const err = error as HttpError;
      log.error("修改密码失败:", error);
      const errorMsg =
        err.response?.data?.detail || err.message || "修改密码失败";
      ElMessage.error(errorMsg);
      return { success: false, error: errorMsg };
    }
  };

  // 重置用户状态
  const resetUser = (): void => {
    setToken("");
    setUserInfo({
      id: null,
      username: "",
      email: "",
      avatar: "",
      role: "user",
      permissions: [],
    });
    Cookies.remove("loginTime");
    lastActiveTime.value = Date.now();
  };

  // 获取用户统计信息
  const getUserStats = async (): Promise<OperationResult> => {
    try {
      // 这里应该调用获取用户统计的API
      // const response = await api.getUserStats()

      // 模拟统计数据
      const mockStats = {
        totalCollectedData: 156,
        totalGeneratedContent: 89,
        totalPublishedContent: 67,
        successRate: 85.2,
        lastLoginTime: loginTime.value,
        accountAge: "30天",
      };

      return { success: true, data: mockStats };
    } catch (error) {
      const err = error as HttpError;
      log.error("获取用户统计失败:", error);
      return { success: false, error: err.message };
    }
  };

  return {
    // 状态
    token,
    userInfo,
    loginTime,
    lastActiveTime,

    // 计算属性
    isLoggedIn,
    isAdmin,
    hasPermission,

    // 方法
    setToken,
    setUserInfo,
    setLoginTime,
    updateLastActiveTime,
    login,
    register,
    logout,
    checkUserStatus,
    checkUserStatusSync,
    updateUserInfo,
    changePassword,
    resetUser,
    getUserStats,
    initializeUser,

    // 用户数据管理方法
    saveUserData,
    getUserData,
    clearUserData,
    clearOtherUsersData,
  };
});
