/**
 * 微交互动画工具 - Micro Interaction Animations
 * 为发布页面提供细致的微交互动画效果
 */

import {
  globalAnimationConfig,
  globalAnimationManager,
  animate,
} from "@/config/animation.js";

// 微交互动画配置
const MICRO_ANIMATION_CONFIG = {
  // 按钮点击动画
  BUTTON_CLICK: {
    duration: "FAST",
    easing: "BOUNCE",
    keyframes: [
      { transform: "scale(1)" },
      { transform: "scale(0.95)" },
      { transform: "scale(1.02)" },
      { transform: "scale(1)" },
    ],
  },

  // 按钮悬停动画
  BUTTON_HOVER: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      {
        transform: "translateY(0) scale(1)",
        boxShadow: "0 2px 8px rgba(0, 0, 0, 0.1)",
      },
      {
        transform: "translateY(-2px) scale(1.02)",
        boxShadow: "0 8px 25px rgba(0, 0, 0, 0.15)",
      },
    ],
  },

  // 输入框聚焦动画
  INPUT_FOCUS: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      { transform: "scale(1)", borderColor: "var(--border-color, #ddd)" },
      {
        transform: "scale(1.01)",
        borderColor: "var(--primary-color, #667eea)",
      },
    ],
  },

  // 输入框失焦动画
  INPUT_BLUR: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      {
        transform: "scale(1.01)",
        borderColor: "var(--primary-color, #667eea)",
      },
      { transform: "scale(1)", borderColor: "var(--border-color, #ddd)" },
    ],
  },

  // 卡片悬停动画
  CARD_HOVER: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      {
        transform: "translateY(0) scale(1)",
        boxShadow: "0 2px 8px rgba(0, 0, 0, 0.1)",
        filter: "brightness(1)",
      },
      {
        transform: "translateY(-8px) scale(1.02)",
        boxShadow: "0 12px 40px rgba(0, 0, 0, 0.15)",
        filter: "brightness(1.05)",
      },
    ],
  },

  // 卡片点击动画
  CARD_CLICK: {
    duration: "FAST",
    easing: "BOUNCE",
    keyframes: [
      { transform: "scale(1)" },
      { transform: "scale(0.98)" },
      { transform: "scale(1.01)" },
      { transform: "scale(1)" },
    ],
  },

  // 图标旋转动画
  ICON_SPIN: {
    duration: "SLOW",
    easing: "LINEAR",
    keyframes: [{ transform: "rotate(0deg)" }, { transform: "rotate(360deg)" }],
  },

  // 图标弹跳动画
  ICON_BOUNCE: {
    duration: "SLOW",
    easing: "BOUNCE",
    keyframes: [
      { transform: "scale(1) rotate(0deg)" },
      { transform: "scale(1.2) rotate(5deg)" },
      { transform: "scale(1) rotate(0deg)" },
    ],
  },

  // 波纹扩散动画
  RIPPLE_EFFECT: {
    duration: "SLOW",
    easing: "EASE_OUT",
    keyframes: [
      { transform: "scale(0)", opacity: 0.8 },
      { transform: "scale(4)", opacity: 0 },
    ],
  },

  // 状态变化动画
  STATUS_CHANGE: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      { transform: "scale(1)", opacity: 1 },
      { transform: "scale(1.1)", opacity: 0.8 },
      { transform: "scale(1)", opacity: 1 },
    ],
  },

  // 加载动画
  LOADING_PULSE: {
    duration: "SLOW",
    easing: "EASE_IN_OUT",
    iterationCount: Infinity,
    direction: "alternate",
    keyframes: [
      { opacity: 0.6, transform: "scale(1)" },
      { opacity: 1, transform: "scale(1.05)" },
    ],
  },

  // 成功动画
  SUCCESS_BOUNCE: {
    duration: "SLOW",
    easing: "BOUNCE",
    keyframes: [
      { transform: "scale(1)", color: "var(--text-primary, #333)" },
      { transform: "scale(1.2)", color: "var(--success-color, #52c41a)" },
      { transform: "scale(1)", color: "var(--success-color, #52c41a)" },
    ],
  },

  // 错误震动动画
  ERROR_SHAKE: {
    duration: "SLOW",
    easing: "EASE_IN_OUT",
    keyframes: [
      { transform: "translateX(0)", borderColor: "var(--border-color, #ddd)" },
      {
        transform: "translateX(-4px)",
        borderColor: "var(--error-color, #ff4d4f)",
      },
      {
        transform: "translateX(4px)",
        borderColor: "var(--error-color, #ff4d4f)",
      },
      {
        transform: "translateX(-4px)",
        borderColor: "var(--error-color, #ff4d4f)",
      },
      {
        transform: "translateX(4px)",
        borderColor: "var(--error-color, #ff4d4f)",
      },
      {
        transform: "translateX(0)",
        borderColor: "var(--error-color, #ff4d4f)",
      },
    ],
  },

  // 警告闪烁动画
  WARNING_BLINK: {
    duration: "NORMAL",
    easing: "EASE_IN_OUT",
    iterationCount: 3,
    keyframes: [
      { backgroundColor: "transparent", color: "var(--text-primary, #333)" },
      { backgroundColor: "var(--warning-color, #fa8c16)", color: "white" },
    ],
  },
};

