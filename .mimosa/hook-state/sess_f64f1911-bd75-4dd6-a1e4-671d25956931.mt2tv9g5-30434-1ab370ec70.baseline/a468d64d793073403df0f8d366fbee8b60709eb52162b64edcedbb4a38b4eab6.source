/**
 * 页面级动画工具 - Page Level Animation Utilities
 * 为发布页面提供统一的页面级动画效果
 */

import {
  globalAnimationConfig,
  globalAnimationManager,
  ANIMATION_PRESETS,
  animate,
} from "@/config/animation";

// 页面动画状态管理
class PageAnimationState {
  // 字段声明
  isPageLoading: boolean;
  loadedComponents: Set<string>;
  animationQueue: unknown[];
  currentPageTransition: Promise<void> | null;

  constructor() {
    this.isPageLoading = false;
    this.loadedComponents = new Set();
    this.animationQueue = [];
    this.currentPageTransition = null;
  }

  setPageLoading(loading: boolean) {
    this.isPageLoading = loading;
  }

  markComponentLoaded(componentId: string) {
    this.loadedComponents.add(componentId);
  }

  isComponentLoaded(componentId: string): boolean {
    return this.loadedComponents.has(componentId);
  }

  clearLoadedComponents() {
    this.loadedComponents.clear();
  }
}

// 页面动画管理器
export class PageAnimationManager {
  // 字段声明
  private state: PageAnimationState;
  private intersectionObserver: IntersectionObserver | null;

  constructor() {
    this.state = pageAnimationState;
    this.intersectionObserver = null;
    this.setupIntersectionObserver();
  }

  // 设置交叉观察器，用于检测元素进入视口
  getIntersectionObserver() {
    return this.intersectionObserver;
  }

