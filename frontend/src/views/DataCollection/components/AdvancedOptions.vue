<template>
  <div class="advanced-options">
    <el-collapse v-model="activeCollapse" class="advanced-options-collapse">
      <el-collapse-item name="advanced" class="advanced-options-item">
        <template #title>
          <div class="collapse-title">
            <el-icon><Setting /></el-icon>
            <span>高级选项</span>
            <el-tag size="small" type="info" class="options-badge">
              {{ activeOptionsCount }} 项已配置
            </el-tag>
          </div>
        </template>

        <div class="advanced-options-content">
          <!-- 需求 2.4: AI优化开关移至高级选项 -->
          <!-- 需求 8.2: 响应式布局 - 小屏幕垂直堆叠 -->
          <el-row :gutter="16" class="compact-row responsive-row">
            <el-col :span="12" :xs="24" :sm="12">
              <el-form-item label="AI优化" class="ai-optimization-item">
                <el-switch
                  v-model="options.useAIOptimization"
                  active-text="启用"
                  inactive-text="禁用"
                  :active-value="true"
                  :inactive-value="false"
                  @change="handleChange"
                />
                <div class="form-hint">
                  <el-icon><InfoFilled /></el-icon>
                  <span>使用Dify智能体优化内容（提取关键词、生成摘要）</span>
                </div>
              </el-form-item>
            </el-col>

            <el-col :span="12" :xs="24" :sm="12">
              <el-form-item label="采集模式">
                <el-radio-group v-model="options.mode" @change="handleChange">
                  <el-radio label="trending">
                    <el-icon><TrendCharts /></el-icon>
                    热门内容
                  </el-radio>
                  <el-radio label="latest">
                    <el-icon><Clock /></el-icon>
                    最新内容
                  </el-radio>
                  <el-radio label="custom">
                    <el-icon><Edit /></el-icon>
                    自定义
                  </el-radio>
                </el-radio-group>
              </el-form-item>
            </el-col>
          </el-row>

          <!-- 需求 3.4: 保留日期范围和数据字段选择 -->
          <!-- 需求 8.2: 响应式布局 -->
          <el-row :gutter="16" class="compact-row responsive-row">
            <el-col :span="12" :xs="24" :sm="12">
              <el-form-item label="日期范围">
                <el-date-picker
                  v-model="options.dateRange"
                  type="daterange"
                  range-separator="至"
                  start-placeholder="开始日期"
                  end-placeholder="结束日期"
                  :shortcuts="dateShortcuts"
                  style="width: 100%"
                  format="YYYY-MM-DD"
                  value-format="YYYY-MM-DD"
                  @change="handleChange"
                />
                <div class="form-hint">
                  <el-icon><InfoFilled /></el-icon>
                  <span>限制采集指定时间范围内的内容</span>
                </div>
              </el-form-item>
            </el-col>

            <el-col :span="12" :xs="24" :sm="12">
              <el-form-item label="数据字段">
                <el-checkbox-group
                  v-model="options.formats"
                  @change="handleChange"
                >
                  <el-checkbox label="title">标题</el-checkbox>
                  <el-checkbox label="content">内容</el-checkbox>
                  <el-checkbox label="author">作者</el-checkbox>
                  <el-checkbox label="stats">统计数据</el-checkbox>
                  <el-checkbox label="images">图片</el-checkbox>
                  <el-checkbox label="tags">标签</el-checkbox>
                </el-checkbox-group>
                <div class="form-hint">
                  <el-icon><InfoFilled /></el-icon>
                  <span>选择要保存的数据字段</span>
                </div>
              </el-form-item>
            </el-col>
          </el-row>
        </div>
      </el-collapse-item>
    </el-collapse>
  </div>
</template>

