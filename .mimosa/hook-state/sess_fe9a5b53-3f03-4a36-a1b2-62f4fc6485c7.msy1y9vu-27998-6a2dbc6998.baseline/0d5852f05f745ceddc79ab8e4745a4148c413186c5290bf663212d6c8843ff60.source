/**
 * 主题性能优化工具 - Theme Performance Optimizer
 *
 * 功能:
 * - 主题切换性能优化
 * - will-change属性管理
 * - 设备性能检测
 * - 批量CSS变量更新
 * - 过渡样式生命周期管理
 *
 * 需求: 1.1, 4.1, 4.3, 4.4
 */

const PERFORMANCE_CONFIG = {
  cache: { maxSize: 50, ttl: 24 * 60 * 60 * 1000 },
  monitoring: { enabled: false },
  optimization: { debounceDelay: 150, throttleDelay: 100 },
  transition: {
    duration: 200, // 过渡时长(ms) - 需求1.1
    properties: ["background-color", "border-color", "color", "box-shadow"],
    willChangeTargets: [
      ".charts-section",
      ".el-table",
      ".stats-card",
      ".stat-card",
      ".el-card",
      '[class*="chart"]',
      ".recent-activity",
    ],
  },
  performance: {
    // 性能检测阈值
    highPerformanceThreshold: 60, // FPS
    mediumPerformanceThreshold: 30,
    memoryThreshold: 4 * 1024 * 1024 * 1024, // 4GB
  },
};

// 过渡样式ID
const TRANSITION_STYLE_ID = "theme-performance-transition-style";
const WILL_CHANGE_CLASS = "theme-will-change-optimized";

class ThemeCacheManager {
  cache: Map<string, unknown>;

  constructor() {
    this.cache = new Map();
  }

  get(key: string) {
    return this.cache.get(key);
  }

  set(key: string, value: unknown) {
    this.cache.set(key, value);
  }

  clear() {
    this.cache.clear();
  }
}

type PerformanceLevel = "high" | "medium" | "low";

class ThemePerformanceOptimizer {
  cacheManager: ThemeCacheManager;
  metrics: Map<string, number>;
  isTransitioning: boolean;
  devicePerformance: PerformanceLevel | null;
  willChangeElements: Set<HTMLElement>;

  constructor() {
    this.cacheManager = new ThemeCacheManager();
    this.metrics = new Map();
    this.isTransitioning = false;
    this.devicePerformance = null;
    this.willChangeElements = new Set();
  }

  /**
   * 准备主题切换过渡
   * 为复杂组件添加will-change属性以优化渲染
   * 需求: 4.1
   */
  prepareTransition() {
    if (this.isTransitioning) {
      return;
    }

    this.isTransitioning = true;
    const startTime = performance.now();

    // 检测设备性能，决定是否使用优化
    const performanceLevel = this.detectDevicePerformance();

    // 低性能设备跳过will-change优化
    if (performanceLevel === "low") {
      this.metrics.set("prepareTime", performance.now() - startTime);
      return;
    }

    // 为复杂组件添加will-change属性
    this._addWillChangeToTargets();

    // 添加过渡样式
    this._injectTransitionStyle();

    // 添加过渡类到html元素
    document.documentElement.classList.add("theme-transitioning");

    this.metrics.set("prepareTime", performance.now() - startTime);
  }

  /**
   * 清理过渡状态
   * 移除临时过渡样式和will-change属性
   * 需求: 1.4, 4.4
   */
  cleanupTransition() {
    if (!this.isTransitioning) {
      return;
    }

    const startTime = performance.now();

    // 使用requestAnimationFrame确保在下一帧清理
    requestAnimationFrame(() => {
      // 移除will-change属性
      this._removeWillChangeFromTargets();

      // 移除过渡样式
      this._removeTransitionStyle();

      // 移除过渡类
      document.documentElement.classList.remove("theme-transitioning");

      this.isTransitioning = false;
      this.metrics.set("cleanupTime", performance.now() - startTime);
    });
  }

  /**
   * 检测设备性能级别
   * 需求: 4.5
   * @returns {'high' | 'medium' | 'low'} 性能级别
   */
  detectDevicePerformance(): PerformanceLevel {
    // 如果已经检测过，返回缓存结果
    if (this.devicePerformance) {
      return this.devicePerformance;
    }

    let score = 0;

    // 1. 检测硬件并发数 (CPU核心数)
    const hardwareConcurrency = navigator.hardwareConcurrency || 2;
    if (hardwareConcurrency >= 8) {
      score += 3;
    } else if (hardwareConcurrency >= 4) {
      score += 2;
    } else {
      score += 1;
    }

    // 2. 检测设备内存 (如果可用)
    const deviceMemory = (navigator as Navigator & {
      deviceMemory?: number;
    }).deviceMemory;
    if (deviceMemory) {
      if (deviceMemory >= 8) {
        score += 3;
      } else if (deviceMemory >= 4) {
        score += 2;
      } else {
        score += 1;
      }
    } else {
      // 默认中等
      score += 2;
    }

    // 3. 检测是否为移动设备
    const isMobile =
      /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
        navigator.userAgent,
      );
    if (isMobile) {
      score -= 1;
    }

