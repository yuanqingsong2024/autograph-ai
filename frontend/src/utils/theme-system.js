/**
 * 主题系统管理工具 - Theme System Manager
 * 为发布页面提供完整的主题配置和切换功能
 */

import {
  themePerformanceOptimizer,
  themePerformanceUtils,
} from "./theme-performance.js";

// 主题类型定义
export const THEME_TYPES = {
  LIGHT: "light",
  DARK: "dark",
  AUTO: "auto",
};

// 浅色主题配置
export const LIGHT_THEME = {
  name: "light",
  displayName: "浅色主题",

  // 基础色彩
  colors: {
    // 主色调
    primary: "#667eea",
    primaryHover: "#5a6fd8",
    primaryActive: "#4c63d2",
    primaryLight: "#e8ebff",
    primaryDark: "#3b4ec7",

    // 辅助色
    secondary: "#764ba2",
    secondaryHover: "#6a4190",
    secondaryActive: "#5e377e",
    secondaryLight: "#f0ebff",
    secondaryDark: "#52296c",

    // 功能色
    success: "#52c41a",
    successHover: "#73d13d",
    successActive: "#389e0d",
    successLight: "#f6ffed",
    successDark: "#237804",

    warning: "#fa8c16",
    warningHover: "#ffa940",
    warningActive: "#d46b08",
    warningLight: "#fff7e6",
    warningDark: "#ad4e00",

    error: "#ff4d4f",
    errorHover: "#ff7875",
    errorActive: "#d9363e",
    errorLight: "#fff2f0",
    errorDark: "#a8071a",

    info: "#1890ff",
    infoHover: "#40a9ff",
    infoActive: "#096dd9",
    infoLight: "#e6f7ff",
    infoDark: "#0050b3",

    // 文本色
    textPrimary: "#262626",
    textSecondary: "#595959",
    textTertiary: "#8c8c8c",
    textDisabled: "#bfbfbf",
    textInverse: "#ffffff",

    // 背景色
    bgPrimary: "#ffffff",
    bgSecondary: "#fafafa",
    bgTertiary: "#f5f5f5",
    bgQuaternary: "#f0f0f0",
    bgElevated: "#ffffff",
    bgOverlay: "rgba(0, 0, 0, 0.45)",

    // 边框色
    borderPrimary: "#d9d9d9",
    borderSecondary: "#f0f0f0",
    borderTertiary: "#e8e8e8",
    borderFocus: "#667eea",

    // 阴影色
    shadowPrimary: "rgba(0, 0, 0, 0.02)",
    shadowSecondary: "rgba(0, 0, 0, 0.03)",
    shadowTertiary: "rgba(0, 0, 0, 0.06)",
    shadowQuaternary: "rgba(0, 0, 0, 0.08)",
    shadowElevated: "rgba(0, 0, 0, 0.12)",
  },

  // 渐变色
  gradients: {
    primary: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    success: "linear-gradient(135deg, #52c41a 0%, #73d13d 100%)",
    warning: "linear-gradient(135deg, #fa8c16 0%, #ffc53d 100%)",
    error: "linear-gradient(135deg, #ff4d4f 0%, #ff7875 100%)",
    info: "linear-gradient(135deg, #1890ff 0%, #40a9ff 100%)",
    background: "linear-gradient(135deg, #fafafa 0%, #f5f5f5 100%)",
  },

  // 阴影定义
  shadows: {
    xs: "0 1px 2px rgba(0, 0, 0, 0.05)",
    sm: "0 2px 4px rgba(0, 0, 0, 0.06), 0 1px 2px rgba(0, 0, 0, 0.04)",
    md: "0 4px 8px rgba(0, 0, 0, 0.08), 0 2px 4px rgba(0, 0, 0, 0.06)",
    lg: "0 8px 16px rgba(0, 0, 0, 0.10), 0 4px 8px rgba(0, 0, 0, 0.08)",
    xl: "0 16px 32px rgba(0, 0, 0, 0.12), 0 8px 16px rgba(0, 0, 0, 0.10)",
    xxl: "0 24px 48px rgba(0, 0, 0, 0.15), 0 12px 24px rgba(0, 0, 0, 0.12)",
  },
};

