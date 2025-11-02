/**
 * Error Tracker
 * 错误追踪系统
 */

/**
 * 错误追踪器
 */
export class ErrorTracker {
  constructor(options = {}) {
    this.enabled = options.enabled !== false;
    this.debug = options.debug || false;
    this.apiEndpoint = options.apiEndpoint || '/api/errors';
    this.maxErrors = options.maxErrors || 50;
    this.environment = options.environment || 'production';
    this.version = options.version || '1.0.0';
    
    this.errorQueue = [];
    this.errorCounts = new Map();
    this.sessionId = this.generateSessionId();
    
    this.init();
  }

  /**
   * 初始化错误追踪
   */
  init() {
    if (!this.enabled) {
      return;
    }

    // 全局错误处理
    window.addEventListener('error', (event) => {
      this.handleError({
        message: event.message,
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno,
        error: event.error,
        type: 'javascript'
      });
    });

    // Promise 拒绝处理
    window.addEventListener('unhandledrejection', (event) => {
      this.handleError({
        message: event.reason?.message || 'Unhandled Promise Rejection',
        error: event.reason,
        type: 'promise'
      });
    });

    // 资源加载错误
    window.addEventListener('error', (event) => {
      if (event.target !== window) {
        this.handleError({
          message: `Resource failed to load: ${event.target.src || event.target.href}`,
          filename: event.target.src || event.target.href,
          type: 'resource',
          element: event.target.tagName
        });
      }
    }, true);

    // Vue 错误处理（如果使用 Vue）
    if (window.Vue && window.Vue.config) {
      const originalErrorHandler = window.Vue.config.errorHandler;
      
      window.Vue.config.errorHandler = (error, vm, info) => {
        this.handleError({
          message: error.message,
          error: error,
          type: 'vue',
          componentInfo: info,
          componentName: vm?.$options?.name || 'Unknown'
        });
        
        if (originalErrorHandler) {
          originalErrorHandler(error, vm, info);
        }
      };
    }

    this.log('Error tracker initialized');
  }

  /**
   * 处理错误
   */
  handleError(errorInfo) {
    try {
      const error = this.normalizeError(errorInfo);
      
      // 检查是否是重复错误
      const errorKey = this.getErrorKey(error);
      const count = this.errorCounts.get(errorKey) || 0;
      
      if (count >= 10) {
        // 避免同一错误过多上报
        return;
      }
      
      this.errorCounts.set(errorKey, count + 1);
      
      // 添加到队列
      this.errorQueue.push({
        ...error,
        count: count + 1,
        firstOccurrence: count === 0 ? Date.now() : undefined
      });
      
      // 限制队列大小
      if (this.errorQueue.length > this.maxErrors) {
        this.errorQueue.shift();
      }
      
      this.log('Error tracked:', error);
      
      // 立即发送严重错误
      if (this.isCriticalError(error)) {
        this.flush();
      }
      
    } catch (trackingError) {
      console.error('Error tracking failed:', trackingError);
    }
  }

  /**
   * 手动追踪错误
   */
  trackError(error, context = {}) {
    this.handleError({
      message: error.message,
      error: error,
      type: 'manual',
      context
    });
  }

  /**
   * 追踪网络错误
   */
  trackNetworkError(url, status, response, context = {}) {
    this.handleError({
      message: `Network error: ${status} ${url}`,
      type: 'network',
      url,
      status,
      response: typeof response === 'string' ? response.substring(0, 500) : response,
      context
    });
  }

  /**
   * 追踪性能错误
   */
  trackPerformanceError(metric, value, threshold, context = {}) {
    this.handleError({
      message: `Performance threshold exceeded: ${metric} = ${value} (threshold: ${threshold})`,
      type: 'performance',
      metric,
      value,
      threshold,
      context
    });
  }

  /**
   * 追踪用户操作错误
   */
  trackUserError(action, error, context = {}) {
    this.handleError({
      message: `User action failed: ${action}`,
      error: error,
      type: 'user_action',
      action,
      context
    });
  }

  /**
   * 标准化错误信息
   */
  normalizeError(errorInfo) {
    const normalized = {
      timestamp: Date.now(),
      sessionId: this.sessionId,
      environment: this.environment,
      version: this.version,
      url: window.location.href,
      userAgent: navigator.userAgent,
      ...errorInfo
    };

    // 处理错误对象
    if (errorInfo.error) {
      normalized.stack = errorInfo.error.stack;
      normalized.name = errorInfo.error.name;
      
      if (!normalized.message) {
        normalized.message = errorInfo.error.message;
      }
    }

    // 添加浏览器信息
    normalized.browserInfo = this.getBrowserInfo();
    
    // 添加页面信息
    normalized.pageInfo = this.getPageInfo();
    
    return normalized;
  }

  /**
   * 获取错误唯一键
   */
  getErrorKey(error) {
    const key = [
      error.message,
      error.filename,
      error.lineno,
      error.type
    ].filter(Boolean).join('|');
    
    return btoa(key).substring(0, 32);
  }

