<template>
  <el-dialog
    v-model="visible"
    :title="`${platformName} 爬虫配置`"
    width="480px"
    class="crawler-config-dialog"
    destroy-on-close
  >
    <el-form label-position="top" size="default" class="config-form">
      <!-- 请求频率限制 -->
      <el-form-item label="请求频率限制" class="form-item">
        <div class="input-wrapper">
          <el-input-number
            v-model="localConfig.rate_limit"
            :min="1"
            :max="60"
            :step="1"
            controls-position="right"
          />
          <span class="input-suffix">次/分钟</span>
        </div>
        <div class="field-hint">
          <el-icon><InfoFilled /></el-icon>
          每分钟最大请求次数（1-60），建议10次以下避免被封禁
        </div>
      </el-form-item>

      <!-- 缓存时间 -->
      <el-form-item label="数据缓存时间" class="form-item">
        <div class="input-wrapper">
          <el-input-number
            v-model="localConfig.cache_ttl"
            :min="0"
            :max="3600"
            :step="60"
            controls-position="right"
          />
          <span class="input-suffix">秒</span>
        </div>
        <div class="field-hint">
          <el-icon><InfoFilled /></el-icon>
          数据缓存时间（0-3600秒），0表示不缓存，建议300秒
        </div>
      </el-form-item>

      <!-- 预设配置 -->
      <div class="preset-section">
        <span class="preset-label">快速配置：</span>
        <div class="preset-buttons">
          <el-button size="small" @click="applyPreset('conservative')">
            保守模式
          </el-button>
          <el-button size="small" @click="applyPreset('balanced')">
            均衡模式
          </el-button>
          <el-button size="small" @click="applyPreset('aggressive')">
            激进模式
          </el-button>
        </div>
      </div>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="handleSave">
          <el-icon><Check /></el-icon>
          保存配置
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from "vue";
import { Check, InfoFilled } from "@element-plus/icons-vue";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  platformId: { type: String, default: "" },
  platformName: { type: String, default: "" },
  config: { type: Object, default: () => ({ rate_limit: 10, cache_ttl: 300 }) },
});

const emit = defineEmits(["update:modelValue", "save"]);

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit("update:modelValue", val),
});

const localConfig = ref({ ...props.config });

watch(
  () => props.config,
  (newConfig) => {
    localConfig.value = { ...newConfig };
  },
  { deep: true },
);

watch(
  () => props.modelValue,
  (newVal) => {
    if (newVal) {
      localConfig.value = { ...props.config };
    }
  },
);

function applyPreset(preset) {
  const presets = {
    conservative: { rate_limit: 5, cache_ttl: 600 },
    balanced: { rate_limit: 10, cache_ttl: 300 },
    aggressive: { rate_limit: 30, cache_ttl: 60 },
  };
  localConfig.value = { ...presets[preset] };
}

function handleSave() {
  emit("save", {
    platformId: props.platformId,
    config: { ...localConfig.value },
  });
  visible.value = false;
}
</script>

<style scoped>
.crawler-config-dialog :deep(.el-dialog) {
  border-radius: 16px;
  overflow: hidden;
}

