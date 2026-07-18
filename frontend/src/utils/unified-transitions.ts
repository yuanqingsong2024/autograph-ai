/**
 * Unified Transitions System - 统一过渡动画系统
 *
 * 功能:
 * - 0.3s ease 统一过渡
 * - 状态变化动画
 * - 页面切换动画
 * - 性能优化
 *
 * 需求: 1.5 (0.3s ease过渡、状态变化动画、页面切换动画)
 */

/**
 * 过渡配置
 */
export const TRANSITION_CONFIG = {
  // 过渡时长
  DURATION: {
    INSTANT: 0,
    FAST: 150,
    NORMAL: 300,
    SLOW: 500,
    SLOWER: 800,
  },

  // 缓动函数
  EASING: {
    LINEAR: "linear",
    EASE: "ease",
    EASE_IN: "ease-in",
    EASE_OUT: "ease-out",
    EASE_IN_OUT: "ease-in-out",
    SMOOTH: "cubic-bezier(0.4, 0, 0.2, 1)",
    BOUNCE: "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
    SPRING: "cubic-bezier(0.175, 0.885, 0.32, 1.275)",
    ELASTIC: "cubic-bezier(0.175, 0.885, 0.32, 1.275)",
  },

  // 过渡属性
  PROPERTIES: {
    ALL: "all",
    BACKGROUND: "background-color",
    COLOR: "color",
    BORDER: "border-color",
    SHADOW: "box-shadow",
    TRANSFORM: "transform",
    OPACITY: "opacity",
    WIDTH: "width",
    HEIGHT: "height",
  },
};

/** 过渡记录 */
interface TransitionRecord {
  element: EventTarget;
  property: string;
  startTime: number;
}

/**
 * 统一过渡管理器
 */
export class UnifiedTransitionManager {
  /** 样式元素 */
  private transitionStyle: HTMLStyleElement | null = null;
  /** 活跃过渡记录 */
  private activeTransitions = new Map<string, TransitionRecord>();

  constructor() {
    this.init();
  }

  /**
   * 初始化
   */
  init(): void {
    this.createGlobalTransitionStyles();
    this.setupTransitionTracking();
  }

