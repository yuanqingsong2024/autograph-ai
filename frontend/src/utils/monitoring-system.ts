/**
 * Comprehensive Monitoring System
 * 综合监控系统
 */

/** PerformanceTracker 配置 */
interface PerformanceTrackerConfig {
  sampleRate?: number;
  reportInterval?: number;
  endpoint?: string;
}

/** 单条性能指标 */
interface PerformanceMetric {
  value: unknown;
  timestamp: number;
  url: string;
  userAgent: string;
}

/** CLS 条目（lib.dom 中 LayoutShift 的最小子集，兼容旧版 TS） */
interface LayoutShiftEntry {
  readonly hadRecentInput: boolean;
  readonly value: number;
  readonly startTime: number;
}

/**
 * 性能监控器
 */
export class PerformanceTracker {
  config: Required<PerformanceTrackerConfig>;
  metrics: Map<string, PerformanceMetric[]>;
  observers: PerformanceObserver[];
  reportTimer: ReturnType<typeof setInterval> | null;

  constructor(config: PerformanceTrackerConfig = {}) {
    this.config = {
      sampleRate: 0.1, // 10% 采样率
      reportInterval: 30000, // 30秒报告间隔
      endpoint: "/api/monitoring/performance",
      ...config,
    };

    this.metrics = new Map();
    this.observers = [];
    this.reportTimer = null;

    this.init();
  }

  init() {
    // 只对采样用户启用监控
    if (Math.random() > this.config.sampleRate) {
      return;
    }

    this.setupPerformanceObservers();
    this.trackNavigationTiming();
    this.trackResourceTiming();
    this.startReporting();
  }

