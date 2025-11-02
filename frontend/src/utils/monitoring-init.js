/**
 * Monitoring System Initialization
 * 监控系统初始化
 */

import { 
  MONITORING_CONFIG, 
  PERFORMANCE_CONFIG, 
  ERROR_CONFIG,
  CACHE_CONFIG,
  REALTIME_CONFIG,
  FEEDBACK_CONFIG,
  HEALTH_CONFIG
} from '../config/monitoring.js';

import AnalyticsTracker from './analytics-tracker.js';
import ErrorTracker from './error-tracker.js';
import PerformanceMonitor from './performance-monitor.js';
import CacheManager from './cache-manager.js';

/**
 * 初始化监控系统
 */
export async function initializeMonitoring() {
  try {
    console.log('Initializing comprehensive monitoring system...');
    
    // 检查是否应该启用监控
    if (!MONITORING_CONFIG.enabled) {
      console.log('Monitoring is disabled');
      return;
    }

    // 初始化缓存管理器
    const cacheManager = new CacheManager(CACHE_CONFIG);
    await cacheManager.init();
    window.cacheManager = cacheManager;
    console.log('✓ Cache manager initialized');

    // 初始化性能监控
    const performanceMonitor = new PerformanceMonitor({
      enabled: true,
      debug: MONITORING_CONFIG.debug,
      apiEndpoint: MONITORING_CONFIG.endpoints.performance,
      sampleRate: MONITORING_CONFIG.sampleRates.performance,
      thresholds: {
        fcp: PERFORMANCE_CONFIG.thresholds.lcp.good,
        lcp: PERFORMANCE_CONFIG.thresholds.lcp.good,
        fid: PERFORMANCE_CONFIG.thresholds.fid.good,
        cls: PERFORMANCE_CONFIG.thresholds.cls.good,
        ttfb: 600
      }
    });
    window.performanceMonitor = performanceMonitor;
    console.log('✓ Performance monitor initialized');

    // 初始化错误追踪
    const errorTracker = new ErrorTracker({
      enabled: true,
      debug: MONITORING_CONFIG.debug,
      apiEndpoint: MONITORING_CONFIG.endpoints.errors,
      maxErrors: MONITORING_CONFIG.retention.maxErrors,
      environment: process.env.NODE_ENV || 'production'
    });
    window.errorTracker = errorTracker;
    console.log('✓ Error tracker initialized');

    // 初始化用户行为分析
    const analyticsTracker = new AnalyticsTracker({
      enabled: true,
      debug: MONITORING_CONFIG.debug,
      apiEndpoint: MONITORING_CONFIG.endpoints.analytics,
      batchSize: 10,
      flushInterval: MONITORING_CONFIG.reportIntervals.analytics
    });
    window.analytics = analyticsTracker;
    console.log('✓ Analytics tracker initialized');

    // 初始化健康检查
    await initHealthCheck();
    console.log('✓ Health check initialized');

    // 初始化实时监控
    if (REALTIME_CONFIG.websocket.enabled) {
      await initRealtimeMonitoring();
      console.log('✓ Realtime monitoring initialized');
    }

    // 初始化用户反馈
    if (FEEDBACK_CONFIG.collection.enabled) {
      await initUserFeedback();
      console.log('✓ User feedback initialized');
    }

    // 注册 Service Worker
    await registerServiceWorker();
    console.log('✓ Service Worker registered');

    // 设置自动数据收集
    setupDataCollection();
    console.log('✓ Data collection started');

    // 设置网络错误追踪
    setupNetworkErrorTracking();
    console.log('✓ Network error tracking enabled');

    // 设置自动点击追踪
    setupClickTracking();
    console.log('✓ Click tracking enabled');

    // 设置表单追踪
    setupFormTracking();
    console.log('✓ Form tracking enabled');

    console.log('🎉 Monitoring system fully initialized');
    
    // 发送初始化完成事件
    if (window.analytics) {
      window.analytics.trackEvent('monitoring_system_ready', {
        timestamp: Date.now(),
        components: [
          'cache_manager',
          'performance_monitor', 
          'error_tracker',
          'analytics_tracker',
          'health_check',
          'realtime_monitoring',
          'user_feedback',
          'service_worker'
        ]
      });
    }

  } catch (error) {
    console.error('Failed to initialize monitoring system:', error);
    
    // 即使初始化失败，也要追踪这个错误
    if (window.errorTracker) {
      window.errorTracker.trackError(error, {
        context: 'monitoring_initialization',
        critical: true
      });
    }
  }
}