  /**
   * 创建全局过渡样式
   */
  createGlobalTransitionStyles(): void {
    if (this.transitionStyle) {
      return;
    }

    const style = document.createElement("style");
    style.id = "unified-transitions-style";
    style.textContent = `
      /* ===== 全局过渡基础 ===== */
      
      /* 标准过渡 - 0.3s ease */
      .transition-standard {
        transition: all 0.3s ease;
      }

      /* 快速过渡 - 0.15s ease */
      .transition-fast {
        transition: all 0.15s ease;
      }

      /* 缓慢过渡 - 0.5s ease */
      .transition-slow {
        transition: all 0.5s ease;
      }

      /* 特定属性过渡 */
      .transition-colors {
        transition: background-color 0.3s ease, 
                    color 0.3s ease, 
                    border-color 0.3s ease,
                    fill 0.3s ease,
                    stroke 0.3s ease;
      }

      .transition-transform {
        transition: transform 0.3s ease;
      }

      .transition-opacity {
        transition: opacity 0.3s ease;
      }

      .transition-shadow {
        transition: box-shadow 0.3s ease;
      }

      .transition-size {
        transition: width 0.3s ease, height 0.3s ease;
      }

      /* ===== 状态变化动画 ===== */

      /* 悬停状态 */
      .state-hover {
        transition: all 0.3s ease;
      }

      .state-hover:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
      }

      /* 活跃状态 */
      .state-active {
        transition: all 0.3s ease;
      }

      .state-active.is-active {
        color: var(--theme-primary);
        border-color: var(--theme-primary);
      }

      /* 禁用状态 */
      .state-disabled {
        transition: all 0.3s ease;
      }

      .state-disabled:disabled,
      .state-disabled.is-disabled {
        opacity: 0.5;
        cursor: not-allowed;
      }

      /* 加载状态 */
      .state-loading {
        transition: all 0.3s ease;
      }

      .state-loading.is-loading {
        opacity: 0.7;
        pointer-events: none;
      }

      /* 错误状态 */
      .state-error {
        transition: all 0.3s ease;
      }

      .state-error.is-error {
        border-color: var(--theme-danger);
        color: var(--theme-danger);
      }

      /* 成功状态 */
      .state-success {
        transition: all 0.3s ease;
      }

      .state-success.is-success {
        border-color: var(--theme-success);
        color: var(--theme-success);
      }

      /* ===== 页面切换动画 ===== */

      /* 页面进入 */
      .page-enter-active {
        animation: pageEnter 0.3s ease forwards;
      }

      @keyframes pageEnter {
        from {
          opacity: 0;
          transform: translateY(10px);
        }
        to {
          opacity: 1;
          transform: translateY(0);
        }
      }

      /* 页面离开 */
      .page-leave-active {
        animation: pageLeave 0.3s ease forwards;
      }

      @keyframes pageLeave {
        from {
          opacity: 1;
          transform: translateY(0);
        }
        to {
          opacity: 0;
          transform: translateY(-10px);
        }
      }

      /* 页面淡入淡出 */
      .page-fade-enter-active {
        animation: pageFadeEnter 0.3s ease forwards;
      }

      @keyframes pageFadeEnter {
        from {
          opacity: 0;
        }
        to {
          opacity: 1;
        }
      }

      .page-fade-leave-active {
        animation: pageFadeLeave 0.3s ease forwards;
      }

      @keyframes pageFadeLeave {
        from {
          opacity: 1;
        }
        to {
          opacity: 0;
        }
      }

      /* 页面滑入 */
      .page-slide-enter-active {
        animation: pageSlideEnter 0.3s ease forwards;
      }

      @keyframes pageSlideEnter {
        from {
          opacity: 0;
          transform: translateX(30px);
        }
        to {
          opacity: 1;
          transform: translateX(0);
        }
      }

      .page-slide-leave-active {
        animation: pageSlideLeave 0.3s ease forwards;
      }

      @keyframes pageSlideLeave {
        from {
          opacity: 1;
          transform: translateX(0);
        }
        to {
          opacity: 0;
          transform: translateX(-30px);
        }
      }

      /* ===== 组件过渡 ===== */

      /* 模态框过渡 */
      .modal-enter-active {
        animation: modalEnter 0.3s ease forwards;
      }

      @keyframes modalEnter {
        from {
          opacity: 0;
          transform: scale(0.95);
        }
        to {
          opacity: 1;
          transform: scale(1);
        }
      }

      .modal-leave-active {
        animation: modalLeave 0.3s ease forwards;
      }

      @keyframes modalLeave {
        from {
          opacity: 1;
          transform: scale(1);
        }
        to {
          opacity: 0;
          transform: scale(0.95);
        }
      }

      /* 下拉菜单过渡 */
      .dropdown-enter-active {
        animation: dropdownEnter 0.3s ease forwards;
      }

      @keyframes dropdownEnter {
        from {
          opacity: 0;
          transform: translateY(-10px);
        }
        to {
          opacity: 1;
          transform: translateY(0);
        }
      }

      .dropdown-leave-active {
        animation: dropdownLeave 0.3s ease forwards;
      }

      @keyframes dropdownLeave {
        from {
          opacity: 1;
          transform: translateY(0);
        }
        to {
          opacity: 0;
          transform: translateY(-10px);
        }
      }

      /* 通知过渡 */
      .notification-enter-active {
        animation: notificationEnter 0.3s ease forwards;
      }

      @keyframes notificationEnter {
        from {
          opacity: 0;
          transform: translateX(30px);
        }
        to {
          opacity: 1;
          transform: translateX(0);
        }
      }

      .notification-leave-active {
        animation: notificationLeave 0.3s ease forwards;
      }

      @keyframes notificationLeave {
        from {
          opacity: 1;
          transform: translateX(0);
        }
        to {
          opacity: 0;
          transform: translateX(30px);
        }
      }

      /* ===== 减少动画支持 ===== */
      @media (prefers-reduced-motion: reduce) {
        .transition-standard,
        .transition-fast,
        .transition-slow,
        .transition-colors,
        .transition-transform,
        .transition-opacity,
        .transition-shadow,
        .transition-size,
        .state-hover,
        .state-active,
        .state-disabled,
        .state-loading,
        .state-error,
        .state-success,
        .page-enter-active,
        .page-leave-active,
        .page-fade-enter-active,
        .page-fade-leave-active,
        .page-slide-enter-active,
        .page-slide-leave-active,
        .modal-enter-active,
        .modal-leave-active,
        .dropdown-enter-active,
        .dropdown-leave-active,
        .notification-enter-active,
        .notification-leave-active {
          animation-duration: 1ms !important;
          transition-duration: 1ms !important;
        }
      }
    `;

    document.head.appendChild(style);
    this.transitionStyle = style;
  }