  setupPerformanceObservers() {
    if (!("PerformanceObserver" in window)) {
      return;
    }

    // 监控 LCP (Largest Contentful Paint)
    try {
      const lcpObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        const lastEntry = entries[entries.length - 1];
        this.recordMetric("lcp", lastEntry.startTime);
      });
      lcpObserver.observe({ entryTypes: ["largest-contentful-paint"] });
      this.observers.push(lcpObserver);
    } catch (e) {
      console.warn("LCP observer not supported");
    }

    // 监控 FID (First Input Delay)
    try {
      const fidObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries() as PerformanceEventTiming[];
        entries.forEach((entry) => {
          this.recordMetric("fid", entry.processingStart - entry.startTime);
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
        const entries = list.getEntries() as unknown as LayoutShiftEntry[];
        entries.forEach((entry) => {
          if (!entry.hadRecentInput) {
            clsValue += entry.value;
            this.recordMetric("cls", clsValue);
          }
        });
      });
      clsObserver.observe({ entryTypes: ["layout-shift"] });
      this.observers.push(clsObserver);
    } catch (e) {
      console.warn("CLS observer not supported");
    }

    // 监控长任务
    try {
      const longTaskObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        entries.forEach((entry) => {
          this.recordMetric("longTask", {
            duration: entry.duration,
            startTime: entry.startTime,
            name: entry.name,
          });
        });
      });
      longTaskObserver.observe({ entryTypes: ["longtask"] });
      this.observers.push(longTaskObserver);
    } catch (e) {
      console.warn("Long task observer not supported");
    }
  }

  trackNavigationTiming() {
    if (!performance.timing) {
      return;
    }

    const timing = performance.timing;
    const navigationMetrics = {
      dnsLookup: timing.domainLookupEnd - timing.domainLookupStart,
      tcpConnect: timing.connectEnd - timing.connectStart,
      request: timing.responseEnd - timing.requestStart,
      domParse: timing.domContentLoadedEventEnd - timing.domLoading,
      resourceLoad: timing.loadEventEnd - timing.domContentLoadedEventEnd,
      totalLoad: timing.loadEventEnd - timing.navigationStart,
    };

    Object.entries(navigationMetrics).forEach(([key, value]) => {
      this.recordMetric(`navigation.${key}`, value);
    });
  }

  trackResourceTiming() {
    const resources = performance.getEntriesByType(
      "resource",
    ) as PerformanceResourceTiming[];
    type ResourceType = "script" | "stylesheet" | "image" | "font" | "other";
    interface ResourceStat {
      count: number;
      size: number;
      duration: number;
    }
    const resourceMetrics: {
      totalResources: number;
      totalSize: number;
      byType: Record<ResourceType, ResourceStat>;
    } = {
      totalResources: resources.length,
      totalSize: 0,
      byType: {
        script: { count: 0, size: 0, duration: 0 },
        stylesheet: { count: 0, size: 0, duration: 0 },
        image: { count: 0, size: 0, duration: 0 },
        font: { count: 0, size: 0, duration: 0 },
        other: { count: 0, size: 0, duration: 0 },
      },
    };

    resources.forEach((resource) => {
      const type = this.getResourceType(resource.name) as ResourceType;
      const size = resource.transferSize || 0;

      resourceMetrics.totalSize += size;

      resourceMetrics.byType[type].count++;
      resourceMetrics.byType[type].size += size;
      resourceMetrics.byType[type].duration += resource.duration;
    });

    this.recordMetric("resources", resourceMetrics);
  }

  getResourceType(url: string): string {
    if (url.match(/\.(js|mjs)$/)) return "script";
    if (url.match(/\.css$/)) return "stylesheet";
    if (url.match(/\.(png|jpg|jpeg|gif|svg|webp|avif)$/)) return "image";
    if (url.match(/\.(woff|woff2|ttf|otf)$/)) return "font";
    return "other";
  }

  recordMetric(name: string, value: unknown) {
    const timestamp = Date.now();

    if (!this.metrics.has(name)) {
      this.metrics.set(name, []);
    }

    this.metrics.get(name)!.push({
      value,
      timestamp,
      url: window.location.href,
      userAgent: navigator.userAgent,
    });
  }

  startReporting() {
    this.reportTimer = setInterval(() => {
      this.sendReport();
    }, this.config.reportInterval);

    // 页面卸载时发送最终报告
    window.addEventListener("beforeunload", () => {
      this.sendReport(true);
    });
  }

  async sendReport(isBeacon = false) {
    if (this.metrics.size === 0) {
      return;
    }

    const report = {
      timestamp: Date.now(),
      sessionId: this.getSessionId(),
      url: window.location.href,
      userAgent: navigator.userAgent,
      metrics: Object.fromEntries(this.metrics),
    };

    try {
      if (isBeacon && navigator.sendBeacon) {
        navigator.sendBeacon(this.config.endpoint, JSON.stringify(report));
      } else {
        await fetch(this.config.endpoint, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(report),
        });
      }

      // 清空已发送的指标
      this.metrics.clear();
    } catch (error) {
      console.warn("Failed to send performance report:", error);
    }
  }

  getSessionId() {
    let sessionId = sessionStorage.getItem("monitoring-session-id");
    if (!sessionId) {
      sessionId =
        "session-" + Date.now() + "-" + Math.random().toString(36).substr(2, 9);
      sessionStorage.setItem("monitoring-session-id", sessionId);
    }
    return sessionId;
  }

  destroy() {
    this.observers.forEach((observer) => observer.disconnect());
    this.observers = [];

    if (this.reportTimer) {
      clearInterval(this.reportTimer);
      this.reportTimer = null;
    }
  }
}

/**
 * 用户行为分析器
 */
/** UserBehaviorTracker 配置 */
interface UserBehaviorTrackerConfig {
  sampleRate?: number;
  reportInterval?: number;
  endpoint?: string;
}

/** 单条用户行为事件 */
interface BehaviorEvent {
  type: string;
  data: unknown;
  sessionId: string;
  userId: string;
  timestamp: number;
}

/** 会话数据 */
interface SessionData {
  startTime: number;
  pageViews: number;
  interactions: number;
  scrollDepth: number;
  timeOnPage: number;
}

export class UserBehaviorTracker {
  config: Required<UserBehaviorTrackerConfig>;
  events: BehaviorEvent[];
  sessionData: SessionData;

  constructor(config: UserBehaviorTrackerConfig = {}) {
    this.config = {
      sampleRate: 0.2, // 20% 采样率
      reportInterval: 60000, // 60秒报告间隔
      endpoint: "/api/monitoring/behavior",
      ...config,
    };

    this.events = [];
    this.sessionData = {
      startTime: Date.now(),
      pageViews: 0,
      interactions: 0,
      scrollDepth: 0,
      timeOnPage: 0,
    };

    this.init();
  }

  init() {
    if (Math.random() > this.config.sampleRate) {
      return;
    }

    this.trackPageView();
    this.trackClicks();
    this.trackScrolling();
    this.trackFormInteractions();
    this.trackRouteChanges();
    this.startReporting();
  }

