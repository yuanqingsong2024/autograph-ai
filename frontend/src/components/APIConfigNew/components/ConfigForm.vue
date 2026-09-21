<template>
  <div class="config-form">
    <el-form label-position="top" size="default" @submit.prevent>
      <!-- 隐藏字段防止密码管理器 -->
      <input
        type="password"
        style="display: none"
        autocomplete="new-password"
      />
      <input type="text" style="display: none" autocomplete="off" />

      <div class="form-fields">
        <!-- 必填字段 - Requirements 2.4 -->
        <el-form-item
          v-for="field in service.required_fields"
          :key="`${service.id}-${field}`"
          :class="['form-field', { 'has-error': fieldErrors[field] }]"
        >
          <template #label>
            <div class="form-label-wrapper">
              <span>{{ getFieldLabel(field) }}</span>
              <el-tooltip
                v-if="service.field_hints && service.field_hints[field]"
                :content="service.field_hints[field]"
                placement="top"
                effect="light"
                :popper-class="'api-config-tooltip'"
              >
                <el-icon class="help-icon"><QuestionFilled /></el-icon>
              </el-tooltip>
            </div>
          </template>
          <div class="field-wrapper">
            <el-input
              :model-value="modelValue[field]"
              :type="isPasswordField(field) ? 'password' : 'text'"
              :placeholder="getPlaceholder(field)"
              :show-password="isPasswordField(field)"
              :class="{ 'is-error': fieldErrors[field] }"
              clearable
              autocomplete="new-password"
              data-form-type="other"
              data-lpignore="true"
              @update:model-value="updateField(field, $event)"
              @blur="validateField(field)"
            >
              <template #suffix>
                <el-icon
                  v-if="fieldValidated[field] && !fieldErrors[field]"
                  class="validation-icon success"
                >
                  <CircleCheck />
                </el-icon>
                <el-icon
                  v-if="fieldErrors[field]"
                  class="validation-icon error"
                >
                  <CircleClose />
                </el-icon>
              </template>
            </el-input>

            <!-- 内联验证反馈 - Requirements 2.4, 3.5 -->
            <transition name="error-slide">
              <div v-if="fieldErrors[field]" class="field-error">
                <el-icon><WarningFilled /></el-icon>
                {{ fieldErrors[field] }}
              </div>
            </transition>

            <!-- 字段提示和帮助文本 - Requirements 2.4 -->
            <div
              v-if="
                field === 'api_key' && service.configured && !modelValue[field]
              "
              class="field-hint success"
            >
              <el-icon><CircleCheck /></el-icon>
              API密钥已安全保存，留空表示保持原密钥不变
            </div>
            <div
              v-else-if="service.field_hints && service.field_hints[field]"
              class="field-hint"
            >
              <el-icon><InfoFilled /></el-icon>
              {{ service.field_hints[field] }}
            </div>
          </div>
        </el-form-item>

        <!-- 可选字段 - Requirements 2.4 -->
        <el-form-item
          v-for="field in service.optional_fields"
          :key="`${service.id}-${field}-optional`"
          :class="[
            'form-field',
            'optional',
            { 'has-error': fieldErrors[field] },
          ]"
        >
          <template #label>
            <div class="form-label-wrapper">
              <span>{{ getFieldLabel(field) }}</span>
              <el-tag type="info" size="small" class="optional-tag"
                >可选</el-tag
              >
              <el-tooltip
                v-if="service.field_hints && service.field_hints[field]"
                :content="service.field_hints[field]"
                placement="top"
                effect="light"
                :popper-class="'api-config-tooltip'"
              >
                <el-icon class="help-icon"><QuestionFilled /></el-icon>
              </el-tooltip>
            </div>
          </template>
          <div class="field-wrapper">
            <el-input
              :model-value="modelValue[field]"
              :type="isPasswordField(field) ? 'password' : 'text'"
              :placeholder="getPlaceholder(field)"
              :show-password="isPasswordField(field)"
              :class="{ 'is-error': fieldErrors[field] }"
              clearable
              autocomplete="new-password"
              data-form-type="other"
              data-lpignore="true"
              @update:model-value="updateField(field, $event)"
              @blur="validateField(field)"
            >
              <template #suffix>
                <el-icon
                  v-if="
                    fieldValidated[field] &&
                    !fieldErrors[field] &&
                    modelValue[field]
                  "
                  class="validation-icon success"
                >
                  <CircleCheck />
                </el-icon>
              </template>
            </el-input>

            <!-- 内联验证反馈 -->
            <transition name="error-slide">
              <div v-if="fieldErrors[field]" class="field-error">
                <el-icon><WarningFilled /></el-icon>
                {{ fieldErrors[field] }}
              </div>
            </transition>

            <!-- 字段提示和帮助文本 -->
            <div
              v-if="service.field_hints && service.field_hints[field]"
              class="field-hint"
            >
              <el-icon><InfoFilled /></el-icon>
              {{ service.field_hints[field] }}
            </div>
          </div>
        </el-form-item>
      </div>

      <!-- 配置预览 - Requirements 9.5 -->
      <div v-if="hasChanges" class="config-preview">
        <div class="preview-header">
          <el-icon><View /></el-icon>
          <span>配置预览</span>
        </div>
        <div class="preview-content">
          <div v-for="field in allFields" :key="field" class="preview-item">
            <span class="preview-label">{{ getFieldLabel(field) }}:</span>
            <span class="preview-value">
              {{ maskSensitiveValue(field, modelValue[field]) || "（未设置）" }}
            </span>
            <el-tag
              v-if="isFieldChanged(field)"
              type="warning"
              size="small"
              class="change-indicator"
            >
              已修改
            </el-tag>
          </div>
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="form-actions">
        <el-button
          type="primary"
          :loading="testing"
          :disabled="!canTest"
          @click="$emit('test')"
        >
          <el-icon v-if="!testing"><Connection /></el-icon>
          测试连接
        </el-button>
        <el-button
          type="success"
          :loading="saving"
          :disabled="!canSave"
          @click="$emit('save')"
        >
          <el-icon v-if="!saving"><Check /></el-icon>
          保存配置
        </el-button>
      </div>
    </el-form>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from "vue";
