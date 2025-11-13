/**
 * Performance Optimization Utilities
 * 性能优化工具
 */

/**
 * 资源预加载管理器
 */
export class ResourcePreloader {
  constructor() {
    this.preloadedResources = new Set();
    this.loadingPromises = new Map();
  }

  /**
   * 预加载图片
   */
  preloadImage(src) {
    if (this.preloadedResources.has(src)) {
      return Promise.resolve();
    }

    if (this.loadingPromises.has(src)) {
      return this.loadingPromises.get(src);
    }

    const promise = new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => {
        this.preloadedResources.add(src);
        this.loadingPromises.delete(src);
        resolve(img);
      };
      img.onerror = () => {
        this.loadingPromises.delete(src);
        reject(new Error(`Failed to load image: ${src}`));
      };
      img.src = src;
    });

    this.loadingPromises.set(src, promise);
    return promise;
  }

  /**
   * 预加载多个图片
   */
  preloadImages(srcs) {
    return Promise.all(srcs.map((src) => this.preloadImage(src)));
  }

  /**
   * 预加载字体
   */
  preloadFont(fontFamily, fontWeight = "normal", fontStyle = "normal") {
    const fontKey = `${fontFamily}-${fontWeight}-${fontStyle}`;

    if (this.preloadedResources.has(fontKey)) {
      return Promise.resolve();
    }

    if (this.loadingPromises.has(fontKey)) {
      return this.loadingPromises.get(fontKey);
    }

    const promise = new Promise((resolve) => {
      const testText =
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
      const canvas = document.createElement("canvas");
      const context = canvas.getContext("2d");

      // 设置字体
      context.font = `${fontWeight} ${fontStyle} 16px ${fontFamily}`;

      // 测量文本宽度
      const initialWidth = context.measureText(testText).width;

      // 创建一个隐藏的元素来触发字体加载
      const testElement = document.createElement("div");
      testElement.style.fontFamily = fontFamily;
      testElement.style.fontWeight = fontWeight;
      testElement.style.fontStyle = fontStyle;
      testElement.style.position = "absolute";
      testElement.style.left = "-9999px";
      testElement.style.visibility = "hidden";
      testElement.textContent = testText;

      document.body.appendChild(testElement);

      // 检查字体是否加载完成
      const checkFont = () => {
        const currentWidth = context.measureText(testText).width;
        if (currentWidth !== initialWidth) {
          document.body.removeChild(testElement);
          this.preloadedResources.add(fontKey);
          this.loadingPromises.delete(fontKey);
          resolve();
        } else {
          setTimeout(checkFont, 100);
        }
      };

      // 使用 Font Loading API（如果支持）
      if (document.fonts && document.fonts.load) {
        document.fonts
          .load(`${fontWeight} 16px ${fontFamily}`)
          .then(() => {
            document.body.removeChild(testElement);
            this.preloadedResources.add(fontKey);
            this.loadingPromises.delete(fontKey);
            resolve();
          })
          .catch(() => {
            // 降级到轮询检查
            checkFont();
          });
      } else {
        checkFont();
      }
    });

    this.loadingPromises.set(fontKey, promise);
    return promise;
  }

  /**
   * 预加载 CSS 文件
   */
  preloadCSS(href) {
    if (this.preloadedResources.has(href)) {
      return Promise.resolve();
    }

    if (this.loadingPromises.has(href)) {
      return this.loadingPromises.get(href);
    }

    const promise = new Promise((resolve, reject) => {
      const link = document.createElement("link");
      link.rel = "preload";
      link.as = "style";
      link.href = href;
      link.onload = () => {
        this.preloadedResources.add(href);
        this.loadingPromises.delete(href);
        resolve();
      };
      link.onerror = () => {
        this.loadingPromises.delete(href);
        reject(new Error(`Failed to preload CSS: ${href}`));
      };
      document.head.appendChild(link);
    });

    this.loadingPromises.set(href, promise);
    return promise;
  }

  /**
   * 预加载 JavaScript 模块
   */
  preloadModule(src) {
    if (this.preloadedResources.has(src)) {
      return Promise.resolve();
    }

    if (this.loadingPromises.has(src)) {
      return this.loadingPromises.get(src);
    }

    const promise = new Promise((resolve, reject) => {
      const link = document.createElement("link");
      link.rel = "modulepreload";
      link.href = src;
      link.onload = () => {
        this.preloadedResources.add(src);
        this.loadingPromises.delete(src);
        resolve();
      };
      link.onerror = () => {
        this.loadingPromises.delete(src);
        reject(new Error(`Failed to preload module: ${src}`));
      };
      document.head.appendChild(link);
    });

    this.loadingPromises.set(src, promise);
    return promise;
  }
}

/**
 * 懒加载管理器
 */
export class LazyLoader {
  constructor() {
    this.observer = null;
    this.loadedElements = new WeakSet();
    this.initIntersectionObserver();
  }