// 微交互管理器
export class MicroInteractionManager {
  constructor() {
    this.activeInteractions = new Map();
    this.hoverStates = new WeakMap();
    this.clickStates = new WeakMap();
    this.setupGlobalListeners();
  }

  // 设置全局事件监听器
  setupGlobalListeners() {
    if (typeof document === "undefined") return;

    // 全局点击事件监听
    document.addEventListener("click", this.handleGlobalClick.bind(this), true);

    // 全局键盘事件监听
    document.addEventListener("keydown", this.handleGlobalKeydown.bind(this));

    // 全局表单事件监听
    document.addEventListener(
      "focusin",
      this.handleGlobalFocusIn.bind(this),
      true,
    );
    document.addEventListener(
      "focusout",
      this.handleGlobalFocusOut.bind(this),
      true,
    );
  }

  // 全局点击事件处理
  handleGlobalClick(event) {
    const element = event.target;

    // 按钮点击动画
    if (this.isButton(element)) {
      this.animateButtonClick(element, event);
    }

    // 卡片点击动画
    if (this.isCard(element)) {
      this.animateCardClick(element);
    }

    // 波纹效果
    if (this.shouldShowRipple(element)) {
      this.createRippleEffect(element, event);
    }
  }

  // 全局键盘事件处理
  handleGlobalKeydown(event) {
    // Enter 键触发点击动画
    if (event.key === "Enter" && this.isInteractiveElement(event.target)) {
      this.animateButtonClick(event.target);
    }

    // 空格键触发点击动画
    if (event.key === " " && this.isButton(event.target)) {
      event.preventDefault();
      this.animateButtonClick(event.target);
    }
  }

  // 全局聚焦事件处理
  handleGlobalFocusIn(event) {
    const element = event.target;

    if (this.isInput(element)) {
      this.animateInputFocus(element);
    }
  }

  // 全局失焦事件处理
  handleGlobalFocusOut(event) {
    const element = event.target;

    if (this.isInput(element)) {
      this.animateInputBlur(element);
    }
  }

  // 判断是否为按钮
  isButton(element) {
    return (
      element.tagName === "BUTTON" ||
      element.classList.contains("el-button") ||
      element.role === "button" ||
      element.classList.contains("btn")
    );
  }

  // 判断是否为卡片
  isCard(element) {
    return (
      element.classList.contains("el-card") ||
      element.classList.contains("card") ||
      element.classList.contains("publishing-platform-card") ||
      element.classList.contains("publishing-stat-card")
    );
  }

  // 判断是否为输入框
  isInput(element) {
    return (
      element.tagName === "INPUT" ||
      element.tagName === "TEXTAREA" ||
      element.classList.contains("el-input__inner") ||
      element.classList.contains("el-textarea__inner")
    );
  }

  // 判断是否为交互元素
  isInteractiveElement(element) {
    return (
      this.isButton(element) || element.tagName === "A" || element.tabIndex >= 0
    );
  }

  // 判断是否应该显示波纹效果
  shouldShowRipple(element) {
    return (
      this.isButton(element) &&
      !element.classList.contains("no-ripple") &&
      globalAnimationConfig.enabled
    );
  }

