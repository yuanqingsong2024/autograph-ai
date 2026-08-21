import { createLogger } from "@/utils/logger";
const log = createLogger("animation");

/**
 * 动画配置系统 - Animation Configuration System
 * 为发布页面UI美化提供统一的动画配置
 */

// 动画持续时间配置
export const ANIMATION_DURATION = {
  FAST: 150,
  NORMAL: 300,
  SLOW: 500,
  SLOWER: 800,
};

// 缓动函数配置
export const EASING_FUNCTIONS = {
  LINEAR: "linear",
  EASE: "ease",
  EASE_IN: "ease-in",
  EASE_OUT: "ease-out",
  EASE_IN_OUT: "ease-in-out",
  SMOOTH: "cubic-bezier(0.4, 0, 0.2, 1)",
  BOUNCE: "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
  SPRING: "cubic-bezier(0.175, 0.885, 0.32, 1.275)",
};

// 动画配置类
export class AnimationConfig {
  enabled: boolean;
  duration: typeof ANIMATION_DURATION;
  easing: typeof EASING_FUNCTIONS;
  reducedMotion: boolean;
  performanceMode: boolean;
  animationQuality: "high" | "medium" | "low";
  performanceMetrics: {
    frameDrops: number;
    averageFPS: number;
    lastFrameTime: number;
  };
  activeAnimations: Set<string>;

  constructor() {
    this.enabled = this.loadUserPreference("animationEnabled", true);
    this.duration = { ...ANIMATION_DURATION };
    this.easing = { ...EASING_FUNCTIONS };
    this.reducedMotion = this.checkReducedMotion();
    this.performanceMode = this.loadUserPreference("performanceMode", false);
    this.animationQuality = this.loadUserPreference("animationQuality", "high"); // high, medium, low

    // 性能监控
    this.performanceMetrics = {
      frameDrops: 0,
      averageFPS: 60,
      lastFrameTime: performance.now(),
    };

    // 活跃动画计数器
    this.activeAnimations = new Set();

    // 监听用户偏好变化
    this.setupReducedMotionListener();
    this.setupPerformanceMonitoring();

    // 初始化动画设置
    this.updateAnimationSettings();
  }

  // 检查用户是否偏好减少动画
  checkReducedMotion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  // 设置减少动画监听器
  setupReducedMotionListener() {
    const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    mediaQuery.addEventListener("change", (e) => {
      this.reducedMotion = e.matches;
      this.updateAnimationSettings();
    });
  }

  // 加载用户偏好设置
  loadUserPreference(key: string, defaultValue: unknown) {
    try {
      const stored = localStorage.getItem(`animation_${key}`);
      return stored !== null ? JSON.parse(stored) : defaultValue;
    } catch {
      return defaultValue;
    }
  }

  // 保存用户偏好设置
  saveUserPreference(key: string, value: unknown) {
    try {
      localStorage.setItem(`animation_${key}`, JSON.stringify(value));
    } catch {
      // 忽略存储错误
    }
  }

  // 设置性能监控
  setupPerformanceMonitoring() {
    let frameCount = 0;
    let lastTime = performance.now();

    const measurePerformance = () => {
      const currentTime = performance.now();
      const deltaTime = currentTime - lastTime;

      if (deltaTime >= 1000) {
        // 每秒计算一次
        this.performanceMetrics.averageFPS = Math.round(
          (frameCount * 1000) / deltaTime,
        );

        // 如果FPS低于30，自动启用性能模式
        if (this.performanceMetrics.averageFPS < 30 && !this.performanceMode) {
          this.enablePerformanceMode();
        }

        frameCount = 0;
        lastTime = currentTime;
      }

      frameCount++;
      requestAnimationFrame(measurePerformance);
    };

    requestAnimationFrame(measurePerformance);
  }

  // 启用性能模式
  enablePerformanceMode() {
    this.performanceMode = true;
    this.animationQuality = "low";
    this.saveUserPreference("performanceMode", true);
    this.saveUserPreference("animationQuality", "low");
    this.updateAnimationSettings();

    // 通知用户
    if (typeof window !== "undefined") {
      const w = window as Window & { ElMessage?: { info: (msg: string) => void } };
      if (w.ElMessage) {
        w.ElMessage.info("检测到性能较低，已自动启用性能模式");
      }
    }
  }