  initIntersectionObserver() {
    if ("IntersectionObserver" in window) {
      this.observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (
              entry.isIntersecting &&
              !this.loadedElements.has(entry.target)
            ) {
              this.loadElement(entry.target);
              this.observer.unobserve(entry.target);
            }
          });
        },
        {
          rootMargin: "50px 0px",
          threshold: 0.1,
        },
      );
    }
  }

  /**
   * 观察元素进行懒加载
   */
  observe(element) {
    if (this.observer && !this.loadedElements.has(element)) {
      this.observer.observe(element);
    } else {
      // 降级处理：立即加载
      this.loadElement(element);
    }
  }

  /**
   * 加载元素
   */
  loadElement(element) {
    if (this.loadedElements.has(element)) {
      return;
    }

    this.loadedElements.add(element);

    // 处理图片懒加载
    if (element.tagName === "IMG") {
      const dataSrc = element.getAttribute("data-src");
      if (dataSrc) {
        element.src = dataSrc;
        element.removeAttribute("data-src");
      }
    }

    // 处理背景图片懒加载
    const dataBg = element.getAttribute("data-bg");
    if (dataBg) {
      element.style.backgroundImage = `url(${dataBg})`;
      element.removeAttribute("data-bg");
    }

    // 处理组件懒加载
    const lazyComponent = element.getAttribute("data-lazy-component");
    if (lazyComponent) {
      this.loadComponent(element, lazyComponent);
    }

    // 添加加载完成的类
    element.classList.add("lazy-loaded");
  }

  /**
   * 懒加载组件
   */
  /**
   * 懒加载组件
   * 注意：使用 @vite-ignore 是有意为之，这是运行时动态加载机制
   */
  async loadComponent(element, componentName) {
    try {
      let module;

      switch (componentName) {
        case "ThemeSwitch":
          module = await import(
            /* @vite-ignore */ "@/components/ThemeSwitch.vue"
          );
          break;
        case "AnimationSettings":
          module = await import(
            /* @vite-ignore */ "@/components/AnimationSettings.vue"
          );
          break;
        case "MicroInteractionDemo":
          module = await import(
            /* @vite-ignore */ "@/components/MicroInteractionDemo.vue"
          );
          break;
        case "PageAnimationDemo":
          module = await import(
            /* @vite-ignore */ "@/components/PageAnimationDemo.vue"
          );
          break;
        case "WorkflowIndicator":
          module = await import(
            /* @vite-ignore */ "@/components/WorkflowIndicator.vue"
          );
          break;
        case "ImageDisplay":
          module = await import(
            /* @vite-ignore */ "@/components/ImageDisplay.vue"
          );
          break;
        case "ErrorBoundary":
          module = await import(
            /* @vite-ignore */ "@/components/ErrorBoundary.vue"
          );
          break;
        case "MonitoringDashboard":
          module = await import(
            /* @vite-ignore */ "@/components/MonitoringDashboard.vue"
          );
          break;
        default:
          console.warn(`Unknown component: ${componentName}`);
          return;
      }

      const component = module.default;

      // 触发自定义事件
      element.dispatchEvent(
        new CustomEvent("lazy-component-loaded", {
          detail: { component, componentName },
        }),
      );
    } catch (error) {
      console.error(`Failed to load lazy component: ${componentName}`, error);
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
  }
}

/**
 * 代码分割工具
 */
export class CodeSplitter {
  constructor() {
    this.loadedChunks = new Set();
    this.loadingPromises = new Map();
  }

  /**
   * 动态导入模块
   * 注意：使用 @vite-ignore 是有意为之，这是通用的模块加载器
   */
  async importModule(modulePath) {
    if (this.loadedChunks.has(modulePath)) {
      return this.loadingPromises.get(modulePath);
    }

    if (this.loadingPromises.has(modulePath)) {
      return this.loadingPromises.get(modulePath);
    }

    const promise = import(/* @vite-ignore */ modulePath)
      .then((module) => {
        this.loadedChunks.add(modulePath);
        return module;
      })
      .catch((error) => {
        this.loadingPromises.delete(modulePath);
        throw error;
      });

    this.loadingPromises.set(modulePath, promise);
    return promise;
  }

  /**
   * 预加载路由组件
   * 注意：此功能已禁用，因为 Vue Router 已经提供了懒加载机制
   * 路由组件的代码分割由 Vue Router 自动处理
   */
  preloadRouteComponent(routeName) {
    // 返回一个已解决的 Promise，不执行实际的预加载
    // Vue Router 会在需要时自动加载组件
    console.log(
      `Route preload requested for: ${routeName} (handled by Vue Router)`,
    );
    return Promise.resolve(null);
  }

  /**
   * 预加载工具模块
   */
  preloadUtilModules() {
    const utilModules = [
      "@/utils/theme-system.js",
      "@/utils/responsive.js",
      "@/utils/micro-interactions.js",
    ];

    return Promise.all(utilModules.map((module) => this.importModule(module)));
  }
}

/**
 * 性能监控器
 */
export class PerformanceMonitor {
  constructor() {
    this.metrics = {};
    this.observers = [];
    this.initObservers();
  }

