<template>
  <div class="profile-form">
    <!-- 表单头部 -->
    <div class="form-header">
      <div class="header-content">
        <div class="header-text">
          <h3>偏好设置</h3>
          <p>个性化您的使用体验，让应用更符合您的使用习惯</p>
        </div>
        <div class="header-actions">
          <el-button :icon="RefreshLeft" @click="resetPreferences"
            >重置默认</el-button
          >
          <el-button
            type="primary"
            :loading="saving"
            :icon="Check"
            @click="savePreferences"
          >
            保存设置
          </el-button>
        </div>
      </div>
    </div>

    <!-- 表单内容 -->
    <div class="form-container">
      <el-form label-position="top" class="profile-form-content">
        <div class="form-card">
          <div class="card-header"><h4>工作区</h4></div>
          <div class="card-content">
            <el-form-item label="界面密度"><DensitySelector v-model="localPreferences.density" /></el-form-item>
            <el-form-item label="登录后打开">
              <el-select v-model="localPreferences.landing" aria-label="登录后打开">
                <el-option v-for="(title, path) in destinations" :key="path" :label="title" :value="path" />
              </el-select>
            </el-form-item>
            <el-form-item label="内容库默认视图">
              <el-radio-group v-model="localPreferences.library_view">
                <el-radio-button value="grid">卡片</el-radio-button>
                <el-radio-button value="table">列表</el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="内容库排序">
              <el-select v-model="localPreferences.library_sort" aria-label="内容库排序">
                <el-option label="最新优先" value="recent" />
                <el-option label="最早优先" value="oldest" />
                <el-option label="标题升序" value="title" />
              </el-select>
            </el-form-item>
          </div>
        </div>
        <!-- 通知设置卡片 -->
        <div class="form-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon class="card-icon"><Bell /></el-icon>
              <h4>通知设置</h4>
            </div>
          </div>
          <div class="card-content">
            <el-row :gutter="32">
              <el-col :xs="24" :sm="12" :md="8">
                <el-form-item label="邮件通知">
                  <el-switch
                    v-model="localPreferences.notifications.email"
                    size="large"
                  />
                  <div class="field-hint">接收重要更新和消息通知</div>
                </el-form-item>
              </el-col>
              <el-col :xs="24" :sm="12" :md="8">
                <el-form-item label="应用内通知">
                  <el-switch
                    v-model="localPreferences.notifications.inApp"
                    size="large"
                  />
                  <div class="field-hint">在应用内显示实时通知</div>
                </el-form-item>
              </el-col>
            </el-row>
          </div>
        </div>

        <!-- 界面设置卡片 -->
        <div class="form-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon class="card-icon"><Setting /></el-icon>
              <h4>界面设置</h4>
            </div>
          </div>
          <div class="card-content">
            <el-row :gutter="32">
              <el-col :xs="24" :sm="12" :md="8">
                <el-form-item label="主题模式">
                  <ThemeSwitcher v-model="localPreferences.theme" />
                  <div class="field-hint">保存后同步到当前账号</div>
                </el-form-item>
              </el-col>
              <el-col :xs="24" :sm="12" :md="8">
                <el-form-item label="界面语言">
                  <el-select
                    v-model="localPreferences.language"
                    placeholder="选择语言"
                    size="large"
                  >
                    <el-option label="简体中文" value="zh-CN" />
                    <el-option label="English" value="en-US" />
                  </el-select>
                  <div class="field-hint">选择界面显示语言</div>
                </el-form-item>
              </el-col>
              <el-col :xs="24" :sm="12" :md="8">
                <el-form-item label="动画效果">
                  <!-- N20：此前 v-model 只改本地 ref，没有 @change ⇒ 开关视觉已翻，
                       但 reduce-motion 只在点「保存」时才生效 ⇒ 视觉状态与真实系统状态
                       （以及无障碍树读到的生效状态）脱节。这里补 @change 立即应用。 -->
                  <el-switch
                    v-model="localPreferences.animationsEnabled"
                    size="large"
                    @change="handleAnimationChange"
                  />
                  <div class="field-hint">启用或禁用界面动画</div>
                </el-form-item>
              </el-col>
            </el-row>
          </div>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("PreferencesPanel");
