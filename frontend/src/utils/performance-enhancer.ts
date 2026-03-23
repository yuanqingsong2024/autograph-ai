/**
 * Performance Enhancer
 * 性能增强工具 - 确保所有功能操作流畅，无明显卡顿
 */

/**
 * 防抖函数 - 延迟执行，避免频繁触发
 */
export function debounce(func, wait = 300, immediate = false) {
  let timeout;
  return function executedFunction(...args) {
    const context = this;
    const later = () => {
      timeout = null;
      if (!immediate) func.apply(context, args);
    };
    const callNow = immediate && !timeout;
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
    if (callNow) func.apply(context, args);
  };
}

/**
 * 节流函数 - 限制执行频率
 */
export function throttle(func, limit = 300) {
  let inThrottle;
  return function executedFunction(...args) {
    const context = this;
    if (!inThrottle) {
      func.apply(context, args);
      inThrottle = true;
      setTimeout(() => (inThrottle = false), limit);
    }
  };
}

/**
 * 请求动画帧节流 - 使用 RAF 优化动画性能
 */
export function rafThrottle(func) {
  let rafId = null;
  return function executedFunction(...args) {
    const context = this;
    if (rafId === null) {
      rafId = requestAnimationFrame(() => {
        func.apply(context, args);
        rafId = null;
      });
    }
  };
}

/**
 * 空闲时执行 - 利用浏览器空闲时间执行任务
 */
export function runWhenIdle(callback, options = {}) {
  if ("requestIdleCallback" in window) {
    return requestIdleCallback(callback, options);
  }
  // 降级方案
  return setTimeout(callback, 1);
}

/**
 * 批量更新管理器 - 合并多个更新操作
 */
export class BatchUpdateManager {
  constructor() {
    this.pendingUpdates = new Map();
    this.rafId = null;
  }

  schedule(key, updateFn) {
    this.pendingUpdates.set(key, updateFn);

    if (!this.rafId) {
      this.rafId = requestAnimationFrame(() => {
        this.flush();
      });
    }
  }

  flush() {
    const updates = Array.from(this.pendingUpdates.values());
    this.pendingUpdates.clear();
    this.rafId = null;

    updates.forEach((updateFn) => {
      try {
        updateFn();
      } catch (error) {
        console.error("Batch update error:", error);
      }
    });
  }

  cancel() {
    if (this.rafId) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
    this.pendingUpdates.clear();
  }
}

/**
 * 虚拟滚动助手 - 优化大列表渲染
 */
export class VirtualScrollHelper {
  constructor(options = {}) {
    this.itemHeight = options.itemHeight || 50;
    this.buffer = options.buffer || 5;
    this.containerHeight = options.containerHeight || 600;
  }

  getVisibleRange(scrollTop, totalItems) {
    const startIndex = Math.max(
      0,
      Math.floor(scrollTop / this.itemHeight) - this.buffer,
    );
    const visibleCount = Math.ceil(this.containerHeight / this.itemHeight);
    const endIndex = Math.min(
      totalItems,
      startIndex + visibleCount + this.buffer * 2,
    );

    return {
      startIndex,
      endIndex,
      offsetY: startIndex * this.itemHeight,
    };
  }

  getTotalHeight(totalItems) {
    return totalItems * this.itemHeight;
  }
}

/**
 * 图片懒加载优化器
 */
export class ImageLazyLoader {
  constructor(options = {}) {
    this.rootMargin = options.rootMargin || "50px";
    this.threshold = options.threshold || 0.01;
    this.loadedImages = new WeakSet();
    this.observer = null;
    this.init();
  }

  init() {
    if ("IntersectionObserver" in window) {
      this.observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting && !this.loadedImages.has(entry.target)) {
              this.loadImage(entry.target);
            }
          });
        },
        {
          rootMargin: this.rootMargin,
          threshold: this.threshold,
        },
      );
    }
  }

  observe(img) {
    if (this.observer && img) {
      this.observer.observe(img);
    } else {
      // 降级方案：直接加载
      this.loadImage(img);
    }
  }

  loadImage(img) {
    const src = img.dataset.src || img.dataset.lazySrc;
    if (src && !this.loadedImages.has(img)) {
      img.src = src;
      this.loadedImages.add(img);
      img.classList.add("loaded");

      if (this.observer) {
        this.observer.unobserve(img);
      }
    }
  }

  disconnect() {
    if (this.observer) {
      this.observer.disconnect();
    }
  }
}

/**
 * 数据缓存管理器 - 减少重复请求
 */
export class DataCacheManager {
  constructor(options = {}) {
    this.maxAge = options.maxAge || 5 * 60 * 1000; // 5分钟
    this.maxSize = options.maxSize || 100;
    this.cache = new Map();
  }

  set(key, value, maxAge = this.maxAge) {
    // 如果缓存已满，删除最旧的项
    if (this.cache.size >= this.maxSize) {
      const firstKey = this.cache.keys().next().value;
      this.cache.delete(firstKey);
    }

    this.cache.set(key, {
      value,
      timestamp: Date.now(),
      maxAge,
    });
  }

  get(key) {
    const item = this.cache.get(key);
    if (!item) return null;

    const age = Date.now() - item.timestamp;
    if (age > item.maxAge) {
      this.cache.delete(key);
      return null;
    }

    return item.value;
  }

  has(key) {
    return this.get(key) !== null;
  }

  clear() {
    this.cache.clear();
  }

  delete(key) {
    this.cache.delete(key);
  }