  /**
   * 判断是否是严重错误
   */
  isCriticalError(error) {
    const criticalPatterns = [
      /network error/i,
      /failed to fetch/i,
      /script error/i,
      /uncaught/i,
      /security/i
    ];
    
    return criticalPatterns.some(pattern => 
      pattern.test(error.message)
    );
  }

  /**
   * 获取浏览器信息
   */
  getBrowserInfo() {
    const ua = navigator.userAgent;
    
    return {
      language: navigator.language,
      platform: navigator.platform,
      cookieEnabled: navigator.cookieEnabled,
      onLine: navigator.onLine,
      screenResolution: `${screen.width}x${screen.height}`,
      viewportSize: `${window.innerWidth}x${window.innerHeight}`,
      devicePixelRatio: window.devicePixelRatio,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone
    };
  }

  /**
   * 获取页面信息
   */
  getPageInfo() {
    return {
      title: document.title,
      referrer: document.referrer,
      pathname: window.location.pathname,
      search: window.location.search,
      hash: window.location.hash,
      loadTime: performance.timing ? 
        performance.timing.loadEventEnd - performance.timing.navigationStart : 
        null
    };
  }

  /**
   * 发送错误到服务器
   */
  async flush() {
    if (this.errorQueue.length === 0) {
      return;
    }

    const errors = [...this.errorQueue];
    this.errorQueue = [];

    try {
      const response = await fetch(this.apiEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          errors,
          sessionId: this.sessionId,
          timestamp: Date.now()
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      this.log(`Sent ${errors.length} errors`);
    } catch (error) {
      console.error('Failed to send errors:', error);
      // 重新加入队列
      this.errorQueue.unshift(...errors);
    }
  }

  /**
   * 获取错误统计
   */
  getErrorStats() {
    const stats = {
      totalErrors: this.errorQueue.length,
      errorTypes: {},
      topErrors: []
    };

    // 统计错误类型
    this.errorQueue.forEach(error => {
      stats.errorTypes[error.type] = (stats.errorTypes[error.type] || 0) + 1;
    });

    // 获取最频繁的错误
    const errorFrequency = new Map();
    this.errorQueue.forEach(error => {
      const key = error.message;
      errorFrequency.set(key, (errorFrequency.get(key) || 0) + 1);
    });

    stats.topErrors = Array.from(errorFrequency.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)
      .map(([message, count]) => ({ message, count }));

    return stats;
  }

  /**
   * 生成会话ID
   */
  generateSessionId() {
    return `error_session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 日志输出
   */
  log(...args) {
    if (this.debug) {
      console.log('[ErrorTracker]', ...args);
    }
  }

  /**
   * 清除错误队列
   */
  clearErrors() {
    this.errorQueue = [];
    this.errorCounts.clear();
    this.log('Error queue cleared');
  }

  /**
   * 销毁错误追踪器
   */
  destroy() {
    this.flush();
    this.enabled = false;
    this.log('Error tracker destroyed');
  }
}

/**
 * 错误边界装饰器（用于 Vue 组件）
 */
export function withErrorBoundary(component, errorHandler) {
  const originalCreated = component.created;
  const originalMounted = component.mounted;
  
  component.created = function() {
    this.$options.errorCaptured = (error, instance, info) => {
      if (window.errorTracker) {
        window.errorTracker.handleError({
          message: error.message,
          error: error,
          type: 'component',
          componentName: this.$options.name,
          componentInfo: info
        });
      }
      
      if (errorHandler) {
        errorHandler(error, instance, info);
      }
      
      return false; // 阻止错误继续传播
    };
    
    if (originalCreated) {
      originalCreated.call(this);
    }
  };
  
  return component;
}

/**
 * 网络请求错误拦截器
 */
export function setupNetworkErrorTracking() {
  // 拦截 fetch 请求
  const originalFetch = window.fetch;
  
  window.fetch = async function(...args) {
    try {
      const response = await originalFetch.apply(this, args);
      
      if (!response.ok && window.errorTracker) {
        window.errorTracker.trackNetworkError(
          args[0],
          response.status,
          response.statusText
        );
      }
      
      return response;
    } catch (error) {
      if (window.errorTracker) {
        window.errorTracker.trackNetworkError(
          args[0],
          0,
          error.message
        );
      }
      throw error;
    }
  };

  // 拦截 XMLHttpRequest
  const originalXHROpen = XMLHttpRequest.prototype.open;
  const originalXHRSend = XMLHttpRequest.prototype.send;
  
  XMLHttpRequest.prototype.open = function(method, url, ...args) {
    this._url = url;
    this._method = method;
    return originalXHROpen.apply(this, [method, url, ...args]);
  };
  
  XMLHttpRequest.prototype.send = function(...args) {
    this.addEventListener('error', () => {
      if (window.errorTracker) {
        window.errorTracker.trackNetworkError(
          this._url,
          this.status,
          this.statusText
        );
      }
    });
    
    this.addEventListener('load', () => {
      if (this.status >= 400 && window.errorTracker) {
        window.errorTracker.trackNetworkError(
          this._url,
          this.status,
          this.statusText
        );
      }
    });
    
    return originalXHRSend.apply(this, args);
  };
}

export default ErrorTracker;