import { ref, watch, nextTick, onMounted } from "vue";
import { ElMessage } from "element-plus";
import api from "@/api";
import { applyPreferences, defaults, destinations, normalizeExperience } from "@/composables/useExperience";
import DensitySelector from "@/components/DensitySelector.vue";
import ThemeSwitcher from "@/components/ThemeSwitcher.vue";
import { useUserStore } from "@/stores/user";
import { useReducedMotion } from "@/composables/useReducedMotion";
import {
  Bell,
  Setting,
  Message,
  ChatDotSquare,
  Sunny,
  ChatLineSquare,
  Grid,
  Check,
  RefreshLeft,
} from "@element-plus/icons-vue";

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
const saving = ref(false);

/**
 * N20 根因修复：动画开关的初值必须与「真实生效状态」同源。
 *
 * 此前初值只取 props.preferences.animationsEnabled，而父组件 userPreferences
 * 里并没有这个字段（后端返回的是 animations_enabled，合并时未映射），
 * 于是 `!== false` 恒为 true ⇒ 开关永远显示「开」。
 * 但真实生效状态来自 useReducedMotion 落的 localStorage（reduce-motion-preference）
 * ——上次关过动画的用户进来，开关视觉与 aria-checked 都是「开」，
 * 页面却仍然没有动画，两者相反（N20 报告的现象）。
 *
 * 现在：props 里没有明确布尔值时，回落到 localStorage 里的真实生效状态，
 * 保证「视觉状态 == 无障碍状态 == 生效状态」。
 */
const readStoredAnimationsEnabled = () => {
  try {
    const stored = localStorage.getItem("reduce-motion-preference");
    // useReducedMotion 存的是「是否减少动画」：true = 已关闭动画
    if (stored !== null) return JSON.parse(stored) !== true;
  } catch (error) {
    log.warn("读取动画偏好失败，按默认开启处理:", error);
  }
  return true;
};

/** props 明确给了布尔值就用它，否则以真实生效状态为准 */
const resolveAnimationsEnabled = (pref) =>
  typeof pref === "boolean" ? pref : readStoredAnimationsEnabled();

const localPreferences = ref({
  ...normalizeExperience(props.preferences),
  theme: props.preferences.theme || "light",
  language: props.preferences.language || "zh-CN",
  animationsEnabled: resolveAnimationsEnabled(
    props.preferences.animationsEnabled,
  ),
  notifications: {
    email: props.preferences.notifications?.email !== false,
    inApp: props.preferences.notifications?.inApp !== false,
  },
});

watch(
  () => props.preferences,
  (newVal) => {
    const animationsEnabled = resolveAnimationsEnabled(
      newVal.animationsEnabled,
    );
    localPreferences.value = {
      ...normalizeExperience(newVal),
      theme: newVal.theme || "light",
      language: newVal.language || "zh-CN",
      animationsEnabled,
      notifications: {
        email: newVal.notifications?.email !== false,
        inApp: newVal.notifications?.inApp !== false,
      },
    };
    /**
     * N20：偏好从服务端刷新回来时，必须同步把生效状态一起改。
     *
     * 只改 localPreferences 会让「开关显示的状态」与「document 上真正生效的
     * reduce-motion 类」各说各话：服务端说开、本地类还挂着 reduce-motion，
     * 视觉是「开」而页面仍无动画 —— 这正是 N20 的脱节现象。
     */
    applyAnimationPreference(animationsEnabled);
  },
  { deep: true },
);

// Apply language change immediately
const applyLanguage = (language) => {
  localStorage.setItem("app-language", language);
};

