<template>
  <div class="user-profile-page page-background">
    <!-- 统一容器包装 -->
    <div class="user-profile-container">
      <div class="main-content-area">
        <!-- Profile Header with Avatar and Quick Stats -->
        <ProfileHeader
          :user-info="userInfo"
          :stats="quickStats"
        />

    <!-- Main Content Tabs -->
    <el-tabs v-model="activeTab" class="profile-tabs" @tab-change="handleTabChange">
      <!-- Overview Tab -->
      <el-tab-pane label="概览" name="overview">
        <div class="overview-content">
          <!-- Statistics Cards -->
          <StatisticsCards
            :statistics="statistics"
            :loading="statisticsLoading"
          />

          <!-- Activity Timeline -->
          <div class="section-card">
            <div class="section-header">
              <h3>最近活动</h3>
            </div>
            <ActivityTimeline
              :activities="activities"
              :loading="activitiesLoading"
              :has-more="hasMoreActivities"
              @activity-click="handleActivityClick"
              @load-more="loadMoreActivities"
            />
          </div>
        </div>
      </el-tab-pane>

      <!-- Edit Profile Tab -->
      <el-tab-pane label="编辑资料" name="edit">
        <div class="edit-content">
          <ProfileForm
            :initial-data="profileFormData"
            @save="handleProfileSave"
          />
        </div>
      </el-tab-pane>

      <!-- Security Tab -->
      <el-tab-pane label="安全设置" name="security">
        <div class="security-content">
          <el-card class="security-card">
            <template #header>
              <div class="card-header">
                <span>密码管理</span>
              </div>
            </template>
            <el-button type="primary" @click="showPasswordDialog">
              修改密码
            </el-button>
          </el-card>
        </div>
      </el-tab-pane>

      <!-- Preferences Tab -->
      <el-tab-pane label="偏好设置" name="preferences">
        <div class="preferences-content">
          <PreferencesPanel
            :preferences="userPreferences"
            @update="handlePreferencesUpdate"
          />
        </div>
      </el-tab-pane>
    </el-tabs>

        <!-- Password Change Dialog -->
        <PasswordChangeDialog
          v-model="passwordDialogVisible"
          @success="handlePasswordChangeSuccess"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'

// Import components
import ProfileHeader from './components/ProfileHeader.vue'
import StatisticsCards from './components/StatisticsCards.vue'
import ActivityTimeline from './components/ActivityTimeline.vue'
import ProfileForm from './components/ProfileForm.vue'
import PreferencesPanel from './components/PreferencesPanel.vue'
import PasswordChangeDialog from './components/PasswordChangeDialog.vue'

const router = useRouter()
const userStore = useUserStore()

// Active tab
const activeTab = ref('overview')

// User info from store
const userInfo = computed(() => userStore.userInfo)

// Quick stats for header
const quickStats = computed(() => ({
  contentCreated: statistics.value.contentCreated,
  contentPublished: statistics.value.contentPublished,
  dataCollected: statistics.value.dataCollected
}))

// Statistics data
const statistics = ref({
  contentCreated: 0,
  contentPublished: 0,
  dataCollected: 0,
  successRate: 0,
  totalViews: 0,
  engagement: 0
})
const statisticsLoading = ref(false)

// Activities data
const activities = ref([])
const activitiesLoading = ref(false)
const hasMoreActivities = ref(false)
const activitiesPage = ref(1)

// Profile form data
const profileFormData = computed(() => ({
  username: userInfo.value.username || '',
  email: userInfo.value.email || '',
  bio: userInfo.value.bio || '',
  website: userInfo.value.website || '',
  location: userInfo.value.location || ''
}))

// User preferences
const userPreferences = ref({
  theme: 'auto',
  language: 'zh-CN',
  notifications: {
    email: true,
    push: false,
    inApp: true
  },
  privacy: {
    profileVisibility: 'public',
    showActivity: true
  },
  display: {
    animationsEnabled: true,
    compactMode: false
  }
})

// Password dialog
const passwordDialogVisible = ref(false)

// Load statistics
const loadStatistics = async () => {
  statisticsLoading.value = true
  try {
    // TODO: Replace with actual API call
    // const response = await api.getUserStatistics()
    // statistics.value = response.data
    
    // Mock data for now
    await new Promise(resolve => setTimeout(resolve, 500))
    statistics.value = {
      contentCreated: 156,
      contentPublished: 142,
      dataCollected: 1234,
      successRate: 95,
      totalViews: 45678,
      engagement: 3456
    }
  } catch (error) {
    console.error('加载统计数据失败:', error)
    ElMessage.error('加载统计数据失败')
  } finally {
    statisticsLoading.value = false
  }
}

