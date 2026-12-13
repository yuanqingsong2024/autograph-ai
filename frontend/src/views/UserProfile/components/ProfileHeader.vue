<template>
  <header class="profile-header" role="banner" aria-label="用户个人资料头部">
    <!-- Gradient Background -->
    <div class="header-background" aria-hidden="true"></div>

    <!-- Main Content with Glassmorphism -->
    <div class="header-content">
      <!-- Avatar Section -->
      <div class="avatar-section" role="img" aria-label="用户头像区域">
        <AvatarUpload
          :current-avatar="userInfo.avatar"
          :username="userInfo.username"
          :size="120"
          @upload="handleAvatarUpload"
          @upload-success="handleUploadSuccess"
          @upload-error="handleUploadError"
          @validation-error="handleValidationError"
        />
      </div>

      <!-- User Info Section -->
      <div
        v-memo="[
          userInfo.username,
          userInfo.email,
          userInfo.role,
          userInfo.joinDate,
        ]"
        class="info-section"
        role="region"
        aria-label="用户基本信息"
      >
        <h2
          id="user-name"
          class="username"
          :title="userInfo.username"
        >{{ userInfo.username }}</h2>
        <p class="email" aria-label="邮箱地址">{{ userInfo.email }}</p>
        <div
          class="role-badge"
          :class="`role-${userInfo.role}`"
          role="status"
          :aria-label="`用户角色: ${userInfo.role === 'admin' ? '管理员' : '普通用户'}`"
        >
          {{ userInfo.role === "admin" ? "管理员" : "普通用户" }}
        </div>
        <!-- D-G4：加入时间仅在拿到真实值时显示整行，无值时不显示（不再出现「加入于 未知」） -->
        <div v-if="hasJoinDate" class="join-date" aria-label="加入时间">
          加入于 {{ formatJoinDate(userInfo.joinDate) }}
        </div>
      </div>

      <!-- Quick Stats Section with Animation -->
      <div class="stats-section" role="region" aria-label="快速统计数据">
        <div
          v-for="(stat, index) in statsData"
          :key="stat.key"
          class="stat-item"
          :style="{ animationDelay: `${index * 100}ms` }"
          role="group"
          :aria-label="`${stat.label}: ${formatNumber(stat.value)}`"
        >
          <div class="stat-value" aria-hidden="true">
            {{ formatNumber(stat.value) }}
          </div>
          <div class="stat-label" aria-hidden="true">{{ stat.label }}</div>
        </div>
      </div>
    </div>
  </header>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("ProfileHeader");
import { computed, nextTick, watch } from "vue";
import { ElMessage } from "element-plus";
import { useUserStore } from "@/stores/user";
import AvatarUpload from "./AvatarUpload.vue";

const userStore = useUserStore();

const props = defineProps({
  userInfo: {
    type: Object,
    required: true,
    default: () => ({
      username: "",
      email: "",
      avatar: "",
      role: "user",
      joinDate: "",
    }),
  },
  stats: {
    type: Object,
    default: () => ({
      contentCreated: 0,
      contentPublished: 0,
      dataCollected: 0,
    }),
  },
});

// 专门监听头像属性的变化（确保头像更新触发重新渲染）
watch(
  () => props.userInfo?.avatar,
  () => {
    // 头像变化时触发重新渲染
  },
  { immediate: true },
);

// 添加深度监听 userInfo prop 的变化
watch(
  () => props.userInfo,
  (newVal, oldVal) => {
    const avatarChanged = oldVal?.avatar !== newVal?.avatar;

    // 如果头像发生变化，触发 DOM 更新
    if (avatarChanged) {
      nextTick(() => {
        // DOM 更新完成
      });
    }
  },
  {
    deep: true,
    immediate: true,
  },
);

// Computed stats data for rendering
const statsData = computed(() => [
  {
    key: "created",
    value: props.stats.contentCreated || 0,
    label: "已创建",
  },
  {
    key: "published",
    value: props.stats.contentPublished || 0,
    label: "已发布",
  },
  {
    key: "collected",
    value: props.stats.dataCollected || 0,
    label: "已收集",
  },
]);

