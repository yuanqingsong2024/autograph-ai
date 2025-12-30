/**
 * Image Loader Utilities
 * 
 * 提供图片预加载、懒加载和优化功能
 * 用于优化数据采集模块的图片加载性能
 */

/**
 * 图片预加载器
 */
export class ImagePreloader {
  constructor(options = {}) {
    this.queue = [];
    this.loading = new Set();
    this.loaded = new Map();
    this.failed = new Set();
    this.maxConcurrent = options.maxConcurrent || 3;
    this.timeout = options.timeout || 10000;
    this.retries = options.retries || 2;
  }

  /**
   * 预加载单张图片
   * @param {string} url - 图片URL
   * @param {Object} options - 选项
   * @returns {Promise<HTMLImageElement>}
   */
  async preload(url, options = {}) {
    // 检查缓存
    if (this.loaded.has(url)) {
      return this.loaded.get(url);
    }

    // 检查是否正在加载
    if (this.loading.has(url)) {
      return this._waitForLoad(url);
    }

    // 标记为加载中
    this.loading.add(url);

    try {
      const img = await this._loadImage(url, options);
      this.loaded.set(url, img);
      this.loading.delete(url);
      return img;
    } catch (error) {
      this.loading.delete(url);
      this.failed.add(url);
      throw error;
    }
  }

  /**
   * 批量预加载图片
   * @param {Array<string>} urls - 图片URL数组
   * @param {Object} options - 选项
   * @returns {Promise<Array>}
   */
  async preloadBatch(urls, options = {}) {
    const { priority = false } = options;

    if (priority) {
      // 优先加载，立即开始
      return Promise.allSettled(
        urls.map(url => this.preload(url, options))
      );
    } else {
      // 添加到队列
      urls.forEach(url => {
        if (!this.loaded.has(url) && !this.loading.has(url)) {
          this.queue.push({ url, options });
        }
      });

      // 处理队列
      this._processQueue();

      // 等待所有图片加载完成
      return this._waitForBatch(urls);
    }
  }

  /**
   * 加载图片
   * @private
   */
  _loadImage(url, options = {}) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      
      // 设置超时
      const timeoutId = setTimeout(() => {
        img.src = '';
        reject(new Error(`Image load timeout: ${url}`));
      }, this.timeout);

      img.onload = () => {
        clearTimeout(timeoutId);
        resolve(img);
      };

      img.onerror = () => {
        clearTimeout(timeoutId);
        reject(new Error(`Image load failed: ${url}`));
      };

      // 设置跨域
      if (options.crossOrigin) {
        img.crossOrigin = options.crossOrigin;
      }

      img.src = url;
    });
  }

  /**
   * 等待图片加载完成
   * @private
   */
  _waitForLoad(url) {
    return new Promise((resolve, reject) => {
      const checkInterval = setInterval(() => {
        if (this.loaded.has(url)) {
          clearInterval(checkInterval);
          resolve(this.loaded.get(url));
        } else if (this.failed.has(url)) {
          clearInterval(checkInterval);
          reject(new Error(`Image load failed: ${url}`));
        }
      }, 100);

      // 超时处理
      setTimeout(() => {
        clearInterval(checkInterval);
        reject(new Error(`Wait timeout: ${url}`));
      }, this.timeout);
    });
  }

  /**
   * 等待批量加载完成
   * @private
   */
  async _waitForBatch(urls) {
    const results = await Promise.allSettled(
      urls.map(url => this._waitForLoad(url))
    );
    return results;
  }

  /**
   * 处理加载队列
   * @private
   */
  _processQueue() {
    while (this.loading.size < this.maxConcurrent && this.queue.length > 0) {
      const { url, options } = this.queue.shift();
      this.preload(url, options).catch(() => {
        // 忽略错误，继续处理队列
      });
    }
  }

  /**
   * 清除缓存
   */
  clear() {
    this.loaded.clear();
    this.failed.clear();
    this.queue = [];
  }

  /**
   * 获取统计信息
   */
  getStats() {
    return {
      loaded: this.loaded.size,
      loading: this.loading.size,
      failed: this.failed.size,
      queued: this.queue.length
    };
  }
}

/**
 * 懒加载观察器
 */
export class LazyLoadObserver {
  constructor(options = {}) {
    this.options = {
      rootMargin: options.rootMargin || '50px',
      threshold: options.threshold || 0.01,
      ...options
    };
    
    this.observer = null;
    this.elements = new Map();
    this.loaded = new Set();
  }

