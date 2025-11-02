/**
 * Monitoring Configuration
 * 监控配置
 */

// 环境配置
const isDevelopment = process.env.NODE_ENV === 'development';
const isProduction = process.env.NODE_ENV === 'production';

// 基础监控配置
export const MONITORING_CONFIG = {
  // 是否启用监控
  enabled: isProduction,
  
  // 调试模式
  debug: isDevelopment,
  
  // API 端点
  endpoints: {
    performance: '/api/monitoring/performance',
    behavior: '/api/monitoring/behavior',
    errors: '/api/monitoring/errors',
    analytics: '/api/monitoring/analytics'
  },
  
  // 采样率配置
  sampleRates: {
    performance: isProduction ? 0.1 : 1.0, // 生产环境 10%，开发环境 100%
    behavior: isProduction ? 0.2 : 1.0,    // 生产环境 20%，开发环境 100%
    errors: 1.0,                           // 错误始终 100% 收集
    analytics: isProduction ? 0.3 : 1.0    // 生产环境 30%，开发环境 100%
  },
  
  // 报告间隔（毫秒）
  reportIntervals: {
    performance: 30000,  // 30秒
    behavior: 60000,     // 60秒
    errors: 5000,        // 5秒（错误立即发送）
    analytics: 120000    // 2分钟
  },
  
  // 数据保留配置
  retention: {
    maxEvents: 1000,     // 最大事件数量
    maxErrors: 50,       // 最大错误数量
    maxMetrics: 200,     // 最大指标数量
    sessionTimeout: 30 * 60 * 1000 // 30分钟会话超时
  }
};

// 性能监控配置
export const PERFORMANCE_CONFIG = {
  // Core Web Vitals 阈值
  thresholds: {
    lcp: {
      good: 2500,      // < 2.5s
      needsImprovement: 4000  // 2.5s - 4s
    },
    fid: {
      good: 100,       // < 100ms
      needsImprovement: 300   // 100ms - 300ms
    },
    cls: {
      good: 0.1,       // < 0.1
      needsImprovement: 0.25  // 0.1 - 0.25
    }
  },
  
  // 自定义性能指标
  customMetrics: {
    routeChangeTime: 1000,    // 路由切换时间阈值
    componentLoadTime: 500,   // 组件加载时间阈值
    apiResponseTime: 2000,    // API 响应时间阈值
    bundleLoadTime: 3000,     // 包加载时间阈值
    imageLoadTime: 1500       // 图片加载时间阈值
  },
  
  // 监控的资源类型
  resourceTypes: [
    'script',
    'stylesheet', 
    'image',
    'font',
    'fetch',
    'xmlhttprequest'
  ],
  
  // 长任务阈值
  longTaskThreshold: 50 // 50ms
};

// 用户行为分析配置
export const BEHAVIOR_CONFIG = {
  // 跟踪的事件类型
  eventTypes: {
    pageView: true,
    click: true,
    scroll: true,
    formInteraction: true,
    routeChange: true,
    search: true,
    download: true,
    share: true
  },
  
  // 热力图配置
  heatmap: {
    enabled: isProduction,
    sampleRate: 0.1,
    maxPoints: 1000
  },
  
  // 会话录制配置
  sessionRecording: {
    enabled: false, // 默认关闭，隐私考虑
    sampleRate: 0.01, // 1%
    maskSensitiveData: true
  },
  
  // A/B 测试配置
  abTesting: {
    enabled: isProduction,
    experiments: {
      // 实验配置将在这里定义
    }
  }
};

// 错误追踪配置
export const ERROR_CONFIG = {
  // 错误级别
  levels: {
    fatal: 'fatal',
    error: 'error', 
    warning: 'warning',
    info: 'info'
  },
  
  // 忽略的错误模式
  ignorePatterns: [
    /Script error/i,
    /Non-Error promise rejection captured/i,
    /ResizeObserver loop limit exceeded/i,
    /ChunkLoadError/i // 开发环境常见
  ],
  
  // 错误分类
  categories: {
    javascript: 'JavaScript Runtime Error',
    network: 'Network Error',
    resource: 'Resource Loading Error',
    unhandledPromise: 'Unhandled Promise Rejection',
    custom: 'Custom Application Error'
  },
  
  // 上下文信息收集
  contextCollection: {
    userAgent: true,
    url: true,
    timestamp: true,
    userId: true,
    sessionId: true,
    viewport: true,
    screen: true,
    connection: true,
    memory: true,
    localStorage: false, // 隐私考虑
    cookies: false       // 隐私考虑
  }
};

// 分析和报告配置
export const ANALYTICS_CONFIG = {
  // 仪表板配置
  dashboard: {
    refreshInterval: 30000, // 30秒刷新
    charts: {
      performance: true,
      behavior: true,
      errors: true,
      realtime: true
    }
  },
  
  // 告警配置
  alerts: {
    performance: {
      lcpThreshold: 4000,     // LCP > 4s
      fidThreshold: 300,      // FID > 300ms
      clsThreshold: 0.25,     // CLS > 0.25
      errorRateThreshold: 0.05 // 错误率 > 5%
    },
    
    behavior: {
      bounceRateThreshold: 0.8,    // 跳出率 > 80%
      sessionDurationMin: 30000,   // 会话时长 < 30s
      conversionRateMin: 0.02      // 转化率 < 2%
    }
  },
  
  // 数据导出配置
  export: {
    formats: ['json', 'csv', 'xlsx'],
    maxRecords: 10000,
    compression: true
  }
};

