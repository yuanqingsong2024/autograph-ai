# 前端模块文档

## 概述

Autograph.ai 前端采用 Vue.js 3 + Element Plus 构建，遵循组件化、模块化的设计原则。本文档详细描述前端各个模块的职责、接口和使用方法。

## 目录结构

```
frontend/src/
├── api/                    # API 接口层
├── components/            # 通用组件
├── config/                # 配置文件
├── layout/                # 布局组件
├── router/                # 路由配置
├── stores/                # 状态管理
├── styles/                # 样式文件
├── utils/                 # 工具函数
├── views/                 # 页面组件
├── App.vue                # 根组件
└── main.js                # 入口文件
```

## 1. 页面组件 (Views)

### 1.1 Dashboard.vue - 仪表盘

**职责**
- 展示系统整体数据统计
- 提供快速操作入口
- 显示最近活动和趋势图表

**主要功能**
- 数据统计卡片（采集数量、生成数量、发布数量）
- 趋势图表（使用 ECharts）
- 快速操作按钮
- 最近活动列表

**使用示例**
```vue
<template>
  <div class="dashboard">
    <!-- 统计卡片 -->
    <el-row :gutter="20">
      <el-col :span="8">
        <StatCard title="数据采集" :value="stats.collected" icon="Collection" />
      </el-col>
    </el-row>
    
    <!-- 趋势图表 -->
    <el-card>
      <v-chart :option="chartOption" />
    </el-card>
  </div>
</template>
```

**依赖**
- Element Plus (el-row, el-col, el-card)
- ECharts (v-chart)
- API: `/api/statistics/user`


### 1.2 DataCollection.vue - 数据采集

**职责**
- 提供多平台数据采集界面
- 配置采集参数（关键词、平台、数量）
- 展示采集结果列表

**主要功能**
- 平台选择器（微博、知乎、百度等）
- 关键词输入（支持多个关键词）
- 采集参数配置
- 采集结果展示和管理

**使用示例**
```vue
<template>
  <div class="data-collection">
    <!-- 采集表单 -->
    <el-form :model="form" label-width="120px">
      <el-form-item label="选择平台">
        <el-checkbox-group v-model="form.platforms">
          <el-checkbox label="weibo">微博</el-checkbox>
          <el-checkbox label="zhihu">知乎</el-checkbox>
        </el-checkbox-group>
      </el-form-item>
      
      <el-form-item label="关键词">
        <el-input v-model="form.keywords" placeholder="多个关键词用逗号分隔" />
      </el-form-item>
      
      <el-form-item>
        <el-button type="primary" @click="startCollection">开始采集</el-button>
      </el-form-item>
    </el-form>
    
    <!-- 结果列表 -->
    <el-table :data="collectionResults">
      <el-table-column prop="title" label="标题" />
      <el-table-column prop="platform" label="平台" />
    </el-table>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { collectData } from '@/api'

const form = ref({
  platforms: [],
  keywords: '',
  maxCount: 20
})

const startCollection = async () => {
  const result = await collectData(form.value)
  // 处理结果
}
</script>
```

**依赖**
- Element Plus (el-form, el-table, el-checkbox-group)
- API: `/api/data-collection/collect`, `/api/data-collection/list`

### 1.3 AIGeneration.vue - AI 内容生成

**职责**
- 配置 AI 生成参数
- 调用 AI 模型生成内容
- 展示和编辑生成结果

**主要功能**
- 数据源选择
- 内容类型选择（文章、动态、标题等）
- 写作风格选择（专业、随意、创意等）
- 在线编辑器
- 生成历史记录

**使用示例**
```vue
<template>
  <div class="ai-generation">
    <!-- 生成配置 -->
    <el-form :model="genForm">
      <el-form-item label="内容类型">
        <el-select v-model="genForm.contentType">
          <el-option label="文章" value="article" />
          <el-option label="动态" value="post" />
        </el-select>
      </el-form-item>
      
      <el-form-item label="写作风格">
        <el-select v-model="genForm.style">
          <el-option label="专业正式" value="professional" />
          <el-option label="轻松随意" value="casual" />
        </el-select>
      </el-form-item>
      
      <el-button type="primary" @click="generateContent">生成内容</el-button>
    </el-form>
    
    <!-- 生成结果 -->
    <el-card v-if="generatedContent">
      <el-input type="textarea" v-model="generatedContent.content" :rows="10" />
    </el-card>
  </div>
</template>
```

