import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { createPinia } from 'pinia'
import './utils/nullCheckPatch'
import './utils/chromeExtensionHandler'

// Element Plus
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'

// 自定义样式
import './styles/index.css'
import './styles/common.css'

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