<template>
  <div class="preferences-settings-container">
    <div class="settings-header card-header-enhanced">
      <div class="card-header-content">
        <div class="card-header-icon-wrapper">
          <el-icon class="card-header-icon"><Setting /></el-icon>
        </div>
        <div class="card-header-text">
          <h3 class="card-header-title settings-title">偏好设置</h3>
          <p class="card-header-subtitle settings-description">
            自定义您的使用体验，让应用更符合您的使用习惯
          </p>
        </div>
      </div>
    </div>

    <div class="preferences-content-wrapper">
      <div class="preferences-content">
        <!-- 外观设置 -->
        <div class="preference-group">
          <div class="group-title">
            <el-icon><Sunny /></el-icon>
            <span>外观</span>
          </div>
          <div class="preference-grid">
            <div class="preference-item">
              <div class="item-info">
                <label class="item-label" for="theme-select">主题模式</label>
                <span class="item-hint">选择界面主题</span>
              </div>
              <el-select
                id="theme-select"
                v-model="localPreferences.theme"
                class="preference-control"
                size="default"
                @change="handleThemeChange"
              >
                <el-option label="浅色" value="light" />
                <el-option label="深色" value="dark" />
                <el-option label="跟随系统" value="auto" />
              </el-select>
            </div>

            <div class="preference-item">
              <div class="item-info">
                <label class="item-label" for="animation-switch"
                  >动画效果</label
                >
                <span class="item-hint">启用界面动画</span>
              </div>
              <el-switch
                id="animation-switch"
                v-model="localPreferences.animationsEnabled"
                @change="handleAnimationChange"
              />
            </div>
          </div>
        </div>

        <!-- 语言设置 -->
        <div class="preference-group">
          <div class="group-title">
            <el-icon><ChatDotRound /></el-icon>
            <span>语言</span>
          </div>
          <div class="preference-grid">
            <div class="preference-item">
              <div class="item-info">
                <label class="item-label" for="language-select">界面语言</label>
                <span class="item-hint">选择显示语言</span>
              </div>
              <el-select
                id="language-select"
                v-model="localPreferences.language"
                class="preference-control"
                size="default"
                @change="handleLanguageChange"
              >
                <el-option label="简体中文" value="zh-CN" />
                <el-option label="English" value="en-US" />
              </el-select>
            </div>
          </div>
        </div>

        <!-- 通知设置 -->
        <div class="preference-group">
          <div class="group-title">
            <el-icon><Bell /></el-icon>
            <span>通知</span>
          </div>
          <div class="preference-grid">
            <div class="preference-item">
              <div class="item-info">
                <label class="item-label" for="email-notification"
                  >邮件通知</label
                >
                <span class="item-hint">接收邮件更新</span>
              </div>
              <el-switch
                id="email-notification"
                v-model="localPreferences.notifications.email"
                @change="handleNotificationChange"
              />
            </div>

            <div class="preference-item">
              <div class="item-info">
                <label class="item-label" for="inapp-notification"
                  >应用内通知</label
                >
                <span class="item-hint">显示通知消息</span>
              </div>
              <el-switch
                id="inapp-notification"
                v-model="localPreferences.notifications.inApp"
                @change="handleNotificationChange"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from "vue";
import { ElMessage } from "element-plus";
import { Setting, Sunny, ChatDotRound, Bell } from "@element-plus/icons-vue";
import { useUserStore } from "@/stores/user";
import { useReducedMotion } from "@/composables/useReducedMotion";

const props = defineProps({
  preferences: {
    type: Object,
    default: () => ({
      theme: "light",
      language: "zh-CN",
      animationsEnabled: true,
      notifications: {
        email: true,
        inApp: true,
      },
    }),
  },
});

const emit = defineEmits(["update:preferences"]);
const userStore = useUserStore();
const { setReducedMotion } = useReducedMotion();

const localPreferences = ref({
  theme: props.preferences.theme || "light",
  language: props.preferences.language || "zh-CN",
  animationsEnabled: props.preferences.animationsEnabled !== false,
  notifications: {
    email: props.preferences.notifications?.email !== false,
    inApp: props.preferences.notifications?.inApp !== false,
  },
});

watch(
  () => props.preferences,
  (newVal) => {
    localPreferences.value = {
      theme: newVal.theme || "light",
      language: newVal.language || "zh-CN",
      animationsEnabled: newVal.animationsEnabled !== false,
      notifications: {
        email: newVal.notifications?.email !== false,
        inApp: newVal.notifications?.inApp !== false,
      },
    };
  },
  { deep: true },
);

const applyTheme = (theme) => {
  if (theme === "auto") {
    const prefersDark =
      window.matchMedia?.("(prefers-color-scheme: dark)")?.matches || false;
    document.documentElement.setAttribute(
      "data-theme",
      prefersDark ? "dark" : "light",
    );
  } else {
    document.documentElement.setAttribute("data-theme", theme);
  }
};

const applyLanguage = (language) => {
  localStorage.setItem("app-language", language);
};

const applyAnimationPreference = (enabled) => {
  setReducedMotion(!enabled);
};

const handleThemeChange = async () => {
  applyTheme(localPreferences.value.theme);
  userStore.saveUserData("preferences", localPreferences.value);
  emit("update:preferences", localPreferences.value);
  await nextTick();
  ElMessage.success("主题设置已更新");
};

const handleLanguageChange = async () => {
  applyLanguage(localPreferences.value.language);
  userStore.saveUserData("preferences", localPreferences.value);
  emit("update:preferences", localPreferences.value);
  await nextTick();
  ElMessage.success("语言设置已更新");
};