// 深色主题配置
export const DARK_THEME = {
  name: "dark",
  displayName: "深色主题",

  // 基础色彩
  colors: {
    // 主色调
    primary: "#7c3aed",
    primaryHover: "#8b5cf6",
    primaryActive: "#6d28d9",
    primaryLight: "#2d1b69",
    primaryDark: "#5b21b6",

    // 辅助色
    secondary: "#ec4899",
    secondaryHover: "#f472b6",
    secondaryActive: "#db2777",
    secondaryLight: "#4c1d3d",
    secondaryDark: "#be185d",

    // 功能色
    success: "#10b981",
    successHover: "#34d399",
    successActive: "#059669",
    successLight: "#064e3b",
    successDark: "#047857",

    warning: "#f59e0b",
    warningHover: "#fbbf24",
    warningActive: "#d97706",
    warningLight: "#451a03",
    warningDark: "#b45309",

    error: "#ef4444",
    errorHover: "#f87171",
    errorActive: "#dc2626",
    errorLight: "#450a0a",
    errorDark: "#b91c1c",

    info: "#3b82f6",
    infoHover: "#60a5fa",
    infoActive: "#2563eb",
    infoLight: "#1e3a8a",
    infoDark: "#1d4ed8",

    // 文本色
    textPrimary: "#f9fafb",
    textSecondary: "#d1d5db",
    textTertiary: "#9ca3af",
    textDisabled: "#6b7280",
    textInverse: "#111827",

    // 背景色
    bgPrimary: "#111827",
    bgSecondary: "#1f2937",
    bgTertiary: "#374151",
    bgQuaternary: "#4b5563",
    bgElevated: "#1f2937",
    bgOverlay: "rgba(0, 0, 0, 0.75)",

    // 边框色
    borderPrimary: "#374151",
    borderSecondary: "#4b5563",
    borderTertiary: "#6b7280",
    borderFocus: "#7c3aed",

    // 阴影色
    shadowPrimary: "rgba(0, 0, 0, 0.25)",
    shadowSecondary: "rgba(0, 0, 0, 0.35)",
    shadowTertiary: "rgba(0, 0, 0, 0.45)",
    shadowQuaternary: "rgba(0, 0, 0, 0.55)",
    shadowElevated: "rgba(0, 0, 0, 0.65)",
  },

  // 渐变色
  gradients: {
    primary: "linear-gradient(135deg, #7c3aed 0%, #ec4899 100%)",
    success: "linear-gradient(135deg, #10b981 0%, #34d399 100%)",
    warning: "linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%)",
    error: "linear-gradient(135deg, #ef4444 0%, #f87171 100%)",
    info: "linear-gradient(135deg, #3b82f6 0%, #60a5fa 100%)",
    background: "linear-gradient(135deg, #111827 0%, #1f2937 100%)",
  },

  // 阴影定义
  shadows: {
    xs: "0 1px 2px rgba(0, 0, 0, 0.25)",
    sm: "0 2px 4px rgba(0, 0, 0, 0.30), 0 1px 2px rgba(0, 0, 0, 0.25)",
    md: "0 4px 8px rgba(0, 0, 0, 0.35), 0 2px 4px rgba(0, 0, 0, 0.30)",
    lg: "0 8px 16px rgba(0, 0, 0, 0.40), 0 4px 8px rgba(0, 0, 0, 0.35)",
    xl: "0 16px 32px rgba(0, 0, 0, 0.45), 0 8px 16px rgba(0, 0, 0, 0.40)",
    xxl: "0 24px 48px rgba(0, 0, 0, 0.50), 0 12px 24px rgba(0, 0, 0, 0.45)",
  },
};

// 主题系统管理器
export class ThemeSystemManager {
  constructor() {
    this.currentTheme = THEME_TYPES.LIGHT;
    this.systemPreference = this.getSystemPreference();
    this.themes = new Map([
      [THEME_TYPES.LIGHT, LIGHT_THEME],
      [THEME_TYPES.DARK, DARK_THEME],
    ]);
    this.listeners = new Set();
    this.transitionDuration = 300;
    this.isTransitioning = false;

    // 集成性能优化器
    this.performanceOptimizer = themePerformanceOptimizer;

    this.init();
  }

  // 初始化主题系统
  init() {
    // 加载保存的主题偏好
    this.loadThemePreference();

    // 监听系统主题变化
    this.setupSystemThemeListener();

    // 应用初始主题
    this.applyTheme(this.getEffectiveTheme());

    // 设置主题切换过渡
    this.setupThemeTransition();
  }

