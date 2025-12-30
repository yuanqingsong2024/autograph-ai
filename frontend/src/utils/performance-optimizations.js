/**
 * Performance Optimization Utilities
 * 
 * 提供防抖、节流和其他性能优化工具函数
 * 用于优化数据采集模块的交互响应性能
 */

import { useDebounceFn, useThrottleFn } from '@vueuse/core';
import { ref, watch, nextTick } from 'vue';

/**
 * 创建防抖搜索处理器
 * @param {Function} searchFn - 搜索函数
 * @param {number} delay - 延迟时间(ms)，默认300ms
 * @returns {Function} 防抖后的搜索函数
 */
export function createDebouncedSearch(searchFn, delay = 300) {
  return useDebounceFn(searchFn, delay);
}

/**
 * 创建节流滚动处理器
 * @param {Function} scrollFn - 滚动处理函数
 * @param {number} delay - 延迟时间(ms)，默认100ms
 * @returns {Function} 节流后的滚动函数
 */
export function createThrottledScroll(scrollFn, delay = 100) {
  return useThrottleFn(scrollFn, delay);
}

/**
 * 创建防抖输入处理器
 * @param {Function} inputFn - 输入处理函数
 * @param {number} delay - 延迟时间(ms)，默认500ms
 * @returns {Function} 防抖后的输入函数
 */
export function createDebouncedInput(inputFn, delay = 500) {
  return useDebounceFn(inputFn, delay);
}

/**
 * 创建节流窗口调整处理器
 * @param {Function} resizeFn - 窗口调整处理函数
 * @param {number} delay - 延迟时间(ms)，默认200ms
 * @returns {Function} 节流后的调整函数
 */
export function createThrottledResize(resizeFn, delay = 200) {
  return useThrottleFn(resizeFn, delay);
}

/**
 * 批量状态更新优化器
 * 将多个状态更新合并到一个nextTick中执行
 * @param {Function} updateFn - 更新函数
 * @returns {Function} 优化后的更新函数
 */
export function createBatchedUpdate(updateFn) {
  let pending = false;
  let updates = [];

  return (...args) => {
    updates.push(args);
    
    if (!pending) {
      pending = true;
      nextTick(() => {
        const allUpdates = [...updates];
        updates = [];
        pending = false;
        updateFn(allUpdates);
      });
    }
  };
}

/**
 * 创建智能防抖器
 * 根据输入频率自动调整防抖延迟
 * @param {Function} fn - 要防抖的函数
 * @param {Object} options - 配置选项
 * @returns {Function} 智能防抖函数
 */
export function createSmartDebounce(fn, options = {}) {
  const {
    minDelay = 100,
    maxDelay = 1000,
    threshold = 5, // 触发次数阈值
  } = options;

  let count = 0;
  let lastTime = 0;
  let timer = null;

  return function(...args) {
    const now = Date.now();
    const timeSinceLastCall = now - lastTime;
    
    // 计算当前延迟
    if (timeSinceLastCall < 200) {
      count++;
    } else {
      count = 0;
    }
    
    const delay = Math.min(
      maxDelay,
      minDelay + (count * 50)
    );
    
    lastTime = now;
    
    if (timer) {
      clearTimeout(timer);
    }
    
    timer = setTimeout(() => {
      fn.apply(this, args);
      count = 0;
    }, delay);
  };
}

/**
 * 减少不必要的重渲染
 * 使用浅比较检查值是否真正改变
 * @param {Ref} targetRef - 目标ref
 * @param {Function} updateFn - 更新函数
 * @returns {Function} 优化后的更新函数
 */
export function createOptimizedUpdate(targetRef, updateFn) {
  return (newValue) => {
    // 浅比较
    if (JSON.stringify(targetRef.value) !== JSON.stringify(newValue)) {
      updateFn(newValue);
    }
  };
}

/**
 * 创建请求去重器
 * 防止相同请求在短时间内重复发送
 * @param {Function} requestFn - 请求函数
 * @param {number} ttl - 缓存时间(ms)，默认1000ms
 * @returns {Function} 去重后的请求函数
 */