<script setup>
/**
 * AdvancedOptions - 高级选项组件
 *
 * 需求 3.1-3.5: 优化后的高级选项
 * - 移除内容类型选择器（当前后端不支持）
 * - 移除质量过滤滑块（当前后端不支持）
 * - 移除排序方式选择器（当前后端不支持）
 * - 保留日期范围、采集模式和数据字段选择
 * - 需求 2.4: 添加AI优化开关
 *
 * @component
 * @example
 * <AdvancedOptions v-model="advancedOptions" />
 */

import { ref, computed } from "vue";
import {
  Setting,
  InfoFilled,
  TrendCharts,
  Clock,
  Edit,
} from "@element-plus/icons-vue";

/**
 * @typedef {Object} AdvancedOptionsData
 * @property {[Date, Date] | null} dateRange - 日期范围
 * @property {string} mode - 采集模式
 * @property {string[]} formats - 数据字段
 * @property {boolean} useAIOptimization - AI优化开关
 */

/**
 * Props定义
 */
const props = defineProps({
  /** 高级选项数据 */
  modelValue: {
    type: Object,
    default: () => ({
      dateRange: null,
      mode: "trending",
      formats: ["title", "content"],
      useAIOptimization: false,
    }),
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新选项数据 */
  "update:modelValue": (value) => true,
  /** 选项变化 */
  change: (value) => true,
});

// 折叠状态
const activeCollapse = ref([]);

// 选项数据 - 需求 3.2, 3.3: 移除后端不支持的配置项
const options = computed({
  get: () => ({
    dateRange: props.modelValue.dateRange || null,
    mode: props.modelValue.mode || "trending",
    formats: props.modelValue.formats || ["title", "content"],
    useAIOptimization: props.modelValue.useAIOptimization || false,
  }),
  set: (value) => {
    emit("update:modelValue", value);
  },
});

// 日期快捷选项
const dateShortcuts = [
  {
    text: "最近一周",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 7);
      return [start, end];
    },
  },
  {
    text: "最近一个月",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 30);
      return [start, end];
    },
  },
  {
    text: "最近三个月",
    value: () => {
      const end = new Date();
      const start = new Date();
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 90);
      return [start, end];
    },
  },
];

// 需求 3.5: 已配置选项数量 - 仅统计保留的配置项
const activeOptionsCount = computed(() => {
  let count = 0;
  // AI优化开关
  if (options.value.useAIOptimization) count++;
  // 日期范围
  if (options.value.dateRange && options.value.dateRange.length === 2) count++;
  // 采集模式（非默认值）
  if (options.value.mode && options.value.mode !== "trending") count++;
  // 数据字段（超过默认2个）
  if (options.value.formats && options.value.formats.length > 2) count++;
  return count;
});

/**
 * 处理选项变化
 */
const handleChange = () => {
  emit("update:modelValue", { ...options.value });
  emit("change", { ...options.value });
};

/**
 * 重置选项
 */
const reset = () => {
  emit("update:modelValue", {
    dateRange: null,
    mode: "trending",
    formats: ["title", "content"],
    useAIOptimization: false,
  });
};

/**
 * 展开/折叠面板
 */
const toggle = () => {
  if (activeCollapse.value.includes("advanced")) {
    activeCollapse.value = [];
  } else {
    activeCollapse.value = ["advanced"];
  }
};

// 暴露方法给父组件
defineExpose({
  reset,
  toggle,
  activeOptionsCount,
});
</script>

<style scoped>
.advanced-options {
  width: 100%;
}

