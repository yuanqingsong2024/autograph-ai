<template>
  <div class="platform-selector-wrapper">
    <el-select
      :model-value="modelValue"
      multiple
      :placeholder="placeholder"
      :style="{ width: width }"
      collapse-tags
      collapse-tags-tooltip
      :max-collapse-tags="3"
      popper-class="platform-selector-popper"
      @update:model-value="handleChange"
    >
      <el-option
        v-for="platform in platforms"
        :key="platform.value"
        :label="platform.label"
        :value="platform.value"
        :disabled="platform.disabled"
      >
        <span class="platform-option-simple">
          <span
            class="platform-logo"
            :style="{ backgroundColor: getPlatformBgColor(platform.value) }"
          >
            <span
              class="platform-logo-text"
              :style="{ color: getPlatformColor(platform.value) }"
              >{{ getPlatformInitial(platform.value) }}</span
            >
          </span>
          <span class="platform-label">{{ platform.label }}</span>
          <span v-if="platform.supportsApi" class="method-tag api">API</span>
          <span v-if="platform.supportsCrawler" class="method-tag crawler"
            >爬虫</span
          >
          <span v-if="platform.supportsAi" class="method-tag ai">AI</span>
          <el-tag
            v-if="platform.badge"
            size="small"
            :type="platform.badgeType || 'info'"
            class="platform-badge"
            >{{ platform.badge }}</el-tag
          >
          <el-icon v-if="isSelected(platform.value)" class="selected-check-icon"
            ><Check
          /></el-icon>
        </span>
      </el-option>
    </el-select>

    <!-- 已选数量显示 - 仅在 showQuickActions 为 true 时显示 -->
    <div v-if="showQuickActions" class="selection-info">
      <div
        class="selection-count"
        :class="{ 'has-selection': selectedCount > 0 }"
      >
        <el-icon><Check /></el-icon>
        <span
          >已选择 <strong>{{ selectedCount }}</strong> 个平台</span
        >
      </div>
      <div class="quick-actions">
        <el-link
          type="primary"
          :underline="false"
          :disabled="selectedCount === availableCount"
          @click="onSelectAll"
          >全选</el-link
        >
        <el-divider direction="vertical" />
        <el-link
          type="danger"
          :underline="false"
          :disabled="selectedCount === 0"
          @click="onClearAll"
          >清空</el-link
        >
      </div>
    </div>

    <!-- 已选平台标签 -->
    <div v-if="showSelectedTags && selectedCount > 0" class="selected-tags">
      <el-tag
        v-for="platform in selectedPlatformObjects"
        :key="platform.value"
        closable
        size="small"
        :type="getPlatformTagType(platform)"
        class="selected-tag"
        @close="removePlatform(platform.value)"
      >
        <span class="tag-emoji">{{ getPlatformEmoji(platform.value) }}</span>
        {{ platform.label }}
      </el-tag>
    </div>

    <!-- 兼容性警告 - 需求 4.4 -->
    <div v-if="compatibilityWarning" class="compatibility-warning">
      <el-alert
        :title="compatibilityWarning.title"
        type="warning"
        :closable="false"
        show-icon
      >
        <template #default>
          <div class="warning-content">
            <p>{{ compatibilityWarning.message }}</p>
            <div
              v-if="
                compatibilityWarning.suggestions &&
                compatibilityWarning.suggestions.length > 0
              "
              class="suggestions"
            >
              <span class="suggestion-label">建议：</span>
              <span
                v-for="(suggestion, index) in compatibilityWarning.suggestions"
                :key="index"
                class="suggestion-item"
              >
                {{ suggestion
                }}{{
                  index < compatibilityWarning.suggestions.length - 1
                    ? "、"
                    : ""
                }}
              </span>
            </div>
          </div>
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
/**
 * PlatformSelector - 平台选择器组件
 *
 * 优化功能：
 * - 增加已选数量显示
 * - 优化多选界面样式
 * - 支持全选/清空快捷操作
 * - 显示已选平台标签
 *
 * @component
 * @example
 * <PlatformSelector
 *   v-model="selectedPlatforms"
 *   :platforms="availablePlatforms"
 *   placeholder="选择采集平台"
 *   show-quick-actions
 *   show-selected-tags
 * />
 */

import { computed } from "vue";
import { SuccessFilled, Check } from "@element-plus/icons-vue";