// 隐私和合规配置
export const PRIVACY_CONFIG = {
  // GDPR 合规
  gdpr: {
    enabled: true,
    consentRequired: true,
    dataRetentionDays: 365,
    anonymization: true
  },
  
  // 数据脱敏
  dataMasking: {
    enabled: true,
    patterns: {
      email: /[\w\.-]+@[\w\.-]+\.\w+/g,
      phone: /\b\d{3}-?\d{3}-?\d{4}\b/g,
      creditCard: /\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b/g,
      ssn: /\b\d{3}-?\d{2}-?\d{4}\b/g
    },
    replacement: '[MASKED]'
  },
  
  // 用户控制
  userControls: {
    optOut: true,           // 允许用户退出
    dataDownload: true,     // 允许用户下载数据
    dataDelete: true        // 允许用户删除数据
  }
};

// 开发环境特殊配置
export const DEVELOPMENT_CONFIG = {
  // 控制台日志
  console: {
    enabled: true,
    level: 'debug',
    grouping: true
  },
  
  // 模拟数据
  mockData: {
    enabled: false,
    scenarios: []
  },
  
  // 调试工具
  debugTools: {
    performancePanel: true,
    errorPanel: true,
    behaviorPanel: true
  }
};

// 缓存策略配置
export const CACHE_CONFIG = {
  // Service Worker 缓存策略
  strategies: {
    static: {
      strategy: 'CacheFirst',
      maxAge: 365 * 24 * 60 * 60 * 1000, // 1 year
      maxEntries: 100
    },
    api: {
      strategy: 'NetworkFirst',
      maxAge: 5 * 60 * 1000, // 5 minutes
      maxEntries: 100
    },
    images: {
      strategy: 'CacheFirst',
      maxAge: 30 * 24 * 60 * 60 * 1000, // 30 days
      maxEntries: 200
    },
    fonts: {
      strategy: 'CacheFirst',
      maxAge: 365 * 24 * 60 * 60 * 1000, // 1 year
      maxEntries: 30
    }
  },
  
  // 内存缓存配置
  memory: {
    maxSize: 100,
    ttl: 5 * 60 * 1000 // 5 minutes
  },
  
  // LocalStorage 缓存配置
  localStorage: {
    prefix: 'autograph_cache_',
    maxSize: 50,
    ttl: 24 * 60 * 60 * 1000 // 24 hours
  },
  
  // IndexedDB 缓存配置
  indexedDB: {
    dbName: 'AutographCache',
    version: 1,
    storeName: 'cache',
    ttl: 7 * 24 * 60 * 60 * 1000 // 7 days
  }
};

// 实时监控配置
export const REALTIME_CONFIG = {
  // WebSocket 连接
  websocket: {
    enabled: isProduction,
    url: process.env.VUE_APP_WS_URL || 'ws://localhost:8080/ws',
    reconnectInterval: 5000,
    maxReconnectAttempts: 10,
    heartbeatInterval: 30000
  },
  
  // 实时指标
  metrics: {
    activeUsers: true,
    pageViews: true,
    errors: true,
    performance: true,
    systemHealth: true
  },
  
  // 告警阈值
  alerts: {
    highErrorRate: 0.05,      // 5% 错误率
    slowResponse: 3000,       // 3秒响应时间
    highMemoryUsage: 0.8,     // 80% 内存使用率
    lowBatteryLevel: 0.2      // 20% 电池电量
  }
};

// 用户反馈配置
export const FEEDBACK_CONFIG = {
  // 反馈收集
  collection: {
    enabled: true,
    triggers: {
      onError: true,
      onSlowPerformance: true,
      onUserRequest: true,
      onPageExit: false
    }
  },
  
  // 反馈类型
  types: {
    bugReport: {
      enabled: true,
      fields: ['description', 'steps', 'expected', 'actual']
    },
    featureRequest: {
      enabled: true,
      fields: ['title', 'description', 'priority', 'useCase']
    },
    performanceIssue: {
      enabled: true,
      fields: ['description', 'device', 'browser', 'network']
    },
    uiFeedback: {
      enabled: true,
      fields: ['component', 'issue', 'suggestion']
    }
  },
  
  // 反馈小部件
  widget: {
    enabled: true,
    position: 'bottom-right',
    theme: 'auto',
    showScreenshot: true,
    showDeviceInfo: true
  }
};

// 健康检查配置
export const HEALTH_CONFIG = {
  // 检查间隔
  intervals: {
    api: 60000,        // 1 minute
    database: 300000,  // 5 minutes
    cache: 120000,     // 2 minutes
    external: 600000   // 10 minutes
  },
  
  // 检查端点
  endpoints: {
    api: ['/api/health', '/api/status'],
    database: ['/api/db/health'],
    cache: ['/api/cache/health'],
    external: []
  },
  
  // 超时配置
  timeouts: {
    api: 5000,      // 5 seconds
    database: 10000, // 10 seconds
    cache: 3000,    // 3 seconds
    external: 15000 // 15 seconds
  },
  
  // 重试配置
  retry: {
    attempts: 3,
    delay: 1000,
    backoff: 2
  }
};

// 导出所有配置
export default {
  MONITORING_CONFIG,
  PERFORMANCE_CONFIG,
  BEHAVIOR_CONFIG,
  ERROR_CONFIG,
  ANALYTICS_CONFIG,
  PRIVACY_CONFIG,
  DEVELOPMENT_CONFIG,
  CACHE_CONFIG,
  REALTIME_CONFIG,
  FEEDBACK_CONFIG,
  HEALTH_CONFIG
};