import {
  Check,
  Connection,
  CircleCheck,
  CircleClose,
  WarningFilled,
  InfoFilled,
  QuestionFilled,
  View,
} from "@element-plus/icons-vue";
import { ElTooltip, ElTag } from "element-plus";

const props = defineProps({
  service: { type: Object, required: true },
  modelValue: { type: Object, required: true },
  testing: { type: Boolean, default: false },
  saving: { type: Boolean, default: false },
});

const emit = defineEmits(["update:modelValue", "test", "save"]);

// 字段验证状态 - Requirements 2.4, 3.5
const fieldErrors = reactive({});
const fieldValidated = reactive({});

const canTest = computed(() => props.service.configured || hasRequiredFields());
const canSave = computed(() => {
  // 检查是否有验证错误
  const hasErrors = Object.values(fieldErrors).some((error) => error);
  if (hasErrors) return false;
  return props.service.configured || hasRequiredFields();
});

function hasRequiredFields() {
  if (!props.service.required_fields?.length) return true;
  return props.service.required_fields.every(
    (field) => props.modelValue[field],
  );
}

function updateField(field, value) {
  emit("update:modelValue", { ...props.modelValue, [field]: value });
  // 清除该字段的错误
  if (fieldErrors[field]) {
    delete fieldErrors[field];
  }
}