  setupIntersectionObserver() {
    if (typeof window === "undefined" || !window.IntersectionObserver) {
      return;
    }

    this.intersectionObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const element = entry.target as HTMLElement;
            const animationType =
              element.dataset.enterAnimation || "COMPONENT_ENTER_BOTTOM";
            const delay = parseInt(element.dataset.animationDelay || "0") || 0;

            // 延迟执行动画
            setTimeout(() => {
              this.animateComponentEnter(element, animationType);
            }, delay);

            // 停止观察已动画的元素
            this.intersectionObserver?.unobserve(element);
          }
        });
      },
      {
        threshold: 0.1,
        rootMargin: "0px 0px -50px 0px",
      },
    );
  }

  // 页面加载动画
  async animatePageLoad(pageElement: HTMLElement) {
    if (!pageElement || this.state.isPageLoading) {
      return;
    }

    this.state.setPageLoading(true);

    try {
      // 设置初始状态
      pageElement.style.opacity = "0";
      pageElement.style.transform = "translateY(20px) scale(0.98)";
      pageElement.style.filter = "blur(2px)";

      // 等待一帧确保样式应用
      await new Promise((resolve) => requestAnimationFrame(resolve));

      // 执行页面入场动画
      await globalAnimationManager.createAnimation(
        pageElement,
        PAGE_ANIMATION_CONFIG.PAGE_ENTER.keyframes,
        {
          duration: globalAnimationConfig.getDuration(
            PAGE_ANIMATION_CONFIG.PAGE_ENTER.duration as any,
          ),
          easing: globalAnimationConfig.getEasing(
            PAGE_ANIMATION_CONFIG.PAGE_ENTER.easing as any,
          ),
          fill: "forwards",
        },
      );

      // 清除内联样式
      pageElement.style.opacity = "";
      pageElement.style.transform = "";
      pageElement.style.filter = "";
    } catch (error) {
      console.warn("Page load animation failed:", error);
    } finally {
      this.state.setPageLoading(false);
    }
  }

  // 页面切换动画
  async animatePageTransition(fromElement: HTMLElement | null, toElement: HTMLElement | null) {
    const existing = this.state.currentPageTransition;
    if (existing) {
      return existing;
    }

    const transition = this._performPageTransition(fromElement, toElement);
    this.state.currentPageTransition = transition;

    try {
      await transition;
    } finally {
      this.state.currentPageTransition = null;
    }
  }

  // 执行页面切换动画
  private async _performPageTransition(fromElement: HTMLElement | null, toElement: HTMLElement | null) {
    const promises: Promise<unknown>[] = [];

    // 退出动画
    if (fromElement) {
      promises.push(
        globalAnimationManager.createAnimation(
          fromElement,
          PAGE_ANIMATION_CONFIG.PAGE_EXIT.keyframes,
          {
            duration: globalAnimationConfig.getDuration(
              PAGE_ANIMATION_CONFIG.PAGE_EXIT.duration as any,
            ),
            easing: globalAnimationConfig.getEasing(
              PAGE_ANIMATION_CONFIG.PAGE_EXIT.easing as any,
            ),
            fill: "forwards",
          },
        ),
      );
    }

    // 等待退出动画完成一半后开始入场动画
    if (promises.length > 0) {
      setTimeout(
        () => {
          if (toElement) {
            this.animatePageLoad(toElement);
          }
        },
        globalAnimationConfig.getDuration(
          PAGE_ANIMATION_CONFIG.PAGE_EXIT.duration as any,
        ) / 2,
      );
    } else if (toElement) {
      promises.push(this.animatePageLoad(toElement));
    }

    await Promise.all(promises);
  }

  // 组件入场动画
  async animateComponentEnter(
    element: HTMLElement,
    animationType: string = "COMPONENT_ENTER_BOTTOM",
  ) {
    const componentId =
      element.dataset.componentId || element.id || Math.random().toString(36);

    // 避免重复动画
    if (this.state.isComponentLoaded(componentId)) {
      return;
    }

    const config = PAGE_ANIMATION_CONFIG[animationType as keyof typeof PAGE_ANIMATION_CONFIG];
    if (!config) {
      console.warn(`Animation type "${animationType}" not found`);
      return;
    }

    try {
      // 设置初始状态
      const initialKeyframe = config.keyframes[0];
      Object.keys(initialKeyframe).forEach((property) => {
        (element.style as unknown as Record<string, string>)[property] = (initialKeyframe as unknown as Record<string, string>)[property];
      });

      // 等待一帧
      await new Promise((resolve) => requestAnimationFrame(resolve));

      // 执行动画
      await globalAnimationManager.createAnimation(element, config.keyframes, {
        duration: globalAnimationConfig.getDuration(config.duration as any),
        easing: globalAnimationConfig.getEasing(config.easing as any),
        fill: "forwards",
      });

      // 清除内联样式
      Object.keys(initialKeyframe).forEach((property) => {
        (element.style as unknown as Record<string, string>)[property] = "";
      });

      // 标记组件已加载
      this.state.markComponentLoaded(componentId);
    } catch (error) {
      console.warn("Component enter animation failed:", error);
    }
  }

  // 组件出场动画
  async animateComponentExit(element: HTMLElement) {
    try {
      await globalAnimationManager.createAnimation(
        element,
        PAGE_ANIMATION_CONFIG.COMPONENT_EXIT.keyframes,
        {
          duration: globalAnimationConfig.getDuration(PAGE_ANIMATION_CONFIG.COMPONENT_EXIT.duration as any),
          easing: globalAnimationConfig.getEasing(PAGE_ANIMATION_CONFIG.COMPONENT_EXIT.easing as any),
          fill: "forwards",
        },
      );
    } catch (error) {
      console.warn("Component exit animation failed:", error);
    }
  }

  // 批量组件动画（错开执行）
  async animateComponentsStaggered(
    elements: NodeListOf<Element> | Element[],
    animationType: string = "COMPONENT_ENTER_BOTTOM",
    staggerDelay: number = 100,
  ) {
    const animationList = Array.from(elements).map((element, index) => ({
      element: element as HTMLElement,
      delay: index * staggerDelay,
      animationType,
    }));

    // 并发执行所有动画，但每个都有不同的延迟
    const promises = animationList.map(
      ({ element, delay, animationType }) =>
        new Promise((resolve) => {
          setTimeout(async () => {
            await this.animateComponentEnter(element, animationType);
            resolve(undefined);
          }, delay);
        }),
    );

    await Promise.all(promises);
  }

  // 观察元素，当进入视口时自动播放动画
  observeElement(element: HTMLElement, animationType: string = "COMPONENT_ENTER_BOTTOM", delay: number = 0) {
    if (!this.intersectionObserver) {
      // 如果不支持 IntersectionObserver，直接播放动画
      setTimeout(() => {
        this.animateComponentEnter(element, animationType);
      }, delay);
      return;
    }

    // 设置动画类型和延迟
    element.dataset.enterAnimation = animationType;
    if (delay > 0) {
      element.dataset.animationDelay = delay.toString();
    }

    // 开始观察
    this.intersectionObserver.observe(element);
  }

  // 批量观察元素
  observeElements(
    elements: NodeListOf<Element> | Element[],
    animationType: string = "COMPONENT_ENTER_BOTTOM",
    staggerDelay: number = 100,
  ) {
    Array.from(elements).forEach((element, index) => {
      this.observeElement(element as HTMLElement, animationType, index * staggerDelay);
    });
  }

  // 停止观察所有元素
  stopObserving() {
    if (this.intersectionObserver) {
      this.intersectionObserver.disconnect();
    }
  }

  // 重置页面动画状态
  resetPageState() {
    this.state.clearLoadedComponents();
    this.state.setPageLoading(false);
  }

  // 销毁管理器
  destroy() {
    this.stopObserving();
    this.resetPageState();
  }
}