  // 获取系统主题偏好
  getSystemPreference() {
    if (typeof window === "undefined") return THEME_TYPES.LIGHT;

    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? THEME_TYPES.DARK
      : THEME_TYPES.LIGHT;
  }

  // 加载主题偏好
  loadThemePreference() {
    try {
      const saved = localStorage.getItem("theme-preference");
      if (saved && Object.values(THEME_TYPES).includes(saved)) {
        this.currentTheme = saved;
      }
    } catch (error) {
      console.warn("Failed to load theme preference:", error);
    }
  }

  // 保存主题偏好
  saveThemePreference(theme) {
    try {
      localStorage.setItem("theme-preference", theme);
    } catch (error) {
      console.warn("Failed to save theme preference:", error);
    }
  }

  // 设置系统主题监听器
  setupSystemThemeListener() {
    if (typeof window === "undefined") return;

    const mediaQuery = window.matchMedia("(prefers-color-scheme: dark)");

    const handleChange = (e) => {
      this.systemPreference = e.matches ? THEME_TYPES.DARK : THEME_TYPES.LIGHT;

      // 如果当前是自动模式，应用系统主题
      if (this.currentTheme === THEME_TYPES.AUTO) {
        this.applyTheme(this.systemPreference);
      }

      this.notifyListeners("system-change", {
        systemPreference: this.systemPreference,
        effectiveTheme: this.getEffectiveTheme(),
      });
    };

    mediaQuery.addEventListener("change", handleChange);
  }

  // 设置主题切换过渡
  setupThemeTransition() {
    if (typeof document === "undefined") return;

    const style = document.createElement("style");
    style.textContent = `
      * {
        transition: background-color ${this.transitionDuration}ms ease,
                   border-color ${this.transitionDuration}ms ease,
                   color ${this.transitionDuration}ms ease,
                   box-shadow ${this.transitionDuration}ms ease !important;
      }
      
      *::before,
      *::after {
        transition: background-color ${this.transitionDuration}ms ease,
                   border-color ${this.transitionDuration}ms ease,
                   color ${this.transitionDuration}ms ease,
                   box-shadow ${this.transitionDuration}ms ease !important;
      }
    `;
    document.head.appendChild(style);

    // 过渡完成后移除过渡样式
    setTimeout(() => {
      style.remove();
    }, this.transitionDuration + 100);
  }

  // 获取有效主题
  getEffectiveTheme() {
    if (this.currentTheme === THEME_TYPES.AUTO) {
      return this.systemPreference;
    }
    return this.currentTheme;
  }

  // 应用主题
  async applyTheme(themeName) {
    const theme = this.themes.get(themeName);
    if (!theme) {
      console.warn(`Theme "${themeName}" not found`);
      return;
    }

    this.isTransitioning = true;

    try {
      // 使用性能优化器应用主题
      await this.performanceOptimizer.applyTheme(themeName, {
        transition: true,
        duration: this.transitionDuration,
        critical: [".publishing-header", ".platform-card", ".stat-card"],
      });

      // 设置主题切换过渡
      this.setupThemeTransition();

      // 应用CSS变量（作为备用）
      this.applyCSSVariables(theme);

      // 更新body类名
      this.updateBodyClasses(themeName);

      // 更新meta标签
      this.updateMetaTags(theme);

      // 通知监听器
      this.notifyListeners("theme-change", {
        theme: themeName,
        config: theme,
      });

      // 标记过渡完成
      setTimeout(() => {
        this.isTransitioning = false;
        this.notifyListeners("theme-transition-complete", {
          theme: themeName,
        });
      }, this.transitionDuration);
    } catch (error) {
      console.error(
        "Failed to apply theme with performance optimization:",
        error,
      );

      // 降级到传统方式
      this.applyThemeFallback(theme, themeName);
    }
  }

  // 降级主题应用方法
  applyThemeFallback(theme, themeName) {
    // 设置主题切换过渡
    this.setupThemeTransition();

    // 应用CSS变量
    this.applyCSSVariables(theme);

    // 更新body类名
    this.updateBodyClasses(themeName);

    // 更新meta标签
    this.updateMetaTags(theme);

    // 通知监听器
    this.notifyListeners("theme-change", {
      theme: themeName,
      config: theme,
    });

    // 标记过渡完成
    setTimeout(() => {
      this.isTransitioning = false;
      this.notifyListeners("theme-transition-complete", {
        theme: themeName,
      });
    }, this.transitionDuration);
  }

