/**
 * Theme Transition Manager - 主题过渡管理器
 *
 * 功能:
 * - 平滑的主题切换过渡
 * - 无闪烁切换
 * - 视觉一致性保证
 * - 性能优化
 *
 * 需求: 1.4 (平滑的主题过渡、保持视觉一致性、无闪烁切换)
 */

/** ThemeTransitionManager 构造选项 */
interface ThemeTransitionOptions {
  transitionDuration?: number;
  enableFlash?: boolean;
  preloadTheme?: boolean;
}

/** 主题事件监听回调 */
type ThemeTransitionListener = (
  event: string,
  data: Record<string, unknown>,
) => void;

/**
 * 主题过渡管理器类
 */
export class ThemeTransitionManager {
  options: Required<ThemeTransitionOptions>;
  isTransitioning: boolean;
  currentTheme: string | null;
  transitionStyle: HTMLStyleElement | null;
  preloadedThemes: Map<string, boolean>;
  listeners: Set<ThemeTransitionListener>;

  constructor(options: ThemeTransitionOptions = {}) {
    this.options = {
      transitionDuration: 300, // 过渡时长(ms)
      enableFlash: false, // 是否启用闪烁防护
      preloadTheme: true, // 是否预加载主题
      ...options,
    };

    this.isTransitioning = false;
    this.currentTheme = null;
    this.transitionStyle = null;
    this.preloadedThemes = new Map();
    this.listeners = new Set();

    this.init();
  }

  /**
   * 初始化
   */
  init() {
    this.createTransitionStyle();
    this.setupThemePreloading();
  }

  /**
   * 创建过渡样式
   */
  createTransitionStyle() {
    if (this.transitionStyle) {
      return;
    }

    const style = document.createElement("style");
    style.id = "theme-transition-style";
    style.textContent = `
      /* 主题过渡基础 */
      html.theme-transitioning {
        transition: background-color ${this.options.transitionDuration}ms ease,
                    color ${this.options.transitionDuration}ms ease;
      }

      html.theme-transitioning,
      html.theme-transitioning * {
        transition: background-color ${this.options.transitionDuration}ms ease,
                    border-color ${this.options.transitionDuration}ms ease,
                    color ${this.options.transitionDuration}ms ease,
                    box-shadow ${this.options.transitionDuration}ms ease,
                    fill ${this.options.transitionDuration}ms ease,
                    stroke ${this.options.transitionDuration}ms ease !important;
      }

      /* 防止闪烁 */
      html.theme-transitioning::before {
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: transparent;
        pointer-events: none;
        z-index: 9999;
      }

      /* 过渡完成后移除过渡类 */
      html:not(.theme-transitioning),
      html:not(.theme-transitioning) * {
        transition: none;
      }

      /* 减少动画偏好支持 */
      @media (prefers-reduced-motion: reduce) {
        html.theme-transitioning,
        html.theme-transitioning * {
          transition-duration: 1ms !important;
        }
      }
    `;

    document.head.appendChild(style);
    this.transitionStyle = style;
  }

  /**
   * 设置主题预加载
   */
  setupThemePreloading() {
    if (!this.options.preloadTheme) {
      return;
    }

    // 预加载所有主题的CSS变量
    this.preloadTheme("light");
    this.preloadTheme("dark");
  }

  /**
   * 预加载主题
   * @param {string} theme - 主题名称
   */
  preloadTheme(theme: string) {
    if (this.preloadedThemes.has(theme)) {
      return;
    }

    // 创建隐藏的元素来预加载主题
    const preloadElement = document.createElement("div");
    preloadElement.style.display = "none";
    preloadElement.setAttribute("data-theme", theme);
    document.body.appendChild(preloadElement);

    // 获取计算后的样式以触发CSS加载
    const computedStyle = window.getComputedStyle(preloadElement);
    computedStyle.backgroundColor; // 触发样式计算

    // 移除预加载元素
    document.body.removeChild(preloadElement);

    this.preloadedThemes.set(theme, true);
  }

  /**
   * 切换主题(带过渡)
   * @param {string} newTheme - 新主题
   * @param {Function} applyThemeFn - 应用主题的函数
   * @returns {Promise}
   */
  async switchTheme(
    newTheme: string,
    applyThemeFn: (theme: string) => Promise<void> | void,
  ) {
    if (this.isTransitioning) {
      console.warn("Theme transition already in progress");
      return;
    }

    if (this.currentTheme === newTheme) {
      return;
    }

    this.isTransitioning = true;
    const html = document.documentElement;

    try {
      // 1. 预加载新主题
      if (this.options.preloadTheme) {
        this.preloadTheme(newTheme);
      }

      // 2. 添加过渡类
      html.classList.add("theme-transitioning");

      // 3. 应用新主题
      await applyThemeFn(newTheme);
      this.currentTheme = newTheme;

      // 4. 等待过渡完成
      await this.waitForTransition();

      // 5. 移除过渡类
      html.classList.remove("theme-transitioning");

      // 6. 通知监听器
      this.notifyListeners("theme-switched", { theme: newTheme });

      return newTheme;
    } catch (error) {
      console.error("Theme switch failed:", error);
      html.classList.remove("theme-transitioning");
      throw error;
    } finally {
      this.isTransitioning = false;
    }
  }