  // 更新动画设置
  updateAnimationSettings() {
    if (this.reducedMotion || !this.enabled) {
      // 如果用户偏好减少动画或禁用动画，将所有动画时间设为最小值
      this.duration = {
        FAST: 1,
        NORMAL: 1,
        SLOW: 1,
        SLOWER: 1,
      };
    } else if (this.performanceMode) {
      // 性能模式：减少动画时间
      this.duration = {
        FAST: Math.round(ANIMATION_DURATION.FAST * 0.5),
        NORMAL: Math.round(ANIMATION_DURATION.NORMAL * 0.5),
        SLOW: Math.round(ANIMATION_DURATION.SLOW * 0.5),
        SLOWER: Math.round(ANIMATION_DURATION.SLOWER * 0.5),
      };
    } else {
      // 根据动画质量调整时间
      const qualityMultiplier =
        {
          low: 0.7,
          medium: 0.85,
          high: 1.0,
        }[this.animationQuality] || 1.0;

      this.duration = {
        FAST: Math.round(ANIMATION_DURATION.FAST * qualityMultiplier),
        NORMAL: Math.round(ANIMATION_DURATION.NORMAL * qualityMultiplier),
        SLOW: Math.round(ANIMATION_DURATION.SLOW * qualityMultiplier),
        SLOWER: Math.round(ANIMATION_DURATION.SLOWER * qualityMultiplier),
      };
    }

    this.updateGlobalAnimationState();
  }

  // 获取动画持续时间
  getDuration(type: keyof typeof ANIMATION_DURATION = "NORMAL"): number {
    if (!this.enabled || this.reducedMotion) {
      return 1; // 1ms，几乎无动画
    }
    return this.duration[type] || this.duration.NORMAL;
  }

  // 获取缓动函数
  getEasing(type: keyof typeof EASING_FUNCTIONS = "SMOOTH"): string {
    return this.easing[type] || this.easing.SMOOTH;
  }

  // 创建过渡样式
  createTransition(properties: string | string[] = "all", duration: keyof typeof ANIMATION_DURATION = "NORMAL", easing: keyof typeof EASING_FUNCTIONS = "SMOOTH") {
    const durationMs = this.getDuration(duration);
    const easingFunc = this.getEasing(easing);

    if (Array.isArray(properties)) {
      return properties
        .map((prop) => `${prop} ${durationMs}ms ${easingFunc}`)
        .join(", ");
    }

    return `${properties} ${durationMs}ms ${easingFunc}`;
  }

  // 启用/禁用动画
  setEnabled(enabled: boolean) {
    this.enabled = enabled;
    this.saveUserPreference("animationEnabled", enabled);
    this.updateAnimationSettings();
  }

  // 设置动画质量
  setAnimationQuality(quality: "high" | "medium" | "low") {
    if (["low", "medium", "high"].includes(quality)) {
      this.animationQuality = quality;
      this.saveUserPreference("animationQuality", quality);
      this.updateAnimationSettings();
    }
  }

  // 设置性能模式
  setPerformanceMode(enabled: boolean) {
    this.performanceMode = enabled;
    this.saveUserPreference("performanceMode", enabled);

    if (enabled) {
      this.animationQuality = "low";
      this.saveUserPreference("animationQuality", "low");
    }

    this.updateAnimationSettings();
  }

  // 注册活跃动画
  registerAnimation(animationId: string) {
    this.activeAnimations.add(animationId);

    // 如果活跃动画过多，启用性能模式
    if (this.activeAnimations.size > 10 && !this.performanceMode) {
      this.enablePerformanceMode();
    }
  }

  // 注销动画
  unregisterAnimation(animationId: string) {
    this.activeAnimations.delete(animationId);
  }

  // 获取当前配置状态
  getConfig() {
    return {
      enabled: this.enabled,
      reducedMotion: this.reducedMotion,
      performanceMode: this.performanceMode,
      animationQuality: this.animationQuality,
      activeAnimations: this.activeAnimations.size,
      averageFPS: this.performanceMetrics.averageFPS,
      duration: this.duration,
    };
  }

  // 重置为默认设置
  resetToDefaults() {
    this.enabled = true;
    this.performanceMode = false;
    this.animationQuality = "high";

    this.saveUserPreference("animationEnabled", true);
    this.saveUserPreference("performanceMode", false);
    this.saveUserPreference("animationQuality", "high");

    this.updateAnimationSettings();
  }

