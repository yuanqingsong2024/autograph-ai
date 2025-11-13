/**
 * Performance Composable
 * Vue 组合式 API 性能优化钩子
 */

import { ref, onMounted, onUnmounted, watch } from "vue";
import {
  debounce,
  throttle,
  rafThrottle,
  runWhenIdle,
  batchUpdateManager,
  dataCacheManager,
  scrollPerformanceOptimizer,
  formInputOptimizer,
  memoryOptimizer,
} from "@/utils/performance-enhancer";

/**
 * 使用防抖
 */
export function useDebounce(fn, delay = 300) {
  const debouncedFn = debounce(fn, delay);

  onUnmounted(() => {
    // 清理防抖定时器
    if (debouncedFn.cancel) {
      debouncedFn.cancel();
    }
  });

  return debouncedFn;
}

/**
 * 使用节流
 */
export function useThrottle(fn, limit = 300) {
  const throttledFn = throttle(fn, limit);

  return throttledFn;
}

/**
 * 使用 RAF 节流
 */
export function useRafThrottle(fn) {
  const rafThrottledFn = rafThrottle(fn);

  return rafThrottledFn;
}

/**
 * 使用批量更新
 */
export function useBatchUpdate() {
  const scheduleUpdate = (key, updateFn) => {
    batchUpdateManager.schedule(key, updateFn);
  };

  onUnmounted(() => {
    batchUpdateManager.cancel();
  });

  return {
    scheduleUpdate,
  };
}

/**
 * 使用数据缓存
 */
export function useDataCache(options = {}) {
  const cache = dataCacheManager;

  const getCachedData = async (key, fetcher, maxAge) => {
    // 检查缓存
    const cached = cache.get(key);
    if (cached !== null) {
      return cached;
    }

    // 获取新数据
    const data = await fetcher();
    cache.set(key, data, maxAge);
    return data;
  };

  const invalidateCache = (key) => {
    cache.delete(key);
  };

  const clearCache = () => {
    cache.clear();
  };

  return {
    getCachedData,
    invalidateCache,
    clearCache,
  };
}

/**
 * 使用滚动优化
 */
export function useScrollOptimization(handler, options = {}) {
  const key = Symbol("scroll-handler");
  const element = options.element || window;

  onMounted(() => {
    scrollPerformanceOptimizer.addScrollHandler(key, handler, element);
  });

  onUnmounted(() => {
    scrollPerformanceOptimizer.removeScrollHandler(key);
  });
}

/**
 * 使用表单输入优化
 */
export function useFormInputOptimization(handler, delay = 300) {
  const key = Symbol("input-handler");
  const optimizedHandler = formInputOptimizer.addInputHandler(
    key,
    handler,
    delay,
  );

  onUnmounted(() => {
    formInputOptimizer.removeInputHandler(key);
  });

  return optimizedHandler;
}

/**
 * 使用虚拟列表
 */
export function useVirtualList(items, options = {}) {
  const itemHeight = options.itemHeight || 50;
  const containerHeight = options.containerHeight || 600;
  const buffer = options.buffer || 5;

  const scrollTop = ref(0);
  const visibleItems = ref([]);
  const totalHeight = ref(0);
  const offsetY = ref(0);

  const updateVisibleItems = () => {
    const startIndex = Math.max(
      0,
      Math.floor(scrollTop.value / itemHeight) - buffer,
    );
    const visibleCount = Math.ceil(containerHeight / itemHeight);
    const endIndex = Math.min(
      items.value.length,
      startIndex + visibleCount + buffer * 2,
    );

    visibleItems.value = items.value
      .slice(startIndex, endIndex)
      .map((item, index) => ({
        ...item,
        index: startIndex + index,
      }));

    offsetY.value = startIndex * itemHeight;
    totalHeight.value = items.value.length * itemHeight;
  };

  const handleScroll = rafThrottle((event) => {
    scrollTop.value = event.target.scrollTop;
    updateVisibleItems();
  });

  watch(
    items,
    () => {
      updateVisibleItems();
    },
    { immediate: true },
  );

  return {
    visibleItems,
    totalHeight,
    offsetY,
    handleScroll,
  };
}

/**
 * 使用懒加载
 */
