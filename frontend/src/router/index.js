import { createRouter, createWebHistory } from 'vue-router'
import NProgress from 'nprogress'
import { useUserStore } from '@/stores/user'

// 路由组件
const Layout = () => import('@/layout/Layout.vue')
const Dashboard = () => import('@/views/Dashboard.vue')
const DataCollection = () => import('@/views/DataCollection.vue')
const AIGeneration = () => import('@/views/AIGeneration.vue')
const Publishing = () => import('@/views/Publishing.vue')
const Settings = () => import('@/views/Settings.vue')
const Login = () => import('@/views/Login.vue')
const Help = () => import('@/views/Help.vue')
const AuthSuccess = () => import('@/views/AuthSuccess.vue')

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: Login,
    meta: {
      title: '登录',
      requiresAuth: false,
      hideInMenu: true
    }
  },
  {
    path: '/auth/success',
    name: 'AuthSuccess',
    component: AuthSuccess,
    meta: {
      title: '登录成功',
      requiresAuth: false,
      hideInMenu: true
    }
  },
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    meta: {
      requiresAuth: true
    },
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: Dashboard,
        meta: {
          title: '仪表盘',
          icon: 'DataBoard',
          affix: true
        }
      },
      {
        path: 'data-collection',
        name: 'DataCollection',
        component: DataCollection,
        meta: {
          title: '数据采集',
          icon: 'Collection'
        }
      },
      {
        path: 'ai-generation',
        name: 'AIGeneration',
        component: AIGeneration,
        meta: {
          title: 'AI生成',
          icon: 'MagicStick'
        }
      },
      {
        path: 'publishing',
        name: 'Publishing',
        component: Publishing,
        meta: {
          title: '内容发布',
          icon: 'Promotion'
        }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: Settings,
        meta: {
          title: '系统设置',
          icon: 'Setting'
        }
      },
      {
        path: 'help',
        name: 'Help',
        component: Help,
        meta: {
          title: '帮助支持',
          icon: 'QuestionFilled'
        }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/Login.vue'),
    meta: {
      title: '页面不存在',
      hideInMenu: true
    }
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    } else {
      return { top: 0 }
    }
  }
})

// 路由守卫
router.beforeEach(async (to, from, next) => {
  // 开始进度条
  NProgress.start()
  
  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - Autograph.ai`
  } else {
    document.title = 'Autograph.ai - 智能内容生成与发布系统'
  }
  
  // 检查是否需要认证
  if (to.meta.requiresAuth !== false) {
    const userStore = useUserStore()
    
    // 检查用户是否已登录
    if (!userStore.isLoggedIn) {
      // 尝试从本地存储恢复用户状态
      await userStore.checkUserStatus()
      
      if (!userStore.isLoggedIn) {
        // 未登录，重定向到登录页
        next({
          path: '/login',
          query: { redirect: to.fullPath }
        })
        return
      }
    }
  }
  
  // 如果已登录用户访问登录页，重定向到首页
  if (to.path === '/login') {
    const userStore = useUserStore()
    if (userStore.isLoggedIn) {
      next({ path: '/' })
      return
    }
  }
  
  next()
})

router.afterEach(() => {
  // 结束进度条
  NProgress.done()
})

export default router