**依赖**
- Element Plus (el-form, el-select, el-input)
- API: `/api/ai-generation/generate`, `/api/ai-generation/list`

### 1.4 Publishing.vue - 内容发布

**职责**
- 选择要发布的内容
- 配置发布平台和参数
- 跟踪发布状态

**主要功能**
- 内容选择器
- 多平台选择（支持批量发布）
- 发布参数配置
- 发布历史记录
- 状态追踪

**使用示例**
```vue
<template>
  <div class="publishing">
    <!-- 发布表单 -->
    <el-form :model="publishForm">
      <el-form-item label="选择内容">
        <el-select v-model="publishForm.contentId">
          <el-option v-for="item in contentList" :key="item.id" 
                     :label="item.title" :value="item.id" />
        </el-select>
      </el-form-item>
      
      <el-form-item label="发布平台">
        <el-checkbox-group v-model="publishForm.platforms">
          <el-checkbox label="weibo">微博</el-checkbox>
          <el-checkbox label="wechat">微信公众号</el-checkbox>
        </el-checkbox-group>
      </el-form-item>
      
      <el-button type="primary" @click="publishContent">发布</el-button>
    </el-form>
    
    <!-- 发布记录 -->
    <el-table :data="publishRecords">
      <el-table-column prop="title" label="标题" />
      <el-table-column prop="platform" label="平台" />
      <el-table-column prop="status" label="状态">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>
```

**依赖**
- Element Plus (el-form, el-select, el-table, el-tag)
- API: `/api/publishing/publish`, `/api/publishing/batch-publish`

### 1.5 Settings.vue - 系统设置

**职责**
- 管理系统配置
- 配置 AI API 密钥
- 配置发布平台凭据

**主要功能**
- AI 配置标签页
- 平台配置标签页
- 系统配置标签页
- 配置测试功能
- 数据备份恢复

**使用示例**
```vue
<template>
  <div class="settings">
    <el-tabs v-model="activeTab">
      <!-- AI 配置 -->
      <el-tab-pane label="AI 配置" name="ai">
        <el-form :model="aiConfig">
          <el-form-item label="OpenAI API Key">
            <el-input v-model="aiConfig.openaiKey" type="password" />
          </el-form-item>
          <el-button @click="testAIConfig">测试连接</el-button>
          <el-button type="primary" @click="saveAIConfig">保存</el-button>
        </el-form>
      </el-tab-pane>
      
      <!-- 平台配置 -->
      <el-tab-pane label="平台配置" name="platform">
        <!-- 平台配置表单 -->
      </el-tab-pane>
    </el-tabs>
  </div>
</template>
```

**依赖**
- Element Plus (el-tabs, el-form, el-input)
- API: `/api/configs`, `/api/configs/test/{type}`


### 1.6 Login.vue - 登录页

**职责**
- 用户登录认证
- OAuth 第三方登录
- 登录状态管理

**主要功能**
- 用户名密码登录
- Google OAuth 登录
- 记住我功能
- 登录动画效果

**使用示例**
```vue
<template>
  <div class="login-page">
    <el-form :model="loginForm" @submit.prevent="handleLogin">
      <el-form-item>
        <el-input v-model="loginForm.username" placeholder="用户名" />
      </el-form-item>
      <el-form-item>
        <el-input v-model="loginForm.password" type="password" placeholder="密码" />
      </el-form-item>
      <el-form-item>
        <el-checkbox v-model="loginForm.remember">记住我</el-checkbox>
      </el-form-item>
      <el-button type="primary" native-type="submit">登录</el-button>
    </el-form>
    
    <!-- OAuth 登录 -->
    <OAuthLogin />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import OAuthLogin from '@/layout/components/OAuthLogin.vue'

const router = useRouter()
const userStore = useUserStore()

const handleLogin = async () => {
  await userStore.login(loginForm.value)
  router.push('/dashboard')
}
</script>
```

**依赖**
- Element Plus (el-form, el-input, el-button)
- Pinia Store (useUserStore)
- API: `/api/auth/login`

### 1.7 Messages.vue - 消息中心

**职责**
- 展示系统通知
- 管理消息状态
- 消息分类和过滤

**主要功能**
- 通知列表展示
- 消息分类（系统、任务、错误）
- 已读/未读状态管理
- 消息详情查看