    // 4. 检测是否启用了减少动画偏好
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    if (prefersReducedMotion) {
      this.devicePerformance = "low";
      return "low";
    }

    // 5. 检测连接类型 (如果可用)
    const connection = (navigator as Navigator & {
      connection?: { effectiveType: string };
    }).connection;
    if (connection) {
      const effectiveType = connection.effectiveType;
      if (effectiveType === "4g") {
        score += 1;
      } else if (effectiveType === "2g" || effectiveType === "slow-2g") {
        score -= 1;
      }
    }

    // 根据分数确定性能级别
    let level: PerformanceLevel;
    if (score >= 7) {
      level = "high";
    } else if (score >= 4) {
      level = "medium";
    } else {
      level = "low";
    }
    this.devicePerformance = level;

    return level;
  }

  /**
   * 批量更新CSS变量
   * 需求: 4.3
   * @param {Record<string, string>} variables - CSS变量键值对
   */
  batchUpdateCSSVariables(variables: Record<string, string>) {
    if (!variables || typeof variables !== "object") {
      return;
    }

    const startTime = performance.now();
    const root = document.documentElement;

    // 使用requestAnimationFrame批量更新，避免多次重绘
    requestAnimationFrame(() => {
      // 批量设置CSS变量
      Object.entries(variables).forEach(([key, value]) => {
        root.style.setProperty(key, value ?? null);
      });

      this.metrics.set("batchUpdateTime", performance.now() - startTime);
    });
  }

  /**
   * 获取优化后的过渡配置
   * @returns {Object} 过渡配置
   */
  getTransitionConfig() {
    const performanceLevel = this.detectDevicePerformance();

    // 根据性能级别调整配置
    switch (performanceLevel) {
      case "high":
        return {
          duration: PERFORMANCE_CONFIG.transition.duration,
          useGPU: true,
          properties: PERFORMANCE_CONFIG.transition.properties,
          willChangeTargets: PERFORMANCE_CONFIG.transition.willChangeTargets,
        };
      case "medium":
        return {
          duration: 150,
          useGPU: true,
          properties: ["background-color", "color"],
          willChangeTargets: [".stats-card", ".stat-card"],
        };
      case "low":
      default:
        return {
          duration: 0,
          useGPU: false,
          properties: [],
          willChangeTargets: [],
        };
    }
  }

  /**
   * 执行主题切换
   * @param {string} theme - 主题名称
   * @returns {Promise<Object>} 切换结果
   */
  async executeTransition(theme: string) {
    const startTime = performance.now();

    // 准备过渡
    this.prepareTransition();

    // 应用主题
    const result = await this.applyTheme(theme);

    // 等待过渡完成后清理
    const config = this.getTransitionConfig();
    setTimeout(() => {
      this.cleanupTransition();
    }, config.duration);

    this.metrics.set("totalTransitionTime", performance.now() - startTime);

    return result;
  }

  async applyTheme(
    themeName: string,
  ): Promise<{ name: string; variables: Record<string, string>; css: string }> {
    return { name: themeName, variables: {}, css: "" };
  }

  getPerformanceReport() {
    return {
      cacheStats: { size: this.cacheManager.cache.size, hitRate: 0 },
      loadingStats: { averageLoadTime: 0, totalLoads: 0 },
      memoryUsage: null,
      metrics: Object.fromEntries(this.metrics),
      devicePerformance: this.devicePerformance,
      isTransitioning: this.isTransitioning,
    };
  }

  /**
   * 重置性能检测缓存
   * 用于测试或设备状态变化时
   */
  resetPerformanceCache() {
    this.devicePerformance = null;
  }

  // ============ 私有方法 ============

  /**
   * 为目标元素添加will-change属性
   * @private
   */
  _addWillChangeToTargets() {
    const config = this.getTransitionConfig();
    const willChangeValue = config.useGPU
      ? "transform, opacity, background-color, border-color, color"
      : "background-color, border-color, color";

    config.willChangeTargets.forEach((selector) => {
      try {
        const elements = document.querySelectorAll<HTMLElement>(selector);
        elements.forEach((el) => {
          el.style.willChange = willChangeValue;
          el.classList.add(WILL_CHANGE_CLASS);
          this.willChangeElements.add(el);
        });
      } catch (e) {
        // 忽略无效选择器
      }
    });
  }

  /**
   * 从目标元素移除will-change属性
   * @private
   */
  _removeWillChangeFromTargets() {
    this.willChangeElements.forEach((el) => {
      if (el && el.style) {
        el.style.willChange = "";
        el.classList.remove(WILL_CHANGE_CLASS);
      }
    });
    this.willChangeElements.clear();
  }

  /**
   * 注入过渡样式
   * @private
   */
  _injectTransitionStyle() {
    // 移除已存在的样式
    this._removeTransitionStyle();

    const config = this.getTransitionConfig();

    // 低性能设备不添加过渡样式
    if (config.duration === 0) {
      return;
    }

    const style = document.createElement("style");
    style.id = TRANSITION_STYLE_ID;

    // 构建过渡属性字符串
    const transitionProperties = config.properties
      .map((prop) => `${prop} ${config.duration}ms ease`)
      .join(", ");

    style.textContent = `
      /* 主题切换过渡样式 - 自动生成 */
      .theme-transitioning,
      .theme-transitioning *,
      .theme-transitioning *::before,
      .theme-transitioning *::after {
        transition: ${transitionProperties} !important;
      }
      
      /* GPU加速优化 */
      .${WILL_CHANGE_CLASS} {
        transform: translateZ(0);
        backface-visibility: hidden;
      }
      
      /* 减少动画偏好支持 */
      @media (prefers-reduced-motion: reduce) {
        .theme-transitioning,
        .theme-transitioning *,
        .theme-transitioning *::before,
        .theme-transitioning *::after {
          transition: none !important;
        }
      }
    `;

    document.head.appendChild(style);
  }

  /**
   * 移除过渡样式
   * @private
   */
  _removeTransitionStyle() {
    const existingStyle = document.getElementById(TRANSITION_STYLE_ID);
    if (existingStyle) {
      existingStyle.remove();
    }
  }

  debounce(func: (...args: unknown[]) => void, wait: number) {
    let timeout: ReturnType<typeof setTimeout> | null = null;
    return function (...args: unknown[]) {
      if (timeout) clearTimeout(timeout);
      timeout = setTimeout(() => func(...args), wait);
    };
  }

  throttle(func: (...args: unknown[]) => void, limit: number) {
    let inThrottle = false;
    return function (this: unknown, ...args: unknown[]) {
      if (!inThrottle) {
        func.apply(this, args);
        inThrottle = true;
        setTimeout(() => (inThrottle = false), limit);
      }
    };
  }
}

