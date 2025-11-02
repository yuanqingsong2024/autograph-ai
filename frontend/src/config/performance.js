/**
 * Performance Configuration
 * 性能配置
 */

// 资源预加载配置
export const PRELOAD_CONFIG = {
  // 关键字体
  fonts: [
    {
      family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
      weight: 'normal',
      style: 'normal'
    }
  ],
  
  // 关键图片
  images: [
    '/logo.svg',
    '/logo-mini.svg'
  ],
  
  // 关键CSS
  styles: [
    '/src/styles/critical.css'
  ],
  
  // 预加载的路由组件
  routes: [
    'Dashboard',
    'Publishing'
  ]
};

// 懒加载配置
export const LAZY_LOAD_CONFIG = {
  // 图片懒加载阈值
  imageThreshold: 0.1,
  rootMargin: '50px 0px',
  
  // 组件懒加载
  components: {
    'AnimationSettings': () => import('@/components/AnimationSettings.vue'),
    'MicroInteractionDemo': () => import('@/components/MicroInteractionDemo.vue'),
    'PageAnimationDemo': () => import('@/components/PageAnimationDemo.vue'),
    'ThemeSwitch': () => import('@/components/ThemeSwitch.vue')
  },
  
  // 工具模块懒加载
  utils: {
    'theme-system': () => import('@/utils/theme-system.js'),
    'micro-interactions': () => import('@/utils/micro-interactions.js'),
    'page-animations': () => import('@/utils/page-animations.js'),
    'responsive': () => import('@/utils/responsive.js')
  }
};

// 代码分割配置
export const CODE_SPLITTING_CONFIG = {
  // 路由级别分割
  routes: {
    chunkName: 'route-[name]',
    priority: 'high'
  },
  
  // 组件级别分割
  components: {
    chunkName: 'component-[name]',
    priority: 'medium'
  },
  
  // 工具库分割
  utils: {
    chunkName: 'utils-[name]',
    priority: 'low'
  },
  
  // 第三方库分割
  vendors: {
    'vue-core': ['vue', 'vue-router', 'pinia'],
    'ui-library': ['element-plus'],
    'charts': ['echarts', 'vue-echarts'],
    'utils-lib': ['@vueuse/core', 'dayjs', 'axios']
  }
};

// 缓存配置
export const CACHE_CONFIG = {
  // 静态资源缓存
  static: {
    images: {
      maxAge: 365 * 24 * 60 * 60, // 1 year
      strategy: 'CacheFirst'
    },
    fonts: {
      maxAge: 365 * 24 * 60 * 60, // 1 year
      strategy: 'CacheFirst'
    },
    css: {
      maxAge: 30 * 24 * 60 * 60, // 30 days
      strategy: 'StaleWhileRevalidate'
    },
    js: {
      maxAge: 30 * 24 * 60 * 60, // 30 days
      strategy: 'StaleWhileRevalidate'
    }
  },
  
  // API 缓存
  api: {
    default: {
      maxAge: 5 * 60, // 5 minutes
      strategy: 'NetworkFirst'
    },
    static: {
      maxAge: 60 * 60, // 1 hour
      strategy: 'CacheFirst'
    }
  }
};

// 性能监控配置
export const MONITORING_CONFIG = {
  // Core Web Vitals 阈值
  thresholds: {
    lcp: 2500, // Largest Contentful Paint (ms)
    fid: 100,  // First Input Delay (ms)
    cls: 0.1   // Cumulative Layout Shift
  },
  
  // 自定义指标
  customMetrics: {
    routeChangeTime: 1000, // 路由切换时间 (ms)
    componentLoadTime: 500, // 组件加载时间 (ms)
    apiResponseTime: 2000   // API 响应时间 (ms)
  },
  
  // 采样率
  sampleRate: 0, // 暂时禁用性能报告
  
  // 报告端点
  reportEndpoint: null // 禁用后端报告
};

// 优化策略配置
export const OPTIMIZATION_CONFIG = {
  // 图片优化
  images: {
    formats: ['webp', 'avif', 'jpg'],
    sizes: [320, 640, 960, 1280, 1920],
    quality: 80,
    lazyLoad: true
  },
  
  // 字体优化
  fonts: {
    preload: true,
    display: 'swap',
    subset: 'unicode-range'
  },
  
  // CSS 优化
  css: {
    critical: true,
    minify: true,
    purge: true,
    inlineThreshold: 4096
  },
  
  // JavaScript 优化
  js: {
    minify: true,
    treeshake: true,
    splitChunks: true,
    modulePreload: true
  },
  
  // 网络优化
  network: {
    http2Push: true,
    compression: ['gzip', 'brotli'],
    cdn: process.env.NODE_ENV === 'production'
  }
};

// 渐进式加载配置
export const PROGRESSIVE_LOADING_CONFIG = {
  // 首屏优先级
  critical: {
    components: ['Navbar', 'Sidebar', 'MainContent'],
    styles: ['critical.css'],
    scripts: ['app.js']
  },
  
  // 次要优先级
  important: {
    components: ['Dashboard', 'Publishing'],
    styles: ['main.css'],
    scripts: ['vendor.js']
  },
  
  // 延迟加载
  deferred: {
    components: ['Settings', 'Messages'],
    styles: ['animations.css', 'themes.css'],
    scripts: ['analytics.js', 'tracking.js']
  }
};

// 错误处理配置
export const ERROR_HANDLING_CONFIG = {
  // 资源加载失败重试
  retry: {
    maxAttempts: 3,
    delay: 1000,
    backoff: 2
  },
  
  // 降级策略
  fallback: {
    images: '/placeholder.svg',
    fonts: 'system-ui, sans-serif',
    components: 'ErrorBoundary'
  },
  
  // 错误报告
  reporting: {
    enabled: process.env.NODE_ENV === 'production',
    endpoint: '/api/errors/report',
    sampleRate: 1.0
  }
};

// 导出所有配置
export default {
  PRELOAD_CONFIG,
  LAZY_LOAD_CONFIG,
  CODE_SPLITTING_CONFIG,
  CACHE_CONFIG,
  MONITORING_CONFIG,
  OPTIMIZATION_CONFIG,
  PROGRESSIVE_LOADING_CONFIG,
  ERROR_HANDLING_CONFIG
};