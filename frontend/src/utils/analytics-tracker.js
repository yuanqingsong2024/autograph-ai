/**
 * Analytics Tracker
 * 用户行为分析追踪器
 */

/**
 * 用户行为追踪器
 */
export class AnalyticsTracker {
  constructor(options = {}) {
    this.enabled = options.enabled !== false;
    this.debug = options.debug || false;
    this.apiEndpoint = options.apiEndpoint || '/api/analytics';
    this.batchSize = options.batchSize || 10;
    this.flushInterval = options.flushInterval || 30000; // 30 seconds
    
    this.eventQueue = [];
    this.sessionId = this.generateSessionId();
    this.userId = options.userId || null;
    this.deviceInfo = this.getDeviceInfo();
    
    this.init();
  }

  /**
   * 初始化追踪器
   */
  init() {
    if (!this.enabled) {
      return;
    }

    // 开始会话
    this.trackEvent('session_start', {
      sessionId: this.sessionId,
      timestamp: Date.now(),
      userAgent: navigator.userAgent,
      ...this.deviceInfo
    });

    // 设置定时批量发送
    this.flushTimer = setInterval(() => {
      this.flush();
    }, this.flushInterval);

    // 页面卸载时发送剩余事件
    window.addEventListener('beforeunload', () => {
      this.flush(true);
    });

    // 页面可见性变化追踪
    document.addEventListener('visibilitychange', () => {
      this.trackEvent('visibility_change', {
        hidden: document.hidden,
        timestamp: Date.now()
      });
    });

    this.log('Analytics tracker initialized');
  }

  /**
   * 追踪事件
   */
  trackEvent(eventName, properties = {}) {
    if (!this.enabled) {
      return;
    }

    const event = {
      eventName,
      properties: {
        ...properties,
        sessionId: this.sessionId,
        userId: this.userId,
        timestamp: Date.now(),
        url: window.location.href,
        referrer: document.referrer,
        ...this.deviceInfo
      }
    };

    this.eventQueue.push(event);
    this.log('Event tracked:', event);

    // 如果队列满了，立即发送
    if (this.eventQueue.length >= this.batchSize) {
      this.flush();
    }
  }

  /**
   * 追踪页面浏览
   */
  trackPageView(pageName, properties = {}) {
    this.trackEvent('page_view', {
      pageName,
      title: document.title,
      ...properties
    });
  }

  /**
   * 追踪用户交互
   */
  trackInteraction(element, action, properties = {}) {
    const elementInfo = this.getElementInfo(element);
    
    this.trackEvent('user_interaction', {
      action,
      element: elementInfo,
      ...properties
    });
  }

  /**
   * 追踪表单提交
   */
  trackFormSubmit(formName, formData = {}) {
    this.trackEvent('form_submit', {
      formName,
      formData: this.sanitizeFormData(formData)
    });
  }

  /**
   * 追踪错误
   */
  trackError(error, context = {}) {
    this.trackEvent('error', {
      message: error.message,
      stack: error.stack,
      name: error.name,
      context
    });
  }

  /**
   * 追踪性能指标
   */
  trackPerformance(metrics) {
    this.trackEvent('performance', {
      metrics: {
        ...metrics,
        timestamp: Date.now()
      }
    });
  }

  /**
   * 追踪用户流程
   */
  trackUserFlow(flowName, step, properties = {}) {
    this.trackEvent('user_flow', {
      flowName,
      step,
      ...properties
    });
  }

  /**
   * 追踪功能使用
   */
  trackFeatureUsage(featureName, action, properties = {}) {
    this.trackEvent('feature_usage', {
      featureName,
      action,
      ...properties
    });
  }

  /**
   * 设置用户ID
   */
  setUserId(userId) {
    this.userId = userId;
    this.trackEvent('user_identified', { userId });
  }

  /**
   * 设置用户属性
   */
  setUserProperties(properties) {
    this.trackEvent('user_properties', { properties });
  }

  /**
   * 批量发送事件
   */
  async flush(immediate = false) {
    if (this.eventQueue.length === 0) {
      return;
    }

    const events = [...this.eventQueue];
    this.eventQueue = [];

    try {
      const method = immediate ? 'sendBeacon' : 'fetch';
      await this.sendEvents(events, method);
      this.log(`Sent ${events.length} events`);
    } catch (error) {
      console.error('Failed to send analytics events:', error);
      // 重新加入队列
      this.eventQueue.unshift(...events);
    }
  }