const handleAnimationChange = async () => {
  applyAnimationPreference(localPreferences.value.animationsEnabled);
  userStore.saveUserData("preferences", localPreferences.value);
  emit("update:preferences", localPreferences.value);
  await nextTick();
  ElMessage.success("动画设置已更新");
};

const handleNotificationChange = async () => {
  userStore.saveUserData("preferences", localPreferences.value);
  emit("update:preferences", localPreferences.value);
  await nextTick();
  ElMessage.success("通知设置已更新");
};
</script>

<style scoped>
/* 样式已迁移到 @/styles/components/cards.css，通过主入口自动加载 */

.preferences-settings-container {
  max-width: 1400px;
  margin: 0 auto;
  animation: fadeInUp 0.4s ease-out;
  width: 100%;
}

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

/* Settings header uses enhanced card header styles */
.settings-header {
  margin-bottom: 32px;
}

.settings-title {
  font-size: var(--font-size-2xl, 24px);
  font-weight: var(--font-weight-bold, 700);
}

.settings-description {
  font-size: var(--font-size-base, 16px);
  line-height: 1.5;
}

.preferences-content-wrapper {
  background: var(--surface-card);
  border-radius: var(--border-radius-xl, 12px);
  box-shadow: var(--shadow-card, 0 8px 32px rgba(0, 0, 0, 0.08));
  border: 1px solid var(--color-gray-200, #e5e7eb);
}

.preferences-content {
  padding: var(--spacing-6, 24px);
}

.preference-group {
  margin-bottom: var(--spacing-5, 20px);
}

.preference-group:last-child {
  margin-bottom: 0;
}

.group-title {
  display: flex;
  align-items: center;
  gap: var(--spacing-2, 8px);
  font-size: var(--font-size-sm, 14px);
  font-weight: var(--font-weight-semibold, 600);
  color: var(--color-gray-700, #374151);
  margin-bottom: var(--spacing-3, 12px);
  padding-bottom: var(--spacing-2, 8px);
  border-bottom: 1px solid var(--color-gray-200, #e5e7eb);
}

.group-title :deep(.el-icon) {
  font-size: 16px;
  color: var(--color-gray-500, #6b7280);
}

.preference-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: var(--spacing-3, 12px);
}

.preference-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--spacing-3, 12px);
  border-radius: var(--border-radius-md, 6px);
  transition: background var(--duration-fast, 150ms)
    var(--easing-ease-out, ease-out);
}

.preference-item:hover {
  background: var(--color-gray-50, #f9fafb);
}

.item-info {
  flex: 1;
  min-width: 0;
  margin-right: var(--spacing-3, 12px);
}

.item-label {
  display: block;
  font-size: var(--font-size-sm, 14px);
  font-weight: var(--font-weight-medium, 500);
  color: var(--color-gray-900, #111827);
  margin-bottom: var(--spacing-1, 4px);
}

.item-hint {
  display: block;
  font-size: var(--font-size-xs, 12px);
  color: var(--color-gray-500, #6b7280);
}

.preference-control {
  width: 140px;
  flex-shrink: 0;
}

/* Dark theme - Enhanced system handles most styling */

[data-theme="dark"] .preferences-content-wrapper {
  background: var(--color-gray-900, #111827);
  border-color: var(--color-gray-700, #374151);
}

[data-theme="dark"] .group-title {
  color: var(--color-gray-300, #d1d5db);
  border-bottom-color: var(--color-gray-700, #374151);
}

[data-theme="dark"] .item-label {
  color: var(--color-gray-200, #e5e7eb);
}

[data-theme="dark"] .item-hint {
  color: var(--color-gray-400, #9ca3af);
}

[data-theme="dark"] .preference-item:hover {
  background: var(--color-gray-800, #1f2937);
}

/* Responsive */
@media (max-width: 768px) {
  .preference-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .preference-item {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--spacing-2, 8px);
  }

  .item-info {
    margin-right: 0;
  }

  .preference-control {
    width: 100%;
  }
}
</style>

/* Enhanced dark theme - card header enhanced system handles header styling */
[data-theme="dark"] .preferences-settings-container { background: transparent; }
[data-theme="dark"] .preferences-content-wrapper { background:
var(--color-gray-800, #1f2937); border-color: var(--color-gray-700, #374151); }
[data-theme="dark"] .group-title { color: var(--color-gray-200, #e5e7eb);
border-bottom-color: var(--color-gray-700, #374151); } [data-theme="dark"]
.group-title :deep(.el-icon) { color: var(--color-gray-400, #9ca3af); }
[data-theme="dark"] .preference-item { background: transparent; }
[data-theme="dark"] .preference-item:hover { background: var(--color-gray-900,
#111827); } [data-theme="dark"] .item-label { color: var(--color-gray-100,
#f3f4f6); } [data-theme="dark"] .item-hint { color: var(--color-gray-400,
#9ca3af); } [data-theme="dark"] .preference-control :deep(.el-input__wrapper) {
background-color: var(--color-gray-900, #111827); border-color:
var(--color-gray-600, #4b5563); } [data-theme="dark"] .preference-control
:deep(.el-input__wrapper:hover) { border-color: var(--color-primary-500,
#6366f1); } [data-theme="dark"] .preference-control :deep(.el-input__inner) {
color: var(--color-gray-100, #f3f4f6); } [data-theme="dark"]
:deep(.el-switch.is-checked .el-switch__core) { background-color:
var(--color-primary-500, #6366f1); }