/**
 * 初始化健康检查
 */
async function initHealthCheck() {
  const healthChecker = {
    config: HEALTH_CONFIG,
    checks: new Map(),
    
    async runCheck(name, endpoint, timeout = 5000) {
      const startTime = Date.now();
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), timeout);
        
        const response = await fetch(endpoint, {
          signal: controller.signal,
          method: 'GET',
          headers: { 'Content-Type': 'application/json' }
        });
        
        clearTimeout(timeoutId);
        
        const result = {
          name,
          endpoint,
          status: response.ok ? 'healthy' : 'unhealthy',
          responseTime: Date.now() - startTime,
          timestamp: Date.now()
        };
        
        this.checks.set(name, result);
        return result;
        
      } catch (error) {
        const result = {
          name,
          endpoint,
          status: 'error',
          error: error.message,
          responseTime: Date.now() - startTime,
          timestamp: Date.now()
        };
        
        this.checks.set(name, result);
        return result;
      }
    },
    
    async runAllChecks() {
      const results = [];
      
      for (const [name, endpoints] of Object.entries(HEALTH_CONFIG.endpoints)) {
        for (const endpoint of endpoints) {
          const result = await this.runCheck(name, endpoint, HEALTH_CONFIG.timeouts[name]);
          results.push(result);
        }
      }
      
      return results;
    },
    
    startPeriodicChecks() {
      Object.keys(HEALTH_CONFIG.intervals).forEach(checkType => {
        setInterval(async () => {
          const endpoints = HEALTH_CONFIG.endpoints[checkType] || [];
          for (const endpoint of endpoints) {
            await this.runCheck(checkType, endpoint, HEALTH_CONFIG.timeouts[checkType]);
          }
        }, HEALTH_CONFIG.intervals[checkType]);
      });
    }
  };
  
  window.healthChecker = healthChecker;
  
  // 启动定期检查
  healthChecker.startPeriodicChecks();
}

/**
 * 初始化实时监控
 */
async function initRealtimeMonitoring() {
  const realtimeMonitor = {
    ws: null,
    reconnectAttempts: 0,
    maxReconnectAttempts: REALTIME_CONFIG.websocket.maxReconnectAttempts,
    
    connect() {
      try {
        this.ws = new WebSocket(REALTIME_CONFIG.websocket.url);
        
        this.ws.onopen = () => {
          console.log('Realtime monitoring connected');
          this.reconnectAttempts = 0;
          this.sendHeartbeat();
        };
        
        this.ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
          } catch (error) {
            console.error('Failed to parse realtime message:', error);
          }
        };
        
        this.ws.onclose = () => {
          console.log('Realtime monitoring disconnected');
          this.scheduleReconnect();
        };
        
        this.ws.onerror = (error) => {
          console.error('Realtime monitoring error:', error);
        };
        
      } catch (error) {
        console.error('Failed to connect realtime monitoring:', error);
        this.scheduleReconnect();
      }
    },
    
    scheduleReconnect() {
      if (this.reconnectAttempts < this.maxReconnectAttempts) {
        this.reconnectAttempts++;
        setTimeout(() => {
          console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
          this.connect();
        }, REALTIME_CONFIG.websocket.reconnectInterval);
      }
    },
    
    sendHeartbeat() {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({ type: 'heartbeat', timestamp: Date.now() }));
        setTimeout(() => this.sendHeartbeat(), REALTIME_CONFIG.websocket.heartbeatInterval);
      }
    },
    
    handleMessage(data) {
      switch (data.type) {
        case 'alert':
          this.handleAlert(data.payload);
          break;
        case 'metric_update':
          this.handleMetricUpdate(data.payload);
          break;
        case 'system_status':
          this.handleSystemStatus(data.payload);
          break;
        default:
          console.log('Unknown realtime message type:', data.type);
      }
    },
    
    handleAlert(alert) {
      console.warn('Realtime alert:', alert);
      if (window.errorTracker) {
        window.errorTracker.trackError(new Error(alert.message), {
          type: 'realtime_alert',
          severity: alert.severity,
          source: 'realtime_monitoring'
        });
      }
    },
    
    handleMetricUpdate(metrics) {
      // 更新实时指标显示
      if (window.monitoringDashboard) {
        window.monitoringDashboard.updateMetrics(metrics);
      }
    },
    
    handleSystemStatus(status) {
      // 更新系统状态显示
      if (window.monitoringDashboard) {
        window.monitoringDashboard.updateSystemStatus(status);
      }
    },
    
    disconnect() {
      if (this.ws) {
        this.ws.close();
        this.ws = null;
      }
    }
  };
  
  window.realtimeMonitor = realtimeMonitor;
  
  // 连接 WebSocket
  realtimeMonitor.connect();
}

