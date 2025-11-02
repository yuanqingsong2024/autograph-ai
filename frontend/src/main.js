// 立即执行的扩展错误抑制器 - 必须在最前面
import './utils/immediateExtensionErrorSuppressor'
import './utils/serviceErrorSuppressor'

// 性能优化初始化 - 尽早执行
import { initPerformanceOptimization } from './utils/performance-init'

import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { createPinia } from 'pinia'
import './utils/nullCheckPatch'
import './utils/chromeExtensionHandler'
import './utils/extensionErrorHandler'

// Element Plus
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'

// 关键CSS - 首屏渲染必需
import './styles/critical.css'

// 自定义样式 - 延迟加载非关键样式
const loadNonCriticalStyles = () => {
  import('./styles/design-system.css')  // 设计系统基础
  import('./styles/publishing-design-system.css')  // 发布页面专用样式
  import('./styles/page-header-compact.css')  // 紧凑型页面头部样式
  import('./styles/page-header-responsive.css')  // 页面头部响应式样式
  import('./styles/card-header-compact.css')  // 统一紧凑卡片头部样式
  import('./styles/index.css')
  import('./styles/common.css')
}

// 延迟加载非关键样式
if (document.readyState === 'complete') {
  loadNonCriticalStyles()
} else {
  window.addEventListener('load', loadNonCriticalStyles)
}

// 进度条
import NProgress from 'nprogress'
import 'nprogress/nprogress.css'

// 配置进度条
NProgress.configure({ 
  showSpinner: false,
  minimum: 0.2,
  speed: 500
})

const app = createApp(App)

// 注册Element Plus图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

// 使用插件
app.use(createPinia())
app.use(router)
app.use(ElementPlus, {
  size: 'default',
  zIndex: 3000,
  message: {
    offset: 60
  }
})

// 错误处理
app.config.errorHandler = (err, vm, info) => {
  if (process.env.NODE_ENV === 'development') {
    // 安全地处理错误对象，避免对象转换错误
    const errorMessage = err instanceof Error ? err.message : String(err);
    const errorStack = err instanceof Error ? err.stack : '';
    
    console.error('Vue Error:', errorMessage);
    if (errorStack) {
      console.error('Stack:', errorStack);
    }
    console.error('Component:', vm ? vm.$options.name || 'Unknown' : 'Unknown');
    console.error('Info:', String(info));
  }
}

// 挂载应用
app.mount('#app')

// 在应用挂载后初始化认证状态
import { useAuthStore } from './stores/auth'
const authStore = useAuthStore()
authStore.initAuth()

// 初始化设计系统
import { globalThemeConfig } from './config/theme'
import { globalResponsiveManager } from './utils/responsive'
import { globalAnimationConfig } from './config/animation'
import { globalGridSystem } from './config/grid-system'
import { DesignTokens, generateCSSVariables, applyCSSVariables } from './config/design-tokens'

// 应用设计令牌到CSS变量
const cssVariables = generateCSSVariables(DesignTokens)
applyCSSVariables(cssVariables)

// 初始化主题系统
globalThemeConfig.init()

// 初始化响应式系统
globalResponsiveManager.init()

// 初始化动画系统
globalAnimationConfig.updateGlobalAnimationState()

// 初始化网格系统
globalGridSystem.init()

// 初始化性能优化 - 在所有基础系统初始化后
setTimeout(() => {
  initPerformanceOptimization().catch(error => {
    console.warn('Performance optimization initialization failed:', error)
  })
}, 100)