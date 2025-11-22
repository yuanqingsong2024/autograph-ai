/**
 * API配置页面性能优化工具
 */

/**
 * 防抖函数
 * @param {Function} func - 要防抖的函数
 * @param {number} wait - 等待时间(毫秒)
 * @param {boolean} immediate - 是否立即执行
 * @returns {Function} 防抖后的函数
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
 * 节流函数
 * @param {Function} func - 要节流的函数
 * @param {number} limit - 时间限制(毫秒)
 * @returns {Function} 节流后的函数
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
 * 延迟加载函数
 * @param {Function} loader - 加载函数
 * @param {number} delay - 延迟时间(毫秒)
 * @returns {Promise} 加载结果
 */
export function lazyLoad(loader, delay = 0) {
  return new Promise((resolve) => {
    setTimeout(async () => {
      const result = await loader();
      resolve(result);
    }, delay);
  });
}

/**
 * 批量请求优化
 * @param {Array} requests - 请求数组
 * @param {number} batchSize - 批次大小
 * @param {number} delay - 批次间延迟(毫秒)
 * @returns {Promise<Array>} 所有请求结果
 */
export async function batchRequests(requests, batchSize = 3, delay = 100) {
  const results = [];

  for (let i = 0; i < requests.length; i += batchSize) {
    const batch = requests.slice(i, i + batchSize);
    const batchResults = await Promise.all(batch.map((req) => req()));
    results.push(...batchResults);

    // 批次间延迟,避免请求过于密集
    if (i + batchSize < requests.length) {
      await new Promise((resolve) => setTimeout(resolve, delay));
    }
  }

  return results;
}

/**
 * 智能刷新管理器
 * 根据页面可见性和用户活动自动调整刷新频率
 */
export class SmartRefreshManager {
  constructor(options = {}) {
    this.normalInterval = options.normalInterval || 30000; // 正常刷新间隔(30秒)
    this.slowInterval = options.slowInterval || 60000; // 慢速刷新间隔(60秒)
    this.fastInterval = options.fastInterval || 15000; // 快速刷新间隔(15秒)
    this.callback = options.callback || (() => {});

    this.timer = null;
    this.currentInterval = this.normalInterval;
    this.isPageVisible = true;
    this.lastActivityTime = Date.now();

    this.init();
  }

  init() {
    // 监听页面可见性变化
    document.addEventListener("visibilitychange", () => {
      this.isPageVisible = !document.hidden;
      this.adjustInterval();
    });

    // 监听用户活动
    const activityEvents = ["mousedown", "keydown", "scroll", "touchstart"];
    activityEvents.forEach((event) => {
      document.addEventListener(
        event,
        () => {
          this.lastActivityTime = Date.now();
          this.adjustInterval();
        },
        { passive: true },
      );
    });
  }

  adjustInterval() {
    const timeSinceActivity = Date.now() - this.lastActivityTime;
    const isInactive = timeSinceActivity > 60000; // 1分钟无活动

    let newInterval;

    if (!this.isPageVisible) {
      // 页面不可见时,使用慢速刷新
      newInterval = this.slowInterval;
    } else if (isInactive) {
      // 用户不活跃时,使用正常刷新
      newInterval = this.normalInterval;
    } else {
      // 用户活跃时,使用快速刷新
      newInterval = this.fastInterval;
    }

    if (newInterval !== this.currentInterval) {
      this.currentInterval = newInterval;
      this.restart();
    }
  }

  start() {
    this.stop();
    this.timer = setInterval(() => {
      this.callback();
    }, this.currentInterval);
  }

  stop() {
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = null;
    }
  }

  restart() {
    this.stop();
    this.start();
  }

  destroy() {
    this.stop();
    // 移除事件监听器
    document.removeEventListener("visibilitychange", this.adjustInterval);
  }
}

/**
 * 数据缓存管理器
 */
export class DataCacheManager {
  constructor(options = {}) {
    this.ttl = options.ttl || 5000; // 缓存有效期(5秒)
    this.cache = new Map();
  }

  /**
   * 获取缓存数据
   * @param {string} key - 缓存键
   * @returns {*} 缓存的数据,如果过期或不存在则返回null
   */
  get(key) {
    const item = this.cache.get(key);

    if (!item) return null;

    const now = Date.now();
    if (now - item.timestamp > this.ttl) {
      this.cache.delete(key);
      return null;
    }

    return item.data;
  }

  /**
   * 设置缓存数据
   * @param {string} key - 缓存键
   * @param {*} data - 要缓存的数据
   */
  set(key, data) {
    this.cache.set(key, {
      data,
      timestamp: Date.now(),
    });
  }

  /**
   * 清除指定缓存
   * @param {string} key - 缓存键
   */
  clear(key) {
    if (key) {
      this.cache.delete(key);
    } else {
      this.cache.clear();
    }
  }

  /**
   * 清除过期缓存
   */
  clearExpired() {
    const now = Date.now();
    for (const [key, item] of this.cache.entries()) {
      if (now - item.timestamp > this.ttl) {
        this.cache.delete(key);
      }
    }
  }
}

/**
 * 请求队列管理器
 * 避免同时发起过多请求
 */
