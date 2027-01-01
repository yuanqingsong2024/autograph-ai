<template>
  <el-card class="audit-mode-selector" shadow="never">
    <template #header>
      <div class="card-header">
        <span>审核模式</span>
        <el-tooltip content="AI 审核会检测内容风险和合规性">
          <el-icon class="header-help"><QuestionFilled /></el-icon>
        </el-tooltip>
      </div>
    </template>

    <div class="mode-content">
      <el-radio-group
        v-model="selectedMode"
        class="mode-group"
        @change="handleChange"
      >
        <div
          v-for="mode in modes"
          :key="mode.value"
          class="mode-option"
          :class="{ selected: modelValue === mode.value }"
          @click="selectMode(mode.value)"
        >
          <div class="mode-row">
            <div
              class="mode-icon"
              :style="{ color: mode.color, background: mode.bg }"
            >
              <el-icon :size="18">
                <component :is="mode.icon" />
              </el-icon>
            </div>
            <div class="mode-info">
              <span class="mode-label">{{ mode.label }}</span>
              <span class="mode-desc">{{ mode.description }}</span>
            </div>
            <el-radio :value="mode.value" class="mode-radio" />
          </div>
          <div class="mode-tags">
            <el-tag
              v-for="tag in mode.tags"
              :key="tag"
              size="small"
              effect="plain"
              :type="mode.value === modelValue ? 'primary' : 'info'"
            >
              {{ tag }}
            </el-tag>
          </div>
        </div>
      </el-radio-group>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import {
  Warning,
  InfoFilled,
  CircleCheck,
  QuestionFilled,
} from "@element-plus/icons-vue";

interface AuditMode {
  value: "strict" | "standard" | "lenient";
  label: string;
  description: string;
  icon: any;
  color: string;
  bg: string;
  tags: string[];
}

const props = defineProps<{
  modelValue: "strict" | "standard" | "lenient";
}>();

const emit = defineEmits<{
  "update:modelValue": [value: "strict" | "standard" | "lenient"];
}>();

const selectedMode = ref(props.modelValue);

const modes: AuditMode[] = [
  {
    value: "strict",
    label: "严格模式",
    description: "适合官方账号、企业品牌、高风险行业",
    icon: Warning,
    color: "#ea4335",
    bg: "rgba(234, 67, 53, 0.1)",
    tags: ["AI痕迹", "敏感词", "品牌调性", "原创性"],
  },
  {
    value: "standard",
    label: "标准模式",
    description: "适合常规运营、中等风险场景",
    icon: InfoFilled,
    color: "#f9ab00",
    bg: "rgba(249, 171, 0, 0.12)",
    tags: ["AI痕迹", "敏感词"],
  },
  {
    value: "lenient",
    label: "宽松模式",
    description: "适合个人账号、测试阶段",
    icon: CircleCheck,
    color: "#34a853",
    bg: "rgba(52, 168, 83, 0.1)",
    tags: ["高风险敏感词"],
  },
];

watch(
  () => props.modelValue,
  (newVal) => {
    selectedMode.value = newVal;
  },
);

function selectMode(value: "strict" | "standard" | "lenient") {
  selectedMode.value = value;
  emit("update:modelValue", value);
}

function handleChange(value: "strict" | "standard" | "lenient") {
  emit("update:modelValue", value);
}
</script>

<style scoped>
.audit-mode-selector {
  border-radius: var(--radius-md, 12px);
  border: 1px solid var(--el-border-color-lighter);
}

.audit-mode-selector :deep(.el-card__header) {
  padding: 12px 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.audit-mode-selector :deep(.el-card__body) {
  padding: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary, var(--el-text-color-primary));
}

.header-help {
  color: var(--el-text-color-secondary);
  cursor: help;
  font-size: 16px;
}

.mode-content {
  padding: 0;
}

.mode-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-card-gap, 12px);
  width: 100%;
}

.mode-option {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 108px;
  padding: 16px;
  background: var(--el-fill-color-light);
  border: 2px solid transparent;
  border-radius: var(--radius-sm, 8px);
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    background-color 0.2s ease;
}

.mode-option:hover {
  background: var(--el-fill-color);
}

.mode-option.selected {
  border-color: var(--action-primary, #1a73e8);
  background: var(--color-primary-light-9, #e8f0fe);
  box-shadow: none;
}

.mode-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  min-height: 40px;
}

.mode-icon {
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm, 8px);
  display: flex;
  align-items: center;
  justify-content: center;
}

.mode-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-top: 2px;
}

.mode-label {
  font-size: 14px;
  font-weight: 600;
  line-height: 20px;
  color: var(--text-primary, var(--el-text-color-primary));
}

.mode-desc {
  font-size: 12px;
  line-height: 18px;
  color: var(--el-text-color-secondary);
}

.mode-radio {
  flex-shrink: 0;
  margin: 2px 0 0 !important;
  height: 20px;
}

.mode-radio :deep(.el-radio__label) {
  display: none;
}

.mode-option.selected .mode-radio :deep(.el-radio__inner) {
  border-color: var(--action-primary, #1a73e8);
  background: var(--action-primary, #1a73e8);
}

.mode-tags {
  display: flex;
  flex-wrap: wrap;
  align-content: flex-start;
  gap: 8px;
  min-height: 24px;
  padding-left: 48px; /* align under title (36px icon + 12px gap) */
}

.mode-tags :deep(.el-tag) {
  margin: 0;
}
</style>