  // 应用CSS变量
  applyCSSVariables(theme) {
    const root = document.documentElement;

    // 应用颜色变量
    Object.entries(theme.colors).forEach(([key, value]) => {
      root.style.setProperty(`--theme-${key}`, value);
    });

    // 应用渐变变量
    Object.entries(theme.gradients).forEach(([key, value]) => {
      root.style.setProperty(`--theme-gradient-${key}`, value);
    });

    // 应用阴影变量
    Object.entries(theme.shadows).forEach(([key, value]) => {
      root.style.setProperty(`--theme-shadow-${key}`, value);
    });

    // 设置主题名称
    root.style.setProperty("--theme-name", theme.name);
  }

  // 更新body和html类名
  updateBodyClasses(themeName) {
    const body = document.body;
    const html = document.documentElement;
    const elements = [body, html];

    elements.forEach((el) => {
      // 移除之前的主题类
      Object.values(THEME_TYPES).forEach((theme) => {
        el.classList.remove(`theme-${theme}`);
      });

      // 添加当前主题类
      el.classList.add(`theme-${themeName}`);

      // 添加或移除 dark 类
      if (themeName === THEME_TYPES.DARK) {
        el.classList.add("dark");
      } else {
        el.classList.remove("dark");
      }

      // 添加过渡类
      el.classList.add("theme-transitioning");
    });

    setTimeout(() => {
      elements.forEach((el) => el.classList.remove("theme-transitioning"));
    }, this.transitionDuration);
  }

  // 更新meta标签
  updateMetaTags(theme) {
    // 更新主题色meta标签
    let themeColorMeta = document.querySelector('meta[name="theme-color"]');
    if (!themeColorMeta) {
      themeColorMeta = document.createElement("meta");
      themeColorMeta.name = "theme-color";
      document.head.appendChild(themeColorMeta);
    }
    themeColorMeta.content = theme.colors.primary;

    // 更新状态栏样式
    let statusBarMeta = document.querySelector(
      'meta[name="apple-mobile-web-app-status-bar-style"]',
    );
    if (!statusBarMeta) {
      statusBarMeta = document.createElement("meta");
      statusBarMeta.name = "apple-mobile-web-app-status-bar-style";
      document.head.appendChild(statusBarMeta);
    }
    statusBarMeta.content =
      theme.name === "dark" ? "black-translucent" : "default";
  }

  // 切换主题
  switchTheme(themeName) {
    if (!Object.values(THEME_TYPES).includes(themeName)) {
      console.warn(`Invalid theme: ${themeName}`);
      return;
    }

    if (this.isTransitioning) {
      console.warn("Theme transition in progress, please wait");
      return;
    }

    this.currentTheme = themeName;
    this.saveThemePreference(themeName);

    const effectiveTheme = this.getEffectiveTheme();
    this.applyTheme(effectiveTheme);
  }

  // 切换到下一个主题
  switchToNextTheme() {
    const themes = Object.values(THEME_TYPES);
    const currentIndex = themes.indexOf(this.currentTheme);
    const nextIndex = (currentIndex + 1) % themes.length;
    this.switchTheme(themes[nextIndex]);
  }

  // 获取当前主题
  getCurrentTheme() {
    return this.currentTheme;
  }

  // 获取有效主题名称
  getEffectiveThemeName() {
    return this.getEffectiveTheme();
  }

  // 获取主题配置
  getThemeConfig(themeName = null) {
    const theme = themeName || this.getEffectiveTheme();
    return this.themes.get(theme);
  }

  // 获取所有可用主题
  getAvailableThemes() {
    return Array.from(this.themes.keys());
  }

  // 是否为深色主题
  isDarkTheme() {
    return this.getEffectiveTheme() === THEME_TYPES.DARK;
  }

  // 是否为浅色主题
  isLightTheme() {
    return this.getEffectiveTheme() === THEME_TYPES.LIGHT;
  }

  // 是否为自动模式
  isAutoMode() {
    return this.currentTheme === THEME_TYPES.AUTO;
  }

  // 添加主题变化监听器
  addListener(callback) {
    this.listeners.add(callback);
    return () => this.listeners.delete(callback);
  }