**使用示例**
```vue
<template>
  <div class="messages">
    <el-tabs v-model="activeType">
      <el-tab-pane label="全部" name="all" />
      <el-tab-pane label="系统" name="system" />
      <el-tab-pane label="任务" name="task" />
    </el-tabs>
    
    <el-list>
      <el-list-item v-for="msg in messages" :key="msg.id">
        <div :class="{ 'unread': !msg.is_read }">
          <h4>{{ msg.title }}</h4>
          <p>{{ msg.content }}</p>
          <el-button size="small" @click="markAsRead(msg.id)">标记已读</el-button>
        </div>
      </el-list-item>
    </el-list>
  </div>
</template>
```

**依赖**
- Element Plus (el-tabs, el-list)
- API: `/api/notifications`, `/api/notifications/{id}/read`

## 2. 通用组件 (Components)

### 2.1 ThemeSwitch.vue - 主题切换

**职责**
- 切换亮色/暗色主题
- 主题配置持久化
- 平滑过渡动画

**接口**
```typescript
interface Props {
  size?: 'small' | 'default' | 'large'
}

interface Emits {
  (e: 'change', theme: 'light' | 'dark'): void
}
```

**使用示例**
```vue
<template>
  <ThemeSwitch @change="handleThemeChange" />
</template>

<script setup>
import ThemeSwitch from '@/components/ThemeSwitch.vue'

const handleThemeChange = (theme) => {
  console.log('Theme changed to:', theme)
}
</script>
```

**实现原理**
- 使用 CSS 变量切换主题
- localStorage 持久化主题配置
- 监听系统主题变化

### 2.2 ErrorBoundary.vue - 错误边界

**职责**
- 捕获组件错误
- 展示错误信息
- 错误上报

**使用示例**
```vue
<template>
  <ErrorBoundary @error="handleError">
    <YourComponent />
  </ErrorBoundary>
</template>

<script setup>
import ErrorBoundary from '@/components/ErrorBoundary.vue'

const handleError = (error, instance, info) => {
  console.error('Component error:', error)
  // 上报错误
}
</script>
```

**功能特性**
- 错误捕获和展示
- 错误恢复机制
- 错误日志记录
- 友好的错误提示

### 2.3 MonitoringDashboard.vue - 监控面板

**职责**
- 展示性能指标
- 显示错误日志
- 用户行为分析

**使用示例**
```vue
<template>
  <MonitoringDashboard 
    :show-performance="true"
    :show-errors="true"
    :show-analytics="true"
  />
</template>
```

**展示内容**
- 页面加载时间
- API 响应时间
- 错误率统计
- 用户行为追踪

## 3. 状态管理 (Stores)

### 3.1 user.js - 用户状态

**职责**
- 管理用户登录状态
- 存储用户信息
- Token 管理

**状态结构**
```javascript
{
  token: String,           // JWT Token
  userInfo: {              // 用户信息
    id: Number,
    username: String,
    email: String,
    avatar: String,
    role: String,
    permissions: Array
  },
  loginTime: String,       // 登录时间
  lastActiveTime: Number   // 最后活跃时间
}
```

**使用示例**
```javascript
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

// 登录
await userStore.login({ username, password })

// 登出
await userStore.logout()

// 获取用户信息
const userInfo = userStore.userInfo

// 检查权限
const hasPermission = userStore.hasPermission('admin')
```

**主要方法**
- `login(credentials)` - 用户登录
- `logout()` - 用户登出
- `updateUserInfo(info)` - 更新用户信息
- `hasPermission(permission)` - 权限检查
- `checkUserStatusSync()` - 同步检查用户状态
- `initializeUser()` - 初始化用户状态


### 3.2 app.js - 应用状态

**职责**
- 管理全局应用状态
- 控制加载状态
- 主题管理
- 通知管理

**状态结构**
```javascript
{
  loading: Boolean,        // 全局加载状态
  theme: String,           // 主题模式 ('light' | 'dark')
  sidebarCollapsed: Boolean, // 侧边栏折叠状态
  notifications: Array     // 通知列表
}
```

**使用示例**
```javascript
import { useAppStore } from '@/stores/app'

const appStore = useAppStore()

// 显示/隐藏加载状态
appStore.setLoading(true)
appStore.setLoading(false)

// 切换主题
appStore.toggleTheme()

// 切换侧边栏
appStore.toggleSidebar()

// 添加通知
appStore.addNotification({
  type: 'success',
  message: '操作成功'
})
```