// 全局页面动画状态
const pageAnimationState = new PageAnimationState();

// 页面加载动画配置
const PAGE_ANIMATION_CONFIG = {
  // 页面整体加载动画
  PAGE_ENTER: {
    duration: "SLOWER",
    easing: "SMOOTH",
    keyframes: [
      {
        opacity: 0,
        transform: "translateY(20px) scale(0.98)",
        filter: "blur(2px)",
      },
      {
        opacity: 1,
        transform: "translateY(0) scale(1)",
        filter: "blur(0px)",
      },
    ],
  },

  // 页面退出动画
  PAGE_EXIT: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      {
        opacity: 1,
        transform: "translateY(0) scale(1)",
        filter: "blur(0px)",
      },
      {
        opacity: 0,
        transform: "translateY(-10px) scale(1.02)",
        filter: "blur(1px)",
      },
    ],
  },

  // 组件入场动画（从上）
  COMPONENT_ENTER_TOP: {
    duration: "SLOW",
    easing: "SMOOTH",
    keyframes: [
      {
        opacity: 0,
        transform: "translateY(-30px)",
        filter: "blur(1px)",
      },
      {
        opacity: 1,
        transform: "translateY(0)",
        filter: "blur(0px)",
      },
    ],
  },

  // 组件入场动画（从下）
  COMPONENT_ENTER_BOTTOM: {
    duration: "SLOW",
    easing: "SMOOTH",
    keyframes: [
      {
        opacity: 0,
        transform: "translateY(30px)",
        filter: "blur(1px)",
      },
      {
        opacity: 1,
        transform: "translateY(0)",
        filter: "blur(0px)",
      },
    ],
  },

  // 组件入场动画（从左）
  COMPONENT_ENTER_LEFT: {
    duration: "SLOW",
    easing: "SMOOTH",
    keyframes: [
      {
        opacity: 0,
        transform: "translateX(-30px)",
        filter: "blur(1px)",
      },
      {
        opacity: 1,
        transform: "translateX(0)",
        filter: "blur(0px)",
      },
    ],
  },

  // 组件入场动画（从右）
  COMPONENT_ENTER_RIGHT: {
    duration: "SLOW",
    easing: "SMOOTH",
    keyframes: [
      {
        opacity: 0,
        transform: "translateX(30px)",
        filter: "blur(1px)",
      },
      {
        opacity: 1,
        transform: "translateX(0)",
        filter: "blur(0px)",
      },
    ],
  },

  // 组件缩放入场
  COMPONENT_SCALE_IN: {
    duration: "SLOW",
    easing: "BOUNCE",
    keyframes: [
      {
        opacity: 0,
        transform: "scale(0.8)",
        filter: "blur(1px)",
      },
      {
        opacity: 0.8,
        transform: "scale(1.05)",
        filter: "blur(0.5px)",
      },
      {
        opacity: 1,
        transform: "scale(1)",
        filter: "blur(0px)",
      },
    ],
  },

  // 组件旋转入场
  COMPONENT_ROTATE_IN: {
    duration: "SLOW",
    easing: "SMOOTH",
    keyframes: [
      {
        opacity: 0,
        transform: "rotate(-5deg) scale(0.9)",
        filter: "blur(1px)",
      },
      {
        opacity: 1,
        transform: "rotate(0deg) scale(1)",
        filter: "blur(0px)",
      },
    ],
  },

  // 组件出场动画
  COMPONENT_EXIT: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      {
        opacity: 1,
        transform: "translateY(0) scale(1)",
        filter: "blur(0px)",
      },
      {
        opacity: 0,
        transform: "translateY(-20px) scale(0.95)",
        filter: "blur(1px)",
      },
    ],
  },
};

