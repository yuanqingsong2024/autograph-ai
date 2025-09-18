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
  
  console.log('路由守卫执行:', {
    to: to.path,
    from: from.path,
    requiresAuth: to.meta.requiresAuth
  })
  
  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - Autograph.ai`
  } else {
    document.title = 'Autograph.ai - 智能内容生成与发布系统'
  }
  
  // 检查是否需要认证
  if (to.meta.requiresAuth !== false) {
    const userStore = useUserStore()
    
    console.log('检查登录状态:', {
      isLoggedIn: userStore.isLoggedIn,
      token: userStore.token,
      userInfo: userStore.userInfo
    })
    
    // 先进行同步检查
    const syncLoginStatus = userStore.checkUserStatusSync()
    console.log('同步登录状态检查结果:', syncLoginStatus)
    
    if (!syncLoginStatus) {
      console.log('同步检查失败，尝试异步恢复状态...')
      // 如果同步检查失败，尝试异步恢复
      try {
        const result = await userStore.initializeUser()
        console.log('异步初始化结果:', result)
        
        // 再次检查同步状态
        const finalStatus = userStore.checkUserStatusSync()
        console.log('最终登录状态:', finalStatus)
        
        if (!finalStatus) {
          console.log('用户确实未登录，重定向到登录页')
          next({
            path: '/login',
            query: { redirect: to.fullPath }
          })
          return
        }
      } catch (error) {
        console.error('异步初始化失败:', error)
        next({
          path: '/login',
          query: { redirect: to.fullPath }
        })
        return
      }
    }
    
    console.log('用户已登录，允许访问')
  }
  
  // 如果已登录用户访问登录页，重定向到首页
  if (to.path === '/login') {
    const userStore = useUserStore()
    if (userStore.checkUserStatusSync()) {
      console.log('已登录用户访问登录页，重定向到首页')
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