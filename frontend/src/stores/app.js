import { defineStore } from "pinia";
import { ref, computed } from "vue";
import Cookies from "js-cookie";

export const useAppStore = defineStore("app", () => {
  // 状态
  const sidebar = ref({
    opened: (() => {
      const status = Cookies.get("sidebarStatus");
      return status ? !!Number(status) : true;
    })(),
    withoutAnimation: false,
  });

  const device = ref("desktop");
  const size = ref(Cookies.get("size") || "default");
  const theme = ref(Cookies.get("theme") || "light");
  const language = ref(Cookies.get("language") || "zh-cn");

  // 系统信息
  const systemInfo = ref({
    version: "1.0.0",
    buildDate: "2024-01-01",
    apiVersion: "v1",
  });

  // 加载状态
  const loading = ref(false);
  const globalLoading = ref(false);

  // 计算属性
  const isMobile = computed(() => device.value === "mobile");
  const isTablet = computed(() => device.value === "tablet");
  const isDesktop = computed(() => device.value === "desktop");
  const isDark = computed(() => theme.value === "dark");

  // 方法
  const toggleSidebar = () => {
    sidebar.value.opened = !sidebar.value.opened;
    sidebar.value.withoutAnimation = false;
    if (sidebar.value.opened) {
      Cookies.set("sidebarStatus", 1);
    } else {
      Cookies.set("sidebarStatus", 0);
    }
  };

  const closeSidebar = (withoutAnimation = false) => {
    Cookies.set("sidebarStatus", 0);
    sidebar.value.opened = false;
    sidebar.value.withoutAnimation = withoutAnimation;
  };

  const toggleDevice = (deviceType) => {
    device.value = deviceType;
  };

  const setSize = (newSize) => {
    size.value = newSize;
    Cookies.set("size", newSize);
  };

  const setTheme = (newTheme) => {
    theme.value = newTheme;
    Cookies.set("theme", newTheme);

    // 切换HTML类名
    const html = document.documentElement;
    if (newTheme === "dark") {
      html.classList.add("dark");
    } else {
      html.classList.remove("dark");
    }
  };

  const setLanguage = (newLanguage) => {
    language.value = newLanguage;
    Cookies.set("language", newLanguage);
  };

  const setLoading = (status) => {
    loading.value = status;
  };

  const setGlobalLoading = (status) => {
    globalLoading.value = status;
  };

  const initApp = () => {
    // 初始化主题
    const savedTheme = Cookies.get("theme") || "light";
    setTheme(savedTheme);

    // 检测设备类型
    const checkDevice = () => {
      const rect = document.body.getBoundingClientRect();
      const width = rect.width;

      if (width < 768) {
        toggleDevice("mobile");
        closeSidebar(true);
      } else if (width < 1024) {
        toggleDevice("tablet");
      } else {
        toggleDevice("desktop");
      }
    };

    // 初始检测
    checkDevice();

    // 监听窗口大小变化
    window.addEventListener("resize", checkDevice);

    // 获取系统信息
    fetchSystemInfo();
  };

  const fetchSystemInfo = async () => {
    try {
      // 这里可以调用API获取系统信息
      // const response = await api.getSystemInfo()
      // systemInfo.value = response.data

      // 暂时使用静态数据
      systemInfo.value = {
        version: "1.0.0",
        buildDate: "2024-01-01",
        apiVersion: "v1",
        description: "Autograph.ai - 智能内容生成与发布系统",
      };
    } catch (error) {
      console.error("获取系统信息失败:", error);
    }
  };

  // 重置应用状态
  const resetApp = () => {
    sidebar.value = {
      opened: true,
      withoutAnimation: false,
    };
    device.value = "desktop";
    size.value = "default";
    theme.value = "light";
    language.value = "zh-cn";
    loading.value = false;
    globalLoading.value = false;

    // 清除cookies
    Cookies.remove("sidebarStatus");
    Cookies.remove("size");
    Cookies.remove("theme");
    Cookies.remove("language");
  };

  return {
    // 状态
    sidebar,
    device,
    size,
    theme,
    language,
    systemInfo,
    loading,
    globalLoading,

    // 计算属性
    isMobile,
    isTablet,
    isDesktop,
    isDark,

    // 方法
    toggleSidebar,
    closeSidebar,
    toggleDevice,
    setSize,
    setTheme,
    setLanguage,
    setLoading,
    setGlobalLoading,
    initApp,
    fetchSystemInfo,
    resetApp,
  };
});