/**
 * @typedef {Object} Platform
 * @property {string} value - 平台值
 * @property {string} label - 平台标签
 * @property {string} [icon] - 平台图标类名
 * @property {boolean} [disabled] - 是否禁用
 * @property {string} [badge] - 徽章文本
 * @property {string} [color] - 图标颜色
 * @property {boolean} [available] - 是否可用
 * @property {string} [disabledReason] - 禁用原因
 * @property {boolean} [supportsApi] - 是否支持API采集
 * @property {boolean} [supportsCrawler] - 是否支持爬虫采集
 * @property {boolean} [supportsAi] - 是否支持AI智能采集
 * @property {string} [recommendedMethod] - 推荐的采集方式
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
  /** 是否显示快捷操作 */
  showQuickActions: {
    type: Boolean,
    default: true,
  },
  /** 是否显示已选标签 */
  showSelectedTags: {
    type: Boolean,
    default: false,
  },
  /** 是否显示采集方式支持信息 - 需求 4.3 */
  showMethodSupport: {
    type: Boolean,
    default: true,
  },
  /** 当前选择的采集方式（用于兼容性检查）- 需求 4.4 */
  selectedMethod: {
    type: String,
    default: "auto",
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
 * 已选数量
 */
const selectedCount = computed(() => (props.modelValue || []).length);

/**
 * 可用平台数量
 */
const availableCount = computed(
  () =>
    props.platforms.filter((p) => !p.disabled && p.available !== false).length,
);

/**
 * 获取选中的平台对象列表
 */
const selectedPlatformObjects = computed(() => {
  const modelValue = props.modelValue || [];
  return props.platforms.filter((platform) =>
    modelValue.includes(platform.value),
  );
});

/**
 * 兼容性警告 - 需求 4.4
 * 检查选中的平台与采集方式是否兼容
 */
const compatibilityWarning = computed(() => {
  if (props.selectedMethod === "auto" || !props.modelValue.length) {
    return null;
  }

  const incompatiblePlatforms = [];
  const suggestions = [];

  for (const platform of selectedPlatformObjects.value) {
    let isCompatible = true;

    switch (props.selectedMethod) {
      case "api":
        isCompatible = platform.supportsApi !== false;
        break;
      case "crawler":
        isCompatible = platform.supportsCrawler !== false;
        break;
      case "ai":
        isCompatible = platform.supportsAi !== false;
        break;
    }

    if (!isCompatible) {
      incompatiblePlatforms.push(platform);

      // 生成建议
      const platformSuggestions = [];
      if (platform.supportsApi) platformSuggestions.push("API采集");
      if (platform.supportsCrawler) platformSuggestions.push("爬虫采集");
      if (platform.supportsAi) platformSuggestions.push("AI智能采集");

      if (
        platformSuggestions.length > 0 &&
        !suggestions.includes(
          `${platform.label}可使用${platformSuggestions.join("或")}`,
        )
      ) {
        suggestions.push(
          `${platform.label}可使用${platformSuggestions.join("或")}`,
        );
      }
    }
  }

  if (incompatiblePlatforms.length === 0) {
    return null;
  }

  const methodNames = {
    api: "API采集",
    crawler: "爬虫采集",
    ai: "AI智能采集",
  };

  return {
    title: "采集方式兼容性警告",
    message: `以下平台不支持${methodNames[props.selectedMethod] || props.selectedMethod}：${incompatiblePlatforms.map((p) => p.label).join("、")}`,
    suggestions:
      suggestions.length > 0
        ? suggestions
        : ['切换到"自动选择"模式以获得最佳兼容性'],
    incompatiblePlatforms: incompatiblePlatforms.map((p) => p.value),
  };
});

/**
 * 检查平台是否被选中
 * @param {string} value - 平台值
 * @returns {boolean} 是否选中
 */
const isSelected = (value) => {
  return (props.modelValue || []).includes(value);
};

/**
 * 处理选择变化
 * @param {Array} value - 新的选中值
 */
const handleChange = (value) => {
  emit("update:modelValue", value);
  emit("change", value);
};

/**
 * 全选可用平台
 */
const selectAll = () => {
  const availablePlatforms = props.platforms
    .filter((p) => !p.disabled && p.available !== false)
    .map((p) => p.value);
  handleChange(availablePlatforms);
};

/**
 * 全选点击处理
 */
const onSelectAll = () => {
  selectAll();
};

/**
 * 清空选择
 */
const clearAll = () => {
  handleChange([]);
};

/**
 * 清空点击处理
 */
const onClearAll = () => {
  clearAll();
};

/**
 * 移除单个平台
 */
const removePlatform = (value) => {
  const newValue = props.modelValue.filter((v) => v !== value);
  handleChange(newValue);
};

/**
 * 获取平台标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 */
const getPlatformTagType = (platform) => {
  if (platform.disabled) return "info";
  if (platform.badge === "推荐") return "success";
  if (platform.badge === "新") return "warning";
  return "info";
};

/**
 * 获取平台背景色
 * @param {string} platformValue - 平台值
 * @returns {string} 背景色
 */
const getPlatformBgColor = (platformValue) => {
  const bgMap = {
    weibo: "#fff3e6",
    zhihu: "#e6f4ff",
    baidu: "#e8e9ff",
    "36kr": "#e6f0ff",
    huxiu: "#fff2e6",
    sspai: "#ffe6e6",
    ithome: "#ffe6e6",
    wallstreetcn: "#e6f0ff",
    cls: "#ffe6e8",
  };
  return bgMap[platformValue] || "#f5f5f5";
};

/**
 * 获取平台文字颜色
 * @param {string} platformValue - 平台值
 * @returns {string} 文字颜色
 */
const getPlatformColor = (platformValue) => {
  const colorMap = {
    weibo: "#ff6b00",
    zhihu: "#0066ff",
    baidu: "#2932e1",
    "36kr": "#0078ff",
    huxiu: "#ff6600",
    sspai: "#da282a",
    ithome: "#d32f2f",
    wallstreetcn: "#1a73e8",
    cls: "#c41230",
  };
  return colorMap[platformValue] || "#667eea";
};

/**
 * 获取平台emoji图标（作为fallback）
 * @param {string} platformValue - 平台值
 * @returns {string} emoji图标
 */
const getPlatformEmoji = (platformValue) => {
  const emojiMap = {
    weibo: "🔥",
    zhihu: "💡",
    baidu: "🔍",
    "36kr": "📱",
    huxiu: "🐯",
    sspai: "📲",
    ithome: "💻",
    wallstreetcn: "📈",
    cls: "💹",
  };
  return emojiMap[platformValue] || "🌐";
};

/**
 * 获取平台首字母缩写
 * @param {string} platformValue - 平台值
 * @returns {string} 首字母缩写
 */
const getPlatformInitial = (platformValue) => {
  const initialMap = {
    weibo: "微",
    zhihu: "知",
    baidu: "百",
    "36kr": "36",
    huxiu: "虎",
    sspai: "少",
    ithome: "IT",
    wallstreetcn: "华",
    cls: "财",
  };
  return initialMap[platformValue] || platformValue.charAt(0).toUpperCase();
};

// 暴露方法给父组件
defineExpose({
  selectedCount,
  selectedPlatformObjects,
  selectAll,
  clearAll,
  compatibilityWarning,
});
</script>

<style scoped>
.platform-selector-wrapper {
  width: 100%;
}

.platform-option-simple {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

/* 平台Logo样式 */
.platform-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 6px;
  overflow: hidden;
  flex-shrink: 0;
  transition: transform 0.3s ease;
}

.platform-logo-text {
  font-size: 12px;
  font-weight: 600;
  line-height: 1;
}

.platform-label {
  flex: 1;
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  transition: color 0.3s ease;
}

.status-icon {
  font-size: 14px;
  margin-left: auto;
}

.status-icon.available {
  color: var(--el-color-success);
}

.platform-badge {
  margin-left: 4px;
  font-size: 11px;
  padding: 0 6px;
  height: 18px;
  line-height: 18px;
}

/* 选中勾选图标 */
.selected-check-icon {
  margin-left: auto;
  font-size: 16px;
  color: var(--el-color-primary);
  font-weight: bold;
}

/* 悬停效果 */
.platform-option:hover .platform-logo {
  transform: scale(1.1);
}

.platform-option:hover .platform-label {
  color: var(--el-color-primary);
}

/* 禁用状态 */
.el-select-dropdown__item.is-disabled .platform-option {
  opacity: 0.5;
  cursor: not-allowed;
}

.el-select-dropdown__item.is-disabled .platform-option:hover .platform-logo {
  transform: none;
}

/* 选中状态 */
.el-select-dropdown__item.selected .platform-option {
  background: var(--el-color-primary-light-9);
}

.el-select-dropdown__item.selected .platform-label {
  color: var(--el-color-primary);
  font-weight: 600;
}

/* 已选信息区域 */
.selection-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
  padding: 6px 10px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
  font-size: 12px;
}