  trackPageView() {
    this.sessionData.pageViews++;
    this.recordEvent("pageView", {
      url: window.location.href,
      title: document.title,
      referrer: document.referrer,
      timestamp: Date.now(),
    });
  }

  trackClicks() {
    document.addEventListener("click", (event) => {
      const target = event.target as Element | null;
      if (!target) return;
      const elementInfo = {
        tagName: target.tagName,
        className: target.className,
        id: target.id,
        text: target.textContent?.substring(0, 100) || "",
        href: (target as HTMLAnchorElement).href || null,
      };

      this.sessionData.interactions++;
      this.recordEvent("click", {
        element: elementInfo,
        x: event.clientX,
        y: event.clientY,
        timestamp: Date.now(),
      });
    });
  }

  trackScrolling() {
    let maxScrollDepth = 0;
    let scrollTimer: ReturnType<typeof setTimeout> | null = null;

    const trackScroll = () => {
      const scrollTop =
        window.pageYOffset || document.documentElement.scrollTop;
      const documentHeight =
        document.documentElement.scrollHeight - window.innerHeight;
      const scrollDepth = Math.round((scrollTop / documentHeight) * 100);

      if (scrollDepth > maxScrollDepth) {
        maxScrollDepth = scrollDepth;
        this.sessionData.scrollDepth = maxScrollDepth;
      }

      // 防抖处理
      if (scrollTimer) clearTimeout(scrollTimer);
      scrollTimer = setTimeout(() => {
        this.recordEvent("scroll", {
          depth: scrollDepth,
          maxDepth: maxScrollDepth,
          timestamp: Date.now(),
        });
      }, 100);
    };

    window.addEventListener("scroll", trackScroll, { passive: true });
  }

  trackFormInteractions() {
    // 跟踪表单焦点
    document.addEventListener("focusin", (event) => {
      const target = event.target as HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement | null;
      if (!target || !target.matches("input, textarea, select")) return;
      this.recordEvent("formFocus", {
        fieldType: target.type || target.tagName.toLowerCase(),
        fieldName: target.name || target.id,
        timestamp: Date.now(),
      });
    });

    // 跟踪表单提交
    document.addEventListener("submit", (event) => {
      const form = event.target as HTMLFormElement | null;
      if (!form) return;
      const formData = new FormData(form);
      const fields = Array.from(formData.keys());

      this.recordEvent("formSubmit", {
        formId: form.id,
        formClass: form.className,
        fieldCount: fields.length,
        fields: fields,
        timestamp: Date.now(),
      });
    });
  }

  trackRouteChanges() {
    // 监听路由变化（适用于 SPA）
    let currentUrl = window.location.href;

    const checkUrlChange = () => {
      if (window.location.href !== currentUrl) {
        this.recordEvent("routeChange", {
          from: currentUrl,
          to: window.location.href,
          timestamp: Date.now(),
        });
        currentUrl = window.location.href;
        this.trackPageView();
      }
    };

    // 监听 popstate 事件
    window.addEventListener("popstate", checkUrlChange);

    // 监听 pushState 和 replaceState
    const originalPushState = history.pushState;
    const originalReplaceState = history.replaceState;

    history.pushState = function (...args) {
      originalPushState.apply(history, args);
      setTimeout(checkUrlChange, 0);
    };

    history.replaceState = function (...args) {
      originalReplaceState.apply(history, args);
      setTimeout(checkUrlChange, 0);
    };
  }

  recordEvent(type: string, data: unknown) {
    this.events.push({
      type,
      data,
      sessionId: this.getSessionId(),
      userId: this.getUserId(),
      timestamp: Date.now(),
    });

    // 限制事件数量，避免内存泄漏
    if (this.events.length > 1000) {
      this.events = this.events.slice(-500);
    }
  }

  startReporting() {
    setInterval(() => {
      this.updateSessionData();
      this.sendReport();
    }, this.config.reportInterval);

    // 页面卸载时发送最终报告
    window.addEventListener("beforeunload", () => {
      this.updateSessionData();
      this.sendReport(true);
    });
  }

  updateSessionData() {
    this.sessionData.timeOnPage = Date.now() - this.sessionData.startTime;
  }

