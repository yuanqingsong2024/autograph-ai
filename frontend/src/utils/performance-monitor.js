/**
 * Performance Monitor
 * 性能监控系统
 */

/**
 * 性能监控器
 */
export class PerformanceMonitor {
  constructor(options = {}) {
    this.enabled = options.enabled !== false;
    this.debug = options.debug || false;
    this.apiEndpoint = options.apiEndpoint || '/api/performance';
    this.sampleRate = options.sampleRate || 0.1; // 10% 采样率
    this.thresholds = {
      fcp: 2000,      // First Contentful Paint
      lcp: 2500,      // Largest Contentful Paint
      fid: 100,       // First Input Delay
      cls: 0.1,       // Cumulative Layout Shift
      ttfb: 600,      // Time to First Byte
      ...options.thresholds
    };
    
    this.metrics = new Map();
    this.observers = [];
    this.sessionId = this.generateSessionId();
    
    this.init();
  }

  /**
   * 初始化性能监控
   */
  init() {
    if (!this.enabled || Math.random() > this.sampleRate) {
      return;
    }

    // 监控核心 Web Vitals
    this.observeWebVitals();
    
    // 监控资源加载
    this.observeResourceTiming();
    
    // 监控长任务
    this.observeLongTasks();
    
    // 监控内存使用
    this.observeMemoryUsage();
    
    // 监控网络信息
    this.observeNetworkInfo();
    
    // 页面加载完成后收集指标
    if (document.readyState === 'complete') {
      this.collectNavigationTiming();
    } else {
      window.addEventListener('load', () => {
        this.collectNavigationTiming();
      });
    }

    this.log('Performance monitor initialized');
  }

  /**
   * 监控核心 Web Vitals
   */
  observeWebVitals() {
    // First Contentful Paint (FCP)
    this.observePerformanceEntry('paint', (entries) => {
      entries.forEach(entry => {
        if (entry.name === 'first-contentful-paint') {
          this.recordMetric('fcp', entry.startTime, {
            threshold: this.thresholds.fcp
          });
        }
      });
    });

    // Largest Contentful Paint (LCP)
    this.observePerformanceEntry('largest-contentful-paint', (entries) => {
      const lastEntry = entries[entries.length - 1];
      if (lastEntry) {
        this.recordMetric('lcp', lastEntry.startTime, {
          threshold: this.thresholds.lcp,
          element: lastEntry.element?.tagName
        });
      }
    });

    // First Input Delay (FID)
    this.observePerformanceEntry('first-input', (entries) => {
      entries.forEach(entry => {
        this.recordMetric('fid', entry.processingStart - entry.startTime, {
          threshold: this.thresholds.fid,
          eventType: entry.name
        });
      });
    });

    // Cumulative Layout Shift (CLS)
    let clsValue = 0;
    this.observePerformanceEntry('layout-shift', (entries) => {
      entries.forEach(entry => {
        if (!entry.hadRecentInput) {
          clsValue += entry.value;
        }
      });
      
      this.recordMetric('cls', clsValue, {
        threshold: this.thresholds.cls
      });
    });
  }

  /**
   * 监控资源加载时间
   */
  observeResourceTiming() {
    this.observePerformanceEntry('resource', (entries) => {
      entries.forEach(entry => {
        const resourceType = this.getResourceType(entry.name);
        const loadTime = entry.responseEnd - entry.startTime;
        
        this.recordMetric('resource_timing', loadTime, {
          url: entry.name,
          type: resourceType,
          size: entry.transferSize,
          cached: entry.transferSize === 0 && entry.decodedBodySize > 0
        });
      });
    });
  }