// Apply animation preference immediately
const applyAnimationPreference = (enabled) => {
  setReducedMotion(!enabled);
};

/**
 * N20：动画开关变更即生效。
 *
 * 只改 localPreferences 不落系统会让「开关视觉状态」与「真实生效状态」分裂：
 * 用户把动画关掉，页面动画照旧；辅助技术读到的生效状态也不是用户刚选的。
 * 这里把偏好立即写入（setReducedMotion 内部会落 localStorage 并切 document 类），
 * 使视觉状态、无障碍状态与真实系统状态三者同源同步。
 */
const handleAnimationChange = (enabled) => {
  applyAnimationPreference(enabled);
};

/**
 * N20：首帧就把「生效状态」对齐到「开关显示的状态」。
 *
 * 初值可能来自 localStorage 回落（见 resolveAnimationsEnabled），
 * 此时若不对齐，开关显示「关」而 reduce-motion 类未挂 / 反之，两者仍然分裂。
 * 对齐后三者（视觉 / aria-checked / document 上的 reduce-motion）同源。
 */
onMounted(() => {
  applyAnimationPreference(localPreferences.value.animationsEnabled);
});

const savePreferences = async () => {
  saving.value = true;
  try {
    // 先真实持久化到后端，失败就不动本地（D-S2：禁止先报成功）
    const payload = {
      ...normalizeExperience(localPreferences.value),
      theme: localPreferences.value.theme,
      language: localPreferences.value.language,
      animationsEnabled: localPreferences.value.animationsEnabled,
      notifications_email: localPreferences.value.notifications.email,
      notifications_in_app: localPreferences.value.notifications.inApp,
    };
    const resp = await api.user.updatePreferences(payload);
    if (!resp?.success) {
      ElMessage.error(resp?.message || "保存失败，请重试");
      return;
    }

    // 后端已确认落库（后端内部有重读校验，不一致会抛错），再应用本地
    applyPreferences(localPreferences.value);
    applyLanguage(localPreferences.value.language);
    applyAnimationPreference(localPreferences.value.animationsEnabled);

    userStore.saveUserData("preferences", localPreferences.value);
    emit("update:preferences", localPreferences.value);

    await nextTick();
    ElMessage.success("偏好设置已保存");
  } catch (error) {
    log.error("保存偏好设置失败:", error);
    ElMessage.error(
      "保存失败：" + (error?.response?.data?.detail || error?.message || "请重试"),
    );
  } finally {
    saving.value = false;
  }
};

const resetPreferences = () => {
  localPreferences.value = {
    ...defaults,
    theme: "light",
    language: "zh-CN",
    animationsEnabled: true,
    notifications: {
      email: true,
      inApp: true,
    },
  };
  ElMessage.info("已恢复默认选项，保存后生效");
};
</script>

<style scoped>
.profile-form {
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
}