  /**
   * 初始化观察器
   */
  init() {
    if (this.observer) return;

    this.observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            this._loadElement(entry.target);
          }
        });
      },
      this.options
    );
  }

  /**
   * 观察元素
   * @param {HTMLElement} element - 要观察的元素
   * @param {Function} loadFn - 加载函数
   */
  observe(element, loadFn) {
    if (!this.observer) {
      this.init();
    }

    this.elements.set(element, loadFn);
    this.observer.observe(element);
  }

  /**
   * 取消观察元素
   * @param {HTMLElement} element - 元素
   */
  unobserve(element) {
    if (this.observer) {
      this.observer.unobserve(element);
    }
    this.elements.delete(element);
  }

  /**
   * 加载元素
   * @private
   */
  async _loadElement(element) {
    if (this.loaded.has(element)) return;

    const loadFn = this.elements.get(element);
    if (loadFn) {
      try {
        await loadFn(element);
        this.loaded.add(element);
        this.unobserve(element);
      } catch (error) {
        console.error('Lazy load failed:', error);
      }
    }
  }

  /**
   * 销毁观察器
   */
  destroy() {
    if (this.observer) {
      this.observer.disconnect();
      this.observer = null;
    }
    this.elements.clear();
    this.loaded.clear();
  }
}

/**
 * 图片优化工具
 */
export const ImageOptimizer = {
  /**
   * 生成响应式图片URL
   * @param {string} url - 原始URL
   * @param {Object} options - 选项
   * @returns {string} 优化后的URL
   */
  getResponsiveUrl(url, options = {}) {
    const { width, quality = 80, format = 'webp' } = options;
    
    // 如果URL包含查询参数，添加优化参数
    const separator = url.includes('?') ? '&' : '?';
    let optimizedUrl = url;
    
    if (width) {
      optimizedUrl += `${separator}w=${width}`;
    }
    
    if (quality) {
      optimizedUrl += `&q=${quality}`;
    }
    
    if (format) {
      optimizedUrl += `&f=${format}`;
    }
    
    return optimizedUrl;
  },

  /**
   * 生成srcset
   * @param {string} url - 原始URL
   * @param {Array<number>} widths - 宽度数组
   * @returns {string} srcset字符串
   */
  generateSrcset(url, widths = [320, 640, 960, 1280, 1920]) {
    return widths
      .map(width => {
        const optimizedUrl = this.getResponsiveUrl(url, { width });
        return `${optimizedUrl} ${width}w`;
      })
      .join(', ');
  },

  /**
   * 检测WebP支持
   * @returns {Promise<boolean>}
   */
  async supportsWebP() {
    if (this._webpSupport !== undefined) {
      return this._webpSupport;
    }

    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        this._webpSupport = img.width > 0 && img.height > 0;
        resolve(this._webpSupport);
      };
      img.onerror = () => {
        this._webpSupport = false;
        resolve(false);
      };
      img.src = 'data:image/webp;base64,UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA==';
    });
  },

  /**
   * 获取最佳图片格式
   * @returns {Promise<string>}
   */
  async getBestFormat() {
    const supportsWebP = await this.supportsWebP();
    return supportsWebP ? 'webp' : 'jpg';
  }
};

/**
 * 全局图片预加载器实例
 */
export const globalImagePreloader = new ImagePreloader({
  maxConcurrent: 3,
  timeout: 10000,
  retries: 2
});

/**
 * 全局懒加载观察器实例
 */
export const globalLazyLoader = new LazyLoadObserver({
  rootMargin: '100px',
  threshold: 0.01
});

/**
 * 预加载关键图片
 * @param {Array<string>} urls - 图片URL数组
 */
export async function preloadCriticalImages(urls) {
  return globalImagePreloader.preloadBatch(urls, { priority: true });
}

/**
 * 预加载可见区域图片
 * @param {Array<string>} urls - 图片URL数组
 */
export async function preloadVisibleImages(urls) {
  return globalImagePreloader.preloadBatch(urls, { priority: false });
}

/**
 * 设置图片懒加载
 * @param {HTMLElement} element - 图片元素
 * @param {string} src - 图片源
 */
export function setupLazyLoad(element, src) {
  globalLazyLoader.observe(element, async (el) => {
    el.src = src;
    await globalImagePreloader.preload(src);
  });
}

export default {
  ImagePreloader,
  LazyLoadObserver,
  ImageOptimizer,
  globalImagePreloader,
  globalLazyLoader,
  preloadCriticalImages,
  preloadVisibleImages,
  setupLazyLoad
};
