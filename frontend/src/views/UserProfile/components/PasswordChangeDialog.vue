<template>
  <el-dialog
    ref="dialogRef"
    v-model="dialogVisible"
    title="修改密码"
    width="500px"
    :close-on-click-modal="false"
    role="dialog"
    aria-labelledby="password-dialog-title"
    aria-modal="true"
    @close="handleClose"
  >
    <el-form
      ref="formRef"
      :model="formData"
      :rules="rules"
      label-width="120px"
      role="form"
      aria-label="修改密码表单"
      @submit.prevent="handleSubmit"
    >
      <el-form-item label="当前密码" prop="currentPassword">
        <el-input
          v-model="formData.currentPassword"
          type="password"
          show-password
          placeholder="请输入当前密码"
          aria-label="当前密码"
          aria-describedby="current-password-hint"
          aria-required="true"
          autocomplete="current-password"
        />
        <span id="current-password-hint" class="sr-only"
          >请输入您的当前密码以验证身份</span
        >
      </el-form-item>

      <el-form-item label="新密码" prop="newPassword">
        <el-input
          v-model="formData.newPassword"
          type="password"
          show-password
          placeholder="请输入新密码"
          aria-label="新密码"
          aria-describedby="new-password-hint"
          aria-required="true"
          autocomplete="new-password"
        />
        <span id="new-password-hint" class="sr-only"
          >密码长度至少为6个字符，应包含字母和数字</span
        >
      </el-form-item>

      <el-form-item label="确认新密码" prop="confirmPassword">
        <el-input
          v-model="formData.confirmPassword"
          type="password"
          show-password
          placeholder="请再次输入新密码"
          aria-label="确认新密码"
          aria-describedby="confirm-password-hint"
          aria-required="true"
          autocomplete="new-password"
        />
        <span id="confirm-password-hint" class="sr-only"
          >请再次输入新密码以确认</span
        >
      </el-form-item>

      <!-- API Error Display -->
      <el-form-item v-if="apiError">
        <el-alert
          :title="apiError"
          type="error"
          :closable="true"
          role="alert"
          aria-live="assertive"
          @close="apiError = ''"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button
        :disabled="submitting"
        class="button-hover"
        aria-label="取消修改密码"
        @click="handleCancel"
      >
        取消
      </el-button>
      <el-button
        type="primary"
        :loading="loading"
        :disabled="submitting"
        class="button-hover"
        :aria-label="loading ? '正在提交密码修改' : '确认修改密码'"
        :aria-busy="loading"
        @click="handleSubmit"
      >
        确认
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("PasswordChangeDialog");
import { ref, reactive, watch, nextTick } from "vue";
import { useFocusTrap } from "@/composables/useKeyboardNavigation";

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(["update:modelValue", "submit", "cancel"]);

const dialogVisible = ref(props.modelValue);
const formRef = ref(null);
const loading = ref(false);
const dialogRef = ref(null);

// Set up focus trap for dialog
const { activate: activateFocusTrap, deactivate: deactivateFocusTrap } =
  useFocusTrap(dialogRef, {
    autoFocus: true,
    returnFocus: true,
    onEscape: () => {
      if (!loading.value) {
        handleCancel();
      }
    },
  });

const formData = reactive({
  currentPassword: "",
  newPassword: "",
  confirmPassword: "",
});

// Validation rules
const validatePasswordStrength = (rule, value, callback) => {
  if (!value) {
    callback();
    return;
  }

  // Check minimum length
  if (value.length < 6) {
    callback(new Error("密码长度至少为6个字符"));
    return;
  }

  // Check for at least one letter and one number for stronger passwords
  const hasLetter = /[a-zA-Z]/.test(value);
  const hasNumber = /[0-9]/.test(value);

  if (!hasLetter || !hasNumber) {
    callback(new Error("密码应包含字母和数字"));
    return;
  }

  callback();
};

const validateConfirmPassword = (rule, value, callback) => {
  if (!value) {
    callback(new Error("请再次输入新密码"));
    return;
  }

  if (value !== formData.newPassword) {
    callback(new Error("两次输入密码不一致"));
  } else {
    callback();
  }
};

const rules = {
  currentPassword: [
    { required: true, message: "请输入当前密码", trigger: "blur" },
  ],
  newPassword: [
    { required: true, message: "请输入新密码", trigger: "blur" },
    { min: 6, message: "密码长度至少为6个字符", trigger: "blur" },
    { validator: validatePasswordStrength, trigger: "blur" },
  ],
  confirmPassword: [
    { required: true, message: "请再次输入新密码", trigger: "blur" },
    { validator: validateConfirmPassword, trigger: "blur" },
  ],
};

// Watch for prop changes
watch(
  () => props.modelValue,
  (newVal) => {
    dialogVisible.value = newVal;
    if (newVal) {
      resetForm();
      // Activate focus trap when dialog opens
      nextTick(() => {
        activateFocusTrap();
      });
    } else {
      // Deactivate focus trap when dialog closes
      deactivateFocusTrap();
    }
  },
);

// Watch for dialog visibility changes
watch(dialogVisible, (newVal) => {
  emit("update:modelValue", newVal);
});

const resetForm = () => {
  formData.currentPassword = "";
  formData.newPassword = "";
  formData.confirmPassword = "";
  if (formRef.value) {
    formRef.value.clearValidate();
  }
};

const handleClose = () => {
  dialogVisible.value = false;
  resetForm();
};

const handleCancel = () => {
  emit("cancel");
  handleClose();
};

const submitting = ref(false); // Prevent duplicate submissions
const apiError = ref("");

const handleSubmit = async () => {
  // Prevent duplicate submissions
  if (submitting.value) {
    return;
  }

  try {
    // Clear previous API error
    apiError.value = "";

    await formRef.value.validate();
    loading.value = true;
    submitting.value = true;

    emit("submit", {
      currentPassword: formData.currentPassword,
      newPassword: formData.newPassword,
    });
  } catch (error) {
    log.error("表单验证失败:", error);
    // Validation errors are already shown inline by el-form
  }
};

const setApiError = (error) => {
  apiError.value = error;
  loading.value = false;
  submitting.value = false;
};

// Expose methods for parent component
const setLoading = (value) => {
  loading.value = value;
  if (!value) {
    submitting.value = false;
  }
};

const close = () => {
  handleClose();
};

defineExpose({
  setLoading,
  close,
  handleSubmit,
  loading,
  setApiError,
  submitting,
});
</script>

<style scoped>
/* profile.css is @deprecated/not imported; keep styles in this SFC. */

:deep(.el-dialog__header) {
  font-weight: var(--font-weight-semibold, 600);
  border-bottom: 1px solid var(--color-gray-200, #e5e7eb);
  padding-bottom: var(--spacing-4, 16px);
}

:deep(.el-dialog__body) {
  padding: var(--spacing-6, 24px);
}

:deep(.el-form-item__label) {
  font-weight: var(--font-weight-medium, 500);
  color: var(--color-gray-700, #374151);
}

:deep(.el-input__inner) {
  border-radius: var(--border-radius-md, 8px);
}

:deep(.el-button) {
  border-radius: var(--border-radius-md, 8px);
  padding: var(--spacing-2, 8px) var(--spacing-4, 16px);
}

/* Screen reader only content */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border-width: 0;
}
</style>