// 内联验证反馈 - Requirements 2.4, 3.5
function validateField(field) {
  const value = props.modelValue[field];
  const isRequired = props.service.required_fields?.includes(field);

  // 标记为已验证
  fieldValidated[field] = true;

  // 必填字段验证
  if (isRequired && !value && !props.service.configured) {
    fieldErrors[field] = "此字段为必填项";
    return false;
  }

  // API密钥格式验证
  if (field === "api_key" && value) {
    if (value.length < 10) {
      fieldErrors[field] = "API密钥长度不能少于10个字符";
      return false;
    }
    if (!/^[a-zA-Z0-9_-]+$/.test(value)) {
      fieldErrors[field] = "API密钥只能包含字母、数字、下划线和连字符";
      return false;
    }
  }

  // URL格式验证
  if (field === "base_url" && value) {
    try {
      new URL(value);
    } catch {
      fieldErrors[field] = "请输入有效的URL地址";
      return false;
    }
  }

  // 清除错误
  if (fieldErrors[field]) {
    delete fieldErrors[field];
  }
  return true;
}

function isPasswordField(field) {
  return (
    field.toLowerCase().includes("key") ||
    field.toLowerCase().includes("secret") ||
    field.toLowerCase().includes("password")
  );
}

function getFieldLabel(field) {
  const labels = {
    api_key: "API密钥",
    api_secret: "API密钥",
    agent_id: "智能体ID",
    base_url: "API基础URL",
  };
  return labels[field] || field;
}

function getPlaceholder(field) {
  if (
    (field === "api_key" || field === "api_secret") &&
    props.service.configured
  ) {
    return "密钥已安全保存，如需修改请输入新密钥";
  }
  const placeholders = {
    api_key: `请输入${props.service.name}的API密钥`,
    api_secret: `请输入${props.service.name}的API密钥`,
    agent_id: "请输入智能体ID（可选）",
    base_url: "请输入API基础URL（可选）",
  };
  return placeholders[field] || `请输入${field}`;
}

// 配置预览相关函数 - Requirements 9.5
const allFields = computed(() => [
  ...(props.service.required_fields || []),
  ...(props.service.optional_fields || []),
]);

const hasChanges = computed(() => {
  return allFields.value.some((field) => props.modelValue[field]);
});

function maskSensitiveValue(field, value) {
  if (!value) return "";
  if (isPasswordField(field)) {
    // 显示前4个和后4个字符，中间用*代替
    if (value.length <= 8) return "****";
    return value.substring(0, 4) + "****" + value.substring(value.length - 4);
  }
  return value;
}

function isFieldChanged(field) {
  // 如果是新配置，所有填写的字段都是"已修改"
  if (!props.service.configured) {
    return !!props.modelValue[field];
  }
  // 如果是已配置的服务，只有非空的字段才算修改
  return !!props.modelValue[field];
}
</script>

<style scoped>
/* 优化表单布局和间距 - Requirements 2.4 */
.config-form {
  padding-top: 16px;
}

.form-fields {
  display: flex;
  flex-direction: column;
  gap: 20px; /* 优化间距 */
}

.form-field {
  margin-bottom: 0;
}

/* 移除可选字段的伪元素，因为已经有可选标签了 */
.form-field.optional :deep(.el-form-item__label)::after {
  content: none;
}

.form-field :deep(.el-form-item__label) {
  font-size: 13px;
  font-weight: 600; /* 加粗标签 */
  color: var(--text-regular, #606266);
  padding-bottom: 8px; /* 增加间距 */
  line-height: 1.4;
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100%; /* 确保标签占满宽度 */
}

/* 表单标签包装器 - 优化布局防止文字换行 */
.form-label-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  flex-wrap: nowrap; /* 防止换行 */
}

.form-label-wrapper span {
  flex-shrink: 0; /* 标签文字不收缩 */
  white-space: nowrap; /* 不换行 */
}

/* 帮助图标 - Requirements 9.2 */
.help-icon {
  font-size: 14px;
  color: #909399;
  cursor: help;
  transition: all 0.3s ease;
  flex-shrink: 0;
  margin-left: 2px;
}

