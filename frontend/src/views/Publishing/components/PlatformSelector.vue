<template>
  <el-form-item label="发布平台" prop="platforms">
    <el-checkbox-group v-model="selectedPlatforms">
      <el-row :gutter="20">
        <el-col v-for="platform in platforms" :key="platform.value" :span="8">
          <el-checkbox :label="platform.value" :disabled="!platform.enabled">
            <div class="platform-option">
              <el-icon class="platform-icon" :class="platform.iconClass">
                <component :is="platform.icon" />
              </el-icon>
              <span>{{ platform.label }}</span>
              <el-tag v-if="!platform.enabled" size="small" type="warning">
                未配置
              </el-tag>
            </div>
          </el-checkbox>
        </el-col>
      </el-row>
    </el-checkbox-group>
  </el-form-item>
</template>

<script setup>
/**
 * PlatformSelector - 发布平台选择组件
 *
 * @component
 * @example
 * <PlatformSelector
 *   v-model="selectedPlatforms"
 *   :platforms="availablePlatforms"
 * />
 */
import { computed } from "vue";

/**
 * @typedef {Object} Platform
 * @property {string} value - 平台值
 * @property {string} label - 平台标签
 * @property {string} icon - 平台图标组件名
 * @property {string} iconClass - 图标样式类
 * @property {boolean} enabled - 是否已启用
 */

/**
 * Props定义
 */
const props = defineProps({
  /** 选中的平台列表 */
  modelValue: {
    type: Array,
    default: () => [],
  },
  /** 可用平台列表 */
  platforms: {
    type: Array,
    required: true,
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新选中的平台 */
  "update:modelValue": (value) => Array.isArray(value),
});

// 双向绑定的计算属性
const selectedPlatforms = computed({
  get: () => props.modelValue,
  set: (value) => emit("update:modelValue", value),
});
</script>

<style scoped>
.platform-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-icon {
  font-size: 18px;
  color: #667eea;
  transition: all 0.3s ease;
}

.el-checkbox:hover .platform-icon {
  transform: scale(1.1);
}

:deep(.el-checkbox) {
  margin-right: 0 !important;
  padding: 8px 12px !important;
  border-radius: 8px !important;
  transition: all 0.3s ease;
  width: 100%;
}

:deep(.el-checkbox:hover) {
  background-color: #f3f4f6;
}

:deep(.el-checkbox__label) {
  font-size: 14px;
  font-weight: 500;
  color: #374151;
  padding-left: 10px;
  width: 100%;
}

.dark :deep(.el-checkbox:hover) {
  background-color: #1e293b;
}

.dark :deep(.el-checkbox__label) {
  color: #e2e8f0;
}

.dark .platform-option span {
  color: #e2e8f0;
}
</style>