  // 更新全局动画状态
  updateGlobalAnimationState() {
    const root = document.documentElement;

    if (!this.enabled || this.reducedMotion) {
      root.style.setProperty("--duration-fast", "1ms");
      root.style.setProperty("--duration-normal", "1ms");
      root.style.setProperty("--duration-slow", "1ms");
      root.style.setProperty("--duration-slower", "1ms");
    } else {
      root.style.setProperty("--duration-fast", `${this.duration.FAST}ms`);
      root.style.setProperty("--duration-normal", `${this.duration.NORMAL}ms`);
      root.style.setProperty("--duration-slow", `${this.duration.SLOW}ms`);
      root.style.setProperty("--duration-slower", `${this.duration.SLOWER}ms`);
    }
  }
}

// 预定义的动画配置
export const ANIMATION_PRESETS = {
  // 页面加载动画
  PAGE_LOAD: {
    duration: "SLOWER",
    easing: "SMOOTH",
    delay: 0,
    keyframes: [
      { opacity: 0, transform: "translateY(20px)" },
      { opacity: 1, transform: "translateY(0)" },
    ],
  },

  // 卡片悬停动画
  CARD_HOVER: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      { transform: "translateY(0) scale(1)" },
      { transform: "translateY(-8px) scale(1.02)" },
    ],
  },

  // 按钮点击动画
  BUTTON_CLICK: {
    duration: "FAST",
    easing: "BOUNCE",
    keyframes: [
      { transform: "scale(1)" },
      { transform: "scale(0.95)" },
      { transform: "scale(1)" },
    ],
  },

  // 模态框动画
  MODAL: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      { opacity: 0, transform: "scale(0.9)" },
      { opacity: 1, transform: "scale(1)" },
    ],
  },

  // 进度条动画
  PROGRESS: {
    duration: "SLOW",
    easing: "EASE_OUT",
    keyframes: [{ width: "0%" }, { width: "var(--target-width, 100%)" }],
  },

  // 数字计数动画
  COUNT_UP: {
    duration: "SLOWER",
    easing: "EASE_OUT",
  },

  // 平台卡片选中动画
  PLATFORM_SELECT: {
    duration: "NORMAL",
    easing: "BOUNCE",
    keyframes: [
      { transform: "scale(1)" },
      { transform: "scale(1.05)" },
      { transform: "scale(1)" },
    ],
  },

  // 统计卡片动画
  STATS_CARD: {
    duration: "SLOW",
    easing: "SMOOTH",
    stagger: 100,
    keyframes: [
      { opacity: 0, transform: "translateY(30px) rotateX(15deg)" },
      { opacity: 0.8, transform: "translateY(-5px) rotateX(-2deg)" },
      { opacity: 1, transform: "translateY(0) rotateX(0deg)" },
    ],
  },

  // 淡入动画
  FADE_IN: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [{ opacity: 0 }, { opacity: 1 }],
  },

  // 滑入动画
  SLIDE_IN_UP: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      { opacity: 0, transform: "translateY(20px)" },
      { opacity: 1, transform: "translateY(0)" },
    ],
  },

  // 滑入动画（从左）
  SLIDE_IN_LEFT: {
    duration: "NORMAL",
    easing: "SMOOTH",
    keyframes: [
      { opacity: 0, transform: "translateX(-20px)" },
      { opacity: 1, transform: "translateX(0)" },
    ],
  },

  // 弹跳入场
  BOUNCE_IN: {
    duration: "SLOW",
    easing: "BOUNCE",
    keyframes: [
      { opacity: 0, transform: "scale(0.3)" },
      { opacity: 0.9, transform: "scale(1.1)" },
      { opacity: 1, transform: "scale(1)" },
    ],
  },

  // 脉冲动画
  PULSE: {
    duration: "SLOW",
    easing: "EASE_IN_OUT",
    iterationCount: Infinity,
    direction: "alternate",
    keyframes: [{ opacity: 1 }, { opacity: 0.7 }],
  },

  // 震动动画
  SHAKE: {
    duration: "SLOW",
    easing: "EASE_IN_OUT",
    keyframes: [
      { transform: "translateX(0)" },
      { transform: "translateX(-4px)" },
      { transform: "translateX(4px)" },
      { transform: "translateX(-4px)" },
      { transform: "translateX(4px)" },
      { transform: "translateX(0)" },
    ],
  },
};