/* 表单头部样式 */
.form-header {
  margin-bottom: 32px;
  padding: 32px;
  /* D-G5 / D-S6：浅色渐变底改用深靛蓝文字，保证 ≥4.5:1 对比度；
     此前页眉「重置默认/保存设置」按钮为白字，压在浅蓝底上近乎看不见。 */
  background: linear-gradient(135deg, #f0f4ff 0%, #e0e7ff 100%);
  border-radius: 12px;
  border: 1px solid #c7d2fe;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

/* D-G5：页眉操作按钮在浅色底上一律深色字，禁用白字低对比。 */
.header-actions :deep(.el-button) {
  color: #3730a3;
}

.header-actions :deep(.el-button--primary) {
  color: #ffffff; /* primary 实底按钮保留白字（底色足够深） */
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 24px;
}

.header-text h3 {
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 700;
  color: #4338ca;
  letter-spacing: -0.5px;
}

.header-text p {
  margin: 0;
  color: #5b21b6;
  font-size: 16px;
  line-height: 1.5;
  opacity: 0.9;
}

.header-actions {
  display: flex;
  gap: 12px;
  flex-shrink: 0;
}

/* 表单容器样式 */
.form-container {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.profile-form-content {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

/* 表单卡片样式 */
.form-card {
  background: var(--surface-card);
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  overflow: hidden;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.card-header {
  padding: 24px 32px;
  background: #f9fafb;
  border-bottom: 1px solid #e5e7eb;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.card-icon {
  font-size: 20px;
  color: #5b21b6;
}

.card-title h4 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #374151;
}

.card-content {
  padding: 32px;
}

/* 表单项提示文字 */
.field-hint {
  margin-top: 8px; /* D-G5：与开关拉开间距，避免旋钮遮住首字 */
  font-size: 12px;
  color: #6b7280;
  line-height: 1.4;
}

/* D-G5：开关与标签/提示之间加间距，旋钮不再压住文字。 */
:deep(.el-switch) {
  margin-bottom: 6px;
}

/* Element Plus 组件样式覆盖 */
:deep(.el-form-item__label) {
  font-weight: 500;
  color: #374151;
  font-size: 14px;
  margin-bottom: 8px;
}

:deep(.el-input__wrapper) {
  border-radius: 8px;
}

:deep(.el-select) {
  width: 100%;
}

:deep(.el-switch) {
  --el-switch-on-color: #5b21b6;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    gap: 16px;
  }

  .header-actions {
    width: 100%;
    justify-content: flex-end;
  }

  .form-header {
    padding: 24px;
  }

  .card-header {
    padding: 20px 24px;
  }

  .card-content {
    padding: 24px;
  }
}
</style>

/* Dark theme optimization - 与编辑资料页面完全一致 */ [data-theme="dark"]
.profile-form { background: transparent; } [data-theme="dark"] .form-header {
background: linear-gradient(135deg, rgba(30, 41, 59, 0.95) 0%, rgba(51, 65, 85,
0.9) 100%) !important; border: 1px solid rgba(99, 102, 241, 0.3) !important;
backdrop-filter: blur(10px); box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3), 0
2px 4px -1px rgba(0, 0, 0, 0.2) !important; } [data-theme="dark"] .header-text
h3 { color: #e2e8f0 !important; text-shadow: 0 2px 4px rgba(0, 0, 0, 0.5);
font-weight: 700 !important; } [data-theme="dark"] .header-text p { color:
#cbd5e1 !important; opacity: 0.9; } [data-theme="dark"] .form-card { background:
var(--color-gray-800, #1f2937); border-color: var(--color-gray-700, #374151); }
[data-theme="dark"] .form-card:hover { background: var(--color-gray-800,
#1f2937); border-color: var(--color-gray-600, #4b5563); } [data-theme="dark"]
.card-header { background: var(--color-gray-900, #111827); border-bottom-color:
var(--color-gray-700, #374151); } [data-theme="dark"] .card-icon { color:
var(--color-primary-400, #818cf8); } [data-theme="dark"] .card-title h4 { color:
var(--color-gray-100, #f3f4f6); } [data-theme="dark"] .field-hint { color:
var(--color-gray-400, #9ca3af); } [data-theme="dark"] .profile-form-content
:deep(.el-form-item__label) { color: var(--color-gray-200, #e5e7eb); }
[data-theme="dark"] .profile-form-content :deep(.el-input__wrapper) {
background-color: var(--color-gray-900, #111827); border-color:
var(--color-gray-600, #4b5563); } [data-theme="dark"] .profile-form-content
:deep(.el-input__wrapper:hover) { border-color: var(--color-primary-500,
#6366f1); } [data-theme="dark"] .profile-form-content :deep(.el-input__inner) {
color: var(--color-gray-100, #f3f4f6); background-color: transparent; }
[data-theme="dark"] .profile-form-content :deep(.el-textarea__inner) {
background-color: var(--color-gray-900, #111827); border-color:
var(--color-gray-600, #4b5563); color: var(--color-gray-100, #f3f4f6); }
[data-theme="dark"] .profile-form-content :deep(.el-textarea__inner:hover) {
border-color: var(--color-primary-500, #6366f1); } [data-theme="dark"]
.profile-form-content :deep(.el-input.is-disabled .el-input__wrapper) {
background-color: var(--color-gray-900, #111827); border-color:
var(--color-gray-700, #374151); } [data-theme="dark"] .profile-form-content
:deep(.el-input.is-disabled .el-input__inner) { color: var(--color-gray-500,
#6b7280); } [data-theme="dark"] .profile-form-content :deep(.el-input__prefix) {
color: var(--color-gray-400, #9ca3af); } [data-theme="dark"]
.profile-form-content :deep(.el-select .el-input__wrapper) { background-color:
var(--color-gray-900, #111827); border-color: var(--color-gray-600, #4b5563); }
[data-theme="dark"] .profile-form-content :deep(.el-select
.el-input__wrapper:hover) { border-color: var(--color-primary-500, #6366f1); }
[data-theme="dark"] .profile-form-content :deep(.el-select .el-input__inner) {
color: var(--color-gray-100, #f3f4f6); } /* 强制深色主题样式 -
更高优先级，与编辑资料页面完全一致 */ html[data-theme="dark"] .profile-form
.form-header, [data-theme="dark"] #pane-preferences .form-header,
[data-theme="dark"] .el-tab-pane .form-header { background:
linear-gradient(135deg, rgba(30, 41, 59, 0.95) 0%, rgba(51, 65, 85, 0.9) 100%)
!important; border: 1px solid rgba(99, 102, 241, 0.3) !important;
backdrop-filter: blur(10px); box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3), 0
2px 4px -1px rgba(0, 0, 0, 0.2) !important; } html[data-theme="dark"]
.profile-form .header-text h3, [data-theme="dark"] #pane-preferences
.header-text h3, [data-theme="dark"] .el-tab-pane .header-text h3 { color:
#e2e8f0 !important; text-shadow: 0 2px 4px rgba(0, 0, 0, 0.5); font-weight: 700
!important; } html[data-theme="dark"] .profile-form .header-text p,
[data-theme="dark"] #pane-preferences .header-text p, [data-theme="dark"]
.el-tab-pane .header-text p { color: #cbd5e1 !important; opacity: 0.9; }
html[data-theme="dark"] .profile-form .header-actions .el-button,
[data-theme="dark"] #pane-preferences .header-actions .el-button,
[data-theme="dark"] .el-tab-pane .header-actions .el-button { background-color:
rgba(51, 65, 85, 0.8) !important; border-color: rgba(99, 102, 241, 0.5)
!important; color: #e2e8f0 !important; } html[data-theme="dark"] .profile-form
.header-actions .el-button:hover, [data-theme="dark"] #pane-preferences
.header-actions .el-button:hover, [data-theme="dark"] .el-tab-pane
.header-actions .el-button:hover { background-color: rgba(99, 102, 241, 0.2)
!important; border-color: rgba(99, 102, 241, 0.7) !important; }
html[data-theme="dark"] .profile-form .header-actions .el-button--primary,
[data-theme="dark"] #pane-preferences .header-actions .el-button--primary,
[data-theme="dark"] .el-tab-pane .header-actions .el-button--primary {
background-color: rgba(99, 102, 241, 0.8) !important; border-color: rgba(99,
102, 241, 0.8) !important; color: #ffffff !important; } html[data-theme="dark"]
.profile-form .header-actions .el-button--primary:hover, [data-theme="dark"]
#pane-preferences .header-actions .el-button--primary:hover, [data-theme="dark"]
.el-tab-pane .header-actions .el-button--primary:hover { background-color:
rgba(99, 102, 241, 1) !important; border-color: rgba(99, 102, 241, 1)
!important; }