/* 需求 5.2: 折叠面板样式 - 淡蓝色头部背景 */
.advanced-options-collapse {
  border: 1px solid var(--advanced-options-border, #e5e7eb);
  border-radius: 8px;
  overflow: hidden;
  transition: all 0.3s ease;
}

/* 需求 5.2: 淡蓝色折叠面板头部背景 */
.advanced-options-collapse :deep(.el-collapse-item__header) {
  padding: 10px 14px;
  background: var(--advanced-options-header-bg, #f0f5ff);
  border: none;
  font-weight: 500;
  transition: all 0.3s ease;
}

.advanced-options-collapse :deep(.el-collapse-item__header:hover) {
  background: var(--advanced-options-header-hover-bg, #e6edff);
}

.advanced-options-collapse :deep(.el-collapse-item__wrap) {
  border: none;
}

.advanced-options-collapse :deep(.el-collapse-item__content) {
  padding: 14px;
  background: var(--advanced-options-content-bg, #ffffff);
}

.collapse-title {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.collapse-title .el-icon {
  font-size: 16px;
  color: var(--el-color-primary);
}

.collapse-title span {
  flex: 1;
  font-size: 14px;
}

.options-badge {
  font-size: 11px;
  padding: 0 8px;
  height: 20px;
  line-height: 20px;
}

/* 需求 5.2: 优化展开动画效果 */
.advanced-options-content {
  animation: fadeInSlide 0.3s ease;
}

@keyframes fadeInSlide {
  from {
    opacity: 0;
    transform: translateY(-8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 紧凑行样式 */
.compact-row {
  margin-bottom: 8px;
}

.compact-row:last-child {
  margin-bottom: 0;
}

/* AI优化开关样式 */
.ai-optimization-item {
  margin-bottom: 8px;
}

.form-hint {
  margin-top: 3px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  display: flex;
  align-items: center;
  gap: 3px;
}

/* 复选框组样式 */
.el-checkbox-group {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.el-checkbox-group .el-checkbox {
  margin-right: 0;
}

/* 单选框组样式 */
.el-radio-group {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.el-radio-group .el-radio {
  margin-right: 0;
}

.el-radio .el-icon {
  margin-right: 4px;
  font-size: 14px;
}

/* 深色主题适配 - 需求 6.2 */
.dark .advanced-options-collapse {
  border-color: var(--advanced-options-border, #475569);
}

/* 深色主题折叠面板头部 - 半透明深色背景 - 需求 6.2 */
.dark .advanced-options-collapse :deep(.el-collapse-item__header) {
  background: var(--advanced-options-header-bg, rgba(255, 255, 255, 0.05));
  color: var(--advanced-options-title-color, #e2e8f0);
}

.dark .advanced-options-collapse :deep(.el-collapse-item__header:hover) {
  background: var(
    --advanced-options-header-hover-bg,
    rgba(255, 255, 255, 0.08)
  );
}

/* 深色主题折叠面板内容区 - 需求 6.2 */
.dark .advanced-options-collapse :deep(.el-collapse-item__content) {
  background: var(--advanced-options-content-bg, #1e293b);
}

/* 深色主题折叠标题样式 - 需求 6.2 */
.dark .collapse-title {
  color: var(--advanced-options-title-color, #e2e8f0);
}

.dark .collapse-title .el-icon {
  color: var(--collection-section-icon-color, #60a5fa);
}

/* 深色主题徽章样式 - 需求 6.5 */
.dark .options-badge {
  background: var(
    --advanced-options-badge-bg,
    rgba(96, 165, 250, 0.15)
  ) !important;
  color: var(--advanced-options-badge-text, #60a5fa) !important;
  border-color: var(
    --advanced-options-badge-bg,
    rgba(96, 165, 250, 0.15)
  ) !important;
}

/* 深色主题表单提示 - 需求 6.4: 确保文本可读性 */
.dark .form-hint {
  color: var(--form-hint-color, #94a3b8);
}

.dark .form-hint .el-icon {
  color: var(--form-hint-icon-color, #64748b);
}

/* 深色主题单选框和复选框 - 需求 6.4 */
.dark .el-radio,
.dark .el-checkbox {
  color: var(--collection-text-secondary, #cbd5e1);
}

.dark .el-radio:hover,
.dark .el-checkbox:hover {
  color: #60a5fa;
}

/* 深色主题开关组件 */
.dark .el-switch {
  --el-switch-on-color: #60a5fa;
  --el-switch-off-color: #475569;
}

/* 深色主题表单标签 - 需求 6.4 */
.dark .el-form-item__label {
  color: var(--collection-text-secondary, #cbd5e1);
}
</style>
