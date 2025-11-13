import { defineStore } from "pinia";
import { ref, computed, nextTick } from "vue";
import Cookies from "js-cookie";
import { ElMessage } from "element-plus";
import axios from "axios";
import { apiConfig } from "@/config/api";

export const useUserStore = defineStore("user", () => {
  // 状态
  const token = ref(Cookies.get("token") || "");

  // 尝试从localStorage恢复用户信息（需要先有token才能确定用户ID）
  let savedUserInfo = {};
  if (token.value) {
    try {
      // 先尝试解析token获取用户ID（简单解析，不验证签名）
      const tokenParts = token.value.split(".");
      if (tokenParts.length === 3) {
        const payload = JSON.parse(atob(tokenParts[1]));
        const userId = payload.sub;

        if (userId) {
          const userKey = `userInfo_${userId}`;
          const saved = localStorage.getItem(userKey);
          if (saved) {
            savedUserInfo = JSON.parse(saved);
            console.log(
              `从localStorage恢复用户信息，键: ${userKey}`,
              savedUserInfo,
            );
          }
        }
      }
    } catch (error) {
      console.error("解析token或恢复用户信息失败:", error);
    }
  }

  const userInfo = ref({
    id: savedUserInfo.id || null,
    username: savedUserInfo.username || "",
    email: savedUserInfo.email || "",
    avatar: savedUserInfo.avatar || "",
    role: savedUserInfo.role || "user",
    permissions: savedUserInfo.permissions || [],
  });

  const loginTime = ref(Cookies.get("loginTime") || "");
  const lastActiveTime = ref(Date.now());

  console.log("用户store初始化:", {
    token: token.value,
    userInfo: userInfo.value,
    hasToken: !!token.value,
    hasUserInfo: !!(userInfo.value && userInfo.value.id),
  });

  // 初始化时如果有token，尝试恢复用户状态
  const initializeUser = async () => {
    console.log("initializeUser 开始执行, token:", token.value);
    if (token.value) {
      console.log("发现token，开始检查用户状态...");
      const result = await checkUserStatus();
      console.log("用户状态检查结果:", result);
      return result;
    } else {
      console.log("没有token，跳过用户状态检查");
      return { success: false, message: "没有token" };
    }
  };

  // 同步检查用户状态（不调用API，仅基于本地数据）
  const checkUserStatusSync = () => {
    console.log(
      "同步检查用户状态, token:",
      token.value,
      "userInfo:",
      userInfo.value,
    );
    // 修复：如果有token，认为已登录（不强制要求userInfo.id）
    // 因为登录成功后token会立即设置，但userInfo可能有延迟
    const hasValidToken = !!token.value;
    const hasUserInfo = !!(userInfo.value && userInfo.value.id);

    console.log("状态检查详情:", {
      hasValidToken,
      hasUserInfo,
      tokenValue: token.value,
      userInfoId: userInfo.value?.id,
    });

    // 如果有token就认为已登录，userInfo可以后续异步获取
    return hasValidToken;
  };

  // 在store创建后不立即初始化，而是在需要时才初始化
  console.log("用户store初始化完成");

  // 计算属性
  const isLoggedIn = computed(() => !!token.value);
  const isAdmin = computed(() => userInfo.value.role === "admin");
  const hasPermission = computed(() => (permission) => {
    return userInfo.value.permissions.includes(permission);
  });

  // 方法
  const setToken = (newToken) => {
    console.log("setToken 被调用，新token:", newToken);
    token.value = newToken;
    if (newToken) {
      Cookies.set("token", newToken, { expires: 7 }); // 7天过期
      console.log("token已保存到cookie");
    } else {
      Cookies.remove("token");
      console.log("token已从cookie中移除");
    }
    console.log("当前token状态:", token.value);
  };

  const setUserInfo = (info) => {
    console.log("setUserInfo 被调用，新用户信息:", info);
    userInfo.value = { ...userInfo.value, ...info };
    console.log("用户信息已更新:", userInfo.value);

    // 同时保存到localStorage作为备份，使用用户ID作为键的一部分
    if (info && info.id) {
      const userKey = `userInfo_${info.id}`;
      localStorage.setItem(userKey, JSON.stringify(userInfo.value));
      console.log(`用户信息已保存到localStorage，键: ${userKey}`);

      // 清除其他用户的数据
      clearOtherUsersData(info.id);
    }
  };

  // 清除其他用户的localStorage数据
  const clearOtherUsersData = (currentUserId) => {
    try {
      const keysToRemove = [];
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
        console.log(`已清除其他用户数据: ${key}`);
      });
    } catch (error) {
      console.error("清除其他用户数据失败:", error);
    }
  };

  // 获取用户专属的localStorage键
  const getUserStorageKey = (key, userId = null) => {
    const id = userId || userInfo.value?.id;
    return id ? `${key}_${id}` : key;
  };

  // 保存用户专属数据到localStorage
  const saveUserData = (key, data) => {
    if (!userInfo.value?.id) return false;

    try {
      const userKey = getUserStorageKey(key, userInfo.value.id);
      localStorage.setItem(userKey, JSON.stringify(data));
      console.log(`用户数据已保存: ${userKey}`);
      return true;
    } catch (error) {
      console.error("保存用户数据失败:", error);
      return false;
    }
  };

  // 获取用户专属数据
  const getUserData = (key) => {
    if (!userInfo.value?.id) return null;

    try {
      const userKey = getUserStorageKey(key, userInfo.value.id);
      const data = localStorage.getItem(userKey);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      console.error("获取用户数据失败:", error);
      return null;
    }
  };

  // 清除用户专属数据
  const clearUserData = (key = null) => {
    if (!userInfo.value?.id) return;

    try {
      if (key) {
        // 清除指定键的数据
        const userKey = getUserStorageKey(key, userInfo.value.id);
        localStorage.removeItem(userKey);
        console.log(`已清除用户数据: ${userKey}`);
      } else {
        // 清除当前用户的所有数据
        const userId = userInfo.value.id;
        const keysToRemove = [];

        for (let i = 0; i < localStorage.length; i++) {
          const storageKey = localStorage.key(i);
          if (storageKey && storageKey.endsWith(`_${userId}`)) {
            keysToRemove.push(storageKey);
          }
        }

        keysToRemove.forEach((storageKey) => {
          localStorage.removeItem(storageKey);
          console.log(`已清除用户数据: ${storageKey}`);
        });
      }
    } catch (error) {
      console.error("清除用户数据失败:", error);
    }
  };

  const setLoginTime = (time) => {
    loginTime.value = time;
    Cookies.set("loginTime", time, { expires: 7 });
  };

  const updateLastActiveTime = () => {
    lastActiveTime.value = Date.now();
  };

  // 登录
  const login = async (credentials) => {
    try {
      console.log("开始登录，凭据:", {
        username: credentials.username,
        rememberMe: credentials.rememberMe,
      });

      // 调用后端登录API
      const response = await axios.post(apiConfig.auth.login, {
        username: credentials.username,
        password: credentials.password,
        remember_me: credentials.rememberMe || false,
      });

      console.log("登录API响应:", response.data);

      const { access_token, user } = response.data;

      console.log("准备保存token和用户信息:", { access_token, user });

      // 先保存token，再保存用户信息
      setToken(access_token);

      // 确保用户信息包含必要字段
      if (user && user.id) {
        setUserInfo(user);
      } else {
        console.error("用户信息缺少必要字段:", user);
        throw new Error("用户信息格式错误");
      }

      setLoginTime(new Date().toISOString());
      updateLastActiveTime();

      // 验证登录状态
      const loginStatus = checkUserStatusSync();
      console.log("登录后状态验证:", {
        token: token.value,
        userInfo: userInfo.value,
        isLoggedIn: isLoggedIn.value,
        syncStatus: loginStatus,
      });

      // ElMessage.success('登录成功') // 移除重复的成功提示，让调用方处理
      return { success: true, data: response.data };
    } catch (error) {
      console.error("登录失败:", error);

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
      let errorMessage = "登录失败，请重试";
      if (error.response) {
        // 优先使用服务器返回的具体错误信息
        if (error.response.data?.detail) {
          errorMessage = error.response.data.detail;
        } else if (error.response.data?.message) {
          errorMessage = error.response.data.message;
        } else if (error.response.status === 401) {
          errorMessage = "用户名或密码错误";
        }
      } else if (error.request) {
        // 网络错误
        errorMessage = "网络连接失败，请检查网络设置";
      } else if (error.message) {
        errorMessage = error.message;
      }

      // 抛出错误让调用方处理
      throw new Error(errorMessage);
    }
  };

  // 登出
  const logout = async () => {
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

      ElMessage.success("已退出登录");
      return { success: true };
    } catch (error) {
      console.error("登出失败:", error);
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
      return { success: false, error: error.message };
    }
  };

  // 检查用户状态
  const checkUserStatus = async () => {
    console.log("checkUserStatus 开始执行, token:", token.value);

    if (!token.value) {
      console.log("没有token，返回未登录状态");
      return { success: false, message: "未登录" };
    }

    try {
      console.log("调用后端验证token API...");
      // 调用后端验证token的API
      const response = await axios.get(apiConfig.auth.verifyToken, {
        headers: {
          Authorization: `Bearer ${token.value}`,
        },
      });

      console.log("token验证成功，响应数据:", response.data);

      // Token有效，更新用户信息和最后活跃时间
      if (response.data.user) {
        setUserInfo(response.data.user);
        console.log("用户信息已更新:", response.data.user);
      }
      updateLastActiveTime();
      return { success: true, message: "用户状态正常" };
    } catch (error) {
      console.error("检查用户状态失败:", error);

      // 如果token无效或过期，清除登录状态
      if (
        error.response &&
        (error.response.status === 401 || error.response.status === 403)
      ) {
        console.log("token无效或过期，执行登出");
        await logout();
        return { success: false, message: "Token已过期或无效" };
      }

      // 其他错误，暂时保持登录状态
      console.log("其他错误，保持登录状态");
      return { success: false, error: error.message };
    }
  };

  // 更新用户信息
  const updateUserInfo = async (newInfo) => {
    try {
      // 这里应该调用更新用户信息的API
      // const response = await api.updateUserInfo(newInfo)

      // 模拟更新成功
      setUserInfo(newInfo);
      ElMessage.success("用户信息更新成功");
      return { success: true, data: userInfo.value };
    } catch (error) {
      console.error("更新用户信息失败:", error);
      ElMessage.error("更新用户信息失败");
      return { success: false, error: error.message };
    }
  };

  // 修改密码
  const changePassword = async (passwordData) => {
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

      if (response.data && response.data.success) {
        ElMessage.success("密码修改成功");
        return { success: true };
      } else {
        throw new Error(response.data?.message || "修改密码失败");
      }
    } catch (error) {
      console.error("修改密码失败:", error);
      const errorMsg =
        error.response?.data?.detail || error.message || "修改密码失败";
      ElMessage.error(errorMsg);
      return { success: false, error: errorMsg };
    }
  };

  // 重置用户状态
  const resetUser = () => {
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
  const getUserStats = async () => {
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
      console.error("获取用户统计失败:", error);
      return { success: false, error: error.message };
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