.selection-count {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--el-text-color-secondary);
  transition: all 0.3s ease;
}

.selection-count .el-icon {
  font-size: 14px;
}

.selection-count.has-selection {
  color: var(--el-color-primary);
}

.selection-count.has-selection .el-icon {
  color: var(--el-color-success);
}

.selection-count strong {
  font-weight: 600;
  color: var(--el-color-primary);
}

.quick-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}

.quick-actions .el-divider {
  margin: 0 4px;
}

/* 已选标签区域 */
.selected-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
  padding: 8px;
  background: var(--el-fill-color-lighter);
  border-radius: 6px;
}

.selected-tag {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 0 8px;
  height: 24px;
  font-size: 12px;
  transition: all 0.3s ease;
}

.selected-tag:hover {
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.tag-emoji {
  font-size: 14px;
}

/* 采集方式支持标签 - 需求 4.3 */
.method-support-tags {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  margin-right: 8px;
}

.method-tag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 1px 5px;
  font-size: 10px;
  font-weight: 500;
  border-radius: 3px;
  line-height: 1.4;
  cursor: default;
  transition: all 0.2s ease;
}

.method-tag.api {
  background: rgba(24, 144, 255, 0.1);
  color: #1890ff;
  border: 1px solid rgba(24, 144, 255, 0.3);
}