  // 按钮点击动画
  async animateButtonClick(element, event = null) {
    if (!globalAnimationConfig.enabled) return;

    const interactionId = `click_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

    try {
      // 防止重复动画
      if (this.clickStates.get(element)) return;
      this.clickStates.set(element, true);

      // 执行点击动画
      await globalAnimationManager.createAnimation(
        element,
        MICRO_ANIMATION_CONFIG.BUTTON_CLICK.keyframes,
        {
          duration: globalAnimationConfig.getDuration(
            MICRO_ANIMATION_CONFIG.BUTTON_CLICK.duration,
          ),
          easing: globalAnimationConfig.getEasing(
            MICRO_ANIMATION_CONFIG.BUTTON_CLICK.easing,
          ),
          fill: "forwards",
        },
      );

      // 重置状态
      setTimeout(() => {
        this.clickStates.set(element, false);
      }, globalAnimationConfig.getDuration(MICRO_ANIMATION_CONFIG.BUTTON_CLICK.duration));
    } catch (error) {
      console.warn("Button click animation failed:", error);
    }
  }

  // 按钮悬停动画
  async animateButtonHover(element, isEntering = true) {
    if (!globalAnimationConfig.enabled) return;

    try {
      const keyframes = isEntering
        ? MICRO_ANIMATION_CONFIG.BUTTON_HOVER.keyframes
        : [...MICRO_ANIMATION_CONFIG.BUTTON_HOVER.keyframes].reverse();

      await globalAnimationManager.createAnimation(element, keyframes, {
        duration: globalAnimationConfig.getDuration(
          MICRO_ANIMATION_CONFIG.BUTTON_HOVER.duration,
        ),
        easing: globalAnimationConfig.getEasing(
          MICRO_ANIMATION_CONFIG.BUTTON_HOVER.easing,
        ),
        fill: "forwards",
      });
    } catch (error) {
      console.warn("Button hover animation failed:", error);
    }
  }

  // 卡片点击动画
  async animateCardClick(element) {
    if (!globalAnimationConfig.enabled) return;

    try {
      await globalAnimationManager.createAnimation(
        element,
        MICRO_ANIMATION_CONFIG.CARD_CLICK.keyframes,
        {
          duration: globalAnimationConfig.getDuration(
            MICRO_ANIMATION_CONFIG.CARD_CLICK.duration,
          ),
          easing: globalAnimationConfig.getEasing(
            MICRO_ANIMATION_CONFIG.CARD_CLICK.easing,
          ),
          fill: "forwards",
        },
      );
    } catch (error) {
      console.warn("Card click animation failed:", error);
    }
  }

  // 卡片悬停动画
  async animateCardHover(element, isEntering = true) {
    if (!globalAnimationConfig.enabled) return;

    try {
      const keyframes = isEntering
        ? MICRO_ANIMATION_CONFIG.CARD_HOVER.keyframes
        : [...MICRO_ANIMATION_CONFIG.CARD_HOVER.keyframes].reverse();

      await globalAnimationManager.createAnimation(element, keyframes, {
        duration: globalAnimationConfig.getDuration(
          MICRO_ANIMATION_CONFIG.CARD_HOVER.duration,
        ),
        easing: globalAnimationConfig.getEasing(
          MICRO_ANIMATION_CONFIG.CARD_HOVER.easing,
        ),
        fill: "forwards",
      });
    } catch (error) {
      console.warn("Card hover animation failed:", error);
    }
  }

  // 输入框聚焦动画
  async animateInputFocus(element) {
    if (!globalAnimationConfig.enabled) return;

    try {
      await globalAnimationManager.createAnimation(
        element,
        MICRO_ANIMATION_CONFIG.INPUT_FOCUS.keyframes,
        {
          duration: globalAnimationConfig.getDuration(
            MICRO_ANIMATION_CONFIG.INPUT_FOCUS.duration,
          ),
          easing: globalAnimationConfig.getEasing(
            MICRO_ANIMATION_CONFIG.INPUT_FOCUS.easing,
          ),
          fill: "forwards",
        },
      );
    } catch (error) {
      console.warn("Input focus animation failed:", error);
    }
  }

  // 输入框失焦动画
  async animateInputBlur(element) {
    if (!globalAnimationConfig.enabled) return;

    try {
      await globalAnimationManager.createAnimation(
        element,
        MICRO_ANIMATION_CONFIG.INPUT_BLUR.keyframes,
        {
          duration: globalAnimationConfig.getDuration(
            MICRO_ANIMATION_CONFIG.INPUT_BLUR.duration,
          ),
          easing: globalAnimationConfig.getEasing(
            MICRO_ANIMATION_CONFIG.INPUT_BLUR.easing,
          ),
          fill: "forwards",
        },
      );
    } catch (error) {
      console.warn("Input blur animation failed:", error);
    }
  }

  // 创建波纹效果
  createRippleEffect(element, event) {
    if (!globalAnimationConfig.enabled) return;

    const rect = element.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const x =
      (event?.clientX || rect.left + rect.width / 2) - rect.left - size / 2;
    const y =
      (event?.clientY || rect.top + rect.height / 2) - rect.top - size / 2;

    const ripple = document.createElement("div");
    ripple.className = "micro-ripple-effect";
    ripple.style.cssText = `
      position: absolute;
      border-radius: 50%;
      background: rgba(255, 255, 255, 0.6);
      transform: scale(0);
      left: ${x}px;
      top: ${y}px;
      width: ${size}px;
      height: ${size}px;
      pointer-events: none;
      z-index: 1000;
    `;

    // 确保父元素有相对定位
    const originalPosition = element.style.position;
    if (!originalPosition || originalPosition === "static") {
      element.style.position = "relative";
    }

    element.appendChild(ripple);

    // 执行波纹动画
    globalAnimationManager
      .createAnimation(ripple, MICRO_ANIMATION_CONFIG.RIPPLE_EFFECT.keyframes, {
        duration: globalAnimationConfig.getDuration(
          MICRO_ANIMATION_CONFIG.RIPPLE_EFFECT.duration,
        ),
        easing: globalAnimationConfig.getEasing(
          MICRO_ANIMATION_CONFIG.RIPPLE_EFFECT.easing,
        ),
        fill: "forwards",
      })
      .then(() => {
        ripple.remove();
        // 恢复原始定位
        if (!originalPosition || originalPosition === "static") {
          element.style.position = originalPosition;
        }
      })
      .catch(() => {
        ripple.remove();
      });
  }

  // 图标动画
  async animateIcon(element, animationType = "BOUNCE") {
    if (!globalAnimationConfig.enabled) return;

    const config = MICRO_ANIMATION_CONFIG[`ICON_${animationType}`];
    if (!config) return;

    try {
      await globalAnimationManager.createAnimation(element, config.keyframes, {
        duration: globalAnimationConfig.getDuration(config.duration),
        easing: globalAnimationConfig.getEasing(config.easing),
        fill: "forwards",
      });
    } catch (error) {
      console.warn("Icon animation failed:", error);
    }
  }

  // 状态变化动画
  async animateStatusChange(element, status = "default") {
    if (!globalAnimationConfig.enabled) return;

    let config;
    switch (status) {
      case "success":
        config = MICRO_ANIMATION_CONFIG.SUCCESS_BOUNCE;
        break;
      case "error":
        config = MICRO_ANIMATION_CONFIG.ERROR_SHAKE;
        break;
      case "warning":
        config = MICRO_ANIMATION_CONFIG.WARNING_BLINK;
        break;
      default:
        config = MICRO_ANIMATION_CONFIG.STATUS_CHANGE;
    }

    try {
      await globalAnimationManager.createAnimation(element, config.keyframes, {
        duration: globalAnimationConfig.getDuration(config.duration),
        easing: globalAnimationConfig.getEasing(config.easing),
        iterationCount: config.iterationCount || 1,
        fill: "forwards",
      });
    } catch (error) {
      console.warn("Status change animation failed:", error);
    }
  }

  // 加载动画
  startLoadingAnimation(element) {
    if (!globalAnimationConfig.enabled) return;

    const animationId = `loading_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

    const animation = globalAnimationManager.createAnimation(
      element,
      MICRO_ANIMATION_CONFIG.LOADING_PULSE.keyframes,
      {
        duration: globalAnimationConfig.getDuration(
          MICRO_ANIMATION_CONFIG.LOADING_PULSE.duration,
        ),
        easing: globalAnimationConfig.getEasing(
          MICRO_ANIMATION_CONFIG.LOADING_PULSE.easing,
        ),
        iterationCount: Infinity,
        direction: "alternate",
      },
    );

    this.activeInteractions.set(animationId, animation);
    return animationId;
  }

