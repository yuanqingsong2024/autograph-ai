/**
 * 响应式工具系统 - Responsive Utilities
 * 为发布页面UI美化提供响应式设计支持
 */

import { BREAKPOINTS } from "@/config/theme";

// 响应式断点管理器
export class ResponsiveManager {
  // 字段声明
  private breakpoints: Record<string, string>;
  private currentBreakpoint: string;
  private listeners: Map<symbol, (newBp: string, oldBp: string) => void>;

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
  getCurrentBreakpoint(): string {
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
  notifyListeners(newBreakpoint: string, oldBreakpoint: string) {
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
  addListener(callback: (newBp: string, oldBp: string) => void): symbol {
    const id = Symbol("listener");
    this.listeners.set(id, callback);
    return id;
  }

  // 移除监听器
  removeListener(id: symbol) {
    this.listeners.delete(id);
  }

  // 检查是否匹配断点
  matches(breakpoint: string): boolean {
    const width = window.innerWidth;
    const breakpointValue = parseInt(this.breakpoints[breakpoint]);
    return width >= breakpointValue;
  }

  // 检查是否在断点范围内
  between(minBreakpoint: string, maxBreakpoint: string): boolean {
    const width = window.innerWidth;
    const minValue = parseInt(this.breakpoints[minBreakpoint]);
    const maxValue = parseInt(this.breakpoints[maxBreakpoint]);
    return width >= minValue && width < maxValue;
  }

  // 防抖函数
  debounce(func: (...args: any[]) => void, wait: number): (...args: any[]) => void {
    let timeout: ReturnType<typeof setTimeout> | null;
    return function executedFunction(...args: any[]) {
      const later = () => {
        timeout = null;
        func(...args);
      };
      clearTimeout(timeout!);
      timeout = setTimeout(later, wait);
    };
  }
}

// 网格系统工具
export class GridSystem {
  // 字段声明
  private defaultColumns: number;
  private defaultGap: number;

  constructor() {
    this.defaultColumns = 12;
    this.defaultGap = 16;
  }

  // 创建网格容器
  createGrid(columns: number = this.defaultColumns, gap: number = this.defaultGap) {
    return {
      display: "grid",
      gridTemplateColumns: `repeat(${columns}, 1fr)`,
      gap: `${gap}px`,
    };
  }

  // 创建自适应网格
  createAutoGrid(minColumnWidth: number = 260, gap: number = this.defaultGap) {
    return {
      display: "grid",
      gridTemplateColumns: `repeat(auto-fill, minmax(${minColumnWidth}px, 1fr))`,
      gap: `${gap}px`,
    };
  }

  // 创建平台卡片网格
  createPlatformGrid(gap: number = 16) {
    return {
      display: "grid",
      gridTemplateColumns: "repeat(auto-fill, minmax(260px, 280px))",
      gap: `${gap}px`,
      justifyContent: "start",
    };
  }

  // 创建响应式网格
  createResponsiveGrid(config: Record<string, number>) {
    const styles: Record<string, string | Record<string, string>> = {};

    Object.entries(config).forEach(([breakpoint, columns]) => {
      if (breakpoint === "default") {
        styles.gridTemplateColumns = `repeat(${columns}, 1fr)`;
      } else {
        const mediaQuery = `@media (min-width: ${BREAKPOINTS[breakpoint as keyof typeof BREAKPOINTS]})`;
        styles[mediaQuery] = {
          gridTemplateColumns: `repeat(${columns}, 1fr)`,
        };
      }
    });

    return styles;
  }

  // 计算网格项跨度
  calculateSpan(totalColumns: number, itemsPerRow: number): number {
    return Math.floor(totalColumns / itemsPerRow);
  }
}

// 响应式图片工具
export class ResponsiveImage {
  // 创建响应式图片源
  static createSources(imagePath: string, breakpoints: Record<string, { width: number; quality?: number; format?: string }> = {}) {
    const sources: Array<{ media: string; srcset: string; type: string }> = [];

    Object.entries(breakpoints).forEach(([breakpoint, config]) => {
      const { width, quality = 80, format = "webp" } = config;
      const mediaQuery = `(min-width: ${BREAKPOINTS[breakpoint as keyof typeof BREAKPOINTS]})`;

      sources.push({
        media: mediaQuery,
        srcset: `${imagePath}?w=${width}&q=${quality}&f=${format}`,
        type: `image/${format}`,
      });
    });

    return sources;
  }

  // 获取适合当前屏幕的图片尺寸
  static getOptimalSize(baseWidth: number, currentBreakpoint: string): number {
    const multipliers: Record<string, number> = {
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
  static createResponsiveFontSize(config: Record<string, string>) {
    const styles: Record<string, string | Record<string, string>> = {};

    Object.entries(config).forEach(([breakpoint, fontSize]) => {
      if (breakpoint === "default") {
        styles.fontSize = fontSize;
      } else {
        const mediaQuery = `@media (min-width: ${BREAKPOINTS[breakpoint as keyof typeof BREAKPOINTS]})`;
        styles[mediaQuery] = { fontSize };
      }
    });

    return styles;
  }

  // 获取适合当前屏幕的文本长度
  static getOptimalTextLength(baseLength: number, currentBreakpoint: string): number {
    const multipliers: Record<string, number> = {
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
  static truncateText(text: string, maxLength: number, suffix: string = "..."): string {
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength - suffix.length) + suffix;
  }
}

// 响应式间距工具
export class ResponsiveSpacing {
  // 创建响应式间距
  static createResponsiveSpacing(property: string, config: Record<string, string | number>) {
    const styles: Record<string, string | number | Record<string, string | number>> = {};

    Object.entries(config).forEach(([breakpoint, value]) => {
      if (breakpoint === "default") {
        styles[property] = value;
      } else {
        const mediaQuery = `@media (min-width: ${BREAKPOINTS[breakpoint as keyof typeof BREAKPOINTS]})`;
        styles[mediaQuery] = { [property]: value };
      }
    });

    return styles;
  }

  // 获取适合当前屏幕的间距
  static getOptimalSpacing(baseSpacing: number, currentBreakpoint: string): number {
    const multipliers: Record<string, number> = {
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
  static isTouchDevice(): boolean {
    return "ontouchstart" in window || navigator.maxTouchPoints > 0;
  }

  static hasHover(): boolean {
    return window.matchMedia("(hover: hover)").matches;
  }

  static hasFinePointer(): boolean {
    return window.matchMedia("(pointer: fine)").matches;
  }

  // 获取设备类型
  static getDeviceType(): "mobile" | "tablet" | "desktop" {
    const isTouch = this.isTouchDevice();
    const width = window.innerWidth;

    if (width < 768) {
      return "mobile";
    } else if (width < 1024 && isTouch) {
      return "tablet";
    } else {
      return "desktop";
    }
  }
}

// 响应式工具函数
export const ResponsiveUtils = {
  // 获取当前视口信息
  getViewportInfo(): { width: number; height: number; devicePixelRatio: number; orientation: "landscape" | "portrait" } {
    return {
      width: window.innerWidth,
      height: window.innerHeight,
      devicePixelRatio: window.devicePixelRatio || 1,
      orientation:
        window.innerWidth > window.innerHeight ? "landscape" : "portrait",
    };
  },

  // 检查是否为移动设备
  isMobile(): boolean {
    return window.innerWidth < parseInt(BREAKPOINTS.md);
  },

  // 检查是否为平板设备
  isTablet(): boolean {
    const width = window.innerWidth;
    return (
      width >= parseInt(BREAKPOINTS.md) && width < parseInt(BREAKPOINTS.lg)
    );
  },

  // 检查是否为桌面设备
  isDesktop(): boolean {
    return window.innerWidth >= parseInt(BREAKPOINTS.lg);
  },

  // 创建媒体查询
  createMediaQuery(breakpoint: string, type: "min" | "max" = "min"): string {
    const value = BREAKPOINTS[breakpoint as keyof typeof BREAKPOINTS];
    return `(${type}-width: ${value})`;
  },

  // 监听媒体查询变化
  watchMediaQuery(query: string, callback: (mq: MediaQueryList) => void): () => void {
    const mediaQuery = window.matchMedia(query);
    mediaQuery.addEventListener("change", callback as unknown as EventListener);

    // 立即执行一次
    callback(mediaQuery);

    // 返回清理函数
    return () => {
      mediaQuery.removeEventListener("change", callback as unknown as EventListener);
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
