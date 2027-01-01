<template>
  <div class="user-profile-page page-background">
    <div class="page-track">
      <!-- 统一容器包装 -->
      <div class="user-profile-container">
        <div class="main-content-area">
          <!-- Profile Header with Avatar and Quick Stats -->
          <!-- D-G4：headerUserInfo 携带真实注册时间（来自 /auth/user-info 的 created_at） -->
          <ProfileHeader :user-info="headerUserInfo" :stats="quickStats" />

          <!-- Main Content Tabs -->
          <el-tabs
            v-model="activeTab"
            class="profile-tabs"
            @tab-change="handleTabChange"
          >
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
                <ProductFeedback source="preferences" />
                <PreferencesPanel
                  :preferences="userPreferences"
                  @update:preferences="handlePreferencesUpdate"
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
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("UserProfile");
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { useUserStore } from "@/stores/user";
import api from "@/api";

// Import components
import ProfileHeader from "./components/ProfileHeader.vue";
import StatisticsCards from "./components/StatisticsCards.vue";
import ActivityTimeline from "./components/ActivityTimeline.vue";
import ProfileForm from "./components/ProfileForm.vue";
import ProductFeedback from "@/components/ProductFeedback.vue";
import PreferencesPanel from "./components/PreferencesPanel.vue";
import PasswordChangeDialog from "./components/PasswordChangeDialog.vue";

const router = useRouter();
const userStore = useUserStore();

// Active tab
const activeTab = ref("overview");

// User info from store
const userInfo = computed(() => userStore.userInfo);

// D-G4：真实注册时间（created_at）只能从 /auth/user-info 拿到，登录响应里没有该字段。
// 拿到之前保持空串 ⇒ ProfileHeader 的 hasJoinDate 为 false ⇒「加入于」整行不显示，
// 不再出现「加入于 未知」这种既无信息又占位的行。
const registeredAt = ref("");

// 传给页眉的用户信息：在 store 的 userInfo 之上补 joinDate
const headerUserInfo = computed(() => ({
  ...userInfo.value,
  joinDate: registeredAt.value,
}));

// Quick stats for header
const quickStats = computed(() => ({
  contentCreated: statistics.value.contentCreated,
  contentPublished: statistics.value.contentPublished,
  dataCollected: statistics.value.dataCollected,
}));

// Statistics data
const statistics = ref({
  contentCreated: 0,
  contentPublished: 0,
  dataCollected: 0,
  successRate: 0,
  totalViews: 0,
  engagement: 0,
});
const statisticsLoading = ref(false);

// Activities data
const activities = ref([]);
const activitiesLoading = ref(false);
const hasMoreActivities = ref(false);
const activitiesPage = ref(1);

// Profile form data
const profileFormData = computed(() => ({
  username: userInfo.value.username || "",
  email: userInfo.value.email || "",
  bio: userInfo.value.bio || "",
  website: userInfo.value.website || "",
  location: userInfo.value.location || "",
}));

// User preferences
const userPreferences = ref({
  theme: "auto",
  language: "zh-CN",
  notifications: {
    email: true,
    push: false,
    inApp: true,
  },
  privacy: {
    profileVisibility: "public",
    showActivity: true,
  },
  display: {
    animationsEnabled: true,
    compactMode: false,
  },
});

// Password dialog
const passwordDialogVisible = ref(false);

// Load statistics
const loadStatistics = async () => {
  statisticsLoading.value = true;
  try {
    const response = await api.user.getStatistics();
    if (response.success && response.data) {
      statistics.value = {
        contentCreated: response.data.content_created || 0,
        contentPublished: response.data.content_published || 0,
        dataCollected: response.data.data_collected || 0,
        successRate: response.data.success_rate || 0,
        totalViews: response.data.total_views || 0,
        engagement: response.data.engagement || 0,
      };
    }
  } catch (error) {
    log.error("加载统计数据失败:", error);
    ElMessage.error("加载统计数据失败");
  } finally {
    statisticsLoading.value = false;
  }
};