  // 停止加载动画
  stopLoadingAnimation(animationId) {
    const animation = this.activeInteractions.get(animationId);
    if (animation) {
      animation.cancel();
      this.activeInteractions.delete(animationId);
    }
  }

  // 设置元素悬停监听器
  setupHoverListeners(element, options = {}) {
    const {
      hoverAnimation = "BUTTON_HOVER",
      clickAnimation = "BUTTON_CLICK",
      enableRipple = true,
    } = options;

    let isHovering = false;

    element.addEventListener("mouseenter", () => {
      if (isHovering) return;
      isHovering = true;

      if (this.isButton(element)) {
        this.animateButtonHover(element, true);
      } else if (this.isCard(element)) {
        this.animateCardHover(element, true);
      }
    });

    element.addEventListener("mouseleave", () => {
      if (!isHovering) return;
      isHovering = false;

      if (this.isButton(element)) {
        this.animateButtonHover(element, false);
      } else if (this.isCard(element)) {
        this.animateCardHover(element, false);
      }
    });

    // 存储悬停状态
    this.hoverStates.set(element, { isHovering: false });
  }

  // 批量设置微交互
  setupBatchMicroInteractions(selector, options = {}) {
    const elements = document.querySelectorAll(selector);
    elements.forEach((element) => {
      this.setupHoverListeners(element, options);
    });
  }