  /**
   * 设置过渡追踪
   */
  setupTransitionTracking(): void {
    document.addEventListener("transitionstart", (e) => {
      if (!e.target) return;
      const id = this.getElementId(e.target);
      this.activeTransitions.set(id, {
        element: e.target,
        property: e.propertyName,
        startTime: Date.now(),
      });
    });

    document.addEventListener("transitionend", (e) => {
      if (!e.target) return;
      const id = this.getElementId(e.target);
      this.activeTransitions.delete(id);
    });

    document.addEventListener("transitioncancel", (e) => {
      if (!e.target) return;
      const id = this.getElementId(e.target);
      this.activeTransitions.delete(id);
    });
  }

  /**
   * 获取元素ID
   * @param {Element} element - 元素
   * @returns {string}
   */
  getElementId(element: EventTarget | null): string {
    const el = element as Element | null;
    return (el && el.id) || `element_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 创建过渡字符串
   * @param {string|string[]} properties - 属性
   * @param {number} duration - 时长
   * @param {string} easing - 缓动函数
   * @returns {string}
   */
  createTransition(
    properties: string | string[] = "all",
    duration = 300,
    easing = "ease",
  ): string {
    if (Array.isArray(properties)) {
      return properties
        .map((prop) => `${prop} ${duration}ms ${easing}`)
        .join(", ");
    }
    return `${properties} ${duration}ms ${easing}`;
  }

  /**
   * 应用过渡到元素
   * @param {HTMLElement} element - 元素
   * @param {string} className - 类名
   * @param {number} duration - 时长
   */
  applyTransition(
    element: HTMLElement,
    className = "transition-standard",
    duration = 300,
  ): void {
    element.classList.add(className);

    // 如果需要自定义时长,创建内联样式
    if (duration !== 300) {
      const transition = this.createTransition("all", duration, "ease");
      element.style.transition = transition;
    }
  }

  /**
   * 移除过渡
   * @param {HTMLElement} element - 元素
   * @param {string} className - 类名
   */
  removeTransition(element: HTMLElement, className = "transition-standard"): void {
    element.classList.remove(className);
    element.style.transition = "";
  }

  /**
   * 等待过渡完成
   * @param {HTMLElement} element - 元素
   * @param {number} timeout - 超时时间
   * @returns {Promise<void>}
   */
  waitForTransition(element: HTMLElement, timeout = 1000): Promise<void> {
    return new Promise<void>((resolve) => {
      const handleTransitionEnd = () => {
        element.removeEventListener("transitionend", handleTransitionEnd);
        element.removeEventListener("transitioncancel", handleTransitionEnd);
        clearTimeout(timeoutId);
        resolve();
      };

      const timeoutId = setTimeout(() => {
        element.removeEventListener("transitionend", handleTransitionEnd);
        element.removeEventListener("transitioncancel", handleTransitionEnd);
        resolve();
      }, timeout);

      element.addEventListener("transitionend", handleTransitionEnd);
      element.addEventListener("transitioncancel", handleTransitionEnd);
    });
  }

  /**
   * 获取活跃过渡数量
   * @returns {number}
   */
  getActiveTransitionCount(): number {
    return this.activeTransitions.size;
  }

  /**
   * 获取所有活跃过渡
   * @returns {TransitionRecord[]}
   */
  getActiveTransitions(): TransitionRecord[] {
    return Array.from(this.activeTransitions.values());
  }
}

/**
 * 创建全局实例
 */
export const unifiedTransitionManager = new UnifiedTransitionManager();

/**
 * 便捷函数
 */
export const createTransition = (
  properties: string | string[],
  duration?: number,
  easing?: string,
) =>
  unifiedTransitionManager.createTransition(properties, duration, easing);

export const applyTransition = (
  element: HTMLElement,
  className?: string,
  duration?: number,
) =>
  unifiedTransitionManager.applyTransition(element, className, duration);

export const removeTransition = (element: HTMLElement, className?: string) =>
  unifiedTransitionManager.removeTransition(element, className);

export const waitForTransition = (element: HTMLElement, timeout?: number) =>
  unifiedTransitionManager.waitForTransition(element, timeout);

export const getActiveTransitionCount = () =>
  unifiedTransitionManager.getActiveTransitionCount();

export default unifiedTransitionManager;
