/**
 * 响应式工具系统 - Responsive Utilities
 * 为发布页面UI美化提供响应式设计支持
 */

import { BREAKPOINTS } from "@/config/theme";

// 响应式断点管理器
export class ResponsiveManager {
  constructor() {
    this.breakpoints = BREAKPOINTS;
    this.currentBreakpoint = this.getCurrentBreakpoint();
    this.listeners = new Map();
    this.init();
  }

  // 初始化
  init() {
    this.setupBreakpointListeners();
    this.updateBreakpointClasses();
  }

  // 获取当前断点
  getCurrentBreakpoint() {
    const width = window.innerWidth;

    if (width < parseInt(this.breakpoints.xs)) return "xs";
    if (width < parseInt(this.breakpoints.sm)) return "sm";
    if (width < parseInt(this.breakpoints.md)) return "md";
    if (width < parseInt(this.breakpoints.lg)) return "lg";
    if (width < parseInt(this.breakpoints.xl)) return "xl";
    return "2xl";
  }

  // 设置断点监听器
  setupBreakpointListeners() {
    Object.entries(this.breakpoints).forEach(([name, value]) => {
      const mediaQuery = window.matchMedia(`(min-width: ${value})`);

      mediaQuery.addEventListener("change", () => {
        const newBreakpoint = this.getCurrentBreakpoint();
        if (newBreakpoint !== this.currentBreakpoint) {
          const oldBreakpoint = this.currentBreakpoint;
          this.currentBreakpoint = newBreakpoint;
          this.updateBreakpointClasses();
          this.notifyListeners(newBreakpoint, oldBreakpoint);
        }
      });
    });

    // 监听窗口大小变化
    window.addEventListener(
      "resize",
      this.debounce(() => {
        const newBreakpoint = this.getCurrentBreakpoint();
        if (newBreakpoint !== this.currentBreakpoint) {
          const oldBreakpoint = this.currentBreakpoint;
          this.currentBreakpoint = newBreakpoint;
          this.updateBreakpointClasses();
          this.notifyListeners(newBreakpoint, oldBreakpoint);
        }
      }, 100),
    );
  }

  // 更新断点类名
  updateBreakpointClasses() {
    const root = document.documentElement;

    // 移除所有断点类
    Object.keys(this.breakpoints).forEach((bp) => {
      root.classList.remove(`bp-${bp}`);
    });

    // 添加当前断点类
    root.classList.add(`bp-${this.currentBreakpoint}`);

    // 添加所有匹配的断点类
    const width = window.innerWidth;
    Object.entries(this.breakpoints).forEach(([name, value]) => {
      if (width >= parseInt(value)) {
        root.classList.add(`bp-${name}-up`);
      } else {
        root.classList.remove(`bp-${name}-up`);
      }
    });
  }

  // 通知监听器
  notifyListeners(newBreakpoint, oldBreakpoint) {
    this.listeners.forEach((callback) => {
      callback(newBreakpoint, oldBreakpoint);
    });

    // 触发全局事件
    window.dispatchEvent(
      new CustomEvent("breakpointChange", {
        detail: { current: newBreakpoint, previous: oldBreakpoint },
      }),
    );
  }

  // 添加断点变化监听器
  addListener(callback) {
    const id = Symbol("listener");
    this.listeners.set(id, callback);
    return id;
  }

  // 移除监听器
  removeListener(id) {
    this.listeners.delete(id);
  }

  // 检查是否匹配断点
  matches(breakpoint) {
    const width = window.innerWidth;
    const breakpointValue = parseInt(this.breakpoints[breakpoint]);
    return width >= breakpointValue;
  }

  // 检查是否在断点范围内
  between(minBreakpoint, maxBreakpoint) {
    const width = window.innerWidth;
    const minValue = parseInt(this.breakpoints[minBreakpoint]);
    const maxValue = parseInt(this.breakpoints[maxBreakpoint]);
    return width >= minValue && width < maxValue;
  }

  // 防抖函数
  debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }
}

// 网格系统工具
export class GridSystem {
  constructor() {
    this.defaultColumns = 12;
    this.defaultGap = 16;
  }

  // 创建网格容器
  createGrid(columns = this.defaultColumns, gap = this.defaultGap) {
    return {
      display: "grid",
      gridTemplateColumns: `repeat(${columns}, 1fr)`,
      gap: `${gap}px`,
    };
  }

  // 创建自适应网格
  createAutoGrid(minColumnWidth = 260, gap = this.defaultGap) {
    return {
      display: "grid",
      gridTemplateColumns: `repeat(auto-fill, minmax(${minColumnWidth}px, 1fr))`,
      gap: `${gap}px`,
    };
  }

  // 创建平台卡片网格
  createPlatformGrid(gap = 16) {
    return {
      display: "grid",
      gridTemplateColumns: "repeat(auto-fill, minmax(260px, 280px))",
      gap: `${gap}px`,
      justifyContent: "start",
    };
  }

  // 创建响应式网格
  createResponsiveGrid(config) {
    const styles = {};

    Object.entries(config).forEach(([breakpoint, columns]) => {
      if (breakpoint === "default") {
        styles.gridTemplateColumns = `repeat(${columns}, 1fr)`;
      } else {
        const mediaQuery = `@media (min-width: ${BREAKPOINTS[breakpoint]})`;
        styles[mediaQuery] = {
          gridTemplateColumns: `repeat(${columns}, 1fr)`,
        };
      }
    });

    return styles;
  }

  // 计算网格项跨度
  calculateSpan(totalColumns, itemsPerRow) {
    return Math.floor(totalColumns / itemsPerRow);
  }
}