// Load activities
const loadActivities = async (page = 1) => {
  activitiesLoading.value = true;
  try {
    const response = await api.user.getActivities({ page, page_size: 10 });
    if (response.success && response.data) {
      const items = response.data.items || [];
      // 转换后端数据格式为前端格式
      const formattedItems = items.map((item) => ({
        id: item.id,
        type: item.type,
        title: item.title,
        description: item.description,
        timestamp: item.timestamp,
        relatedId: item.related_id,
        relatedType: item.related_type,
      }));

      if (page === 1) {
        activities.value = formattedItems;
      } else {
        activities.value.push(...formattedItems);
      }
      hasMoreActivities.value = response.data.has_more || false;
    }
  } catch (error) {
    log.error("加载活动记录失败:", error);
    ElMessage.error("加载活动记录失败");
  } finally {
    activitiesLoading.value = false;
  }
};

// Load more activities
const loadMoreActivities = () => {
  activitiesPage.value++;
  loadActivities(activitiesPage.value);
};

// 处理标签切换
const handleTabChange = (tabName) => {
  // 加载特定标签的数据
  if (tabName === "overview" && activities.value.length === 0) {
    loadActivities();
  }
};

// 处理活动点击
const handleActivityClick = (activity) => {
  // 导航到相关内容
  if (activity.relatedId && activity.relatedType) {
    const routeMap = {
      content: { path: "/creation-center", query: { tab: "generation" } },
      collection: { path: "/creation-center", query: { tab: "collection" } },
      publish: { path: "/creation-center", query: { tab: "publishing" } },
    };
    const target = routeMap[activity.relatedType];
    if (target) {
      router.push({
        path: target.path,
        query: { ...target.query, id: activity.relatedId },
      });
    }
  }
};

// Handle profile save
const handleProfileSave = async (formData) => {
  try {
    await api.user.updateProfile(formData);
    // Update user store
    await userStore.updateUserInfo(formData);
    ElMessage.success("个人资料更新成功");
  } catch (error) {
    log.error("保存个人资料失败:", error);
    ElMessage.error("保存个人资料失败");
  }
};

// Handle preferences update（D-S2：真实持久化已在 PreferencesPanel.savePreferences 内完成，
// 这里只同步父组件状态，避免重复请求）
const handlePreferencesUpdate = (preferences) => {
  userPreferences.value = { ...preferences };
};

// 从后端读回已持久化的偏好（刷新后应保持上次保存的值）
const loadPreferences = async () => {
  try {
    const resp = await api.user.getPreferences();
    if (resp?.success && resp.data) {
      const d = resp.data;
      /**
       * N20：字段名口径统一。
       *
       * 后端返回的是 snake_case（animations_enabled），而 PreferencesPanel
       * 读的是 camelCase（animationsEnabled）——此前直接 `...d` 合并，
       * 面板永远取不到值 ⇒ 开关恒显示「开」，与真实生效状态分裂。
       * 这里显式映射，兼容 display.animationsEnabled 这种嵌套写法。
       */
      const animationsEnabled =
        typeof d.animationsEnabled === "boolean"
          ? d.animationsEnabled
          : typeof d.animations_enabled === "boolean"
            ? d.animations_enabled
            : typeof d.display?.animationsEnabled === "boolean"
              ? d.display.animationsEnabled
              : undefined;

      userPreferences.value = {
        ...userPreferences.value,
        ...d,
        ...(animationsEnabled === undefined ? {} : { animationsEnabled }),
        notifications: {
          ...userPreferences.value.notifications,
          ...(d.notifications || {}),
        },
      };
    }
  } catch (error) {
    log.error("加载偏好设置失败:", error);
  }
};

// Show password dialog
const showPasswordDialog = () => {
  passwordDialogVisible.value = true;
};

// Handle password change success
const handlePasswordChangeSuccess = () => {
  passwordDialogVisible.value = false;
  ElMessage.success("密码修改成功");
};

// D-G4：拉取 /auth/user-info 拿到真实注册时间（created_at），失败时保持空串（整行不显示）
const loadProfileInfo = async () => {
  try {
    const resp = await api.user.getInfo();
    const data = resp?.data?.data ?? resp?.data ?? null;
    const createdAt = data?.created_at ?? data?.createdAt ?? "";
    if (typeof createdAt === "string" && createdAt.trim()) {
      registeredAt.value = createdAt;
    }
  } catch (error) {
    // 非阻断：拿不到注册时间就不显示该行，不打扰用户
    log.error("加载用户注册时间失败:", error);
  }
};

// Initialize on mount
onMounted(() => {
  loadStatistics();
  loadActivities();
  loadPreferences();
  loadProfileInfo();
});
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
  background: var(--surface-card);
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
  background: var(--surface-card);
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
