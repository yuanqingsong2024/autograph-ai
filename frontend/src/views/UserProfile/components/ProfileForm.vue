<template>
  <div class="profile-form">
    <div class="form-header">
      <div class="header-content">
        <div class="header-text">
          <h3>编辑个人资料</h3>
          <p>更新您的个人信息和联系方式，让其他人更好地了解您</p>
        </div>
        <div class="header-actions">
          <el-button :icon="RefreshLeft" @click="resetForm">重置</el-button>
          <el-button
            type="primary"
            :loading="saving"
            :icon="Check"
            @click="handleSubmit"
          >
            保存更改
          </el-button>
        </div>
      </div>
    </div>

    <div class="form-container">
      <el-form
        ref="formRef"
        :model="formData"
        :rules="rules"
        label-position="top"
        class="profile-form-content"
      >
        <!-- 基本信息卡片 -->
        <div class="form-card">
          <div class="card-header card-header-enhanced">
            <div class="card-header-content">
              <div class="card-header-icon-wrapper">
                <el-icon class="card-header-icon"><User /></el-icon>
              </div>
              <div class="card-header-text">
                <h4 class="card-header-title">基本信息</h4>
              </div>
            </div>
          </div>
          <div class="card-content">
            <el-row :gutter="32">
              <el-col :span="12">
                <el-form-item label="用户名" prop="username">
                  <el-input
                    v-model="formData.username"
                    placeholder="请输入用户名"
                    size="large"
                  >
                    <template #prefix>
                      <el-icon><User /></el-icon>
                    </template>
                  </el-input>
                  <div class="field-hint">用于登录和显示的唯一标识</div>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="邮箱地址" prop="email">
                  <el-input
                    v-model="formData.email"
                    placeholder="请输入邮箱地址"
                    type="email"
                    size="large"
                    :disabled="true"
                  >
                    <template #prefix>
                      <el-icon><Message /></el-icon>
                    </template>
                  </el-input>
                  <div class="field-hint">邮箱地址创建后不可修改</div>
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
const log = createLogger("ProfileForm");
import { ref, reactive, computed, watch, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { useUserStore } from "@/stores/user";
import {
  User,
  Message,
  InfoFilled,
  Check,
  RefreshLeft,
} from "@element-plus/icons-vue";

const userStore = useUserStore();
const formRef = ref(null);
const saving = ref(false);

// Props
const props = defineProps({
  initialData: {
    type: Object,
    default: () => ({
      username: "",
      email: "",
      bio: "",
    }),
  },
});

// Emit
const emit = defineEmits(["update:success", "update:error"]);

// Form data
const formData = reactive({
  username: "",
  email: "",
  bio: "",
});

// Original data for change detection
const originalData = reactive({
  username: "",
  email: "",
  bio: "",
});

// Validation rules
const rules = {
  username: [
    {
      required: true,
      message: "请输入用户名",
      trigger: "blur",
    },
    {
      min: 2,
      max: 50,
      message: "用户名长度应在 2 到 50 个字符之间",
      trigger: "blur",
    },
    {
      pattern: /^[a-zA-Z0-9_\u4e00-\u9fa5]+$/,
      message: "用户名只能包含字母、数字、下划线和中文",
      trigger: "blur",
    },
  ],
  bio: [
    {
      max: 200,
      message: "个人简介不能超过 200 个字符",
      trigger: "blur",
    },
  ],
};

// Computed: Check if form has changes
const hasChanges = computed(() => {
  return (
    formData.username !== originalData.username ||
    formData.bio !== originalData.bio
  );
});

// Initialize form data
const initializeForm = () => {
  const userData = props.initialData || userStore.userInfo;

  formData.username = userData.username || "";
  formData.email = userData.email || "";
  formData.bio = userData.bio || "";

  // Store original data
  originalData.username = formData.username;
  originalData.email = formData.email;
  originalData.bio = formData.bio;
};

const submitting = ref(false);
const apiErrors = ref({});

// Handle form submission
const handleSubmit = async () => {
  if (!formRef.value) return;

  if (submitting.value) {
    ElMessage.warning("正在保存中，请稍候...");
    return;
  }

  try {
    apiErrors.value = {};
    await formRef.value.validate();

    if (!hasChanges.value) {
      ElMessage.info("没有需要保存的更改");
      return;
    }

    saving.value = true;
    submitting.value = true;

    const updateData = {};
    if (formData.username !== originalData.username) {
      updateData.username = formData.username;
    }
    if (formData.bio !== originalData.bio) {
      updateData.bio = formData.bio;
    }

    const result = await userStore.updateUserInfo(updateData);

    if (result.success) {
      originalData.username = formData.username;
      originalData.bio = formData.bio;

      ElMessage.success("个人资料更新成功");
      emit("update:success", result.data);
    } else {
      throw new Error(result.error || "更新失败");
    }
  } catch (error) {
    log.error("保存个人资料失败:", error);

    if (error.errors) {
      return;
    }

    if (error.response?.data?.errors) {
      apiErrors.value = error.response.data.errors;
      const firstError = Object.values(apiErrors.value)[0];
      if (firstError) {
        ElMessage.error(Array.isArray(firstError) ? firstError[0] : firstError);
      }
    } else {
      let errorMsg = "保存失败，请重试";

      if (error.message) {
        if (
          error.message.includes("网络") ||
          error.message.includes("Network")
        ) {
          errorMsg = "网络连接失败，请检查网络后重试";
        } else if (
          error.message.includes("超时") ||
          error.message.includes("timeout")
        ) {
          errorMsg = "请求超时，请重试";
        } else {
          errorMsg = error.message;
        }
      }

      ElMessage.error(errorMsg);
    }

    emit("update:error", error);
  } finally {
    saving.value = false;
    submitting.value = false;
  }
};

// Reset form
const resetForm = () => {
  formData.username = originalData.username;
  formData.email = originalData.email;
  formData.bio = originalData.bio;
  formRef.value?.clearValidate();
  ElMessage.info("已重置表单");
};

// Watch for prop changes
watch(
  () => props.initialData,
  () => {
    initializeForm();
  },
  { deep: true },
);

// Initialize on mount
onMounted(() => {
  initializeForm();
});

// Expose methods for parent component
defineExpose({
  validate: () => formRef.value?.validate(),
  resetFields: () => formRef.value?.resetFields(),
  hasChanges: () => hasChanges.value,
});
</script>

<style scoped>
/* 样式已迁移到 @/styles/components/cards.css，通过主入口自动加载 */

.profile-form {
  padding: 0;
  max-width: 100%;
}

.form-header {
  margin-bottom: var(--spacing-8, 32px);
  padding: var(--spacing-8, 32px);
  background: linear-gradient(
    135deg,
    var(--color-primary-50, #f0f4ff) 0%,
    var(--color-primary-100, #e0e7ff) 100%
  );
  border-radius: var(--border-radius-xl, 12px);
  border: 1px solid var(--color-primary-200, #c7d2fe);
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--spacing-6, 24px);
}

.header-text h3 {
  margin: 0 0 var(--spacing-2, 8px) 0;
  font-size: var(--font-size-2xl, 24px);
  font-weight: var(--font-weight-bold, 700);
  color: var(--color-primary-700, #4338ca);
}

.header-text p {
  margin: 0;
  color: var(--color-primary-600, #5b21b6);
  font-size: var(--font-size-base, 16px);
  line-height: 1.5;
}

.header-actions {
  display: flex;
  gap: var(--spacing-3, 12px);
  flex-shrink: 0;
}

.form-container {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-8, 32px);
}

.form-card {
  background: var(--surface-card);
  border-radius: var(--border-radius-xl, 12px);
  border: 1px solid var(--color-border-light, #e5e7eb);
  box-shadow:
    0 4px 6px -1px rgba(0, 0, 0, 0.1),
    0 2px 4px -1px rgba(0, 0, 0, 0.06);
  overflow: hidden;
  transition: all 0.3s ease;
}

.form-card:hover {
  box-shadow:
    0 10px 15px -3px rgba(0, 0, 0, 0.1),
    0 4px 6px -2px rgba(0, 0, 0, 0.05);
  transform: translateY(-2px);
}

.card-header {
  border-bottom: 1px solid var(--color-border-light, #e5e7eb);
}

.card-header-title {
  font-size: var(--font-size-lg, 18px);
}

.card-content {
  padding: var(--spacing-8, 32px);
}

.field-hint {
  margin-top: var(--spacing-1, 4px);
  font-size: var(--font-size-sm, 14px);
  color: var(--color-text-tertiary, #9ca3af);
  line-height: 1.4;
}

/* Element Plus 样式覆盖 */
.profile-form-content :deep(.el-form-item) {
  margin-bottom: var(--spacing-6, 24px);
}

.profile-form-content :deep(.el-form-item__label) {
  font-weight: var(--font-weight-semibold, 600);
  color: var(--color-text-primary, #1f2937);
  font-size: var(--font-size-sm, 14px);
  margin-bottom: var(--spacing-2, 8px);
  line-height: 1.4;
}

.profile-form-content :deep(.el-input__wrapper) {
  border-radius: var(--border-radius-lg, 8px);
  border: 2px solid var(--color-border-light, #e5e7eb);
  transition: all 0.3s ease;
  padding: var(--spacing-3, 12px) var(--spacing-4, 16px);
}

.profile-form-content :deep(.el-input__wrapper:hover) {
  border-color: var(--color-primary-300, #a5b4fc);
}

.profile-form-content :deep(.el-input__wrapper.is-focus) {
  border-color: var(--color-primary-500, #6366f1);
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}

.profile-form-content :deep(.el-textarea__inner) {
  border-radius: var(--border-radius-lg, 8px);
  border: 2px solid var(--color-border-light, #e5e7eb);
  transition: all 0.3s ease;
  padding: var(--spacing-4, 16px);
  font-family: inherit;
  line-height: 1.6;
}

.profile-form-content :deep(.el-textarea__inner:hover) {
  border-color: var(--color-primary-300, #a5b4fc);
}

.profile-form-content :deep(.el-textarea__inner:focus) {
  border-color: var(--color-primary-500, #6366f1);
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}

.profile-form-content :deep(.el-input.is-disabled .el-input__wrapper) {
  background-color: var(--color-bg-soft, #f9fafb);
  border-color: var(--color-border-light, #e5e7eb);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    align-items: stretch;
  }

  .header-actions {
    justify-content: flex-end;
  }

  .card-content {
    padding: var(--spacing-6, 24px);
  }

  .form-header {
    padding: var(--spacing-6, 24px);
  }
}

/* ===== 深色主题综合修复 ===== */

/* Card Header 深色主题 - Enhanced system handles most styling */
[data-theme="dark"] .card-header {
  border-bottom-color: #374151 !important;
}

/* 卡片背景统一 */
html[data-theme="dark"] .profile-form .form-card,
html[data-theme="dark"] .form-card,
[data-theme="dark"] .profile-form .form-card,
[data-theme="dark"] .form-card {
  background: #1f2937 !important;
  background-color: #1f2937 !important;
  border-color: #374151 !important;
}

/* 卡片内容区域背景 */
html[data-theme="dark"] .profile-form .card-content,
html[data-theme="dark"] .form-card .card-content,
html[data-theme="dark"] .card-content,
[data-theme="dark"] .profile-form .card-content,
[data-theme="dark"] .form-card .card-content,
[data-theme="dark"] .card-content {
  background: #1f2937 !important;
  background-color: #1f2937 !important;
}
</style>

/* ===== 深色主题全面优化 ===== */ /* 页面背景 */ [data-theme="dark"]
.profile-form { background: transparent; } /* 顶部Header区域 */
html[data-theme="dark"] .profile-form .form-header, [data-theme="dark"]
.profile-form .form-header, [data-theme="dark"] #pane-edit .form-header,
[data-theme="dark"] .el-tab-pane .form-header { background:
linear-gradient(135deg, rgba(30, 41, 59, 0.95) 0%, rgba(51, 65, 85, 0.9) 100%)
!important; border: 1px solid rgba(99, 102, 241, 0.3) !important;
backdrop-filter: blur(10px); } html[data-theme="dark"] .profile-form
.header-text h3, [data-theme="dark"] .header-text h3, [data-theme="dark"]
#pane-edit .header-text h3, [data-theme="dark"] .el-tab-pane .header-text h3 {
color: #e2e8f0 !important; text-shadow: 0 1px 2px rgba(0, 0, 0, 0.5); }
html[data-theme="dark"] .profile-form .header-text p, [data-theme="dark"]
.header-text p, [data-theme="dark"] #pane-edit .header-text p,
[data-theme="dark"] .el-tab-pane .header-text p { color: #cbd5e1 !important; }
/* Header按钮 */ html[data-theme="dark"] .profile-form .header-actions
.el-button, [data-theme="dark"] .header-actions .el-button, [data-theme="dark"]
#pane-edit .header-actions .el-button, [data-theme="dark"] .el-tab-pane
.header-actions .el-button { background-color: rgba(51, 65, 85, 0.8) !important;
border-color: rgba(99, 102, 241, 0.5) !important; color: #e2e8f0 !important; }
html[data-theme="dark"] .profile-form .header-actions .el-button:hover,
[data-theme="dark"] .header-actions .el-button:hover, [data-theme="dark"]
#pane-edit .header-actions .el-button:hover, [data-theme="dark"] .el-tab-pane
.header-actions .el-button:hover { background-color: rgba(99, 102, 241, 0.2)
!important; border-color: rgba(99, 102, 241, 0.7) !important; }
html[data-theme="dark"] .profile-form .header-actions .el-button--primary,
[data-theme="dark"] .header-actions .el-button--primary, [data-theme="dark"]
#pane-edit .header-actions .el-button--primary, [data-theme="dark"] .el-tab-pane
.header-actions .el-button--primary { background-color: rgba(99, 102, 241, 0.8)
!important; border-color: rgba(99, 102, 241, 0.8) !important; color: #ffffff
!important; } html[data-theme="dark"] .profile-form .header-actions
.el-button--primary:hover, [data-theme="dark"] .header-actions
.el-button--primary:hover, [data-theme="dark"] #pane-edit .header-actions
.el-button--primary:hover, [data-theme="dark"] .el-tab-pane .header-actions
.el-button--primary:hover { background-color: rgba(99, 102, 241, 1) !important;
border-color: rgba(99, 102, 241, 1) !important; } /* 表单卡片背景 */
html[data-theme="dark"] .profile-form .form-card, html[data-theme="dark"]
.form-card, [data-theme="dark"] .profile-form .form-card, [data-theme="dark"]
.form-card, [data-theme="dark"] #pane-edit .form-card, [data-theme="dark"]
.el-tab-pane .form-card { background: #1f2937 !important; background-color:
#1f2937 !important; border-color: #374151 !important; } html[data-theme="dark"]
.profile-form .form-card:hover, html[data-theme="dark"] .form-card:hover,
[data-theme="dark"] .profile-form .form-card:hover, [data-theme="dark"]
.form-card:hover { background: #1f2937 !important; border-color: #4b5563
!important; } /* 提示文字 */ html[data-theme="dark"] .field-hint,
[data-theme="dark"] .field-hint { color: #9ca3af !important; } /* 表单标签 */
html[data-theme="dark"] .profile-form-content :deep(.el-form-item__label),
[data-theme="dark"] .profile-form-content :deep(.el-form-item__label) { color:
#e5e7eb !important; } /* 输入框 */ html[data-theme="dark"] .profile-form-content
:deep(.el-input__wrapper), [data-theme="dark"] .profile-form-content
:deep(.el-input__wrapper) { background-color: #111827 !important; border-color:
#4b5563 !important; } html[data-theme="dark"] .profile-form-content
:deep(.el-input__wrapper:hover), [data-theme="dark"] .profile-form-content
:deep(.el-input__wrapper:hover) { border-color: #6366f1 !important; }
html[data-theme="dark"] .profile-form-content :deep(.el-input__inner),
[data-theme="dark"] .profile-form-content :deep(.el-input__inner) { color:
#f3f4f6 !important; background-color: transparent !important; } /* 文本域 */
html[data-theme="dark"] .profile-form-content :deep(.el-textarea__inner),
[data-theme="dark"] .profile-form-content :deep(.el-textarea__inner) {
background-color: #111827 !important; border-color: #4b5563 !important; color:
#f3f4f6 !important; } html[data-theme="dark"] .profile-form-content
:deep(.el-textarea__inner:hover), [data-theme="dark"] .profile-form-content
:deep(.el-textarea__inner:hover) { border-color: #6366f1 !important; } /*
禁用状态输入框 */ html[data-theme="dark"] .profile-form-content
:deep(.el-input.is-disabled .el-input__wrapper), [data-theme="dark"]
.profile-form-content :deep(.el-input.is-disabled .el-input__wrapper) {
background-color: #111827 !important; border-color: #374151 !important; }
html[data-theme="dark"] .profile-form-content :deep(.el-input.is-disabled
.el-input__inner), [data-theme="dark"] .profile-form-content
:deep(.el-input.is-disabled .el-input__inner) { color: #6b7280 !important; } /*
输入框前缀图标 */ html[data-theme="dark"] .profile-form-content
:deep(.el-input__prefix), [data-theme="dark"] .profile-form-content
:deep(.el-input__prefix) { color: #9ca3af !important; }