/**
 * 初始化用户反馈
 */
async function initUserFeedback() {
  const feedbackSystem = {
    config: FEEDBACK_CONFIG,
    
    showFeedbackWidget() {
      // 检查是否已存在
      if (document.getElementById('feedback-widget')) {
        return;
      }
      
      // 创建反馈小部件 UI
      const widget = document.createElement('div');
      widget.id = 'feedback-widget';
      widget.innerHTML = `
        <div class="feedback-button" onclick="window.feedbackSystem.openFeedbackModal()">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
            <path d="M20 2H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h4l4 4 4-4h4c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/>
          </svg>
        </div>
      `;
      
      widget.style.cssText = `
        position: fixed;
        ${FEEDBACK_CONFIG.widget.position.includes('right') ? 'right: 20px;' : 'left: 20px;'}
        ${FEEDBACK_CONFIG.widget.position.includes('bottom') ? 'bottom: 20px;' : 'top: 20px;'}
        z-index: 10000;
        background: #007bff;
        color: white;
        border-radius: 50%;
        width: 50px;
        height: 50px;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        transition: all 0.3s ease;
      `;
      
      // 添加悬停效果
      widget.addEventListener('mouseenter', () => {
        widget.style.transform = 'scale(1.1)';
        widget.style.background = '#0056b3';
      });
      
      widget.addEventListener('mouseleave', () => {
        widget.style.transform = 'scale(1)';
        widget.style.background = '#007bff';
      });
      
      document.body.appendChild(widget);
    },
    
    openFeedbackModal() {
      // 检查是否已存在
      if (document.getElementById('feedback-modal')) {
        return;
      }
      
      // 创建反馈模态框
      const modal = document.createElement('div');
      modal.id = 'feedback-modal';
      modal.innerHTML = `
        <div class="feedback-overlay" onclick="window.feedbackSystem.closeFeedbackModal()"></div>
        <div class="feedback-content">
          <div class="feedback-header">
            <h3>发送反馈</h3>
            <button onclick="window.feedbackSystem.closeFeedbackModal()" class="close-btn">×</button>
          </div>
          <form id="feedback-form">
            <div class="form-group">
              <label>反馈类型:</label>
              <select name="type" required>
                <option value="">请选择类型...</option>
                <option value="bug_report">错误报告</option>
                <option value="feature_request">功能建议</option>
                <option value="performance_issue">性能问题</option>
                <option value="ui_feedback">界面反馈</option>
              </select>
            </div>
            <div class="form-group">
              <label>详细描述:</label>
              <textarea name="description" required rows="4" placeholder="请详细描述您的反馈..."></textarea>
            </div>
            <div class="form-actions">
              <button type="button" onclick="window.feedbackSystem.closeFeedbackModal()">取消</button>
              <button type="submit">发送反馈</button>
            </div>
          </form>
        </div>
      `;
      
      modal.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        z-index: 10001;
        display: flex;
        align-items: center;
        justify-content: center;
      `;
      
      // 添加样式
      const style = document.createElement('style');
      style.textContent = `
        .feedback-overlay {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          background: rgba(0, 0, 0, 0.5);
        }
        .feedback-content {
          background: white;
          border-radius: 8px;
          padding: 0;
          width: 90%;
          max-width: 500px;
          position: relative;
          box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
        }
        .feedback-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 20px;
          border-bottom: 1px solid #eee;
        }
        .feedback-header h3 {
          margin: 0;
          color: #333;
        }
        .close-btn {
          background: none;
          border: none;
          font-size: 24px;
          cursor: pointer;
          color: #666;
          padding: 0;
          width: 30px;
          height: 30px;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        .close-btn:hover {
          color: #333;
        }
        #feedback-form {
          padding: 20px;
        }
        .form-group {
          margin-bottom: 15px;
        }
        .form-group label {
          display: block;
          margin-bottom: 5px;
          font-weight: 500;
          color: #333;
        }
        .form-group select,
        .form-group textarea {
          width: 100%;
          padding: 8px 12px;
          border: 1px solid #ddd;
          border-radius: 4px;
          font-size: 14px;
          box-sizing: border-box;
        }
        .form-group textarea {
          resize: vertical;
          min-height: 80px;
        }
        .form-actions {
          display: flex;
          gap: 10px;
          justify-content: flex-end;
          margin-top: 20px;
        }
        .form-actions button {
          padding: 8px 16px;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          font-size: 14px;
        }
        .form-actions button[type="button"] {
          background: #f8f9fa;
          color: #666;
        }
        .form-actions button[type="submit"] {
          background: #007bff;
          color: white;
        }
        .form-actions button:hover {
          opacity: 0.9;
        }
      `;
      
      document.head.appendChild(style);
      document.body.appendChild(modal);
      
      // 绑定表单提交事件
      document.getElementById('feedback-form').addEventListener('submit', (e) => {
        e.preventDefault();
        this.submitFeedback(new FormData(e.target));
      });
    },
    
    closeFeedbackModal() {
      const modal = document.getElementById('feedback-modal');
      if (modal) {
        modal.remove();
      }
    },
    
    async submitFeedback(formData) {
      try {
        const feedback = {
          type: formData.get('type'),
          description: formData.get('description'),
          timestamp: Date.now(),
          sessionId: window.analytics?.sessionId || 'unknown',
          url: window.location.href,
          userAgent: navigator.userAgent,
          viewport: {
            width: window.innerWidth,
            height: window.innerHeight
          }
        };
        
        const response = await fetch('/api/feedback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(feedback)
        });
        
        if (response.ok) {
          console.log('Feedback submitted successfully');
          this.closeFeedbackModal();
          
          // 显示成功消息
          this.showNotification('感谢您的反馈！', 'success');
          
          // 追踪反馈提交事件
          if (window.analytics) {
            window.analytics.trackEvent('feedback_submitted', {
              type: feedback.type,
              timestamp: feedback.timestamp
            });
          }
        } else {
          throw new Error('Failed to submit feedback');
        }
        
      } catch (error) {
        console.error('Failed to submit feedback:', error);
        this.showNotification('反馈提交失败，请稍后重试。', 'error');
        
        if (window.errorTracker) {
          window.errorTracker.trackError(error, {
            context: 'feedback_submission'
          });
        }
      }
    },
    
    showNotification(message, type = 'info') {
      const notification = document.createElement('div');
      notification.textContent = message;
      notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 12px 20px;
        background: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#007bff'};
        color: white;
        border-radius: 4px;
        z-index: 10002;
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        font-size: 14px;
      `;
      
      document.body.appendChild(notification);
      
      setTimeout(() => {
        notification.remove();
      }, 3000);
    }
  };
  
  window.feedbackSystem = feedbackSystem;
  
  // 显示反馈小部件
  if (FEEDBACK_CONFIG.widget.enabled) {
    feedbackSystem.showFeedbackWidget();
  }
}