// 响应式图片工具
export class ResponsiveImage {
  // 创建响应式图片源
  static createSources(imagePath, breakpoints = {}) {
    const sources = [];

    Object.entries(breakpoints).forEach(([breakpoint, config]) => {
      const { width, quality = 80, format = "webp" } = config;
      const mediaQuery = `(min-width: ${BREAKPOINTS[breakpoint]})`;

      sources.push({
        media: mediaQuery,
        srcset: `${imagePath}?w=${width}&q=${quality}&f=${format}`,
        type: `image/${format}`,
      });
    });

    return sources;
  }

  // 获取适合当前屏幕的图片尺寸
  static getOptimalSize(baseWidth, currentBreakpoint) {
    const multipliers = {
      xs: 0.5,
      sm: 0.7,
      md: 0.8,
      lg: 1,
      xl: 1.2,
      "2xl": 1.5,
    };

    return Math.round(baseWidth * (multipliers[currentBreakpoint] || 1));
  }
}

// 响应式文本工具
export class ResponsiveText {
  // 创建响应式字体大小
  static createResponsiveFontSize(config) {
    const styles = {};

    Object.entries(config).forEach(([breakpoint, fontSize]) => {
      if (breakpoint === "default") {
        styles.fontSize = fontSize;
      } else {
        const mediaQuery = `@media (min-width: ${BREAKPOINTS[breakpoint]})`;
        styles[mediaQuery] = { fontSize };
      }
    });

    return styles;
  }

  // 获取适合当前屏幕的文本长度
  static getOptimalTextLength(baseLength, currentBreakpoint) {
    const multipliers = {
      xs: 0.6,
      sm: 0.7,
      md: 0.8,
      lg: 1,
      xl: 1.1,
      "2xl": 1.2,
    };

    return Math.round(baseLength * (multipliers[currentBreakpoint] || 1));
  }

  // 截断文本
  static truncateText(text, maxLength, suffix = "...") {
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength - suffix.length) + suffix;
  }
}

// 响应式间距工具
export class ResponsiveSpacing {
  // 创建响应式间距
  static createResponsiveSpacing(property, config) {
    const styles = {};

    Object.entries(config).forEach(([breakpoint, value]) => {
      if (breakpoint === "default") {
        styles[property] = value;
      } else {
        const mediaQuery = `@media (min-width: ${BREAKPOINTS[breakpoint]})`;
        styles[mediaQuery] = { [property]: value };
      }
    });

    return styles;
  }

  // 获取适合当前屏幕的间距
  static getOptimalSpacing(baseSpacing, currentBreakpoint) {
    const multipliers = {
      xs: 0.5,
      sm: 0.7,
      md: 0.8,
      lg: 1,
      xl: 1.1,
      "2xl": 1.2,
    };

    return baseSpacing * (multipliers[currentBreakpoint] || 1);
  }
}

// 触摸设备检测
export class TouchDetection {
  static isTouchDevice() {
    return "ontouchstart" in window || navigator.maxTouchPoints > 0;
  }

  static hasHover() {
    return window.matchMedia("(hover: hover)").matches;
  }

  static hasFinePointer() {
    return window.matchMedia("(pointer: fine)").matches;
  }

  // 获取设备类型
  static getDeviceType() {
    const isTouchDevice = this.isTouchDevice();
    const hasHover = this.hasHover();
    const width = window.innerWidth;

    if (width < 768) {
      return "mobile";
    } else if (width < 1024 && isTouchDevice) {
      return "tablet";
    } else {
      return "desktop";
    }
  }
}

// 响应式工具函数
export const ResponsiveUtils = {
  // 获取当前视口信息
  getViewportInfo() {
    return {
      width: window.innerWidth,
      height: window.innerHeight,
      devicePixelRatio: window.devicePixelRatio || 1,
      orientation:
        window.innerWidth > window.innerHeight ? "landscape" : "portrait",
    };
  },

  // 检查是否为移动设备
  isMobile() {
    return window.innerWidth < parseInt(BREAKPOINTS.md);
  },

  // 检查是否为平板设备
  isTablet() {
    const width = window.innerWidth;
    return (
      width >= parseInt(BREAKPOINTS.md) && width < parseInt(BREAKPOINTS.lg)
    );
  },

  // 检查是否为桌面设备
  isDesktop() {
    return window.innerWidth >= parseInt(BREAKPOINTS.lg);
  },

  // 创建媒体查询
  createMediaQuery(breakpoint, type = "min") {
    const value = BREAKPOINTS[breakpoint];
    return `(${type}-width: ${value})`;
  },

  // 监听媒体查询变化
  watchMediaQuery(query, callback) {
    const mediaQuery = window.matchMedia(query);
    mediaQuery.addEventListener("change", callback);

    // 立即执行一次
    callback(mediaQuery);

    // 返回清理函数
    return () => {
      mediaQuery.removeEventListener("change", callback);
    };
  },
};

// 创建全局响应式管理器实例
export const globalResponsiveManager = new ResponsiveManager();
export const globalGridSystem = new GridSystem();

// 在DOM加载完成后初始化
if (typeof window !== "undefined") {
  document.addEventListener("DOMContentLoaded", () => {
    globalResponsiveManager.init();
  });
}

export default {
  ResponsiveManager,
  GridSystem,
  ResponsiveImage,
  ResponsiveText,
  ResponsiveSpacing,
  TouchDetection,
  ResponsiveUtils,
  globalResponsiveManager,
  globalGridSystem,
};