export const themePerformanceOptimizer = new ThemePerformanceOptimizer();

export const themePerformanceUtils = {
  // 主题应用
  applyTheme: (themeName: string) =>
    themePerformanceOptimizer.applyTheme(themeName),
  preloadTheme: () => Promise.resolve(),

  // 过渡管理
  prepareTransition: () => themePerformanceOptimizer.prepareTransition(),
  cleanupTransition: () => themePerformanceOptimizer.cleanupTransition(),
  executeTransition: (theme: string) =>
    themePerformanceOptimizer.executeTransition(theme),

  // 性能检测
  detectDevicePerformance: () =>
    themePerformanceOptimizer.detectDevicePerformance(),
  getTransitionConfig: () => themePerformanceOptimizer.getTransitionConfig(),
  resetPerformanceCache: () =>
    themePerformanceOptimizer.resetPerformanceCache(),

  // CSS变量批量更新
  batchUpdateCSSVariables: (variables: Record<string, string>) =>
    themePerformanceOptimizer.batchUpdateCSSVariables(variables),

  // 报告和缓存
  getReport: () => themePerformanceOptimizer.getPerformanceReport(),
  clearCache: () => themePerformanceOptimizer.cacheManager.clear(),
  getCacheStats: () => ({
    size: themePerformanceOptimizer.cacheManager.cache.size,
    maxSize: PERFORMANCE_CONFIG.cache.maxSize,
  }),

  // 状态查询
  isTransitioning: () => themePerformanceOptimizer.isTransitioning,
};

export function useThemePerformance() {
  return {
    themePerformanceOptimizer,
    themePerformanceUtils,
    PERFORMANCE_CONFIG,
    // 便捷方法
    prepareTransition: () => themePerformanceOptimizer.prepareTransition(),
    cleanupTransition: () => themePerformanceOptimizer.cleanupTransition(),
    detectDevicePerformance: () =>
      themePerformanceOptimizer.detectDevicePerformance(),
    batchUpdateCSSVariables: (variables: Record<string, string>) =>
      themePerformanceOptimizer.batchUpdateCSSVariables(variables),
  };
}

export default {
  ThemePerformanceOptimizer,
  ThemeCacheManager,
  themePerformanceOptimizer,
  themePerformanceUtils,
  useThemePerformance,
  PERFORMANCE_CONFIG,
  TRANSITION_STYLE_ID,
  WILL_CHANGE_CLASS,
};