.method-tag.crawler {
  background: rgba(250, 140, 22, 0.1);
  color: #fa8c16;
  border: 1px solid rgba(250, 140, 22, 0.3);
}

.method-tag.ai {
  background: rgba(114, 46, 209, 0.1);
  color: #722ed1;
  border: 1px solid rgba(114, 46, 209, 0.3);
}

.method-tag:hover {
  transform: scale(1.05);
}

/* 兼容性警告 - 需求 4.4 */
.compatibility-warning {
  margin-top: 10px;
}

.compatibility-warning .el-alert {
  padding: 8px 12px;
  border-radius: 6px;
}

.compatibility-warning .warning-content {
  font-size: 12px;
  line-height: 1.5;
}

.compatibility-warning .warning-content p {
  margin: 0 0 6px 0;
}

.compatibility-warning .suggestions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
  padding-top: 4px;
  border-top: 1px dashed rgba(230, 162, 60, 0.3);
}

.compatibility-warning .suggestion-label {
  font-weight: 600;
  color: var(--el-color-warning);
}

.compatibility-warning .suggestion-item {
  color: var(--el-text-color-regular);
}

/* 深色主题适配 */
.dark .platform-label {
  color: var(--el-text-color-primary);
}

.dark .el-select-dropdown__item.selected .platform-option-simple {
  background: rgba(102, 126, 234, 0.15);
}

.dark .selection-info {
  background: rgba(255, 255, 255, 0.05);
}

.dark .selected-tags {
  background: rgba(255, 255, 255, 0.03);
}

.dark .method-tag.api {
  background: rgba(24, 144, 255, 0.15);
  border-color: rgba(24, 144, 255, 0.4);
}

.dark .method-tag.crawler {
  background: rgba(250, 140, 22, 0.15);
  border-color: rgba(250, 140, 22, 0.4);
}

.dark .method-tag.ai {
  background: rgba(114, 46, 209, 0.15);
  border-color: rgba(114, 46, 209, 0.4);
}

.dark .compatibility-warning .suggestions {
  border-top-color: rgba(230, 162, 60, 0.4);
}
</style>

<!-- 全局样式，用于下拉框弹出层 -->
<style>
/* 平台选择器下拉框宽度控制 */
.platform-selector-popper {
  max-width: 420px !important;
  min-width: 320px !important;
}

.platform-selector-popper .el-select-dropdown__item {
  padding: 8px 12px;
  height: auto;
  cursor: pointer;
  transition: all 0.2s ease;
  border-radius: 4px;
  margin: 2px 4px;
}

/* 悬停状态 */
.platform-selector-popper .el-select-dropdown__item:hover {
  background-color: var(--el-fill-color-light);
}

/* 选中状态样式 - 增强视觉效果 */
.platform-selector-popper .el-select-dropdown__item.is-selected {
  background-color: var(--el-color-primary-light-9) !important;
  border-left: 3px solid var(--el-color-primary);
}

.platform-selector-popper
  .el-select-dropdown__item.is-selected
  .platform-option-simple {
  font-weight: 600;
}

.platform-selector-popper
  .el-select-dropdown__item.is-selected
  .platform-label {
  color: var(--el-color-primary) !important;
  font-weight: 600;
}

.platform-selector-popper .el-select-dropdown__item.is-selected .platform-logo {
  transform: scale(1.05);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

/* 悬停状态 */
.platform-selector-popper .el-select-dropdown__item:hover {
  background-color: var(--el-fill-color-light);
}

/* 深色主题选中状态 */
.dark .platform-selector-popper .el-select-dropdown__item.is-selected {
  background-color: rgba(64, 158, 255, 0.15) !important;
}
</style>