// 动画工具函数
export const AnimationUtils = {
  // 创建错开动画
  createStaggeredAnimation(elements: Element[], animation: (el: Element, index: number) => void, staggerDelay = 100) {
    elements.forEach((element, index) => {
      setTimeout(() => {
        animation(element, index);
      }, index * staggerDelay);
    });
  },

  // 数字计数动画
  animateNumber(element: HTMLElement, start: number, end: number, duration = 2000, easing = "easeOutQuart") {
    const startTime = performance.now();
    const change = end - start;

    const easingFunctions: Record<string, (t: number) => number> = {
      easeOutQuart: (t: number) => 1 - --t * t * t * t,
      easeInOutCubic: (t: number) =>
        t < 0.5 ? 4 * t * t * t : (t - 1) * (2 * t - 2) * (2 * t - 2) + 1,
      linear: (t: number) => t,
    };

    const easingFunc = easingFunctions[easing] || easingFunctions.easeOutQuart;

    const updateNumber = (currentTime: number) => {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const easedProgress = easingFunc(progress);
      const currentValue = start + change * easedProgress;

      element.textContent = String(Math.round(currentValue));

      if (progress < 1) {
        requestAnimationFrame(updateNumber);
      } else {
        element.textContent = String(end);
      }
    };

    requestAnimationFrame(updateNumber);
  },

  // 创建波纹效果
  createRippleEffect(element: HTMLElement, event: MouseEvent) {
    const rect = element.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const x = event.clientX - rect.left - size / 2;
    const y = event.clientY - rect.top - size / 2;

    const ripple = document.createElement("div");
    ripple.style.cssText = `
      position: absolute;
      border-radius: 50%;
      background: rgba(255, 255, 255, 0.6);
      transform: scale(0);
      animation: ripple 600ms linear;
      left: ${x}px;
      top: ${y}px;
      width: ${size}px;
      height: ${size}px;
      pointer-events: none;
    `;

    element.appendChild(ripple);

    setTimeout(() => {
      ripple.remove();
    }, 600);
  },

  // 平滑滚动到元素
  scrollToElement(element: HTMLElement, offset = 0, duration = 500) {
    const targetPosition = element.offsetTop - offset;
    const startPosition = window.pageYOffset;
    const distance = targetPosition - startPosition;
    let startTime: number | null = null;

    const animation = (currentTime: DOMHighResTimeStamp) => {
      if (startTime === null) startTime = currentTime;
      const timeElapsed = currentTime - startTime;
      const progress = Math.min(timeElapsed / duration, 1);

      // 使用 easeInOutCubic 缓动函数
      const ease =
        progress < 0.5
          ? 4 * progress * progress * progress
          : (progress - 1) * (2 * progress - 2) * (2 * progress - 2) + 1;

      window.scrollTo(0, startPosition + distance * ease);

      if (timeElapsed < duration) {
        requestAnimationFrame(animation);
      }
    };

    requestAnimationFrame(animation);
  },
};

// 动画管理器类
export class AnimationManager {
  config: AnimationConfig;
  runningAnimations: Map<string, Animation>;

  constructor(config: AnimationConfig) {
    this.config = config;
    this.runningAnimations = new Map();
  }