  /**
   * 发送事件到服务器
   */
  async sendEvents(events, method = 'fetch') {
    const payload = {
      events,
      sessionId: this.sessionId,
      timestamp: Date.now()
    };

    if (method === 'sendBeacon' && navigator.sendBeacon) {
      const success = navigator.sendBeacon(
        this.apiEndpoint,
        JSON.stringify(payload)
      );
      
      if (!success) {
        throw new Error('sendBeacon failed');
      }
    } else {
      const response = await fetch(this.apiEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
    }
  }

  /**
   * 生成会话ID
   */
  generateSessionId() {
    return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 获取设备信息
   */
  getDeviceInfo() {
    return {
      screenWidth: screen.width,
      screenHeight: screen.height,
      viewportWidth: window.innerWidth,
      viewportHeight: window.innerHeight,
      devicePixelRatio: window.devicePixelRatio || 1,
      language: navigator.language,
      platform: navigator.platform,
      cookieEnabled: navigator.cookieEnabled,
      onlineStatus: navigator.onLine,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone
    };
  }

  /**
   * 获取元素信息
   */
  getElementInfo(element) {
    if (!element) {
      return null;
    }

    return {
      tagName: element.tagName,
      id: element.id,
      className: element.className,
      textContent: element.textContent?.substring(0, 100),
      attributes: this.getElementAttributes(element)
    };
  }

  /**
   * 获取元素属性
   */
  getElementAttributes(element) {
    const attributes = {};
    const relevantAttrs = ['data-track', 'data-action', 'type', 'name', 'value'];
    
    relevantAttrs.forEach(attr => {
      if (element.hasAttribute(attr)) {
        attributes[attr] = element.getAttribute(attr);
      }
    });

    return attributes;
  }

  /**
   * 清理表单数据（移除敏感信息）
   */
  sanitizeFormData(formData) {
    const sanitized = {};
    const sensitiveFields = ['password', 'token', 'secret', 'key'];
    
    Object.keys(formData).forEach(key => {
      const isSensitive = sensitiveFields.some(field => 
        key.toLowerCase().includes(field)
      );
      
      if (isSensitive) {
        sanitized[key] = '[REDACTED]';
      } else {
        sanitized[key] = formData[key];
      }
    });

    return sanitized;
  }

  /**
   * 日志输出
   */
  log(...args) {
    if (this.debug) {
      console.log('[Analytics]', ...args);
    }
  }

  /**
   * 销毁追踪器
   */
  destroy() {
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
    }
    
    this.flush(true);
    this.enabled = false;
    this.log('Analytics tracker destroyed');
  }
}

/**
 * 自动追踪装饰器
 */
export function trackMethod(eventName, getProperties) {
  return function(target, propertyKey, descriptor) {
    const originalMethod = descriptor.value;
    
    descriptor.value = function(...args) {
      const result = originalMethod.apply(this, args);
      
      // 获取追踪属性
      const properties = typeof getProperties === 'function' 
        ? getProperties.apply(this, args)
        : getProperties || {};
      
      // 追踪事件
      if (window.analytics) {
        window.analytics.trackEvent(eventName, {
          method: propertyKey,
          ...properties
        });
      }
      
      return result;
    };
    
    return descriptor;
  };
}

/**
 * 自动追踪点击事件
 */
export function setupClickTracking() {
  document.addEventListener('click', (event) => {
    const element = event.target;
    
    // 检查是否有追踪标记
    if (element.hasAttribute('data-track')) {
      const trackingData = element.getAttribute('data-track');
      const action = element.getAttribute('data-action') || 'click';
      
      if (window.analytics) {
        window.analytics.trackInteraction(element, action, {
          trackingData
        });
      }
    }
  });
}

/**
 * 自动追踪表单事件
 */
export function setupFormTracking() {
  document.addEventListener('submit', (event) => {
    const form = event.target;
    
    if (form.tagName === 'FORM') {
      const formName = form.name || form.id || 'unnamed_form';
      const formData = new FormData(form);
      const data = Object.fromEntries(formData.entries());
      
      if (window.analytics) {
        window.analytics.trackFormSubmit(formName, data);
      }
    }
  });
}

/**
 * 默认导出
 */
export default AnalyticsTracker;