  /**
   * 等待过渡完成
   * @returns {Promise}
   */
  waitForTransition(): Promise<void> {
    return new Promise((resolve) => {
      setTimeout(resolve, this.options.transitionDuration);
    });
  }

  /**
   * 立即切换主题(无过渡)
   * @param {string} newTheme - 新主题
   * @param {Function} applyThemeFn - 应用主题的函数
   */
  switchThemeImmediate(
    newTheme: string,
    applyThemeFn: (theme: string) => void,
  ) {
    const html = document.documentElement;
    html.classList.add("no-theme-transition");

    try {
      applyThemeFn(newTheme);
      this.currentTheme = newTheme;
      this.notifyListeners("theme-switched", { theme: newTheme });
    } finally {
      // 使用 requestAnimationFrame 确保样式已应用
      requestAnimationFrame(() => {
        html.classList.remove("no-theme-transition");
      });
    }
  }

  /**
   * 防止闪烁
   * 在页面加载时应用保存的主题,防止闪烁
   * @param {Function} getThemeFn - 获取主题的函数
   * @param {Function} applyThemeFn - 应用主题的函数
   */
  preventFlash(
    getThemeFn: () => string | null,
    applyThemeFn: (theme: string) => void,
  ) {
    const html = document.documentElement;

    // 添加防闪烁类
    html.classList.add("no-theme-transition");

    // 获取保存的主题
    const savedTheme = getThemeFn();

    // 立即应用主题
    if (savedTheme) {
      applyThemeFn(savedTheme);
      this.currentTheme = savedTheme;
    }

    // 移除防闪烁类
    requestAnimationFrame(() => {
      html.classList.remove("no-theme-transition");
    });
  }

  /**
   * 添加监听器
   * @param {Function} callback - 回调函数
   * @returns {Function} 取消监听的函数
   */
  addListener(callback: ThemeTransitionListener) {
    this.listeners.add(callback);
    return () => this.removeListener(callback);
  }

  /**
   * 移除监听器
   * @param {Function} callback - 回调函数
   */
  removeListener(callback: ThemeTransitionListener) {
    this.listeners.delete(callback);
  }

  /**
   * 通知监听器
   * @param {string} event - 事件名称
   * @param {Object} data - 事件数据
   */
  notifyListeners(event: string, data: Record<string, unknown>) {
    this.listeners.forEach((callback) => {
      try {
        callback(event, data);
      } catch (error) {
        console.error("Listener error:", error);
      }
    });
  }

  /**
   * 获取过渡时长
   * @returns {number}
   */
  getTransitionDuration() {
    return this.options.transitionDuration;
  }

  /**
   * 设置过渡时长
   * @param {number} duration - 时长(ms)
   */
  setTransitionDuration(duration: number) {
    this.options.transitionDuration = Math.max(0, Math.min(1000, duration));
    this.createTransitionStyle(); // 重新创建样式
  }

  /**
   * 是否正在过渡
   * @returns {boolean}
   */
  isInTransition() {
    return this.isTransitioning;
  }

  /**
   * 获取当前主题
   * @returns {string}
   */
  getCurrentTheme() {
    return this.currentTheme;
  }
}

/**
 * 创建全局实例
 */
export const themeTransitionManager = new ThemeTransitionManager({
  transitionDuration: 300,
  enableFlash: true,
  preloadTheme: true,
});

/**
 * 便捷函数
 */
export const switchTheme = (
  theme: string,
  applyFn: (theme: string) => Promise<void> | void,
) => themeTransitionManager.switchTheme(theme, applyFn);

export const switchThemeImmediate = (
  theme: string,
  applyFn: (theme: string) => void,
) => themeTransitionManager.switchThemeImmediate(theme, applyFn);

export const preventFlash = (
  getFn: () => string | null,
  applyFn: (theme: string) => void,
) => themeTransitionManager.preventFlash(getFn, applyFn);

export const addThemeTransitionListener = (callback: ThemeTransitionListener) =>
  themeTransitionManager.addListener(callback);

export const removeThemeTransitionListener = (callback: ThemeTransitionListener) =>
  themeTransitionManager.removeListener(callback);

export default themeTransitionManager;