  // 创建动画
  createAnimation(element: Element, keyframes: Keyframe[] | PropertyIndexedKeyframes | null, options: KeyframeAnimationOptions = {}) {
    const animationId = `anim_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

    // 应用配置 - 先展开options，然后覆盖duration和easing为转换后的值
    const finalOptions = {
      fill: "forwards",
      ...options,
      duration: this.config.getDuration((options.duration || "NORMAL") as "NORMAL"),
      easing: this.config.getEasing((options.easing || "SMOOTH") as "SMOOTH"),
    };

    // 如果动画被禁用，返回一个立即完成的Promise
    if (!this.config.enabled || this.config.reducedMotion) {
      return Promise.resolve();
    }

    // 注册动画
    this.config.registerAnimation(animationId);

    // 创建Web Animation
    const animation = element.animate(keyframes, finalOptions as unknown as KeyframeAnimationOptions);
    this.runningAnimations.set(animationId, animation);

    // 返回Promise
    return new Promise<void>((resolve, reject) => {
      animation.addEventListener("finish", () => {
        this.config.unregisterAnimation(animationId);
        this.runningAnimations.delete(animationId);
        resolve();
      });

      animation.addEventListener("cancel", () => {
        this.config.unregisterAnimation(animationId);
        this.runningAnimations.delete(animationId);
        reject(new Error("Animation cancelled"));
      });
    });
  }

  // 批量动画
  createBatchAnimation(animations: Array<{ element: Element; keyframes: Keyframe[] | PropertyIndexedKeyframes | null; options?: KeyframeAnimationOptions }>, options: { stagger?: number; concurrent?: boolean } = {}) {
    const { stagger = 0, concurrent = false } = options;

    if (concurrent) {
      // 并发执行
      return Promise.all(
        animations.map(({ element, keyframes, options }) =>
          this.createAnimation(element, keyframes, options),
        ),
      );
    } else {
      // 错开执行
      return animations.reduce(
        (promise, { element, keyframes, options }, index) => {
          return promise.then(() => {
            if (stagger > 0 && index > 0) {
              return new Promise((resolve) =>
                setTimeout(resolve, stagger),
              ).then(() => this.createAnimation(element, keyframes, options));
            }
            return this.createAnimation(element, keyframes, options);
          });
        },
        Promise.resolve(),
      );
    }
  }

  // 停止所有动画
  stopAllAnimations() {
    this.runningAnimations.forEach((animation) => {
      animation.cancel();
    });
    this.runningAnimations.clear();
    this.config.activeAnimations.clear();
  }

  // 暂停所有动画
  pauseAllAnimations() {
    this.runningAnimations.forEach((animation) => {
      animation.pause();
    });
  }

  // 恢复所有动画
  resumeAllAnimations() {
    this.runningAnimations.forEach((animation) => {
      animation.play();
    });
  }

  // 获取运行中的动画数量
  getActiveAnimationCount() {
    return this.runningAnimations.size;
  }
}

// 创建全局动画配置实例
export const globalAnimationConfig = new AnimationConfig();

// 创建全局动画管理器实例
export const globalAnimationManager = new AnimationManager(
  globalAnimationConfig,
);

// 在DOM加载完成后初始化
if (typeof window !== "undefined") {
  document.addEventListener("DOMContentLoaded", () => {
    globalAnimationConfig.updateGlobalAnimationState();
  });
}

// 便捷的动画函数
export const animate = {
  // 快速创建动画
  create: (element: Element, preset: string, options: KeyframeAnimationOptions = {}) => {
    const presetConfig = (ANIMATION_PRESETS as Record<string, { keyframes?: unknown; duration?: unknown; easing?: unknown }>)[preset];
    if (!presetConfig || typeof presetConfig !== "object") {
      log.warn(`Animation preset "${preset}" not found`);
      return Promise.resolve();
    }

    const { keyframes, ...presetOptions } = presetConfig;
    return globalAnimationManager.createAnimation(
      element,
      keyframes as Keyframe[],
      { ...presetOptions, ...options } as KeyframeAnimationOptions,
    );
  },

  // 批量动画
  batch: (animations: Array<{ element: Element; keyframes: Keyframe[] | PropertyIndexedKeyframes | null; options?: KeyframeAnimationOptions }>, options: { stagger?: number; concurrent?: boolean } = {}) => {
    return globalAnimationManager.createBatchAnimation(animations, options);
  },

  // 数字计数
  countUp: (element: HTMLElement, start: number, end: number, duration?: number) => {
    return AnimationUtils.animateNumber(element, start, end, duration);
  },

  // 波纹效果
  ripple: (element: HTMLElement, event: MouseEvent) => {
    return AnimationUtils.createRippleEffect(element, event);
  },

  // 平滑滚动
  scrollTo: (element: HTMLElement, offset?: number, duration?: number) => {
    return AnimationUtils.scrollToElement(element, offset, duration);
  },
};

export default {
  AnimationConfig,
  AnimationManager,
  ANIMATION_DURATION,
  EASING_FUNCTIONS,
  ANIMATION_PRESETS,
  AnimationUtils,
  globalAnimationConfig,
  globalAnimationManager,
  animate,
};