// Format number with thousand separators
const formatNumber = (num) => {
  if (typeof num !== "number") return "0";
  return num.toLocaleString("zh-CN");
};

// D-G4：仅当加入时间为真实可解析日期时才显示该行，否则整行不渲染
const hasJoinDate = computed(() => {
  const raw = props.userInfo?.joinDate;
  if (!raw) return false;
  const d = new Date(raw);
  return !Number.isNaN(d.getTime());
});

// Format join date
const formatJoinDate = (date) => {
  if (!date) return "";
  try {
    const d = new Date(date);
    if (Number.isNaN(d.getTime())) return "";
    return d.toLocaleDateString("zh-CN", { year: "numeric", month: "long" });
  } catch (e) {
    return "";
  }
};

// Avatar upload handlers
const handleAvatarUpload = async (file, onProgress, resolve, reject) => {
  try {
    const result = await userStore.uploadAvatar(file, onProgress);
    if (result.success) {
      resolve(result.data);
    } else {
      reject(new Error(result.error));
    }
  } catch (error) {
    reject(error);
  }
};

const handleUploadSuccess = (data) => {
  // 显示成功消息
  ElMessage.success("头像上传成功");
};

const handleUploadError = (error) => {
  log.error("头像上传失败:", error);
};

const handleValidationError = (error) => {
  ElMessage.error(error);
};
</script>

<style scoped>
/* profile.css is @deprecated/not imported; keep styles in this SFC. */

.profile-header {
  position: relative;
  border-radius: var(--border-radius-3xl, 20px);
  overflow: hidden;
  margin-bottom: var(--spacing-6, 24px);
  box-shadow: var(--shadow-header, 0 20px 40px rgba(102, 126, 234, 0.3));
  transition: box-shadow var(--duration-normal, 300ms)
    var(--easing-ease-out, ease-out);
}

.profile-header:hover {
  box-shadow: 0 25px 50px rgba(102, 126, 234, 0.4);
}

/* Enhanced Gradient Background */
.header-background {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 220px;
  background: var(
    --gradient-primary,
    linear-gradient(135deg, #667eea 0%, #764ba2 100%)
  );
  z-index: 0;
}

.header-background::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: radial-gradient(
    circle at 30% 50%,
    rgba(255, 255, 255, 0.15) 0%,
    transparent 50%
  );
  animation: shimmer 3s ease-in-out infinite;
}

@keyframes shimmer {
  0%,
  100% {
    opacity: 0.5;
  }
  50% {
    opacity: 1;
  }
}

/* Glassmorphism Content Container */
.header-content {
  position: relative;
  z-index: 1;
  padding: var(--spacing-8, 32px);
  display: flex;
  align-items: center;
  gap: var(--spacing-6, 24px);
  background: linear-gradient(
    to bottom,
    rgba(255, 255, 255, 0.1) 0%,
    rgba(255, 255, 255, 0.95) 60%,
    rgba(255, 255, 255, 1) 100%
  );
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  min-height: 220px;
}

/* Avatar Section */
.avatar-section {
  flex-shrink: 0;
  animation: fadeInUp var(--duration-slow, 500ms)
    var(--easing-ease-out, ease-out);
}

/* User Info Section */
.info-section {
  flex: 1;
  min-width: 0;
  animation: fadeInUp var(--duration-slow, 500ms)
    var(--easing-ease-out, ease-out) 100ms;
}