  initObservers() {
    // 监控 LCP (Largest Contentful Paint)
    if ("PerformanceObserver" in window) {
      try {
        const lcpObserver = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          const lastEntry = entries[entries.length - 1];
          this.metrics.lcp = lastEntry.startTime;
        });
        lcpObserver.observe({ entryTypes: ["largest-contentful-paint"] });
        this.observers.push(lcpObserver);
      } catch (e) {
        console.warn("LCP observer not supported");
      }

      // 监控 FID (First Input Delay)
      try {
        const fidObserver = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          entries.forEach((entry) => {
            this.metrics.fid = entry.processingStart - entry.startTime;
          });
        });
        fidObserver.observe({ entryTypes: ["first-input"] });
        this.observers.push(fidObserver);
      } catch (e) {
        console.warn("FID observer not supported");
      }

      // 监控 CLS (Cumulative Layout Shift)
      try {
        let clsValue = 0;
        const clsObserver = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          entries.forEach((entry) => {
            if (!entry.hadRecentInput) {
              clsValue += entry.value;
              this.metrics.cls = clsValue;
            }
          });
        });
        clsObserver.observe({ entryTypes: ["layout-shift"] });
        this.observers.push(clsObserver);
      } catch (e) {
        console.warn("CLS observer not supported");
      }
    }
  }

  /**
   * 获取页面加载性能指标
   */
  getLoadMetrics() {
    if (!performance.timing) {
      return {};
    }

    const timing = performance.timing;
    const navigation = performance.navigation;

    return {
      // DNS 查询时间
      dnsLookup: timing.domainLookupEnd - timing.domainLookupStart,
      // TCP 连接时间
      tcpConnect: timing.connectEnd - timing.connectStart,
      // 请求响应时间
      request: timing.responseEnd - timing.requestStart,
      // DOM 解析时间
      domParse: timing.domContentLoadedEventEnd - timing.domLoading,
      // 资源加载时间
      resourceLoad: timing.loadEventEnd - timing.domContentLoadedEventEnd,
      // 总加载时间
      totalLoad: timing.loadEventEnd - timing.navigationStart,
      // 首次渲染时间
      firstPaint: this.getFirstPaint(),
      // 首次内容渲染时间
      firstContentfulPaint: this.getFirstContentfulPaint(),
      // 导航类型
      navigationType: navigation.type,
    };
  }

  getFirstPaint() {
    const paintEntries = performance.getEntriesByType("paint");
    const fpEntry = paintEntries.find((entry) => entry.name === "first-paint");
    return fpEntry ? fpEntry.startTime : null;
  }

  getFirstContentfulPaint() {
    const paintEntries = performance.getEntriesByType("paint");
    const fcpEntry = paintEntries.find(
      (entry) => entry.name === "first-contentful-paint",
    );
    return fcpEntry ? fcpEntry.startTime : null;
  }

  /**
   * 获取资源加载性能
   */
  getResourceMetrics() {
    const resources = performance.getEntriesByType("resource");
    const metrics = {
      totalResources: resources.length,
      totalSize: 0,
      totalDuration: 0,
      byType: {},
    };

    resources.forEach((resource) => {
      const type = this.getResourceType(resource.name);
      const size = resource.transferSize || 0;
      const duration = resource.duration;

      metrics.totalSize += size;
      metrics.totalDuration += duration;

      if (!metrics.byType[type]) {
        metrics.byType[type] = {
          count: 0,
          size: 0,
          duration: 0,
        };
      }

      metrics.byType[type].count++;
      metrics.byType[type].size += size;
      metrics.byType[type].duration += duration;
    });

    return metrics;
  }

  getResourceType(url) {
    if (url.match(/\.(js|mjs)$/)) return "script";
    if (url.match(/\.css$/)) return "stylesheet";
    if (url.match(/\.(png|jpg|jpeg|gif|svg|webp)$/)) return "image";
    if (url.match(/\.(woff|woff2|ttf|otf)$/)) return "font";
    return "other";
  }

  /**
   * 获取内存使用情况
   */
  getMemoryMetrics() {
    if (performance.memory) {
      return {
        usedJSHeapSize: performance.memory.usedJSHeapSize,
        totalJSHeapSize: performance.memory.totalJSHeapSize,
        jsHeapSizeLimit: performance.memory.jsHeapSizeLimit,
      };
    }
    return null;
  }

  /**
   * 生成性能报告
   */
  generateReport() {
    return {
      timestamp: Date.now(),
      url: window.location.href,
      userAgent: navigator.userAgent,
      loadMetrics: this.getLoadMetrics(),
      resourceMetrics: this.getResourceMetrics(),
      memoryMetrics: this.getMemoryMetrics(),
      coreWebVitals: {
        lcp: this.metrics.lcp,
        fid: this.metrics.fid,
        cls: this.metrics.cls,
      },
    };
  }

  /**
   * 销毁监控器
   */
  destroy() {
    this.observers.forEach((observer) => observer.disconnect());
    this.observers = [];
  }
}

// 创建全局实例
export const resourcePreloader = new ResourcePreloader();
export const lazyLoader = new LazyLoader();
export const codeSplitter = new CodeSplitter();
export const performanceMonitor = new PerformanceMonitor();

// 导出默认配置
export default {
  resourcePreloader,
  lazyLoader,
  codeSplitter,
  performanceMonitor,
};