// 创建全局页面动画管理器实例
export const globalPageAnimationManager = new PageAnimationManager();

// 便捷的页面动画函数
export const pageAnimations = {
  // 页面加载动画
  loadPage: (element: HTMLElement) => {
    return globalPageAnimationManager.animatePageLoad(element);
  },

  // 页面切换动画
  transitionPage: (fromElement: HTMLElement | null, toElement: HTMLElement | null) => {
    return globalPageAnimationManager.animatePageTransition(fromElement, toElement);
  },

  // 组件入场动画
  enterComponent: (element: HTMLElement, type: string = "COMPONENT_ENTER_BOTTOM") => {
    return globalPageAnimationManager.animateComponentEnter(element, type);
  },

  // 组件出场动画
  exitComponent: (element: HTMLElement) => {
    return globalPageAnimationManager.animateComponentExit(element);
  },

  // 错开动画
  staggerComponents: (
    elements: NodeListOf<Element> | Element[],
    type: string = "COMPONENT_ENTER_BOTTOM",
    delay: number = 100,
  ) => {
    return globalPageAnimationManager.animateComponentsStaggered(elements, type, delay);
  },

  // 观察元素
  observe: (element: HTMLElement, type: string = "COMPONENT_ENTER_BOTTOM", delay: number = 0) => {
    return globalPageAnimationManager.observeElement(element, type, delay);
  },

  // 批量观察
  observeAll: (
    elements: NodeListOf<Element> | Element[],
    type: string = "COMPONENT_ENTER_BOTTOM",
    staggerDelay: number = 100,
  ) => {
    return globalPageAnimationManager.observeElements(elements, type, staggerDelay);
  },

  // 重置状态
  reset: () => {
    return globalPageAnimationManager.resetPageState();
  },
};

// Vue 3 组合式 API 支持
export function usePageAnimations() {
  return {
    pageAnimations,
    globalPageAnimationManager,
    PAGE_ANIMATION_CONFIG,
  };
}

// 页面动画指令（用于 Vue）
export const pageAnimationDirectives = {
  // v-animate-enter 指令
  "animate-enter": {
    mounted(el: HTMLElement, binding: { value?: string; arg?: string; modifiers?: Record<string, boolean> }) {
      const animationType = binding.value || "COMPONENT_ENTER_BOTTOM";
      const delay = binding.modifiers?.delay ? parseInt(binding.arg || "0") || 0 : 0;

      if (binding.modifiers?.observe) {
        // 使用交叉观察器
        globalPageAnimationManager.observeElement(el, animationType, delay);
      } else {
        // 立即执行动画
        setTimeout(() => {
          globalPageAnimationManager.animateComponentEnter(el, animationType);
        }, delay);
      }
    },

    unmounted(el: HTMLElement) {
      const observer = globalPageAnimationManager.getIntersectionObserver();
      if (observer) {
        observer.unobserve(el);
      }
    },
  },

  // v-animate-stagger 指令
  "animate-stagger": {
    mounted(el: HTMLElement, binding: { value?: string; arg?: string; modifiers?: Record<string, boolean> }) {
      const children = el.children;
      const animationType = binding.value || "COMPONENT_ENTER_BOTTOM";
      const staggerDelay = parseInt(binding.arg || "100") || 100;

      if (binding.modifiers?.observe) {
        globalPageAnimationManager.observeElements(
          Array.from(children),
          animationType,
          staggerDelay,
        );
      } else {
        globalPageAnimationManager.animateComponentsStaggered(
          Array.from(children),
          animationType,
          staggerDelay,
        );
      }
    },
  },
};

export default {
  PageAnimationManager,
  globalPageAnimationManager,
  pageAnimations,
  usePageAnimations,
  pageAnimationDirectives,
  PAGE_ANIMATION_CONFIG,
};