  async sendReport(isBeacon = false) {
    if (this.events.length === 0) {
      return;
    }

    const report = {
      sessionId: this.getSessionId(),
      userId: this.getUserId(),
      sessionData: this.sessionData,
      events: this.events.slice(), // 复制数组
      timestamp: Date.now(),
      url: window.location.href,
      userAgent: navigator.userAgent,
    };

    try {
      if (isBeacon && navigator.sendBeacon) {
        navigator.sendBeacon(this.config.endpoint, JSON.stringify(report));
      } else {
        await fetch(this.config.endpoint, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(report),
        });
      }

      // 清空已发送的事件
      this.events = [];
    } catch (error) {
      console.warn("Failed to send behavior report:", error);
    }
  }

  getSessionId() {
    let sessionId = sessionStorage.getItem("behavior-session-id");
    if (!sessionId) {
      sessionId =
        "session-" + Date.now() + "-" + Math.random().toString(36).substr(2, 9);
      sessionStorage.setItem("behavior-session-id", sessionId);
    }
    return sessionId;
  }

  getUserId() {
    let userId = localStorage.getItem("user-id");
    if (!userId) {
      userId =
        "user-" + Date.now() + "-" + Math.random().toString(36).substr(2, 9);
      localStorage.setItem("user-id", userId);
    }
    return userId;
  }
}

/**
 * 错误追踪器
 */
/** ErrorTracker 配置 */
interface ErrorTrackerConfig {
  endpoint?: string;
  maxErrors?: number;
}

export class ErrorTracker {
  config: Required<ErrorTrackerConfig>;
  errors: unknown[];

  constructor(config: ErrorTrackerConfig = {}) {
    this.config = {
      endpoint: "/api/monitoring/errors",
      maxErrors: 50, // 最大错误数量
      ...config,
    };

    this.errors = [];
    this.init();
  }

  init() {
    this.trackJavaScriptErrors();
    this.trackUnhandledPromiseRejections();
    this.trackResourceErrors();
    this.trackNetworkErrors();
  }

  trackJavaScriptErrors() {
    window.addEventListener("error", (event) => {
      this.recordError({
        type: "javascript",
        message: event.message,
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno,
        stack: event.error?.stack,
        timestamp: Date.now(),
        url: window.location.href,
        userAgent: navigator.userAgent,
      });
    });
  }

  trackUnhandledPromiseRejections() {
    window.addEventListener("unhandledrejection", (event) => {
      this.recordError({
        type: "unhandledPromise",
        message: event.reason?.message || String(event.reason),
        stack: event.reason?.stack,
        timestamp: Date.now(),
        url: window.location.href,
        userAgent: navigator.userAgent,
      });
    });
  }

  trackResourceErrors() {
    // 监听资源加载错误
    window.addEventListener(
      "error",
      (event) => {
        const target = event.target as Element | null;
        if (target && target !== (window as unknown as Element)) {
          this.recordError({
            type: "resource",
            message: `Failed to load resource: ${(target as HTMLImageElement).src || (target as HTMLLinkElement).href}`,
            element: {
              tagName: target.tagName,
              src: (target as HTMLImageElement).src,
              href: (target as HTMLLinkElement).href,
            },
            timestamp: Date.now(),
            url: window.location.href,
            userAgent: navigator.userAgent,
          });
        }
      },
      true,
    );
  }