  // 销毁管理器
  destroy() {
    // 停止所有活跃的交互动画
    this.activeInteractions.forEach((animation) => {
      animation.cancel();
    });
    this.activeInteractions.clear();

    // 清理状态
    this.hoverStates = new WeakMap();
    this.clickStates = new WeakMap();
  }
}

// 创建全局微交互管理器实例
export const globalMicroInteractionManager = new MicroInteractionManager();

// 便捷的微交互函数
export const microInteractions = {
  // 按钮动画
  buttonClick: (element, event) => {
    return globalMicroInteractionManager.animateButtonClick(element, event);
  },

  buttonHover: (element, isEntering = true) => {
    return globalMicroInteractionManager.animateButtonHover(
      element,
      isEntering,
    );
  },

  // 卡片动画
  cardClick: (element) => {
    return globalMicroInteractionManager.animateCardClick(element);
  },

  cardHover: (element, isEntering = true) => {
    return globalMicroInteractionManager.animateCardHover(element, isEntering);
  },

  // 输入框动画
  inputFocus: (element) => {
    return globalMicroInteractionManager.animateInputFocus(element);
  },

  inputBlur: (element) => {
    return globalMicroInteractionManager.animateInputBlur(element);
  },

  // 波纹效果
  ripple: (element, event) => {
    return globalMicroInteractionManager.createRippleEffect(element, event);
  },

  // 图标动画
  iconBounce: (element) => {
    return globalMicroInteractionManager.animateIcon(element, "BOUNCE");
  },

  iconSpin: (element) => {
    return globalMicroInteractionManager.animateIcon(element, "SPIN");
  },

  // 状态动画
  statusSuccess: (element) => {
    return globalMicroInteractionManager.animateStatusChange(
      element,
      "success",
    );
  },

  statusError: (element) => {
    return globalMicroInteractionManager.animateStatusChange(element, "error");
  },

  statusWarning: (element) => {
    return globalMicroInteractionManager.animateStatusChange(
      element,
      "warning",
    );
  },

  // 加载动画
  startLoading: (element) => {
    return globalMicroInteractionManager.startLoadingAnimation(element);
  },

  stopLoading: (animationId) => {
    return globalMicroInteractionManager.stopLoadingAnimation(animationId);
  },

  // 批量设置
  setupBatch: (selector, options) => {
    return globalMicroInteractionManager.setupBatchMicroInteractions(
      selector,
      options,
    );
  },
};

// Vue 3 组合式 API 支持
export function useMicroInteractions() {
  return {
    microInteractions,
    globalMicroInteractionManager,
    MICRO_ANIMATION_CONFIG,
  };
}

// 微交互指令（用于 Vue）
export const microInteractionDirectives = {
  // v-micro-click 指令
  "micro-click": {
    mounted(el, binding) {
      const animationType = binding.value || "BUTTON_CLICK";
      el.addEventListener("click", (event) => {
        if (animationType === "BUTTON_CLICK") {
          microInteractions.buttonClick(el, event);
        } else if (animationType === "CARD_CLICK") {
          microInteractions.cardClick(el);
        }
      });
    },
  },

  // v-micro-hover 指令
  "micro-hover": {
    mounted(el, binding) {
      const animationType = binding.value || "BUTTON_HOVER";

      el.addEventListener("mouseenter", () => {
        if (animationType === "BUTTON_HOVER") {
          microInteractions.buttonHover(el, true);
        } else if (animationType === "CARD_HOVER") {
          microInteractions.cardHover(el, true);
        }
      });

      el.addEventListener("mouseleave", () => {
        if (animationType === "BUTTON_HOVER") {
          microInteractions.buttonHover(el, false);
        } else if (animationType === "CARD_HOVER") {
          microInteractions.cardHover(el, false);
        }
      });
    },
  },

  // v-micro-ripple 指令
  "micro-ripple": {
    mounted(el) {
      el.addEventListener("click", (event) => {
        microInteractions.ripple(el, event);
      });
    },
  },
};

export default {
  MicroInteractionManager,
  globalMicroInteractionManager,
  microInteractions,
  useMicroInteractions,
  microInteractionDirectives,
  MICRO_ANIMATION_CONFIG,
};
