/**
 * useStaggerAnimation - 列表错峰动画 Hook
 *
 * 为列表项添加错峰入场动画，提升视觉层次感
 * 支持多种动画类型和自定义配置
 *
 * @param {Ref<Array>} items - 列表数据
 * @param {Object} options - 配置选项
 * @returns {Object} { getStaggerClass, getStaggerStyle, resetAnimation }
 *
 * @example
 * import { useStaggerAnimation } from '@/composables/useStaggerAnimation'
 *
 * const items = ref([...])
 * const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(items, {
 *   type: 'fade',
 *   delay: 0.05,
 *   maxItems: 20
 * })
 *
 * <div
 *   v-for="(item, index) in items"
 *   :key="item.id"
 *   :class="getStaggerClass(index)"
 *   :style="getStaggerStyle(index)"
 * >
 *   {{ item.name }}
 * </div>
 */

import { ref, watch, computed } from "vue";

interface StaggerAnimationOptions {
  type?: "fade" | "slide-left" | "slide-right" | "scale";
  delay?: number;
  maxItems?: number;
  enabled?: boolean;
  respectMotionPreference?: boolean;
  duration?: number;
  easing?: string;
}

export function useStaggerAnimation(
  items: { value?: unknown[] },
  options: StaggerAnimationOptions = {},
) {
  const {
    // 动画类型：fade / slide-left / slide-right / scale
    type = "fade",
    // 每项延迟时间（秒）
    delay = 0.05,
    // 最大应用动画的项数（超过此数量后不再应用延迟）
    maxItems = 20,
    // 是否启用动画
    enabled = true,
    // 是否检测用户动效偏好
    respectMotionPreference = true,
    // 动画持续时间（秒）
    duration = 0.4,
    // 缓动函数
    easing = "cubic-bezier(0.4, 0, 0.2, 1)",
  } = options;

  // 动画是否已触发
  const animated = ref(false);

  // 检测用户是否禁用了动效
  const isMotionReduced = ref(false);

  if (respectMotionPreference && typeof window !== "undefined") {
    const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    isMotionReduced.value = mediaQuery.matches;

    mediaQuery.addEventListener("change", (e: MediaQueryListEvent) => {
      isMotionReduced.value = e.matches;
    });
  }

  // 实际是否启用动画
  const isEnabled = computed(() => {
    return enabled && !isMotionReduced.value;
  });

  /**
   * 获取动画类名
   * @param {number} index - 项目索引
   * @returns {string|Array} 动画类名
   */
  const getStaggerClass = (index: number): string[] => {
    if (!isEnabled.value) {
      return [];
    }

    const classes: string[] = [];

    // 基础动画类
    switch (type) {
      case "fade":
        classes.push("stagger-item");
        break;
      case "slide-left":
        classes.push("stagger-item-slide-left");
        break;
      case "slide-right":
        classes.push("stagger-item-slide-right");
        break;
      case "scale":
        classes.push("stagger-item-scale");
        break;
      default:
        classes.push("stagger-item");
    }

    // 添加延迟类（只对前 maxItems 项应用）
    if (index < maxItems) {
      const delayIndex = Math.min(index + 1, 20);
      classes.push(`stagger-delay-${delayIndex}`);
    }

    return classes;
  };

  /**
   * 获取动画样式（用于超过 maxItems 的项或自定义配置）
   * @param {number} index - 项目索引
   * @returns {Object} 样式对象
   */
  const getStaggerStyle = (index: number): Record<string, string> => {
    if (!isEnabled.value) {
      return {};
    }

    // 对于超过 maxItems 的项，使用行内样式
    if (index >= maxItems) {
      return {
        animation: `staggerFadeIn ${duration}s ${easing} backwards`,
        animationDelay: `${Math.min(index * delay, 1)}s`,
      };
    }

    // 自定义持续时间和缓动函数
    if (duration !== 0.4 || easing !== "cubic-bezier(0.4, 0, 0.2, 1)") {
      return {
        animationDuration: `${duration}s`,
        animationTimingFunction: easing,
      };
    }

    return {};
  };

  /**
   * 重置动画状态
   */
  const resetAnimation = (): void => {
    animated.value = false;
  };

  /**
   * 触发动画
   */
  const triggerAnimation = (): void => {
    animated.value = true;
  };

  // 监听列表变化，自动触发动画
  watch(
    () => items.value?.length,
    (newLength, oldLength) => {
      // 只在列表从空到非空，或长度增加时触发
      if (
        newLength !== undefined &&
        newLength > 0 &&
        (oldLength === 0 || oldLength === undefined)
      ) {
        resetAnimation();
        // 使用 nextTick 确保 DOM 已更新
        setTimeout(() => {
          triggerAnimation();
        }, 10);
      }
    },
    { immediate: true },
  );

  return {
    // 方法
    getStaggerClass,
    getStaggerStyle,
    resetAnimation,
    triggerAnimation,

    // 状态
    animated,
    isEnabled,
    isMotionReduced,
  };
}

/**
 * 批量为列表元素添加 Stagger 动画
 * 不依赖 Vue 的响应式系统，直接操作 DOM
 *
 * @param {string} selector - 列表项选择器
 * @param {Object} options - 配置选项
 *
 * @example
 * applyStaggerAnimation('.content-item', { type: 'slide-left', delay: 0.05 })
 */
export function applyStaggerAnimation(
  selector: string,
  options: Partial<StaggerAnimationOptions> = {},
) {
  const { type = "fade", delay = 0.05, maxItems = 20 } = options;

  const elements = document.querySelectorAll(selector);

  elements.forEach((el, index) => {
    // 添加基础动画类
    let animationClass = "stagger-item";

    switch (type) {
      case "slide-left":
        animationClass = "stagger-item-slide-left";
        break;
      case "slide-right":
        animationClass = "stagger-item-slide-right";
        break;
      case "scale":
        animationClass = "stagger-item-scale";
        break;
    }

    el.classList.add(animationClass);

    // 添加延迟类
    if (index < maxItems) {
      const delayIndex = Math.min(index + 1, 20);
      el.classList.add(`stagger-delay-${delayIndex}`);
    } else {
      // 超过 maxItems 的使用行内样式
      (el as HTMLElement).style.animationDelay =
        `${Math.min(index * delay, 1)}s`;
    }
  });
}