export function createRequestDeduplicator(requestFn, ttl = 1000) {
  const cache = new Map();
  
  return async function(...args) {
    const key = JSON.stringify(args);
    const cached = cache.get(key);
    
    if (cached && Date.now() - cached.timestamp < ttl) {
      return cached.promise;
    }
    
    const promise = requestFn.apply(this, args);
    cache.set(key, {
      promise,
      timestamp: Date.now()
    });
    
    // 清理过期缓存
    setTimeout(() => {
      cache.delete(key);
    }, ttl);
    
    return promise;
  };
}

/**
 * 创建状态合并器
 * 将多个小的状态更新合并为一次更新
 * @param {number} delay - 合并延迟(ms)，默认16ms (一帧)
 * @returns {Object} 包含add和flush方法的合并器
 */
export function createStateMerger(delay = 16) {
  const updates = ref({});
  let timer = null;
  let callback = null;

  const add = (key, value) => {
    updates.value[key] = value;
    
    if (timer) {
      clearTimeout(timer);
    }
    
    timer = setTimeout(() => {
      if (callback) {
        callback({ ...updates.value });
      }
      updates.value = {};
    }, delay);
  };

  const flush = () => {
    if (timer) {
      clearTimeout(timer);
    }
    if (callback && Object.keys(updates.value).length > 0) {
      callback({ ...updates.value });
    }
    updates.value = {};
  };

  const onFlush = (fn) => {
    callback = fn;
  };

  return {
    add,
    flush,
    onFlush
  };
}

/**
 * 监听器优化
 * 创建带防抖的watch
 * @param {Ref} source - 监听源
 * @param {Function} callback - 回调函数
 * @param {Object} options - 配置选项
 * @returns {Function} 停止监听函数
 */
export function watchDebounced(source, callback, options = {}) {
  const { delay = 300, ...watchOptions } = options;
  const debouncedCallback = useDebounceFn(callback, delay);
  
  return watch(source, debouncedCallback, watchOptions);
}

/**
 * 监听器优化
 * 创建带节流的watch
 * @param {Ref} source - 监听源
 * @param {Function} callback - 回调函数
 * @param {Object} options - 配置选项
 * @returns {Function} 停止监听函数
 */
export function watchThrottled(source, callback, options = {}) {
  const { delay = 100, ...watchOptions } = options;
  const throttledCallback = useThrottleFn(callback, delay);
  
  return watch(source, throttledCallback, watchOptions);
}

/**
 * 创建性能监控器
 * 监控函数执行时间
 * @param {Function} fn - 要监控的函数
 * @param {string} name - 函数名称
 * @returns {Function} 包装后的函数
 */
export function createPerformanceMonitor(fn, name) {
  return async function(...args) {
    const start = performance.now();
    try {
      const result = await fn.apply(this, args);
      const duration = performance.now() - start;
      
      if (duration > 100) {
        console.warn(`[Performance] ${name} took ${duration.toFixed(2)}ms`);
      }
      
      return result;
    } catch (error) {
      const duration = performance.now() - start;
      console.error(`[Performance] ${name} failed after ${duration.toFixed(2)}ms`, error);
      throw error;
    }
  };
}

/**
 * 创建渲染优化器
 * 使用requestAnimationFrame优化DOM更新
 * @param {Function} updateFn - 更新函数
 * @returns {Function} 优化后的更新函数
 */
export function createRenderOptimizer(updateFn) {
  let rafId = null;
  let pending = false;
  
  return function(...args) {
    if (pending) {
      return;
    }
    
    pending = true;
    
    if (rafId) {
      cancelAnimationFrame(rafId);
    }
    
    rafId = requestAnimationFrame(() => {
      updateFn.apply(this, args);
      pending = false;
      rafId = null;
    });
  };
}

export default {
  createDebouncedSearch,
  createThrottledScroll,
  createDebouncedInput,
  createThrottledResize,
  createBatchedUpdate,
  createSmartDebounce,
  createOptimizedUpdate,
  createRequestDeduplicator,
  createStateMerger,
  watchDebounced,
  watchThrottled,
  createPerformanceMonitor,
  createRenderOptimizer,
};