export class RequestQueueManager {
  constructor(options = {}) {
    this.maxConcurrent = options.maxConcurrent || 3;
    this.queue = [];
    this.running = 0;
  }

  /**
   * 添加请求到队列
   * @param {Function} requestFn - 请求函数
   * @returns {Promise} 请求结果
   */
  add(requestFn) {
    return new Promise((resolve, reject) => {
      this.queue.push({
        requestFn,
        resolve,
        reject,
      });
      this.process();
    });
  }

  async process() {
    if (this.running >= this.maxConcurrent || this.queue.length === 0) {
      return;
    }

    this.running++;
    const { requestFn, resolve, reject } = this.queue.shift();

    try {
      const result = await requestFn();
      resolve(result);
    } catch (error) {
      reject(error);
    } finally {
      this.running--;
      this.process();
    }
  }

  /**
   * 清空队列
   */
  clear() {
    this.queue = [];
  }

  /**
   * 获取队列长度
   */
  get length() {
    return this.queue.length;
  }
}

/**
 * 性能监控工具
 */
export class PerformanceMonitor {
  constructor() {
    this.marks = new Map();
    this.measures = [];
  }

  /**
   * 标记时间点
   * @param {string} name - 标记名称
   */
  mark(name) {
    this.marks.set(name, performance.now());
  }

  /**
   * 测量两个标记之间的时间
   * @param {string} name - 测量名称
   * @param {string} startMark - 开始标记
   * @param {string} endMark - 结束标记
   * @returns {number} 时间差(毫秒)
   */
  measure(name, startMark, endMark) {
    const startTime = this.marks.get(startMark);
    const endTime = this.marks.get(endMark);

    if (startTime === undefined || endTime === undefined) {
      console.warn(`Performance marks not found: ${startMark} or ${endMark}`);
      return 0;
    }

    const duration = endTime - startTime;
    this.measures.push({ name, duration, timestamp: Date.now() });

    return duration;
  }

  /**
   * 获取所有测量结果
   * @returns {Array} 测量结果数组
   */
  getMeasures() {
    return this.measures;
  }

  /**
   * 清除所有标记和测量
   */
  clear() {
    this.marks.clear();
    this.measures = [];
  }

  /**
   * 记录性能日志
   * @param {string} name - 操作名称
   * @param {number} duration - 持续时间
   */
  log(name, duration) {
    if (duration > 1000) {
      console.warn(
        `⚠️ Performance warning: ${name} took ${duration.toFixed(2)}ms`,
      );
    } else if (duration > 500) {
      console.info(
        `ℹ️ Performance info: ${name} took ${duration.toFixed(2)}ms`,
      );
    }
  }
}

/**
 * 虚拟滚动辅助函数
 * @param {Array} items - 所有项目
 * @param {number} visibleCount - 可见项目数量
 * @param {number} scrollTop - 滚动位置
 * @param {number} itemHeight - 项目高度
 * @returns {Object} 虚拟滚动数据
 */
export function getVirtualScrollData(
  items,
  visibleCount,
  scrollTop,
  itemHeight,
) {
  const startIndex = Math.floor(scrollTop / itemHeight);
  const endIndex = Math.min(startIndex + visibleCount + 1, items.length);

  return {
    visibleItems: items.slice(startIndex, endIndex),
    offsetY: startIndex * itemHeight,
    totalHeight: items.length * itemHeight,
  };
}

/**
 * 图片懒加载辅助函数
 * @param {HTMLElement} container - 容器元素
 * @param {string} selector - 图片选择器
 */
export function setupLazyImages(container, selector = "img[data-src]") {
  if ("IntersectionObserver" in window) {
    const imageObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const img = entry.target;
          img.src = img.dataset.src;
          img.removeAttribute("data-src");
          imageObserver.unobserve(img);
        }
      });
    });

    container.querySelectorAll(selector).forEach((img) => {
      imageObserver.observe(img);
    });

    return imageObserver;
  }
}

/**
 * 内存优化 - 清理未使用的数据
 * @param {Object} data - 数据对象
 * @param {Array} keysToKeep - 要保留的键
 */
export function cleanupUnusedData(data, keysToKeep = []) {
  const allKeys = Object.keys(data);
  allKeys.forEach((key) => {
    if (!keysToKeep.includes(key)) {
      delete data[key];
    }
  });
}

/**
 * 导出性能报告
 * @param {PerformanceMonitor} monitor - 性能监控器
 * @returns {Object} 性能报告
 */
export function generatePerformanceReport(monitor) {
  const measures = monitor.getMeasures();

  if (measures.length === 0) {
    return { message: "No performance data available" };
  }

  const totalDuration = measures.reduce((sum, m) => sum + m.duration, 0);
  const avgDuration = totalDuration / measures.length;
  const maxDuration = Math.max(...measures.map((m) => m.duration));
  const minDuration = Math.min(...measures.map((m) => m.duration));

  return {
    totalMeasures: measures.length,
    totalDuration: totalDuration.toFixed(2),
    avgDuration: avgDuration.toFixed(2),
    maxDuration: maxDuration.toFixed(2),
    minDuration: minDuration.toFixed(2),
    measures: measures.map((m) => ({
      name: m.name,
      duration: m.duration.toFixed(2),
      timestamp: new Date(m.timestamp).toISOString(),
    })),
  };
}