export function useLazyLoad(options = {}) {
  const observer = ref(null);
  const loadedElements = new WeakSet();

  onMounted(() => {
    if ("IntersectionObserver" in window) {
      observer.value = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting && !loadedElements.has(entry.target)) {
              const element = entry.target;
              const src = element.dataset.src || element.dataset.lazySrc;

              if (src) {
                if (element.tagName === "IMG") {
                  element.src = src;
                } else {
                  element.style.backgroundImage = `url(${src})`;
                }

                loadedElements.add(element);
                element.classList.add("loaded");
                observer.value.unobserve(element);
              }
            }
          });
        },
        {
          rootMargin: options.rootMargin || "50px",
          threshold: options.threshold || 0.01,
        },
      );
    }
  });

  onUnmounted(() => {
    if (observer.value) {
      observer.value.disconnect();
    }
  });

  const observe = (element) => {
    if (observer.value && element) {
      observer.value.observe(element);
    }
  };

  const unobserve = (element) => {
    if (observer.value && element) {
      observer.value.unobserve(element);
    }
  };

  return {
    observe,
    unobserve,
  };
}

/**
 * 使用空闲时执行
 */
export function useIdleCallback(callback, options = {}) {
  let idleId = null;

  onMounted(() => {
    idleId = runWhenIdle(callback, options);
  });

  onUnmounted(() => {
    if (idleId && "cancelIdleCallback" in window) {
      cancelIdleCallback(idleId);
    } else if (idleId) {
      clearTimeout(idleId);
    }
  });
}

/**
 * 使用内存优化
 */
export function useMemoryOptimization() {
  const registerCleanup = (task) => {
    memoryOptimizer.registerCleanup(task);
  };

  const checkMemory = () => {
    return memoryOptimizer.checkMemoryUsage();
  };

  onUnmounted(() => {
    memoryOptimizer.cleanup();
  });

  return {
    registerCleanup,
    checkMemory,
  };
}

/**
 * 使用性能监控
 */
export function usePerformanceMonitoring() {
  const metrics = ref({
    fps: 60,
    memory: null,
    loadTime: 0,
  });

  onMounted(() => {
    // 监控 FPS
    let frameCount = 0;
    let lastTime = performance.now();

    const measureFPS = () => {
      const currentTime = performance.now();
      frameCount++;

      if (currentTime >= lastTime + 1000) {
        metrics.value.fps = Math.round(
          (frameCount * 1000) / (currentTime - lastTime),
        );
        frameCount = 0;
        lastTime = currentTime;
      }

      requestAnimationFrame(measureFPS);
    };

    measureFPS();

    // 监控内存
    if (performance.memory) {
      const checkMemory = () => {
        const { usedJSHeapSize, jsHeapSizeLimit } = performance.memory;
        metrics.value.memory = {
          used: (usedJSHeapSize / 1024 / 1024).toFixed(2) + " MB",
          usageRatio:
            ((usedJSHeapSize / jsHeapSizeLimit) * 100).toFixed(2) + "%",
        };
      };

      checkMemory();
      setInterval(checkMemory, 5000);
    }

    // 记录加载时间
    if (performance.timing) {
      metrics.value.loadTime =
        performance.timing.loadEventEnd - performance.timing.navigationStart;
    }
  });

  return {
    metrics,
  };
}

/**
 * 使用组件懒加载
 */
export function useComponentLazyLoad(componentLoader) {
  const component = ref(null);
  const loading = ref(false);
  const error = ref(null);

  const loadComponent = async () => {
    if (component.value) return;

    loading.value = true;
    error.value = null;

    try {
      component.value = await componentLoader();
    } catch (err) {
      error.value = err;
      console.error("Failed to load component:", err);
    } finally {
      loading.value = false;
    }
  };

  return {
    component,
    loading,
    error,
    loadComponent,
  };
}

export default {
  useDebounce,
  useThrottle,
  useRafThrottle,
  useBatchUpdate,
  useDataCache,
  useScrollOptimization,
  useFormInputOptimization,
  useVirtualList,
  useLazyLoad,
  useIdleCallback,
  useMemoryOptimization,
  usePerformanceMonitoring,
  useComponentLazyLoad,
};