  // 清理过期缓存
  cleanup() {
    const now = Date.now();
    for (const [key, item] of this.cache.entries()) {
      if (now - item.timestamp > item.maxAge) {
        this.cache.delete(key);
      }
    }
  }
}

/**
 * 组件加载优化器
 */
export class ComponentLoadOptimizer {
  constructor() {
    this.loadingComponents = new Map();
    this.loadedComponents = new Set();
  }

  async loadComponent(componentName, loader) {
    // 如果已加载，直接返回
    if (this.loadedComponents.has(componentName)) {
      return;
    }

    // 如果正在加载，返回现有的 Promise
    if (this.loadingComponents.has(componentName)) {
      return this.loadingComponents.get(componentName);
    }

    // 开始加载
    const loadPromise = loader()
      .then((component) => {
        this.loadedComponents.add(componentName);
        this.loadingComponents.delete(componentName);
        return component;
      })
      .catch((error) => {
        this.loadingComponents.delete(componentName);
        throw error;
      });

    this.loadingComponents.set(componentName, loadPromise);
    return loadPromise;
  }
}

/**
 * 滚动性能优化器
 */
export class ScrollPerformanceOptimizer {
  constructor(options = {}) {
    this.throttleDelay = options.throttleDelay || 16; // ~60fps
    this.handlers = new Map();
  }

  addScrollHandler(key, handler, element = window) {
    const throttledHandler = rafThrottle(handler);
    this.handlers.set(key, { handler: throttledHandler, element });
    element.addEventListener("scroll", throttledHandler, { passive: true });
  }

  removeScrollHandler(key) {
    const item = this.handlers.get(key);
    if (item) {
      item.element.removeEventListener("scroll", item.handler);
      this.handlers.delete(key);
    }
  }

  removeAllHandlers() {
    this.handlers.forEach((item, key) => {
      this.removeScrollHandler(key);
    });
  }
}

/**
 * 表单输入优化器
 */
export class FormInputOptimizer {
  constructor(options = {}) {
    this.debounceDelay = options.debounceDelay || 300;
    this.handlers = new Map();
  }

  addInputHandler(key, handler, delay = this.debounceDelay) {
    const debouncedHandler = debounce(handler, delay);
    this.handlers.set(key, debouncedHandler);
    return debouncedHandler;
  }

  removeInputHandler(key) {
    this.handlers.delete(key);
  }

  clear() {
    this.handlers.clear();
  }
}

/**
 * 动画性能监控器
 */
export class AnimationPerformanceMonitor {
  constructor() {
    this.frameCount = 0;
    this.lastTime = performance.now();
    this.fps = 60;
    this.monitoring = false;
  }

  start() {
    this.monitoring = true;
    this.measure();
  }

  stop() {
    this.monitoring = false;
  }

  measure() {
    if (!this.monitoring) return;

    const currentTime = performance.now();
    this.frameCount++;

    if (currentTime >= this.lastTime + 1000) {
      this.fps = Math.round(
        (this.frameCount * 1000) / (currentTime - this.lastTime),
      );
      this.frameCount = 0;
      this.lastTime = currentTime;

      // 如果 FPS 低于 30，发出警告
      if (this.fps < 30) {
        console.warn(`Low FPS detected: ${this.fps}`);
      }
    }

    requestAnimationFrame(() => this.measure());
  }

  getFPS() {
    return this.fps;
  }
}

/**
 * 内存优化助手
 */
export class MemoryOptimizer {
  constructor() {
    this.cleanupTasks = [];
  }

  registerCleanup(task) {
    this.cleanupTasks.push(task);
  }

  cleanup() {
    this.cleanupTasks.forEach((task) => {
      try {
        task();
      } catch (error) {
        console.error("Cleanup task error:", error);
      }
    });
    this.cleanupTasks = [];
  }

  // 检查内存使用情况
  checkMemoryUsage() {
    if (performance.memory) {
      const { usedJSHeapSize, totalJSHeapSize, jsHeapSizeLimit } =
        performance.memory;
      const usageRatio = usedJSHeapSize / jsHeapSizeLimit;

      return {
        used: usedJSHeapSize,
        total: totalJSHeapSize,
        limit: jsHeapSizeLimit,
        usageRatio,
        warning: usageRatio > 0.9,
      };
    }
    return null;
  }
}

// 创建全局实例
export const batchUpdateManager = new BatchUpdateManager();
export const imageLazyLoader = new ImageLazyLoader();
export const dataCacheManager = new DataCacheManager();
export const componentLoadOptimizer = new ComponentLoadOptimizer();
export const scrollPerformanceOptimizer = new ScrollPerformanceOptimizer();
export const formInputOptimizer = new FormInputOptimizer();
export const animationPerformanceMonitor = new AnimationPerformanceMonitor();
export const memoryOptimizer = new MemoryOptimizer();

// 导出默认对象
export default {
  debounce,
  throttle,
  rafThrottle,
  runWhenIdle,
  BatchUpdateManager,
  VirtualScrollHelper,
  ImageLazyLoader,
  DataCacheManager,
  ComponentLoadOptimizer,
  ScrollPerformanceOptimizer,
  FormInputOptimizer,
  AnimationPerformanceMonitor,
  MemoryOptimizer,
  // 全局实例
  batchUpdateManager,
  imageLazyLoader,
  dataCacheManager,
  componentLoadOptimizer,
  scrollPerformanceOptimizer,
  formInputOptimizer,
  animationPerformanceMonitor,
  memoryOptimizer,
};
