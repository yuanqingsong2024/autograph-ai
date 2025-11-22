<template>
  <el-select
    :model-value="modelValue"
    multiple
    :placeholder="placeholder"
    :style="{ width: width }"
    @update:model-value="handleChange"
  >
    <el-option
      v-for="platform in platforms"
      :key="platform.value"
      :label="platform.label"
      :value="platform.value"
      :disabled="platform.disabled"
    >
      <div class="platform-option">
        <el-icon v-if="platform.icon" :class="platform.icon"></el-icon>
        <span>{{ platform.label }}</span>
        <el-tag
          v-if="platform.badge"
          size="small"
          type="info"
          class="platform-badge"
        >
          {{ platform.badge }}
        </el-tag>
      </div>
    </el-option>
  </el-select>
</template>

<script setup>
/**
 * PlatformSelector - 平台选择器组件
 *
 * @component
 * @example
 * <PlatformSelector
 *   v-model="selectedPlatforms"
 *   :platforms="availablePlatforms"
 *   placeholder="选择采集平台"
 * />
 */

import { computed } from "vue";

/**
 * @typedef {Object} Platform
 * @property {string} value - 平台值
 * @property {string} label - 平台标签
 * @property {string} [icon] - 平台图标类名
 * @property {boolean} [disabled] - 是否禁用
 * @property {string} [badge] - 徽章文本
 */

/**
 * Props定义
 */
const props = defineProps({
  /** 选中的平台值数组 */
  modelValue: {
    type: Array,
    default: () => [],
  },
  /** 可用平台列表 */
  platforms: {
    type: Array,
    required: true,
    validator: (value) => {
      return value.every((platform) => platform.value && platform.label);
    },
  },
  /** 占位符文本 */
  placeholder: {
    type: String,
    default: "选择平台",
  },
  /** 选择器宽度 */
  width: {
    type: String,
    default: "100%",
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新选中值 */
  "update:modelValue": (value) => Array.isArray(value),
  /** 选择变化 */
  change: (value) => Array.isArray(value),
});

/**
 * 处理选择变化
 * @param {Array} value - 新的选中值
 */
const handleChange = (value) => {
  emit("update:modelValue", value);
  emit("change", value);
};

/**
 * 获取选中的平台对象列表
 */
const selectedPlatforms = computed(() => {
  return props.platforms.filter((platform) =>
    props.modelValue.includes(platform.value),
  );
});

// 暴露方法给父组件
defineExpose({
  selectedPlatforms,
});
</script>

<style scoped>
.platform-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-badge {
  margin-left: auto;
}
</style>