**主要方法**
- `setLoading(loading)` - 设置加载状态
- `toggleTheme()` - 切换主题
- `toggleSidebar()` - 切换侧边栏
- `addNotification(notification)` - 添加通知
- `removeNotification(id)` - 移除通知

### 3.3 auth.js - 认证状态

**职责**
- OAuth 认证流程管理
- 第三方登录状态
- 认证回调处理

**使用示例**
```javascript
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()

// 初始化 OAuth
authStore.initOAuth('google')

// 处理 OAuth 回调
await authStore.handleOAuthCallback(code)

// 检查 OAuth 状态
const isOAuthReady = authStore.isOAuthReady
```

## 4. 工具模块 (Utils)

### 4.1 API 客户端 (api/index.js)

**职责**
- 封装 HTTP 请求
- 统一错误处理
- Token 管理

**使用示例**
```javascript
import api from '@/api'

// GET 请求
const data = await api.get('/api/data-collection/list')

// POST 请求
const result = await api.post('/api/ai-generation/generate', {
  title: 'Test',
  contentType: 'article'
})

// 带自定义配置
const response = await api.post('/api/publishing/publish', data, {
  timeout: 120000  // 120 秒超时
})
```

**拦截器功能**
- 请求拦截：添加 Token、显示 Loading
- 响应拦截：错误处理、Token 过期处理
- 自动重试机制
- 请求取消

**配置**
```javascript
// 默认实例（30 秒超时）
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 30000
})

// AI 专用实例（120 秒超时）
const aiApi = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 120000
})
```

### 4.2 主题系统 (theme-system.js)

**职责**
- 主题切换逻辑
- CSS 变量管理
- 主题持久化

**使用示例**
```javascript
import { ThemeSystem } from '@/utils/theme-system'

const themeSystem = new ThemeSystem()

// 切换主题
themeSystem.toggleTheme()

// 设置主题
themeSystem.setTheme('dark')

// 获取当前主题
const currentTheme = themeSystem.getCurrentTheme()

// 监听系统主题变化
themeSystem.watchSystemTheme()
```

**功能特性**
- 自动检测系统主题
- 平滑过渡动画
- localStorage 持久化
- CSS 变量动态更新

### 4.3 性能优化器 (performance-optimizer.js)

**职责**
- 代码分割
- 懒加载
- 资源预加载
- 缓存策略

**使用示例**
```javascript
import { PerformanceOptimizer } from '@/utils/performance-optimizer'

const optimizer = new PerformanceOptimizer()

// 预加载资源
optimizer.preloadResource('/api/data')

// 懒加载组件
const LazyComponent = optimizer.lazyLoadComponent(() => 
  import('@/components/HeavyComponent.vue')
)

// 图片懒加载
optimizer.lazyLoadImages('.lazy-image')
```

**优化策略**
- 路由懒加载
- 组件按需加载
- 图片懒加载
- 资源预加载
- 代码分割

### 4.4 错误追踪器 (error-tracker.js)

**职责**
- 错误捕获
- 错误上报
- 错误日志

**使用示例**
```javascript
import { ErrorTracker } from '@/utils/error-tracker'

const errorTracker = new ErrorTracker()

// 捕获错误
try {
  // 代码
} catch (error) {
  errorTracker.captureError(error, {
    context: 'DataCollection',
    action: 'fetchData'
  })
}

// 捕获 API 错误
errorTracker.captureApiError(error, {
  url: '/api/data',
  method: 'GET'
})
```

**功能特性**
- 自动错误捕获
- 错误分类和过滤
- 错误上报到后端
- 错误恢复建议

### 4.5 监控系统 (monitoring-system.js)

**职责**
- 性能监控
- 用户行为追踪
- API 调用统计

**使用示例**
```javascript
import { MonitoringSystem } from '@/utils/monitoring-system'

const monitor = new MonitoringSystem()

// 监控页面加载
monitor.trackPageLoad()

// 监控 API 调用
monitor.trackApiCall('/api/data', 250)

// 监控用户行为
monitor.trackUserAction('click', 'generate-button')

// 获取性能指标
const metrics = monitor.getMetrics()
```

**监控指标**
- 页面加载时间
- API 响应时间
- 组件渲染时间
- 用户交互延迟
- 错误率统计