.username {
  font-size: var(--font-size-3xl, 30px);
  font-weight: var(--font-weight-semibold, 600);
  color: var(--color-gray-900, #111827);
  margin: 0 0 var(--spacing-2, 8px) 0;
  line-height: var(--line-height-tight, 1.25);
  /* A-M1：长用户名不再截断成「autograph-qa-…」，完整换行显示 + 悬停 title 提示全名 */
  overflow-wrap: anywhere;
  word-break: break-word;
  white-space: normal;
}

.email {
  font-size: var(--font-size-base, 16px);
  color: var(--color-gray-600, #4b5563);
  margin: 0 0 var(--spacing-3, 12px) 0;
  line-height: var(--line-height-normal, 1.5);
}

.role-badge {
  display: inline-block;
  padding: var(--spacing-1, 4px) var(--spacing-3, 12px);
  border-radius: var(--border-radius-full, 9999px);
  font-size: var(--font-size-sm, 14px);
  font-weight: var(--font-weight-medium, 500);
  transition: transform var(--duration-fast, 150ms)
    var(--easing-ease-out, ease-out);
}

.role-badge:hover {
  transform: scale(1.05);
}

.role-admin {
  background: var(
    --gradient-primary,
    linear-gradient(135deg, #667eea 0%, #764ba2 100%)
  );
  color: white;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
}

.role-user {
  background: var(--color-gray-100, #f3f4f6);
  color: var(--color-gray-700, #374151);
}

.join-date {
  font-size: var(--font-size-sm, 14px);
  color: var(--color-gray-500, #6b7280);
  margin-top: var(--spacing-2, 8px);
}

/* Enhanced Stats Section with Glassmorphism */
.stats-section {
  display: flex;
  align-items: center;
  gap: var(--spacing-6, 24px);
  padding: var(--spacing-5, 20px) var(--spacing-6, 24px);
  background: rgba(255, 255, 255, 0.85);
  border-radius: var(--border-radius-xl, 12px);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.08),
    inset 0 1px 0 rgba(255, 255, 255, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.5);
  animation: fadeInUp var(--duration-slow, 500ms)
    var(--easing-ease-out, ease-out) 200ms;
  animation-fill-mode: both;
}

/* Stat Item with Fade-in Animation */
.stat-item {
  text-align: center;
  padding: var(--spacing-2, 8px) var(--spacing-3, 12px);
  animation: fadeInScale var(--duration-slow, 500ms)
    var(--easing-ease-out, ease-out);
  animation-fill-mode: both;
  transition: transform var(--duration-fast, 150ms)
    var(--easing-ease-out, ease-out);
}

.stat-item:hover {
  transform: translateY(-2px);
}

@keyframes fadeInScale {
  from {
    opacity: 0;
    transform: scale(0.8);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

.stat-value {
  font-size: var(--font-size-2xl, 24px);
  font-weight: var(--font-weight-bold, 700);
  color: var(--color-primary-500, #667eea);
  line-height: 1.2;
  background: var(
    --gradient-primary,
    linear-gradient(135deg, #667eea 0%, #764ba2 100%)
  );
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.stat-label {
  font-size: var(--font-size-sm, 14px);
  color: var(--color-gray-600, #4b5563);
  margin-top: var(--spacing-1, 4px);
  font-weight: var(--font-weight-medium, 500);
}

/* Fade-in animations */
@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* Responsive Design */
@media (max-width: 1024px) {
  .header-content {
    gap: var(--spacing-4, 16px);
  }

  .stats-section {
    gap: var(--spacing-4, 16px);
    padding: var(--spacing-4, 16px);
  }
}

@media (max-width: 640px) {
  .header-content {
    flex-direction: column;
    text-align: center;
    padding: var(--spacing-6, 24px);
  }

  .info-section {
    display: flex;
    flex-direction: column;
    align-items: center;
  }

  .stats-section {
    width: 100%;
    justify-content: space-around;
    gap: var(--spacing-2, 8px);
  }

  .stat-item {
    padding: var(--spacing-2, 8px);
  }

  .stat-value {
    font-size: var(--font-size-xl, 20px);
  }

  .stat-label {
    font-size: var(--font-size-xs, 12px);
  }

  .username {
    font-size: var(--font-size-2xl, 24px);
  }
}

/* Dark theme support */
[data-theme="dark"] .header-content {
  background: linear-gradient(
    to bottom,
    rgba(31, 41, 55, 0.3) 0%,
    rgba(31, 41, 55, 0.95) 60%,
    rgba(31, 41, 55, 1) 100%
  );
}

[data-theme="dark"] .stats-section {
  background: rgba(31, 41, 55, 0.85);
  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.3),
    inset 0 1px 0 rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

/* Reduced motion support */
@media (prefers-reduced-motion: reduce) {
  .profile-header,
  .avatar-wrapper,
  .role-badge,
  .stat-item {
    transition: none;
  }

  .avatar-section,
  .info-section,
  .stats-section,
  .stat-item {
    animation: none;
  }

  .header-background::before {
    animation: none;
  }
}
</style>