.help-icon:hover {
  color: #667eea;
  transform: scale(1.1);
}

/* 可选字段后面的"（可选）"文字 - 移除，因为已有标签 */
.form-field.optional :deep(.el-form-item__content)::before {
  content: none;
}

/* 可选标签 - 优化样式 */
.optional-tag {
  font-size: 10px;
  padding: 1px 6px;
  height: 18px;
  line-height: 16px;
  border-radius: 9px;
  flex-shrink: 0;
  white-space: nowrap;
  margin-left: 2px;
}

.field-wrapper {
  width: 100%;
}

/* 输入框样式优化 */
.form-field :deep(.el-input__wrapper) {
  border-radius: 8px;
  box-shadow: 0 0 0 1px var(--border-color, #dcdfe6) inset;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  padding: 0 12px;
}

.form-field :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--border-hover, #c0c4cc) inset;
}

.form-field :deep(.el-input.is-focus .el-input__wrapper) {
  box-shadow:
    0 0 0 1px #667eea inset,
    0 0 0 3px rgba(64, 158, 255, 0.15);
}

/* 错误状态样式 - Requirements 3.5 */
.form-field.has-error :deep(.el-input__wrapper),
.form-field :deep(.el-input.is-error .el-input__wrapper) {
  box-shadow: 0 0 0 1px #ef4444 inset;
}

.form-field.has-error :deep(.el-input.is-focus .el-input__wrapper),
.form-field :deep(.el-input.is-error.is-focus .el-input__wrapper) {
  box-shadow:
    0 0 0 1px #ef4444 inset,
    0 0 0 3px rgba(245, 108, 108, 0.15);
}

.form-field :deep(.el-input__inner) {
  height: 38px; /* 增加高度 */
  line-height: 38px;
  font-size: 14px;
}

/* 验证图标 - Requirements 2.4 */
.validation-icon {
  font-size: 16px;
  margin-right: 4px;
}

.validation-icon.success {
  color: #10b981;
}

.validation-icon.error {
  color: #ef4444;
}

/* 内联错误反馈 - Requirements 2.4, 3.5 */
.field-error {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 8px 12px;
  background: rgba(245, 108, 108, 0.1);
  border: 1px solid rgba(245, 108, 108, 0.3);
  border-radius: 6px;
  color: #ef4444;
  font-size: 12px;
  line-height: 1.5;
}

.field-error .el-icon {
  font-size: 14px;
  flex-shrink: 0;
}

/* 错误滑入动画 */
.error-slide-enter-active,
.error-slide-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.error-slide-enter-from {
  opacity: 0;
  transform: translateY(-8px);
}

.error-slide-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

/* 字段提示和帮助文本 - Requirements 2.4, 2.1, 2.2, 2.3, 2.4 */
.field-hint {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 8px;
  padding: 8px 12px;
  /* 浅色主题使用明确的浅色背景 - Requirements 2.1 */
  background: #f0f7ff;
  border: 1px solid rgba(64, 158, 255, 0.2);
  border-radius: 6px;
  font-size: 12px;
  /* 确保文字颜色与背景有足够对比度 - Requirements 2.2 */
  color: #606266;
  line-height: 1.6;
}

.field-hint .el-icon {
  font-size: 14px;
  flex-shrink: 0;
  margin-top: 2px;
  color: #667eea;
}

.field-hint.success {
  background: #f0f9eb;
  border-color: rgba(103, 194, 58, 0.25);
  color: #529b2e;
}

.field-hint.success .el-icon {
  color: #10b981;
}

/* 配置预览 - Requirements 9.5 */
.config-preview {
  margin-top: 20px;
  padding: 16px;
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.05) 0%,
    rgba(118, 75, 162, 0.03) 100%
  );
  border: 1px solid rgba(102, 126, 234, 0.15);
  border-radius: 10px;
}

.preview-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #667eea;
  margin-bottom: 12px;
}

