<template>
  <div class="navbar">
    <!-- 左侧区域 -->
    <div class="navbar-left">
      <!-- 折叠按钮 -->
      <div class="hamburger-container" @click="toggleSidebar" style="-webkit-app-region: no-drag;">
        <el-icon class="hamburger" :class="{ 'is-active': appStore.sidebar.opened }">
          <Fold v-if="appStore.sidebar.opened" />
          <Expand v-else />
        </el-icon>
      </div>
      
      <!-- 面包屑导航 -->
      <el-breadcrumb class="breadcrumb" separator="/">
        <el-breadcrumb-item 
          v-for="item in breadcrumbList" 
          :key="item.path"
          :to="item.path"
        >
          {{ item.title }}
        </el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    
    <!-- 右侧区域 -->
    <div class="navbar-right">
      <!-- 搜索框 -->
      <div class="search-container" style="-webkit-app-region: no-drag;">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索功能..."
          prefix-icon="Search"
          size="small"
          style="min-width: 200px; max-width: 300px; flex: 1;"
          @keyup.enter="handleSearch"
          clearable
        />
      </div>
      

      
      <!-- 通知 -->
      <el-dropdown class="notification-dropdown" trigger="click" style="-webkit-app-region: no-drag;">
        <div class="notification-container">
          <el-badge :value="notificationCount" :hidden="notificationCount === 0">
            <el-icon class="notification-icon">
              <Bell />
            </el-icon>
          </el-badge>
        </div>
        <template #dropdown>
          <el-dropdown-menu class="notification-menu">
            <div class="notification-header">
              <span>通知消息</span>
              <el-button 
                type="text" 
                size="small" 
                @click="clearAllNotifications"
              >
                清空
              </el-button>
            </div>
            <el-scrollbar max-height="300px">
              <div v-if="notifications.length === 0" class="no-notifications">
                暂无通知
              </div>
              <div 
                v-for="notification in notifications" 
                :key="notification.id"
                class="notification-item"
                @click="handleNotificationClick(notification)"
              >
                <div class="notification-content">
                  <div class="notification-title">{{ notification.title }}</div>
                  <div class="notification-message">{{ notification.message }}</div>
                  <div class="notification-time">{{ formatRelativeTime(notification.time) }}</div>
                </div>
                <el-button 
                  type="text" 
                  size="small" 
                  @click.stop="removeNotification(notification.id)"
                >
                  <el-icon><Close /></el-icon>
                </el-button>
              </div>
            </el-scrollbar>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
      
      <!-- 主题切换 -->
      <el-tooltip content="切换主题" placement="bottom">
        <div class="theme-switch" @click="toggleTheme" style="-webkit-app-region: no-drag;">
          <el-icon>
            <Sunny v-if="appStore.isDark" />
            <Moon v-else />
          </el-icon>
        </div>
      </el-tooltip>
      
      <!-- 全屏切换 -->
      <el-tooltip content="全屏" placement="bottom">
        <div class="fullscreen-toggle" @click="toggleFullscreen" style="-webkit-app-region: no-drag;">
          <el-icon>
            <FullScreen v-if="!isFullscreen" />
            <Aim v-else />
          </el-icon>
        </div>
      </el-tooltip>
      
      <!-- 用户菜单 -->
      <el-dropdown class="user-dropdown" trigger="click" style="-webkit-app-region: no-drag;">
        <div class="user-container">
          <el-avatar 
            :src="userStore.userInfo.avatar" 
            :size="32"
            class="user-avatar"
          >
            <el-icon><User /></el-icon>
          </el-avatar>
          <span class="username">{{ userStore.userInfo.username || '用户' }}</span>
          <el-icon class="dropdown-icon"><ArrowDown /></el-icon>
        </div>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item @click="goToProfile">
              <el-icon><User /></el-icon>
              个人资料
            </el-dropdown-item>
            <el-dropdown-item @click="goToSettings">
              <el-icon><Setting /></el-icon>
              系统设置
            </el-dropdown-item>
            <el-dropdown-item divided @click="handleLogout">
              <el-icon><SwitchButton /></el-icon>
              退出登录
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'
import { formatRelativeTime } from '@/utils'
import {
  Fold,
  Expand,
  Search,
  Bell,
  Close,
  Sunny,
  Moon,
  FullScreen,
  Aim,
  User,
  ArrowDown,
  Setting,
  SwitchButton
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const appStore = useAppStore()
const userStore = useUserStore()

// 搜索关键词
const searchKeyword = ref('')

// 全屏状态
const isFullscreen = ref(false)





// 通知数据
const notifications = ref([
  {
    id: 1,
    title: '数据采集完成',
    message: '微博热搜数据采集已完成，共采集到50条数据',
    time: new Date(Date.now() - 5 * 60 * 1000),
    type: 'success'
  },
  {
    id: 2,
    title: 'AI生成任务',
    message: '文章生成任务已完成，请查看生成结果',
    time: new Date(Date.now() - 15 * 60 * 1000),
    type: 'info'
  },
  {
    id: 3,
    title: '发布提醒',
    message: '有3篇文章等待发布，请及时处理',
    time: new Date(Date.now() - 30 * 60 * 1000),
    type: 'warning'
  }
])

// 通知数量
const notificationCount = computed(() => notifications.value.length)

// 面包屑导航
const breadcrumbList = computed(() => {
  const matched = route.matched.filter(item => item.meta && item.meta.title)
  const first = matched[0]
  
  if (!first || first.name !== 'Dashboard') {
    matched.unshift({ path: '/dashboard', meta: { title: '首页' } })
  }
  
  return matched.map(item => ({
    path: item.path,
    title: item.meta.title
  }))
})

// 切换侧边栏
const toggleSidebar = () => {
  appStore.toggleSidebar()
}

// 搜索功能
const handleSearch = () => {
  if (!searchKeyword.value.trim()) return
  
  // 这里可以实现搜索功能
  ElMessage.info(`搜索: ${searchKeyword.value}`)
  searchKeyword.value = ''
}

// 切换主题
const toggleTheme = () => {
  const newTheme = appStore.theme === 'light' ? 'dark' : 'light'
  appStore.setTheme(newTheme)
}

// 切换全屏
const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen()
    isFullscreen.value = true
  } else {
    document.exitFullscreen()
    isFullscreen.value = false
  }
}