.crawler-config-dialog :deep(.el-dialog__header) {
  padding: 20px 24px 16px;
  border-bottom: 1px solid var(--border-light, #f0f2f5);
  margin-right: 0;
}

.crawler-config-dialog :deep(.el-dialog__title) {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.crawler-config-dialog :deep(.el-dialog__body) {
  padding: 24px;
}

.crawler-config-dialog :deep(.el-dialog__footer) {
  padding: 16px 24px 20px;
  border-top: 1px solid var(--border-light, #f0f2f5);
}

.config-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.form-item {
  margin-bottom: 0;
}

.form-item :deep(.el-form-item__label) {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary, #303133);
  padding-bottom: 8px;
}

.input-wrapper {
  display: flex;
  align-items: center;
  gap: 12px;
  /* 修复（D-G6）：单位后缀（次/分钟、秒）此前被弹窗宽度挤压换行/裁切。
     输入框固定宽 + 后缀不收缩 + 不换行，保证单位始终完整可见。 */
  flex-wrap: nowrap;
}

.input-wrapper :deep(.el-input-number) {
  width: 160px;
  flex-shrink: 0;
}

.input-wrapper :deep(.el-input-number .el-input__wrapper) {
  border-radius: 8px;
}

.input-suffix {
  font-size: 14px;
  color: var(--text-secondary, #909399);
  flex-shrink: 0; /* 单位后缀不被压缩 */
  white-space: nowrap; /* 单位不换行裁切 */
}

.field-hint {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-muted, #909399);
  line-height: 1.5;
}

.field-hint .el-icon {
  flex-shrink: 0;
  margin-top: 2px;
  font-size: 14px;
  color: #667eea;
}

/* 预设配置 */
.preset-section {
  padding: 16px;
  background: var(--bg-light, #f5f7fa);
  border-radius: 10px;
  margin-top: 4px;
}

.preset-label {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary, #606266);
  margin-bottom: 12px;
}

.preset-buttons {
  display: flex;
  gap: 10px;
}

.preset-buttons :deep(.el-button) {
  flex: 1;
  height: 34px;
  font-size: 13px;
  border-radius: 8px;
}

/* 底部按钮 */
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.dialog-footer :deep(.el-button) {
  min-width: 90px;
  height: 38px;
  font-size: 14px;
  font-weight: 500;
  border-radius: 8px;
}

/* 暗色主题 */
html.dark .crawler-config-dialog :deep(.el-dialog),
.dark .crawler-config-dialog :deep(.el-dialog),
[data-theme="dark"] .crawler-config-dialog :deep(.el-dialog) {
  background: #1f2937;
}

html.dark .crawler-config-dialog :deep(.el-dialog__header),
.dark .crawler-config-dialog :deep(.el-dialog__header),
[data-theme="dark"] .crawler-config-dialog :deep(.el-dialog__header) {
  border-bottom-color: #374151;
}

html.dark .crawler-config-dialog :deep(.el-dialog__title),
.dark .crawler-config-dialog :deep(.el-dialog__title),
[data-theme="dark"] .crawler-config-dialog :deep(.el-dialog__title) {
  color: #f3f4f6;
}

html.dark .crawler-config-dialog :deep(.el-dialog__footer),
.dark .crawler-config-dialog :deep(.el-dialog__footer),
[data-theme="dark"] .crawler-config-dialog :deep(.el-dialog__footer) {
  border-top-color: #374151;
}

html.dark .form-item :deep(.el-form-item__label),
.dark .form-item :deep(.el-form-item__label),
[data-theme="dark"] .form-item :deep(.el-form-item__label) {
  color: #f3f4f6;
}

html.dark .input-suffix,
.dark .input-suffix,
[data-theme="dark"] .input-suffix {
  color: #9ca3af;
}

html.dark .field-hint,
.dark .field-hint,
[data-theme="dark"] .field-hint {
  color: #9ca3af;
}

html.dark .preset-section,
.dark .preset-section,
[data-theme="dark"] .preset-section {
  background: #374151;
}

html.dark .preset-label,
.dark .preset-label,
[data-theme="dark"] .preset-label {
  color: #e5e7eb;
}

html.dark .preset-buttons :deep(.el-button),
.dark .preset-buttons :deep(.el-button),
[data-theme="dark"] .preset-buttons :deep(.el-button) {
  background: #4b5563;
  border-color: #6b7280;
  color: #e5e7eb;
}

html.dark .preset-buttons :deep(.el-button:hover),
.dark .preset-buttons :deep(.el-button:hover),
[data-theme="dark"] .preset-buttons :deep(.el-button:hover) {
  background: #6b7280;
  border-color: #9ca3af;
}

html.dark .dialog-footer :deep(.el-button--default),
.dark .dialog-footer :deep(.el-button--default),
[data-theme="dark"] .dialog-footer :deep(.el-button--default) {
  background: #374151;
  border-color: #4b5563;
  color: #e5e7eb;
}

html.dark .dialog-footer :deep(.el-button--default:hover),
.dark .dialog-footer :deep(.el-button--default:hover),
[data-theme="dark"] .dialog-footer :deep(.el-button--default:hover) {
  background: #4b5563;
  border-color: #6b7280;
}
</style>