.preview-header .el-icon {
  font-size: 16px;
}

.preview-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.preview-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.6);
  border-radius: 6px;
  font-size: 13px;
}

.preview-label {
  font-weight: 600;
  color: var(--text-regular, #606266);
  min-width: 100px;
}

.preview-value {
  flex: 1;
  color: var(--text-secondary, #909399);
  word-break: break-all;
  font-family: "Monaco", "Menlo", "Ubuntu Mono", monospace;
}

.change-indicator {
  flex-shrink: 0;
}

.form-actions {
  display: flex;
  gap: 8px;
  margin-top: 20px;
  padding-top: 18px;
  border-top: 1px solid var(--border-light, #f0f2f5);
  box-sizing: border-box;
  flex-wrap: nowrap;
}

.form-actions :deep(.el-button) {
  flex: 1 1 auto;
  min-width: 0;
  max-width: 110px;
  height: 32px;
  font-size: 12px;
  font-weight: 500;
  border-radius: 8px;
  transition: all 0.25s ease;
  padding: 0 10px;
  white-space: nowrap;
}

.form-actions :deep(.el-button--primary) {
  background: linear-gradient(135deg, #667eea 0%, #337ecc 100%);
  border: none;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.3);
}

.form-actions :deep(.el-button--primary:hover) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.4);
}

.form-actions :deep(.el-button--primary:disabled) {
  background: #a0cfff;
  box-shadow: none;
  transform: none;
}

.form-actions :deep(.el-button--success) {
  background: linear-gradient(135deg, #10b981 0%, #529b2e 100%);
  border: none;
  box-shadow: 0 2px 8px rgba(103, 194, 58, 0.3);
}

.form-actions :deep(.el-button--success:hover) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(103, 194, 58, 0.4);
}

.form-actions :deep(.el-button--success:disabled) {
  background: #b3e19d;
  box-shadow: none;
  transform: none;
}

/* 暗色主题 - Requirements 8.1, 8.2, 8.3 */
html.dark .form-field :deep(.el-form-item__label),
.dark .form-field :deep(.el-form-item__label),
[data-theme="dark"] .form-field :deep(.el-form-item__label) {
  color: #e5e7eb; /* 统一文字颜色 */
}

html.dark .form-field :deep(.el-input__wrapper),
.dark .form-field :deep(.el-input__wrapper),
[data-theme="dark"] .form-field :deep(.el-input__wrapper) {
  background: #374151;
  box-shadow: 0 0 0 1px #4b5563 inset; /* 统一边框颜色 */
}

html.dark .form-field :deep(.el-input__wrapper:hover),
.dark .form-field :deep(.el-input__wrapper:hover),
[data-theme="dark"] .form-field :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px #6b7280 inset;
}

html.dark .form-field :deep(.el-input.is-focus .el-input__wrapper),
.dark .form-field :deep(.el-input.is-focus .el-input__wrapper),
[data-theme="dark"] .form-field :deep(.el-input.is-focus .el-input__wrapper) {
  box-shadow:
    0 0 0 1px #667eea inset,
    0 0 0 3px rgba(102, 126, 234, 0.25);
}

html.dark .form-field.has-error :deep(.el-input__wrapper),
.dark .form-field.has-error :deep(.el-input__wrapper),
[data-theme="dark"] .form-field.has-error :deep(.el-input__wrapper) {
  box-shadow: 0 0 0 1px #f87171 inset;
}

html.dark .form-field :deep(.el-input__inner),
.dark .form-field :deep(.el-input__inner),
[data-theme="dark"] .form-field :deep(.el-input__inner) {
  color: #f3f4f6; /* 统一文字颜色 */
}

html.dark .form-field :deep(.el-input__inner::placeholder),
.dark .form-field :deep(.el-input__inner::placeholder),
[data-theme="dark"] .form-field :deep(.el-input__inner::placeholder) {
  color: #6b7280;
}

