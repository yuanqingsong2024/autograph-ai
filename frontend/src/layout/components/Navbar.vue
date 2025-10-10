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
      <!-- 用户数据统计 -->
      <div class="stats-container" style="-webkit-app-region: no-drag;">
        <el-tooltip content="数据采集数量" placement="bottom">
          <div class="stat-item">
            <el-icon><Document /></el-icon>
            <span>{{ userStats.dataCollectionCount || 0 }}</span>
          </div>
        </el-tooltip>
        
        <el-tooltip content="AI生成数量" placement="bottom">
          <div class="stat-item">
            <el-icon><Lightning /></el-icon>
            <span>{{ userStats.aiGenerationCount || 0 }}</span>
          </div>
        </el-tooltip>
        
        <el-tooltip content="已发布数量" placement="bottom">
          <div class="stat-item">
            <el-icon><Upload /></el-icon>
            <span>{{ userStats.publishedCount || 0 }}</span>
          </div>
        </el-tooltip>
        
        <el-tooltip content="草稿数量" placement="bottom">
          <div class="stat-item">
            <el-icon><EditPen /></el-icon>
            <span>{{ userStats.draftCount || 0 }}</span>
          </div>
        </el-tooltip>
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
                  <div class="notification-message">{{ notification.content }}</div>
                  <div class="notification-time">{{ formatRelativeTime(notification.created_at) }}</div>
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

      <!-- 窗口控制按钮 -->
      <div class="window-controls" style="-webkit-app-region: no-drag;">
        <div class="window-control-btn" @click="minimizeWindow" title="最小化">
          <el-icon><Minus /></el-icon>
        </div>
        <div class="window-control-btn" @click="toggleMaximize" :title="isMaximized ? '还原' : '最大化'">
          <el-icon v-if="!isMaximized"><FullScreen /></el-icon>
          <el-icon v-else><Aim /></el-icon>
        </div>
        <div class="window-control-btn close-btn" @click="closeWindow" title="关闭">
          <el-icon><Close /></el-icon>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'
import { formatRelativeTime } from '@/utils'
import api from '@/api'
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
  SwitchButton,
  Document,
  Lightning,
  Upload,
  EditPen,
  Minus
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const appStore = useAppStore()
const userStore = useUserStore()

// 全屏状态
const isFullscreen = ref(false)

// 窗口最大化状态
const isMaximized = ref(false)

// 用户统计数据
const userStats = ref({
  dataCollectionCount: 0,
  aiGenerationCount: 0,
  publishedCount: 0,
  draftCount: 0
})

// 获取用户统计数据
const fetchUserStats = async () => {
  try {
    const response = await api.statistics.getUserStats()
    if (response.data) {
      userStats.value = response.data
    }
  } catch (error) {
    console.error('获取用户统计数据失败:', error)
  }
}

// 通知列表
const notifications = ref([])

// 通知数量
const notificationCount = computed(() => notifications.value.length)

// 获取当前用户的通知消息
const fetchUserNotifications = async () => {
  try {
    const response = await api.notification.getList()
    if (response.data) {
      notifications.value = response.data
    }
  } catch (error) {
    console.error('获取通知消息失败:', error)
  }
}

// 面包屑导航
const breadcrumbList = computed(() => {
  const matched = route.matched.filter(item => item.meta && item.meta.title)
  
  // 只显示当前页面名称，不显示项目名称前缀
  if (matched.length > 0) {
    const currentPage = matched[matched.length - 1]
    return [{
      path: currentPage.path,
      title: currentPage.meta.title
    }]
  }
  
  return []
})

// 切换侧边栏
const toggleSidebar = () => {
  appStore.toggleSidebar()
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

// 窗口控制方法
const minimizeWindow = () => {
  if (window.electronAPI) {
    window.electronAPI.minimizeWindow()
  }
}

const toggleMaximize = async () => {
  if (window.electronAPI) {
    try {
      const newMaximizedState = await window.electronAPI.toggleMaximize()
      isMaximized.value = newMaximizedState
    } catch (error) {
      console.error('窗口最大化切换失败:', error)
    }
  }
}

const closeWindow = () => {
  if (window.electronAPI) {
    window.electronAPI.closeWindow()
  }
}



// 处理通知点击
const handleNotificationClick = async (notification) => {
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
  
  // 标记为已读
  await api.notification.markAsRead(notification.id)
  
  // 刷新通知列表
  fetchUserNotifications()
}

// 移除单个通知
const removeNotification = async (id) => {
  try {
    await api.notification.delete(id)
    // 刷新通知列表
    fetchUserNotifications()
  } catch (error) {
    console.error('删除通知失败:', error)
  }
}

// 清空所有通知
const clearAllNotifications = async () => {
  try {
    await api.notification.markAllAsRead()
    // 刷新通知列表
    fetchUserNotifications()
  } catch (error) {
    console.error('标记所有通知为已读失败:', error)
  }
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
    
    // 先执行登出操作
    await userStore.logout()
    
    // 使用 nextTick 确保状态更新完成后再跳转
    await nextTick()
    
    // 强制跳转到登录页并刷新页面，确保状态完全更新
    window.location.href = '/login'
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

// 组件挂载时获取数据
onMounted(() => {
  // 获取用户通知
  fetchUserNotifications()
  
  // 获取用户统计数据
  fetchUserStats()
  
  // 设置定时刷新统计数据（每分钟刷新一次）
  const statsInterval = setInterval(fetchUserStats, 60000)
  
  // 监听全屏变化事件
  document.addEventListener('fullscreenchange', handleFullscreenChange)
  
  // 组件卸载时清除定时器和事件监听
  onUnmounted(() => {
    clearInterval(statsInterval)
    document.removeEventListener('fullscreenchange', handleFullscreenChange)
  })
})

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
  // 获取当前用户的通知消息
  fetchUserNotifications()
  // 获取用户统计数据
  fetchUserStats()
  
  // 监听窗口状态变化
  if (window.electronAPI) {
    window.electronAPI.onWindowStateChanged((maximized) => {
      isMaximized.value = maximized
    })
  }
  
  // 定时刷新通知消息和用户统计数据（每分钟）
  const notificationTimer = setInterval(fetchUserNotifications, 60000)
  const statsTimer = setInterval(fetchUserStats, 60000)
  
  onUnmounted(() => {
    clearInterval(notificationTimer)
    clearInterval(statsTimer)
  })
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
    
    &:first-child {
      .el-breadcrumb__inner {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 600;
        font-size: 16px;
        
        &:hover {
          background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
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

.stats-container {
  display: flex;
  align-items: center;
  margin-right: 15px;
  gap: 15px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 5px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
  transition: background-color 0.3s;
  
  &:hover {
    background-color: rgba(0, 0, 0, 0.05);
    
    .dark & {
      background-color: rgba(255, 255, 255, 0.1);
    }
  }
  
  .el-icon {
    font-size: 16px;
    color: #5a6169;
    
    .dark & {
      color: #d1d5db;
    }
  }
  
  span {
    font-size: 14px;
    font-weight: 500;
    color: #303133;
    
    .dark & {
      color: #f9fafb;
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