/**
 * 设计系统入口文件 - Design System Entry Point
 * 统一导出所有设计系统相关的配置和工具
 */

// 设计令牌
export {
  DesignTokens,
  Gradients,
  ComponentTokens,
  generateCSSVariables,
  applyCSSVariables,
  getPlatformColor,
  getPlatformGradient,
} from "../config/design-tokens";

// 主题系统
export {
  ThemeConfig,
  THEME_COLORS,
  PLATFORM_COLORS,
  SHADOWS,
  BORDER_RADIUS,
  SPACING,
  TYPOGRAPHY,
  BREAKPOINTS,
  ThemeUtils,
  globalThemeConfig,
} from "../config/theme";

// 动画系统
export {
  AnimationConfig,
  ANIMATION_DURATION,
  EASING_FUNCTIONS,
  ANIMATION_PRESETS,
  AnimationUtils,
  globalAnimationConfig,
} from "../config/animation";

// 响应式系统
export {
  ResponsiveManager,
  GridSystem as ResponsiveGridSystem,
  ResponsiveImage,
  ResponsiveText,
  ResponsiveSpacing,
  TouchDetection,
  ResponsiveUtils,
  globalResponsiveManager,
} from "../utils/responsive";

// 网格系统
export {
  GridConfig,
  GridSystem,
  GridUtils,
  globalGridSystem,
} from "../config/grid-system";

// 设计系统工具类
export class DesignSystem {
  constructor() {
    this.theme = globalThemeConfig;
    this.animation = globalAnimationConfig;
    this.responsive = globalResponsiveManager;
    this.grid = globalGridSystem;
  }

  // 初始化所有系统
  init() {
    this.theme.init();
    this.animation.updateGlobalAnimationState();
    this.responsive.init();
    this.grid.init();
  }

  // 获取当前主题
  getCurrentTheme() {
    return this.theme.getCurrentTheme();
  }

  // 切换主题
  toggleTheme() {
    this.theme.toggleTheme();
  }

  // 获取当前断点
  getCurrentBreakpoint() {
    return this.responsive.currentBreakpoint;
  }

  // 检查是否为移动设备
  isMobile() {
    return (
      this.responsive.currentBreakpoint === "xs" ||
      this.responsive.currentBreakpoint === "sm"
    );
  }

  // 检查是否为平板设备
  isTablet() {
    return this.responsive.currentBreakpoint === "md";
  }

  // 检查是否为桌面设备
  isDesktop() {
    return ["lg", "xl", "2xl"].includes(this.responsive.currentBreakpoint);
  }

  // 获取平台颜色
  getPlatformColor(platform) {
    return getPlatformColor(platform);
  }

  // 获取平台渐变
  getPlatformGradient(platform) {
    return getPlatformGradient(platform);
  }

  // 创建动画
  createAnimation(type, duration = "normal", easing = "smooth") {
    return this.animation.createTransition(type, duration, easing);
  }

  // 创建网格
  createGrid(columns, gap) {
    return this.grid.createCustomGrid(columns, gap);
  }

  // 监听断点变化
  onBreakpointChange(callback) {
    return this.responsive.addListener(callback);
  }

  // 监听主题变化
  onThemeChange(callback) {
    window.addEventListener("themeChange", callback);
    return () => window.removeEventListener("themeChange", callback);
  }
}

// 创建全局设计系统实例
export const designSystem = new DesignSystem();

// 设计系统常量
export const DS_CONSTANTS = {
  // 常用颜色
  COLORS: {
    PRIMARY: "#667eea",
    SECONDARY: "#764ba2",
    SUCCESS: "#22c55e",
    WARNING: "#f59e0b",
    ERROR: "#ef4444",
    INFO: "#3b82f6",
  },

  // 常用间距
  SPACING: {
    XS: "8px",
    SM: "12px",
    MD: "16px",
    LG: "20px",
    XL: "24px",
    XXL: "32px",
  },

  // 常用圆角
  RADIUS: {
    SM: "4px",
    MD: "8px",
    LG: "12px",
    XL: "16px",
    XXL: "20px",
  },

  // 常用阴影
  SHADOWS: {
    SM: "0 1px 3px rgba(0, 0, 0, 0.1)",
    MD: "0 4px 6px rgba(0, 0, 0, 0.1)",
    LG: "0 10px 15px rgba(0, 0, 0, 0.1)",
    XL: "0 20px 25px rgba(0, 0, 0, 0.1)",
  },

  // 常用动画时长
  DURATION: {
    FAST: "150ms",
    NORMAL: "300ms",
    SLOW: "500ms",
  },

  // 常用缓动函数
  EASING: {
    SMOOTH: "cubic-bezier(0.4, 0, 0.2, 1)",
    BOUNCE: "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
  },
};

// 设计系统工具函数
export const dsUtils = {
  // 获取CSS变量值
  getCSSVariable(name) {
    return getComputedStyle(document.documentElement)
      .getPropertyValue(name)
      .trim();
  },

  // 设置CSS变量值
  setCSSVariable(name, value) {
    document.documentElement.style.setProperty(name, value);
  },

  // 创建媒体查询
  createMediaQuery(breakpoint, type = "min") {
    const breakpoints = designSystem.theme.breakpoints || {};
    return `(${type}-width: ${breakpoints[breakpoint]})`;
  },

  // 检查媒体查询匹配
  matchMedia(query) {
    return window.matchMedia(query).matches;
  },

  // 获取元素计算样式
  getComputedStyle(element, property) {
    return window.getComputedStyle(element).getPropertyValue(property);
  },

  // 添加类名
  addClass(element, className) {
    if (element && className) {
      element.classList.add(className);
    }
  },

  // 移除类名
  removeClass(element, className) {
    if (element && className) {
      element.classList.remove(className);
    }
  },

  // 切换类名
  toggleClass(element, className) {
    if (element && className) {
      element.classList.toggle(className);
    }
  },

  // 检查是否有类名
  hasClass(element, className) {
    return element && className && element.classList.contains(className);
  },
};

// 导出默认设计系统实例
export default designSystem;