// 监听全屏状态变化
const handleFullscreenChange = () => {
  isFullscreen.value = !!document.fullscreenElement
}



// 处理通知点击
const handleNotificationClick = (notification) => {
  // 根据通知类型跳转到相应页面
  switch (notification.type) {
    case 'success':
      router.push('/data-collection/history')
      break
    case 'info':
      router.push('/ai-generation/history')
      break
    case 'warning':
      router.push('/publishing')
      break
  }
  
  // 移除通知
  removeNotification(notification.id)
}

// 移除单个通知
const removeNotification = (id) => {
  const index = notifications.value.findIndex(item => item.id === id)
  if (index > -1) {
    notifications.value.splice(index, 1)
  }
}

// 清空所有通知
const clearAllNotifications = () => {
  notifications.value = []
}



// 跳转到个人资料
const goToProfile = () => {
  router.push('/profile')
}

// 跳转到设置
const goToSettings = () => {
  router.push('/settings')
}

// 退出登录
const handleLogout = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要退出登录吗？',
      '退出确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await userStore.logout()
    router.push('/login')
  } catch {
    // 用户取消
  }
}

// 添加新通知（模拟）
const addNotification = (notification) => {
  notifications.value.unshift({
    id: Date.now(),
    time: new Date(),
    ...notification
  })
}

// 模拟接收通知
const simulateNotifications = () => {
  const mockNotifications = [
    {
      title: '系统更新',
      message: '系统已更新到最新版本',
      type: 'info'
    },
    {
      title: '任务完成',
      message: '批量发布任务已完成',
      type: 'success'
    }
  ]
  
  // 随机添加通知
  setInterval(() => {
    if (Math.random() > 0.8) {
      const notification = mockNotifications[Math.floor(Math.random() * mockNotifications.length)]
      addNotification(notification)
    }
  }, 30000) // 30秒检查一次
}

onMounted(() => {
  document.addEventListener('fullscreenchange', handleFullscreenChange)
  simulateNotifications()
  

})

onUnmounted(() => {
  document.removeEventListener('fullscreenchange', handleFullscreenChange)
})
</script>

<style lang="scss" scoped>
.navbar {
  height: 50px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  background: #f0f2f5;
  box-shadow: 0 1px 2px rgba(0, 21, 41, 0.04);
  border-bottom: 1px solid #e4e7ed;
  -webkit-app-region: drag;
  position: relative;
  z-index: 998; /* 降低z-index，避免遮挡页面内容 */
  
  .dark & {
    background: #111827;
    color: #f9fafb;
    border-bottom-color: #374151;
  }
}

.navbar-left {
  display: flex;
  align-items: center;
  gap: 20px;
}

.hamburger-container {
  cursor: pointer;
  padding: 8px;
  border-radius: 8px;
  transition: all 0.3s ease;
  -webkit-app-region: no-drag;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border: 1px solid rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(5px);
  
  &:hover {
    background: linear-gradient(135deg, rgba(102, 126, 234, 0.2) 0%, rgba(118, 75, 162, 0.2) 100%);
    transform: scale(1.05);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    
    .dark & {
      background: linear-gradient(135deg, rgba(102, 126, 234, 0.3) 0%, rgba(118, 75, 162, 0.3) 100%);
    }
  }
}

.hamburger {
  font-size: 18px;
  color: #5a6169;
  transition: transform 0.3s;
  
  .dark & {
    color: #d1d5db;
  }
  
  &.is-active {
    transform: rotate(180deg);
  }
}

