import { defineStore } from "pinia";
import { ref, computed } from "vue";
import Cookies from "js-cookie";
import { createLogger } from "@/utils/logger";

const log = createLogger("app");

// ==================== 类型定义 ====================

type DeviceType = "desktop" | "tablet" | "mobile";
type ThemeType = "light" | "dark";
type SizeType = "default" | "small" | "large";

interface SidebarState {
    opened: boolean;
    withoutAnimation: boolean;
}

interface SystemInfo {
    version: string;
    buildDate: string;
    apiVersion: string;
    description?: string;
}

// ==================== Store 定义 ====================

export const useAppStore = defineStore("app", () => {
    // 状态
    const sidebar = ref<SidebarState>({
        opened: (() => {
            const status = Cookies.get("sidebarStatus");
            return status ? !!Number(status) : true;
        })(),
        withoutAnimation: false,
    });

    const device = ref<DeviceType>("desktop");
    const size = ref<SizeType>((Cookies.get("size") as SizeType) || "default");
    const theme = ref<ThemeType>((Cookies.get("theme") as ThemeType) || "light");
    const language = ref<string>(Cookies.get("language") || "zh-cn");

    const systemInfo = ref<SystemInfo>({
        version: "1.0.0",
        buildDate: "2024-01-01",
        apiVersion: "v1",
    });

    const loading = ref(false);
    const globalLoading = ref(false);

    // 计算属性
    const isMobile = computed(() => device.value === "mobile");
    const isTablet = computed(() => device.value === "tablet");
    const isDesktop = computed(() => device.value === "desktop");
    const isDark = computed(() => theme.value === "dark");

    // 方法
    const toggleSidebar = (): void => {
        sidebar.value.opened = !sidebar.value.opened;
        sidebar.value.withoutAnimation = false;
        Cookies.set("sidebarStatus", sidebar.value.opened ? "1" : "0");
    };

    const closeSidebar = (withoutAnimation = false): void => {
        Cookies.set("sidebarStatus", "0");
        sidebar.value.opened = false;
        sidebar.value.withoutAnimation = withoutAnimation;
    };

    const toggleDevice = (deviceType: DeviceType): void => {
        device.value = deviceType;
    };

    const setSize = (newSize: SizeType): void => {
        size.value = newSize;
        Cookies.set("size", newSize);
    };

    const setTheme = (newTheme: ThemeType): void => {
        theme.value = newTheme;
        Cookies.set("theme", newTheme);

        // 切换 HTML 类名
        const html = document.documentElement;
        if (newTheme === "dark") {
            html.classList.add("dark");
        } else {
            html.classList.remove("dark");
        }
    };

    const setLanguage = (newLanguage: string): void => {
        language.value = newLanguage;
        Cookies.set("language", newLanguage);
    };

    const setLoading = (status: boolean): void => {
        loading.value = status;
    };

    const setGlobalLoading = (status: boolean): void => {
        globalLoading.value = status;
    };

    const initApp = (): void => {
        const savedTheme = (Cookies.get("theme") as ThemeType) || "light";
        setTheme(savedTheme);

        const checkDevice = (): void => {
            const width = document.body.getBoundingClientRect().width;
            if (width < 768) {
                toggleDevice("mobile");
                closeSidebar(true);
            } else if (width < 1024) {
                toggleDevice("tablet");
            } else {
                toggleDevice("desktop");
            }
        };

        checkDevice();
        window.addEventListener("resize", checkDevice);
        fetchSystemInfo();
    };

    const fetchSystemInfo = async (): Promise<void> => {
        try {
            systemInfo.value = {
                version: "1.0.0",
                buildDate: "2024-01-01",
                apiVersion: "v1",
                description: "Autograph.ai - 智能内容生成与发布系统",
            };
        } catch (error) {
            log.error("获取系统信息失败:", error);
        }
    };

    const resetApp = (): void => {
        sidebar.value = { opened: true, withoutAnimation: false };
        device.value = "desktop";
        size.value = "default";
        theme.value = "light";
        language.value = "zh-cn";
        loading.value = false;
        globalLoading.value = false;

        Cookies.remove("sidebarStatus");
        Cookies.remove("size");
        Cookies.remove("theme");
        Cookies.remove("language");
    };

    return {
        sidebar, device, size, theme, language, systemInfo,
        loading, globalLoading,
        isMobile, isTablet, isDesktop, isDark,
        toggleSidebar, closeSidebar, toggleDevice,
        setSize, setTheme, setLanguage,
        setLoading, setGlobalLoading,
        initApp, fetchSystemInfo, resetApp,
    };
});