// Load activities
const loadActivities = async (page = 1) => {
  activitiesLoading.value = true
  try {
    // TODO: Replace with actual API call
    // const response = await api.getUserActivities({ page, limit: 10 })
    // activities.value = response.data.items
    // hasMoreActivities.value = response.data.hasMore
    
    // Mock data for now
    await new Promise(resolve => setTimeout(resolve, 500))
    const mockActivities = [
      {
        id: '1',
        type: 'create',
        title: '创建了新内容',
        description: '创建了一篇关于AI技术的文章',
        timestamp: new Date(Date.now() - 3600000).toISOString()
      },
      {
        id: '2',
        type: 'publish',
        title: '发布了内容',
        description: '将文章发布到微博平台',
        timestamp: new Date(Date.now() - 7200000).toISOString()
      },
      {
        id: '3',
        type: 'collect',
        title: '收集了数据',
        description: '从知乎收集了热门话题数据',
        timestamp: new Date(Date.now() - 86400000).toISOString()
      }
    ]
    
    if (page === 1) {
      activities.value = mockActivities
    } else {
      activities.value.push(...mockActivities)
    }
    hasMoreActivities.value = page < 3
  } catch (error) {
    console.error('加载活动记录失败:', error)
    ElMessage.error('加载活动记录失败')
  } finally {
    activitiesLoading.value = false
  }
}

// Load more activities
const loadMoreActivities = () => {
  activitiesPage.value++
  loadActivities(activitiesPage.value)
}

// Handle tab change
const handleTabChange = (tabName) => {
  console.log('切换到标签:', tabName)
  
  // Load data for specific tabs if needed
  if (tabName === 'overview' && activities.value.length === 0) {
    loadActivities()
  }
}

// Handle activity click
const handleActivityClick = (activity) => {
  console.log('点击活动:', activity)
  
  // Navigate to related content if available
  if (activity.relatedId && activity.relatedType) {
    // TODO: Navigate to related page
    // router.push({ name: activity.relatedType, params: { id: activity.relatedId } })
  }
}

// Handle profile save
const handleProfileSave = async (formData) => {
  try {
    // TODO: Replace with actual API call
    // await api.updateUserProfile(formData)
    
    // Update user store
    await userStore.updateUserInfo(formData)
    
    ElMessage.success('个人资料更新成功')
  } catch (error) {
    console.error('保存个人资料失败:', error)
    ElMessage.error('保存个人资料失败')
  }
}

// Handle preferences update
const handlePreferencesUpdate = async (preferences) => {
  try {
    // TODO: Replace with actual API call
    // await api.updateUserPreferences(preferences)
    
    userPreferences.value = { ...preferences }
    
    // Apply theme change immediately
    if (preferences.theme) {
      document.documentElement.setAttribute('data-theme', preferences.theme)
    }
    
    ElMessage.success('偏好设置已更新')
  } catch (error) {
    console.error('更新偏好设置失败:', error)
    ElMessage.error('更新偏好设置失败')
  }
}

// Show password dialog
const showPasswordDialog = () => {
  passwordDialogVisible.value = true
}

// Handle password change success
const handlePasswordChangeSuccess = () => {
  passwordDialogVisible.value = false
  ElMessage.success('密码修改成功')
}

// Initialize on mount
onMounted(() => {
  loadStatistics()
  loadActivities()
})
</script>

<style scoped>
/**
 * User Profile Page Styles
 * 使用统一页面布局系统
 */
.user-profile-page {
  min-height: 100vh;
  width: 100%;
  position: relative;
}

/* 统一容器样式 - 由 unified-page-layout.css 提供 */
/* .user-profile-container 和 .main-content-area 使用统一的 CSS 变量 */

.profile-tabs {
  /* 使用 gap 布局，无需额外 margin */
}

.profile-tabs :deep(.el-tabs__header) {
  background: white;
  padding: var(--spacing-4, 16px) var(--spacing-6, 24px);
  border-radius: var(--border-radius-xl, 12px);
  box-shadow: var(--shadow-card, 0 8px 32px rgba(0, 0, 0, 0.08));
}

.profile-tabs :deep(.el-tabs__nav-wrap::after) {
  display: none;
}

.overview-content,
.edit-content,
.security-content,
.preferences-content {
  animation: fadeIn 0.3s ease-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.section-card {
  background: white;
  border-radius: var(--border-radius-xl, 12px);
  padding: var(--spacing-6, 24px);
  box-shadow: var(--shadow-card, 0 8px 32px rgba(0, 0, 0, 0.08));
  /* 使用 gap 布局，无需额外 margin */
}

.section-header {
  margin-bottom: var(--spacing-4, 16px);
}

.section-header h3 {
  font-size: var(--font-size-xl, 20px);
  font-weight: var(--font-weight-semibold, 600);
  color: var(--color-gray-900, #111827);
  margin: 0;
}

.security-card {
  max-width: 600px;
}

.card-header {
  font-size: var(--font-size-lg, 18px);
  font-weight: var(--font-weight-semibold, 600);
  color: var(--color-gray-900, #111827);
}

/* Responsive */
@media (max-width: 768px) {
  .user-profile-page {
    padding: var(--spacing-4, 16px);
  }

  .profile-tabs :deep(.el-tabs__header) {
    padding: var(--spacing-3, 12px);
  }

  .section-card {
    padding: var(--spacing-4, 16px);
  }
}

/* Dark theme support */
[data-theme="dark"] .profile-tabs :deep(.el-tabs__header) {
  background: var(--color-gray-800, #1f2937);
}

[data-theme="dark"] .section-card {
  background: var(--color-gray-800, #1f2937);
}

[data-theme="dark"] .section-header h3,
[data-theme="dark"] .card-header {
  color: var(--color-gray-100, #f3f4f6);
}
</style>