.breadcrumb {
  :deep(.el-breadcrumb__item) {
    .el-breadcrumb__inner {
      color: #97a8be;
      font-weight: normal;
      
      &:hover {
        color: #409eff;
      }
    }
    
    &:last-child {
      .el-breadcrumb__inner {
        color: #303133;
        
        .dark & {
          color: #f9fafb;
        }
      }
    }
  }
}

.navbar-right {
  display: flex;
  align-items: center;
  gap: 15px;
}

.search-container {
  -webkit-app-region: no-drag;
  
  :deep(.el-input) {
    .el-input__wrapper {
      background: #f5f7fa;
      border: 1px solid #e4e7ed;
      
      .dark & {
        background: #374151;
        border-color: #4b5563;
      }
      
      &:hover {
        border-color: #c0c4cc;
      }
      
      &.is-focus {
        border-color: #409eff;
      }
    }
  }
}

.notification-dropdown,
.theme-switch,
.fullscreen-toggle {
  cursor: pointer;
  padding: 8px;
  border-radius: 8px;
  transition: all 0.3s ease;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border: 1px solid rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(5px);
  
  &:hover {
    background: linear-gradient(135deg, rgba(102, 126, 234, 0.2) 0%, rgba(118, 75, 162, 0.2) 100%);
    transform: scale(1.05);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    
    .dark & {
      background: linear-gradient(135deg, rgba(102, 126, 234, 0.3) 0%, rgba(118, 75, 162, 0.3) 100%);
    }
  }
}

.notification-container {
  position: relative;
}

.notification-icon {
  font-size: 18px;
  color: #5a6169;
  
  .dark & {
    color: #d1d5db;
  }
}

.notification-menu {
  width: 350px;
  
  .notification-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 16px;
    border-bottom: 1px solid #ebeef5;
    font-weight: 600;
    
    .dark & {
      border-bottom-color: #4b5563;
    }
  }
  
  .no-notifications {
    padding: 40px 20px;
    text-align: center;
    color: #909399;
  }
  
  .notification-item {
    display: flex;
    align-items: flex-start;
    padding: 12px 16px;
    border-bottom: 1px solid #f5f7fa;
    cursor: pointer;
    transition: background 0.3s;
    
    &:hover {
      background: #f5f7fa;
      
      .dark & {
        background: #374151;
      }
    }
    
    &:last-child {
      border-bottom: none;
    }
    
    .dark & {
      border-bottom-color: #4b5563;
    }
  }
  
  .notification-content {
    flex: 1;
    
    .notification-title {
      font-weight: 600;
      margin-bottom: 4px;
      color: #303133;
      
      .dark & {
        color: #f9fafb;
      }
    }
    
    .notification-message {
      font-size: 13px;
      color: #606266;
      margin-bottom: 4px;
      line-height: 1.4;
      
      .dark & {
        color: #d1d5db;
      }
    }
    
    .notification-time {
      font-size: 12px;
      color: #909399;
      
      .dark & {
        color: #9ca3af;
      }
    }
  }
}

.user-dropdown {
  cursor: pointer;
}

.user-container {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 8px;
  border-radius: 4px;
  transition: background 0.3s;
  
  &:hover {
    background: rgba(0, 0, 0, 0.05);
    
    .dark & {
      background: rgba(255, 255, 255, 0.1);
    }
  }
}

.user-avatar {
  border: 2px solid #e4e7ed;
  
  .dark & {
    border-color: #4b5563;
  }
}

.username {
  font-size: 14px;
  color: #303133;
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  
  .dark & {
    color: #f9fafb;
  }
}

.dropdown-icon {
  font-size: 12px;
  color: #909399;
  transition: transform 0.3s;
  
  .dark & {
    color: #9ca3af;
  }
}

// 窗口控制按钮样式
.window-controls {
  display: flex;
  align-items: center;
  gap: 1px;
  margin-left: 10px;
  
  .dark & {
    background-color: transparent;
  }
}

.window-control-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 46px;
  height: 32px;
  cursor: pointer;
  transition: background-color 0.2s;
  border: none;
  background-color: transparent;
  
  &:hover {
    background-color: rgba(0, 0, 0, 0.1);
  }
  
  &.close-btn:hover {
    background-color: #e81123;
    color: white;
  }
  
  .el-icon {
    font-size: 16px;
    color: #606266;
  }
  
  .dark & {
    &:hover {
      background-color: rgba(255, 255, 255, 0.1);
    }
    
    .el-icon {
      color: #e5e7eb;
    }
  }
}

// 响应式设计
@media (max-width: 768px) {
  .navbar {
    padding: 0 15px;
  }
  
  .navbar-right {
    gap: 10px;
  }
  
  .search-container {
    display: none;
  }
  
  .username {
    display: none;
  }
  
  .breadcrumb {
    display: none;
  }
}

@media (max-width: 480px) {
  .navbar {
    padding: 0 10px;
  }
  
  .navbar-right {
    gap: 8px;
  }
}
</style>