### 4.6 缓存管理器 (cache-manager.js)

**职责**
- LocalStorage 管理
- SessionStorage 管理
- 缓存过期策略

**使用示例**
```javascript
import { CacheManager } from '@/utils/cache-manager'

const cache = new CacheManager()

// 设置缓存
cache.set('user-data', userData, { ttl: 3600 })

// 获取缓存
const data = cache.get('user-data')

// 删除缓存
cache.remove('user-data')

// 清空缓存
cache.clear()

// 按用户隔离缓存
cache.setUserData(userId, 'preferences', preferences)
const userPrefs = cache.getUserData(userId, 'preferences')
```

**功能特性**
- TTL 过期机制
- 按用户隔离存储
- 自动清理过期缓存
- 容量管理

## 5. 路由管理 (Router)

### 5.1 路由配置

**职责**
- 定义应用路由
- 路由守卫
- 权限控制

**路由结构**
```javascript
const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { requiresAuth: true, title: '仪表盘' }
      },
      {
        path: 'data-collection',
        name: 'DataCollection',
        component: () => import('@/views/DataCollection.vue'),
        meta: { requiresAuth: true, title: '数据采集' }
      }
    ]
  }
]
```

### 5.2 路由守卫

**全局前置守卫**
```javascript
router.beforeEach(async (to, from, next) => {
  // 设置页面标题
  document.title = to.meta.title || 'Autograph.ai'
  
  // 检查认证
  if (to.meta.requiresAuth !== false) {
    const userStore = useUserStore()
    
    if (!userStore.checkUserStatusSync()) {
      await userStore.initializeUser()
      
      if (!userStore.token) {
        next({ path: '/login', query: { redirect: to.fullPath } })
        return
      }
    }
  }
  
  next()
})
```

**全局后置守卫**
```javascript
router.afterEach((to, from) => {
  // 页面加载完成
  NProgress.done()
  
  // 记录页面访问
  trackPageView(to.path)
})
```

## 6. 布局组件 (Layout)

### 6.1 Layout.vue - 主布局

**职责**
- 应用主布局结构
- 导航栏和侧边栏
- 内容区域

**结构**
```vue
<template>
  <el-container class="layout">
    <el-header>
      <Navbar />
    </el-header>
    <el-container>
      <el-aside v-if="!isMobile">
        <Sidebar />
      </el-aside>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>
```

### 6.2 Navbar.vue - 导航栏

**职责**
- 顶部导航
- 用户菜单
- 主题切换

**功能**
- Logo 和标题
- 用户头像和下拉菜单
- 主题切换按钮
- 消息通知

### 6.3 OAuthLogin.vue - OAuth 登录

**职责**
- 第三方登录按钮
- OAuth 授权流程

**使用示例**
```vue
<template>
  <OAuthLogin 
    provider="google"
    @success="handleOAuthSuccess"
    @error="handleOAuthError"
  />
</template>
```

## 7. 模块依赖关系

```mermaid
graph TD
    A[Views 页面组件] --> B[Components 通用组件]
    A --> C[Stores 状态管理]
    A --> D[API 客户端]
    A --> E[Utils 工具函数]
    
    B --> C
    B --> E
    
    C --> D
    C --> F[LocalStorage]
    
    D --> G[Axios]
    D --> H[拦截器]
    
    E --> I[主题系统]
    E --> J[性能优化]
    E --> K[错误追踪]
    E --> L[监控系统]
    
    M[Router 路由] --> A
    M --> C
    
    N[Layout 布局] --> A
    N --> B
```

## 8. 最佳实践

### 8.1 组件开发

- 使用 Composition API
- 单一职责原则
- Props 类型验证
- Emits 事件声明
- 适当的组件拆分

### 8.2 状态管理

- 按功能模块划分 Store
- 使用 actions 处理异步操作
- 避免直接修改 state
- 合理使用 getters

### 8.3 API 调用

- 统一使用 API 客户端
- 错误处理
- Loading 状态管理
- 请求取消

### 8.4 性能优化

- 路由懒加载
- 组件按需加载
- 图片懒加载
- 合理使用缓存
- 避免不必要的重渲染

## 9. 总结

前端模块采用清晰的分层架构，各模块职责明确，易于维护和扩展。通过合理的组件化、状态管理和工具函数封装，实现了高效的开发体验和良好的用户体验。