  trackNetworkErrors() {
    // 拦截 fetch 请求
    const originalFetch = window.fetch;
    const self = this;
    window.fetch = async function (...args: Parameters<typeof fetch>) {
      try {
        const response = await originalFetch(...args);
        const requestUrl = String(args[0]);

        if (!response.ok) {
          self.recordError({
            type: "network",
            message: `HTTP ${response.status}: ${response.statusText}`,
            url: requestUrl,
            status: response.status,
            statusText: response.statusText,
            timestamp: Date.now(),
            requestUrl: window.location.href,
            userAgent: navigator.userAgent,
          });
        }

        return response;
      } catch (error) {
        const err = error as Error;
        self.recordError({
          type: "network",
          message: err.message,
          url: String(args[0]),
          stack: err.stack,
          timestamp: Date.now(),
          requestUrl: window.location.href,
          userAgent: navigator.userAgent,
        });
        throw error;
      }
    };

    // 拦截 XMLHttpRequest
    const originalXHROpen = XMLHttpRequest.prototype.open;
    const originalXHRSend = XMLHttpRequest.prototype.send;

    type TrackedXHR = XMLHttpRequest & { _method?: string; _url?: string };

    XMLHttpRequest.prototype.open = function (
      this: TrackedXHR,
      method: string,
      url: string | URL,
      async?: boolean,
      username?: string | null,
      password?: string | null,
    ) {
      this._method = method;
      this._url = String(url);
      return originalXHROpen.call(
        this,
        method,
        url,
        async as boolean,
        username,
        password,
      );
    };

    XMLHttpRequest.prototype.send = function (
      this: TrackedXHR,
      ...args: unknown[]
    ) {
      this.addEventListener("error", () => {
        self.recordError({
          type: "network",
          message: `XMLHttpRequest failed: ${this._method} ${this._url}`,
          method: this._method,
          url: this._url,
          timestamp: Date.now(),
          requestUrl: window.location.href,
          userAgent: navigator.userAgent,
        });
      });

      this.addEventListener("load", () => {
        if (this.status >= 400) {
          self.recordError({
            type: "network",
            message: `HTTP ${this.status}: ${this.statusText}`,
            method: this._method,
            url: this._url,
            status: this.status,
            statusText: this.statusText,
            timestamp: Date.now(),
            requestUrl: window.location.href,
            userAgent: navigator.userAgent,
          });
        }
      });

      return originalXHRSend.call(this, ...(args as [body?: Document | XMLHttpRequestBodyInit]));
    };
  }

  recordError(errorData: Record<string, unknown>) {
    // 添加额外的上下文信息
    const enrichedError = {
      ...errorData,
      sessionId: this.getSessionId(),
      userId: this.getUserId(),
      viewport: {
        width: window.innerWidth,
        height: window.innerHeight,
      },
      screen: {
        width: screen.width,
        height: screen.height,
      },
      connection: (navigator as Navigator & {
        connection?: { effectiveType: string; downlink: number };
      }).connection
        ? {
            effectiveType: (
              navigator as unknown as {
                connection: { effectiveType: string };
              }
            ).connection.effectiveType,
            downlink: (
              navigator as unknown as { connection: { downlink: number } })
              .connection.downlink,
          }
        : null,
    };

    this.errors.push(enrichedError);

    // 限制错误数量
    if (this.errors.length > this.config.maxErrors) {
      this.errors = this.errors.slice(-this.config.maxErrors / 2);
    }

    // 立即发送严重错误
    if (this.isCriticalError(errorData)) {
      this.sendErrorReport([enrichedError]);
    }

    // 批量发送其他错误
    this.debouncedSendErrors();
  }

  isCriticalError(errorData: Record<string, unknown>) {
    const criticalPatterns = [
      /chunk.*failed/i,
      /loading.*failed/i,
      /network.*error/i,
      /script.*error/i,
    ];

    const message = String(errorData.message || "");
    return criticalPatterns.some((pattern) => pattern.test(message));
  }

  debouncedSendErrors = this.debounce(() => {
    if (this.errors.length > 0) {
      this.sendErrorReport(this.errors.slice());
      this.errors = [];
    }
  }, 5000);

  async sendErrorReport(errors: unknown[]) {
    try {
      await fetch(this.config.endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          errors,
          timestamp: Date.now(),
          url: window.location.href,
        }),
      });
    } catch (error) {
      console.warn("Failed to send error report:", error);
    }
  }

  debounce(func: (...args: any[]) => void, wait: number) {
    let timeout: ReturnType<typeof setTimeout> | null = null;
    return function executedFunction(...args: any[]) {
      const later = () => {
        if (timeout) clearTimeout(timeout);
        func(...args);
      };
      if (timeout) clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }

  getSessionId() {
    let sessionId = sessionStorage.getItem("error-session-id");
    if (!sessionId) {
      sessionId =
        "session-" + Date.now() + "-" + Math.random().toString(36).substr(2, 9);
      sessionStorage.setItem("error-session-id", sessionId);
    }
    return sessionId;
  }

  getUserId() {
    let userId = localStorage.getItem("user-id");
    if (!userId) {
      userId =
        "user-" + Date.now() + "-" + Math.random().toString(36).substr(2, 9);
      localStorage.setItem("user-id", userId);
    }
    return userId;
  }
}

// 创建全局实例
export const performanceTracker = new PerformanceTracker();
export const userBehaviorTracker = new UserBehaviorTracker();
export const errorTracker = new ErrorTracker();

// 导出监控系统
export default {
  performanceTracker,
  userBehaviorTracker,
  errorTracker,
};