/**
 * 注册 Service Worker
 */
async function registerServiceWorker() {
  if ('serviceWorker' in navigator && MONITORING_CONFIG.enabled) {
    try {
      const registration = await navigator.serviceWorker.register('/sw.js');
      console.log('Service Worker registered:', registration);
      
      // 监听 Service Worker 消息
      navigator.serviceWorker.addEventListener('message', (event) => {
        handleServiceWorkerMessage(event.data);
      });
      
    } catch (error) {
      console.error('Service Worker registration failed:', error);
      
      if (window.errorTracker) {
        window.errorTracker.trackError(error, {
          context: 'service_worker_registration'
        });
      }
    }
  }
}

/**
 * 处理 Service Worker 消息
 */
function handleServiceWorkerMessage(data) {
  switch (data.type) {
    case 'CACHE_STATS':
      console.log('Cache stats:', data.payload);
      break;
    case 'CACHE_CLEARED':
      console.log('Cache cleared');
      break;
    default:
      console.log('Unknown Service Worker message:', data);
  }
}

/**
 * 设置数据收集
 */
function setupDataCollection() {
  // 定期发送数据
  Object.entries(MONITORING_CONFIG.reportIntervals).forEach(([type, interval]) => {
    setInterval(() => {
      const monitor = getMonitor(type);
      if (monitor && monitor.flush) {
        monitor.flush();
      }
    }, interval);
  });
  
  // 页面卸载时发送剩余数据
  window.addEventListener('beforeunload', () => {
    flushAllData();
  });
  
  // 页面可见性变化时的处理
  document.addEventListener('visibilitychange', () => {
    if (window.analytics) {
      window.analytics.trackEvent('visibility_change', {
        hidden: document.hidden,
        timestamp: Date.now()
      });
    }
  });
}

