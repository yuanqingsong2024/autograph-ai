/**
 * Performance Enhancer
 * 性能增强工具 - 确保所有功能操作流畅，无明显卡顿
 */

/** 任意函数类型（供 debounce/throttle 等通用工具复用） */
type AnyFn = (...args: any[]) => any;

/**
 * 防抖函数 - 延迟执行，避免频繁触发
 */
export function debounce(func: AnyFn, wait = 300, immediate = false) {
  let timeout: ReturnType<typeof setTimeout> | null = null;
  return function executedFunction(this: unknown, ...args: any[]) {
    const context = this;
    const later = () => {
      timeout = null;
      if (!immediate) func.apply(context, args);
    };
    const callNow = immediate && !timeout;
    if (timeout) clearTimeout(timeout);
    timeout = setTimeout(later, wait);
    if (callNow) func.apply(context, args);
  };
}

/**
 * 节流函数 - 限制执行频率
 */
export function throttle(func: AnyFn, limit = 300) {
  let inThrottle = false;
  return function executedFunction(this: unknown, ...args: any[]) {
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
export function rafThrottle(func: AnyFn) {
  let rafId: number | null = null;
  return function executedFunction(this: unknown, ...args: any[]) {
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
export function runWhenIdle(callback: () => void, options: IdleRequestOptions = {}) {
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
  pendingUpdates: Map<unknown, () => void>;
  rafId: number | null;

  constructor() {
    this.pendingUpdates = new Map();
    this.rafId = null;
  }

  schedule(key: unknown, updateFn: () => void) {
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

/** VirtualScrollHelper 构造选项 */
interface VirtualScrollHelperOptions {
  itemHeight?: number;
  buffer?: number;
  containerHeight?: number;
}

/**
 * 虚拟滚动助手 - 优化大列表渲染
 */
export class VirtualScrollHelper {
  itemHeight: number;
  buffer: number;
  containerHeight: number;

  constructor(options: VirtualScrollHelperOptions = {}) {
    this.itemHeight = options.itemHeight || 50;
    this.buffer = options.buffer || 5;
    this.containerHeight = options.containerHeight || 600;
  }

  getVisibleRange(scrollTop: number, totalItems: number) {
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

  getTotalHeight(totalItems: number) {
    return totalItems * this.itemHeight;
  }
}

/** ImageLazyLoader 构造选项 */
interface ImageLazyLoaderOptions {
  rootMargin?: string;
  threshold?: number;
}

/**
 * 图片懒加载优化器
 */
export class ImageLazyLoader {
  rootMargin: string;
  threshold: number;
  loadedImages: WeakSet<Element>;
  observer: IntersectionObserver | null;

  constructor(options: ImageLazyLoaderOptions = {}) {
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

  observe(img: Element | null) {
    if (this.observer && img) {
      this.observer.observe(img);
    } else {
      // 降级方案：直接加载
      this.loadImage(img);
    }
  }

  loadImage(img: any) {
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

/** 缓存条目 */
interface CacheItem {
  value: unknown;
  timestamp: number;
  maxAge: number;
}

/** DataCacheManager 构造选项 */
interface DataCacheManagerOptions {
  maxAge?: number;
  maxSize?: number;
}

/**
 * 数据缓存管理器 - 减少重复请求
 */
export class DataCacheManager {
  maxAge: number;
  maxSize: number;
  cache: Map<unknown, CacheItem>;

  constructor(options: DataCacheManagerOptions = {}) {
    this.maxAge = options.maxAge || 5 * 60 * 1000; // 5分钟
    this.maxSize = options.maxSize || 100;
    this.cache = new Map();
  }

  set(key: unknown, value: unknown, maxAge = this.maxAge) {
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

  get(key: unknown) {
    const item = this.cache.get(key);
    if (!item) return null;

    const age = Date.now() - item.timestamp;
    if (age > item.maxAge) {
      this.cache.delete(key);
      return null;
    }

    return item.value;
  }

  has(key: unknown) {
    return this.get(key) !== null;
  }

  clear() {
    this.cache.clear();
  }

  delete(key: unknown) {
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
  loadingComponents: Map<string, Promise<unknown>>;
  loadedComponents: Set<string>;

  constructor() {
    this.loadingComponents = new Map();
    this.loadedComponents = new Set();
  }

  async loadComponent(componentName: string, loader: () => Promise<unknown>) {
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

/** 滚动处理器条目 */
interface ScrollHandlerEntry {
  handler: (...args: any[]) => void;
  element: Window | HTMLElement;
}

/** ScrollPerformanceOptimizer 构造选项 */
interface ScrollPerformanceOptimizerOptions {
  throttleDelay?: number;
}

/**
 * 滚动性能优化器
 */
export class ScrollPerformanceOptimizer {
  throttleDelay: number;
  handlers: Map<unknown, ScrollHandlerEntry>;

  constructor(options: ScrollPerformanceOptimizerOptions = {}) {
    this.throttleDelay = options.throttleDelay || 16; // ~60fps
    this.handlers = new Map();
  }

  addScrollHandler(key: unknown, handler: (...args: any[]) => void, element: Window | HTMLElement = window) {
    const throttledHandler = rafThrottle(handler);
    this.handlers.set(key, { handler: throttledHandler, element });
    element.addEventListener("scroll", throttledHandler, { passive: true });
  }

  removeScrollHandler(key: unknown) {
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

/** FormInputOptimizer 构造选项 */
interface FormInputOptimizerOptions {
  debounceDelay?: number;
}

/**
 * 表单输入优化器
 */
export class FormInputOptimizer {
  debounceDelay: number;
  handlers: Map<unknown, (...args: any[]) => void>;

  constructor(options: FormInputOptimizerOptions = {}) {
    this.debounceDelay = options.debounceDelay || 300;
    this.handlers = new Map();
  }

  addInputHandler(key: unknown, handler: (...args: any[]) => void, delay = this.debounceDelay) {
    const debouncedHandler = debounce(handler, delay);
    this.handlers.set(key, debouncedHandler);
    return debouncedHandler;
  }

  removeInputHandler(key: unknown) {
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
  frameCount: number;
  lastTime: number;
  fps: number;
  monitoring: boolean;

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
  cleanupTasks: Array<() => void>;

  constructor() {
    this.cleanupTasks = [];
  }

  registerCleanup(task: () => void) {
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
    const perf = performance as Performance & { memory?: { usedJSHeapSize: number; totalJSHeapSize: number; jsHeapSizeLimit: number } };
    if (perf.memory) {
      const { usedJSHeapSize, totalJSHeapSize, jsHeapSizeLimit } =
        perf.memory;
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