  /**
   * 监控长任务
   */
  observeLongTasks() {
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((list) => {
          list.getEntries().forEach(entry => {
            this.recordMetric('long_task', entry.duration, {
              startTime: entry.startTime,
              attribution: entry.attribution?.map(attr => ({
                name: attr.name,
                containerType: attr.containerType,
                containerSrc: attr.containerSrc,
                containerId: attr.containerId,
                containerName: attr.containerName
              }))
            });
          });
        });
        
        observer.observe({ entryTypes: ['longtask'] });
        this.observers.push(observer);
      } catch (error) {
        this.log('Long task observation not supported:', error);
      }
    }
  }

  /**
   * 监控内存使用
   */
  observeMemoryUsage() {
    if ('memory' in performance) {
      const collectMemoryInfo = () => {
        const memory = performance.memory;
        this.recordMetric('memory_usage', memory.usedJSHeapSize, {
          totalJSHeapSize: memory.totalJSHeapSize,
          jsHeapSizeLimit: memory.jsHeapSizeLimit,
          usageRatio: memory.usedJSHeapSize / memory.jsHeapSizeLimit
        });
      };

      // 定期收集内存信息
      setInterval(collectMemoryInfo, 30000); // 每30秒
      collectMemoryInfo(); // 立即收集一次
    }
  }

  /**
   * 监控网络信息
   */
  observeNetworkInfo() {
    if ('connection' in navigator) {
      const connection = navigator.connection;
      
      this.recordMetric('network_info', 0, {
        effectiveType: connection.effectiveType,
        downlink: connection.downlink,
        rtt: connection.rtt,
        saveData: connection.saveData
      });

      // 监听网络变化
      connection.addEventListener('change', () => {
        this.recordMetric('network_change', 0, {
          effectiveType: connection.effectiveType,
          downlink: connection.downlink,
          rtt: connection.rtt
        });
      });
    }
  }

  /**
   * 收集导航时间
   */
  collectNavigationTiming() {
    if (!performance.timing) {
      return;
    }

    const timing = performance.timing;
    const navigation = performance.navigation;
    
    const metrics = {
      // DNS 查询时间
      dnsLookup: timing.domainLookupEnd - timing.domainLookupStart,
      
      // TCP 连接时间
      tcpConnect: timing.connectEnd - timing.connectStart,
      
      // SSL 握手时间
      sslConnect: timing.secureConnectionStart > 0 ? 
        timing.connectEnd - timing.secureConnectionStart : 0,
      
      // Time to First Byte
      ttfb: timing.responseStart - timing.navigationStart,
      
      // 响应时间
      responseTime: timing.responseEnd - timing.responseStart,
      
      // DOM 解析时间
      domParsing: timing.domInteractive - timing.domLoading,
      
      // 资源加载时间
      resourceLoading: timing.loadEventStart - timing.domContentLoadedEventEnd,
      
      // 页面完全加载时间
      pageLoad: timing.loadEventEnd - timing.navigationStart,
      
      // DOM Ready 时间
      domReady: timing.domContentLoadedEventEnd - timing.navigationStart
    };

    Object.entries(metrics).forEach(([name, value]) => {
      if (value >= 0) {
        this.recordMetric(`navigation_${name}`, value, {
          navigationType: navigation.type,
          redirectCount: navigation.redirectCount
        });
      }
    });

    // 检查 TTFB 阈值
    if (metrics.ttfb > this.thresholds.ttfb) {
      this.recordMetric('ttfb_threshold_exceeded', metrics.ttfb, {
        threshold: this.thresholds.ttfb
      });
    }
  }

  /**
   * 监控自定义性能指标
   */
  measureCustomMetric(name, startMark, endMark) {
    try {
      performance.measure(name, startMark, endMark);
      const measure = performance.getEntriesByName(name, 'measure')[0];
      
      this.recordMetric(`custom_${name}`, measure.duration, {
        startTime: measure.startTime
      });
      
      // 清理标记和测量
      performance.clearMarks(startMark);
      performance.clearMarks(endMark);
      performance.clearMeasures(name);
      
    } catch (error) {
      this.log('Custom metric measurement failed:', error);
    }
  }

  /**
   * 开始性能测量
   */
  startMeasure(name) {
    const markName = `${name}_start`;
    performance.mark(markName);
    return markName;
  }

  /**
   * 结束性能测量
   */
  endMeasure(name, startMark) {
    const endMark = `${name}_end`;
    performance.mark(endMark);
    this.measureCustomMetric(name, startMark || `${name}_start`, endMark);
  }

  /**
   * 监控函数执行时间
   */
  measureFunction(fn, name) {
    return (...args) => {
      const startMark = this.startMeasure(name);
      const startTime = performance.now();
      
      try {
        const result = fn.apply(this, args);
        
        // 如果是 Promise，等待完成
        if (result && typeof result.then === 'function') {
          return result.finally(() => {
            this.endMeasure(name, startMark);
          });
        } else {
          this.endMeasure(name, startMark);
          return result;
        }
      } catch (error) {
        this.endMeasure(name, startMark);
        throw error;
      }
    };
  }

  /**
   * 观察性能条目
   */
  observePerformanceEntry(type, callback) {
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((list) => {
          callback(list.getEntries());
        });
        
        observer.observe({ entryTypes: [type] });
        this.observers.push(observer);
      } catch (error) {
        this.log(`Performance observation for ${type} not supported:`, error);
      }
    }
  }

  /**
   * 记录性能指标
   */
  recordMetric(name, value, metadata = {}) {
    const metric = {
      name,
      value,
      timestamp: Date.now(),
      sessionId: this.sessionId,
      url: window.location.href,
      userAgent: navigator.userAgent,
      ...metadata
    };

    this.metrics.set(`${name}_${Date.now()}`, metric);
    this.log('Metric recorded:', metric);

    // 检查是否超过阈值
    if (metadata.threshold && value > metadata.threshold) {
      this.recordThresholdViolation(name, value, metadata.threshold);
    }

    // 定期发送指标
    if (this.metrics.size >= 20) {
      this.flush();
    }
  }

  /**
   * 记录阈值违规
   */
  recordThresholdViolation(metricName, value, threshold) {
    if (window.errorTracker) {
      window.errorTracker.trackPerformanceError(
        metricName,
        value,
        threshold,
        { url: window.location.href }
      );
    }
  }

  /**
   * 获取资源类型
   */
  getResourceType(url) {
    const extension = url.split('.').pop()?.toLowerCase();
    
    if (['js', 'mjs'].includes(extension)) return 'script';
    if (['css'].includes(extension)) return 'stylesheet';
    if (['png', 'jpg', 'jpeg', 'gif', 'svg', 'webp'].includes(extension)) return 'image';
    if (['woff', 'woff2', 'ttf', 'otf'].includes(extension)) return 'font';
    if (['mp4', 'webm', 'ogg'].includes(extension)) return 'video';
    if (['mp3', 'wav', 'ogg'].includes(extension)) return 'audio';
    
    return 'other';
  }

  /**
   * 获取性能摘要
   */
  getPerformanceSummary() {
    const summary = {
      totalMetrics: this.metrics.size,
      metricTypes: {},
      averageValues: {},
      thresholdViolations: 0
    };

    this.metrics.forEach(metric => {
      // 统计指标类型
      summary.metricTypes[metric.name] = (summary.metricTypes[metric.name] || 0) + 1;
      
      // 计算平均值
      if (!summary.averageValues[metric.name]) {
        summary.averageValues[metric.name] = { total: 0, count: 0 };
      }
      summary.averageValues[metric.name].total += metric.value;
      summary.averageValues[metric.name].count += 1;
      
      // 统计阈值违规
      if (metric.threshold && metric.value > metric.threshold) {
        summary.thresholdViolations += 1;
      }
    });

    // 计算最终平均值
    Object.keys(summary.averageValues).forEach(key => {
      const data = summary.averageValues[key];
      summary.averageValues[key] = data.total / data.count;
    });

    return summary;
  }

  /**
   * 发送性能数据
   */
  async flush() {
    if (this.metrics.size === 0) {
      return;
    }

    const metrics = Array.from(this.metrics.values());
    this.metrics.clear();

    try {
      const response = await fetch(this.apiEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          metrics,
          sessionId: this.sessionId,
          timestamp: Date.now(),
          summary: this.getPerformanceSummary()
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      this.log(`Sent ${metrics.length} performance metrics`);
    } catch (error) {
      console.error('Failed to send performance metrics:', error);
    }
  }

  /**
   * 生成会话ID
   */
  generateSessionId() {
    return `perf_session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 日志输出
   */
  log(...args) {
    if (this.debug) {
      console.log('[PerformanceMonitor]', ...args);
    }
  }

  /**
   * 销毁性能监控器
   */
  destroy() {
    // 断开所有观察器
    this.observers.forEach(observer => {
      observer.disconnect();
    });
    
    this.observers = [];
    this.flush();
    this.enabled = false;
    this.log('Performance monitor destroyed');
  }
}

/**
 * 性能装饰器
 */
export function measurePerformance(metricName) {
  return function(target, propertyKey, descriptor) {
    const originalMethod = descriptor.value;
    
    descriptor.value = function(...args) {
      if (window.performanceMonitor) {
        return window.performanceMonitor.measureFunction(
          originalMethod,
          metricName || `${target.constructor.name}.${propertyKey}`
        ).apply(this, args);
      } else {
        return originalMethod.apply(this, args);
      }
    };
    
    return descriptor;
  };
}

export default PerformanceMonitor;