/**
 * 设置网络错误追踪
 */
function setupNetworkErrorTracking() {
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
}

/**
 * 设置自动点击追踪
 */
function setupClickTracking() {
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
 * 设置表单追踪
 */
function setupFormTracking() {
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
 * 获取监控器实例
 */
function getMonitor(type) {
  switch (type) {
    case 'performance':
      return window.performanceMonitor;
    case 'errors':
      return window.errorTracker;
    case 'analytics':
      return window.analytics;
    default:
      return null;
  }
}

/**
 * 发送所有待发送数据
 */
function flushAllData() {
  const monitors = [
    window.performanceMonitor,
    window.errorTracker,
    window.analytics
  ];
  
  monitors.forEach(monitor => {
    if (monitor && monitor.flush) {
      monitor.flush(true); // 立即发送
    }
  });
}

/**
 * 销毁监控系统
 */
export function destroyMonitoring() {
  console.log('Destroying monitoring system...');
  
  // 发送剩余数据
  flushAllData();
  
  // 销毁各个组件
  if (window.performanceMonitor && window.performanceMonitor.destroy) {
    window.performanceMonitor.destroy();
  }
  
  if (window.errorTracker && window.errorTracker.destroy) {
    window.errorTracker.destroy();
  }
  
  if (window.analytics && window.analytics.destroy) {
    window.analytics.destroy();
  }
  
  if (window.cacheManager && window.cacheManager.clear) {
    window.cacheManager.clear();
  }
  
  if (window.realtimeMonitor && window.realtimeMonitor.disconnect) {
    window.realtimeMonitor.disconnect();
  }
  
  // 移除反馈小部件
  const feedbackWidget = document.getElementById('feedback-widget');
  if (feedbackWidget) {
    feedbackWidget.remove();
  }
  
  console.log('Monitoring system destroyed');
}

// 自动初始化
if (typeof window !== 'undefined') {
  // 等待 DOM 加载完成
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      initializeMonitoring();
    });
  } else {
    initializeMonitoring();
  }
}

export default {
  initializeMonitoring,
  destroyMonitoring
};