  // 移除监听器
  removeListener(callback) {
    this.listeners.delete(callback);
  }

  // 通知监听器
  notifyListeners(event, data) {
    this.listeners.forEach((callback) => {
      try {
        callback(event, data);
      } catch (error) {
        console.error("Theme listener error:", error);
      }
    });
  }

  // 设置过渡时长
  setTransitionDuration(duration) {
    this.transitionDuration = Math.max(0, Math.min(1000, duration));
  }

  // 获取过渡时长
  getTransitionDuration() {
    return this.transitionDuration;
  }

  // 注册自定义主题
  registerTheme(name, config) {
    this.themes.set(name, {
      name,
      displayName: config.displayName || name,
      ...config,
    });
  }

  // 注销主题
  unregisterTheme(name) {
    if (name === THEME_TYPES.LIGHT || name === THEME_TYPES.DARK) {
      console.warn("Cannot unregister built-in themes");
      return;
    }
    this.themes.delete(name);
  }

  // 预加载主题
  async preloadTheme(themeName) {
    try {
      await themePerformanceUtils.preloadTheme(themeName);
    } catch (error) {
      console.warn(`Failed to preload theme ${themeName}:`, error);
    }
  }

  // 获取性能报告
  getPerformanceReport() {
    return themePerformanceUtils.getReport();
  }

  // 清理主题缓存
  clearThemeCache() {
    themePerformanceUtils.clearCache();
  }

  // 获取缓存统计
  getCacheStats() {
    return themePerformanceUtils.getCacheStats();
  }

  // 优化主题性能
  optimizePerformance() {
    // 预加载常用主题
    const commonThemes = [THEME_TYPES.LIGHT, THEME_TYPES.DARK];
    commonThemes.forEach((theme) => {
      if (theme !== this.currentTheme) {
        this.preloadTheme(theme);
      }
    });

    // 清理过期缓存
    const report = this.getPerformanceReport();
    if (report.cacheStats.size > 10) {
      console.log("Cleaning up theme cache...");
      // 可以实现更智能的缓存清理策略
    }
  }
}

// 创建全局主题系统管理器实例
export const globalThemeSystemManager = new ThemeSystemManager();

// 便捷函数
export const themeUtils = {
  // 主题切换
  switchTheme: (theme) => globalThemeSystemManager.switchTheme(theme),
  switchToNext: () => globalThemeSystemManager.switchToNextTheme(),

  // 主题查询
  getCurrentTheme: () => globalThemeSystemManager.getCurrentTheme(),
  getEffectiveTheme: () => globalThemeSystemManager.getEffectiveThemeName(),
  getThemeConfig: (theme) => globalThemeSystemManager.getThemeConfig(theme),
  getAvailableThemes: () => globalThemeSystemManager.getAvailableThemes(),

  // 主题状态
  isDark: () => globalThemeSystemManager.isDarkTheme(),
  isLight: () => globalThemeSystemManager.isLightTheme(),
  isAuto: () => globalThemeSystemManager.isAutoMode(),

  // 监听器管理
  addListener: (callback) => globalThemeSystemManager.addListener(callback),
  removeListener: (callback) =>
    globalThemeSystemManager.removeListener(callback),

  // 配置管理
  setTransitionDuration: (duration) =>
    globalThemeSystemManager.setTransitionDuration(duration),
  registerTheme: (name, config) =>
    globalThemeSystemManager.registerTheme(name, config),
  unregisterTheme: (name) => globalThemeSystemManager.unregisterTheme(name),

  // 性能优化功能
  preloadTheme: (theme) => globalThemeSystemManager.preloadTheme(theme),
  getPerformanceReport: () => globalThemeSystemManager.getPerformanceReport(),
  clearThemeCache: () => globalThemeSystemManager.clearThemeCache(),
  getCacheStats: () => globalThemeSystemManager.getCacheStats(),
  optimizePerformance: () => globalThemeSystemManager.optimizePerformance(),
};

// Vue 3 组合式 API 支持
export function useThemeSystem() {
  return {
    themeUtils,
    globalThemeSystemManager,
    THEME_TYPES,
    LIGHT_THEME,
    DARK_THEME,
  };
}

export default {
  ThemeSystemManager,
  globalThemeSystemManager,
  themeUtils,
  useThemeSystem,
  THEME_TYPES,
  LIGHT_THEME,
  DARK_THEME,
};