html.dark .field-error,
.dark .field-error,
[data-theme="dark"] .field-error {
  background: rgba(248, 113, 113, 0.15);
  border-color: rgba(248, 113, 113, 0.4);
  color: #f87171;
}

/* 深色主题提示框样式 - Requirements 2.3 */
html.dark .field-hint,
.dark .field-hint,
[data-theme="dark"] .field-hint {
  background: rgba(64, 158, 255, 0.1);
  border-color: rgba(64, 158, 255, 0.25);
  color: #9ca3af; /* 统一文字颜色 */
}

html.dark .field-hint .el-icon,
.dark .field-hint .el-icon,
[data-theme="dark"] .field-hint .el-icon {
  color: #60a5fa;
}

html.dark .field-hint.success,
.dark .field-hint.success,
[data-theme="dark"] .field-hint.success {
  background: rgba(103, 194, 58, 0.12);
  border-color: rgba(103, 194, 58, 0.35);
  color: #86efac;
}

html.dark .field-hint.success .el-icon,
.dark .field-hint.success .el-icon,
[data-theme="dark"] .field-hint.success .el-icon {
  color: #86efac;
}

/* 配置预览暗色主题 */
html.dark .config-preview,
.dark .config-preview,
[data-theme="dark"] .config-preview {
  background: linear-gradient(
    135deg,
    rgba(102, 126, 234, 0.1) 0%,
    rgba(118, 75, 162, 0.08) 100%
  );
  border-color: rgba(102, 126, 234, 0.25);
}

html.dark .preview-header,
.dark .preview-header,
[data-theme="dark"] .preview-header {
  color: #a5b4fc;
}

html.dark .preview-item,
.dark .preview-item,
[data-theme="dark"] .preview-item {
  background: rgba(255, 255, 255, 0.05);
}

html.dark .preview-label,
.dark .preview-label,
[data-theme="dark"] .preview-label {
  color: #e5e7eb;
}

html.dark .preview-value,
.dark .preview-value,
[data-theme="dark"] .preview-value {
  color: #9ca3af;
}

html.dark .form-actions,
.dark .form-actions,
[data-theme="dark"] .form-actions {
  border-top-color: #374151;
}

html.dark .form-actions :deep(.el-button--primary),
.dark .form-actions :deep(.el-button--primary),
[data-theme="dark"] .form-actions :deep(.el-button--primary) {
  box-shadow: 0 2px 10px rgba(64, 158, 255, 0.4);
}

html.dark .form-actions :deep(.el-button--primary:hover),
.dark .form-actions :deep(.el-button--primary:hover),
[data-theme="dark"] .form-actions :deep(.el-button--primary:hover) {
  box-shadow: 0 4px 16px rgba(64, 158, 255, 0.5);
}

html.dark .form-actions :deep(.el-button--primary:disabled),
.dark .form-actions :deep(.el-button--primary:disabled),
[data-theme="dark"] .form-actions :deep(.el-button--primary:disabled) {
  background: #3a5f8a;
  color: #6b7280;
}

html.dark .form-actions :deep(.el-button--success),
.dark .form-actions :deep(.el-button--success),
[data-theme="dark"] .form-actions :deep(.el-button--success) {
  box-shadow: 0 2px 10px rgba(103, 194, 58, 0.4);
}

html.dark .form-actions :deep(.el-button--success:hover),
.dark .form-actions :deep(.el-button--success:hover),
[data-theme="dark"] .form-actions :deep(.el-button--success:hover) {
  box-shadow: 0 4px 16px rgba(103, 194, 58, 0.5);
}

html.dark .form-actions :deep(.el-button--success:disabled),
.dark .form-actions :deep(.el-button--success:disabled),
[data-theme="dark"] .form-actions :deep(.el-button--success:disabled) {
  background: #3d5c2e;
  color: #6b7280;
}
</style>
