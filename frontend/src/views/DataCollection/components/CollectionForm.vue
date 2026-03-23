<template>
  <el-card class="collection-config modern-card" shadow="hover">
    <template #header>
      <div class="unified-card-header gradient-primary compact">
        <h3 class="header-title">
          <el-icon><Setting /></el-icon>
          采集配置
          <el-tooltip
            content="配置采集参数，选择平台、设置关键词过滤、输入自定义URL等"
            placement="top"
            effect="light"
          >
            <el-icon class="help-icon"><QuestionFilled /></el-icon>
          </el-tooltip>
        </h3>
        <div class="header-actions">
          <!-- 需求 3.1, 3.2, 3.3, 3.4, 3.5: 采集按钮状态优化 -->
          <div class="collection-button-wrapper">
            <el-button
              :type="buttonType"
              :loading="collecting"
              :disabled="
                collecting ||
                buttonState === 'success' ||
                buttonState === 'error'
              "
              size="small"
              class="collection-start-button"
              :class="{
                'is-collecting': collecting,
                'is-success': buttonState === 'success',
                'is-error': buttonState === 'error',
              }"
              @click="handleStartCollection"
            >
              <el-icon v-if="!collecting && buttonState === 'idle'"
                ><VideoPlay
              /></el-icon>
              <span class="button-text">{{ collectionButtonText }}</span>
            </el-button>
            <!-- 需求 3.3: 采集进度百分比显示 -->
            <span
              v-if="collecting && collectionProgress"
              class="collection-progress-indicator"
            >
              {{ Math.round(collectionProgress.percentage || 0) }}%
            </span>
          </div>
          <el-button
            v-if="collecting"
            type="danger"
            size="small"
            @click="handleStopCollection"
          >
            <el-icon><Close /></el-icon>
            停止采集
          </el-button>
        </div>
      </div>
    </template>

    <el-form
      ref="formRef"
      :model="formData"
      :rules="rules"
      label-position="top"
    >
      <!-- 基础配置区 -->
      <section class="config-section basic-config">
        <div class="section-header">
          <el-icon><Setting /></el-icon>
          <span>基础配置</span>
        </div>

        <!-- 优化后的布局：平台选择器独立一行，采集方式和其他选项在下方 -->
        <div class="form-layout-optimized">
          <!-- 第一行：采集平台（全宽） -->
          <el-form-item prop="platforms" class="form-item-full">
            <template #label>
              <span class="form-label">选择采集平台</span>
              <el-tooltip
                content="点击选择要采集的平台，支持多选"
                placement="top"
              >
                <el-icon class="help-icon"><QuestionFilled /></el-icon>
              </el-tooltip>
            </template>
            <!-- 按钮组样式的平台多选器 -->
            <div class="platform-button-group">
              <button
                v-for="platform in availablePlatforms"
                :key="platform.value"
                type="button"
                class="platform-button"
                :class="{
                  'platform-button--selected': isPlatformSelected(
                    platform.value,
                  ),
                  'platform-button--disabled': platform.disabled,
                }"
                :disabled="platform.disabled"
                @click="togglePlatform(platform.value)"
              >
                <span class="platform-emoji">{{
                  getPlatformEmoji(platform.value)
                }}</span>
                <span class="platform-name">{{ platform.label }}</span>
              </button>
            </div>
          </el-form-item>

          <!-- 第二行：采集方式 | 关键词过滤 | 采集数量 - 美化版布局 -->
          <div class="form-row-enhanced">
            <!-- 采集方式卡片 -->
            <div class="form-field-card method-card">
              <div class="field-label">
                <el-icon class="label-icon"><MagicStick /></el-icon>
                <span>采集方式</span>
              </div>
              <div class="method-selector-enhanced" @click="openMethodDialog">
                <div class="method-display">
                  <el-icon
                    class="method-icon"
                    :style="{ color: getMethodColor(formData.strategy) }"
                  >
                    <component :is="getMethodIcon(formData.strategy)" />
                  </el-icon>
                  <span class="method-text">{{
                    getMethodLabel(formData.strategy)
                  }}</span>
                </div>
                <el-button type="primary" link size="small" class="switch-btn">
                  <el-icon><Switch /></el-icon>
                  切换
                </el-button>
              </div>
            </div>

            <!-- 关键词过滤卡片 -->
            <div class="form-field-card keyword-card">
              <div class="field-label">
                <el-icon class="label-icon"><Search /></el-icon>
                <span>关键词过滤</span>
              </div>
              <el-input
                v-model="keywordInputValue"
                placeholder="多个关键词用逗号分隔"
                clearable
                class="keyword-input-enhanced"
                @change="handleKeywordChange"
              >
                <template #prefix>
                  <el-icon class="input-icon"><Filter /></el-icon>
                </template>
              </el-input>
            </div>

            <!-- 采集数量卡片 -->
            <div class="form-field-card count-card">
              <div class="field-label">
                <el-icon class="label-icon"><Histogram /></el-icon>
                <span class="required-mark">采集数量</span>
              </div>
              <el-input-number
                v-model="formData.count"
                :min="1"
                :max="20"
                :step="5"
                controls-position="right"
                class="count-input-enhanced"
                @change="handleCountInput"
              />
            </div>
          </div>
        </div>
      </section>

      <el-divider />

      <!-- URL采集区 -->
      <section class="config-section url-collection">
        <UrlCollector
          v-model="formData.customUrl"
          :collecting="collectingUrl"
          @collect="handleCollectFromUrl"
          @validation-change="handleUrlValidationChange"
        />
      </section>

      <el-divider />

      <!-- 高级选项区 -->
      <section class="config-section advanced-options">
        <AdvancedOptions v-model="advancedOptionsData" />
      </section>
    </el-form>

    <!-- 采集方式选择对话框 - 需求 3.1, 3.2, 3.3, 3.4, 3.5, 4.1, 4.3 -->
    <!-- 使用简化模式 mode="simple"，只显示采集方式选择卡片和详细特点面板 -->
    <CollectionMethodDialog
      v-model:visible="showMethodDialog"
      mode="simple"
      :service-status="serviceStatus"
      :selected-platforms="formData.platforms"
      :collection-count="formData.count"
      :default-method="currentMethod"
      :initial-keyword="formData.keywords"
      @confirm="handleMethodConfirm"
      @cancel="handleMethodCancel"
    />
  </el-card>
</template>

<script setup>
/**
 * CollectionForm - 数据采集配置表单组件
 *
 * 重构后的布局结构：
 * 1. 基础配置区 - 平台选择、采集数量、关键词、策略
 * 2. URL采集区 - 自定义URL输入和采集
 * 3. 高级选项区 - 日期范围、内容类型、排序等
 *
 * @component
 * @example
 * <CollectionForm
 *   v-model="collectionForm"
 *   :collecting="collecting"
 *   :available-platforms="platforms"
 *   @start-collection="handleStart"
 *   @stop-collection="handleStop"
 *   @collect-from-url="handleUrlCollect"
 * />
 */

import { createLogger } from "@/utils/logger";
const log = createLogger("CollectionForm");
import { ref, computed, watch } from "vue";
import { ElMessage } from "element-plus";
import {
  Setting,
  VideoPlay,
  Close,
  InfoFilled,
  QuestionFilled,
  Switch,
  Search,
  Filter,
  Histogram,
  Connection,
  Monitor,
  MagicStick,
} from "@element-plus/icons-vue";
import UrlCollector from "./UrlCollector.vue";
import AdvancedOptions from "./AdvancedOptions.vue";
import CollectionMethodDialog from "./CollectionMethodDialog.vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 表单数据对象 */
  modelValue: {
    type: Object,
    required: true,
  },
  /** 是否正在采集 */
  collecting: {
    type: Boolean,
    default: false,
  },
  /** 可用平台列表 */
  availablePlatforms: {
    type: Array,
    default: () => [],
  },
  /** 采集进度信息 - 需求 3.3 */
  collectionProgress: {
    type: Object,
    default: () => ({
      percentage: 0,
      status: "active",
      current: 0,
      total: 0,
      platform: "",
    }),
  },
  /** 采集元数据 - 需求 3.4, 3.5: 用于显示成功/错误状态 */
  collectionMetadata: {
    type: Object,
    default: () => ({
      errorMessage: "",
      successMessage: "",
      completedAt: null,
    }),
  },
  /** 服务状态列表 - 用于采集方式对话框 */
  serviceStatus: {
    type: Array,
    default: () => [],
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  /** 更新表单数据 */
  "update:modelValue": (value) => true,
  /** 开始采集 */
  "start-collection": () => true,
  /** 停止采集 */
  "stop-collection": () => true,
  /** 从URL采集 */
  "collect-from-url": (urls) => true,
});

// 表单引用
const formRef = ref();

// URL采集状态
const collectingUrl = ref(false);

// 采集方式对话框状态 - 需求 3.1, 4.3
const showMethodDialog = ref(false);

// 当前选中的采集方式 - 需求 4.3
const currentMethod = computed(() => formData.value.strategy || "auto");

/**
 * 按钮状态 - 需求 3.4, 3.5: 用于显示成功/错误状态
 * 'idle' | 'collecting' | 'success' | 'error'
 */
const buttonState = ref("idle");

/**
 * 采集按钮文字 - 需求 3.1, 3.3
 * 采集中显示"采集中..."，否则显示"开始采集"
 */
const collectionButtonText = computed(() => {
  if (props.collecting) {
    const progress = props.collectionProgress;
    if (progress && progress.current > 0) {
      return `采集中 (${progress.current}/${progress.total || props.modelValue.count})`;
    }
    return "采集中...";
  }
  // 需求 3.4, 3.5: 显示成功/错误状态
  if (buttonState.value === "success") {
    return "采集完成 ✓";
  }
  if (buttonState.value === "error") {
    return "采集失败";
  }
  return "开始采集";
});

/**
 * 按钮类型 - 需求 3.4, 3.5: 根据状态改变按钮类型
 */
const buttonType = computed(() => {
  if (buttonState.value === "success") return "success";
  if (buttonState.value === "error") return "danger";
  return "primary";
});

/**
 * 监听采集状态变化 - 需求 3.4, 3.5
 * 采集完成后显示成功/错误状态，然后恢复
 */
watch(
  () => props.collecting,
  (newVal, oldVal) => {
    // 从采集中变为非采集状态
    if (oldVal === true && newVal === false) {
      const progress = props.collectionProgress;
      const metadata = props.collectionMetadata;

      // 判断是成功还是失败
      if (progress?.status === "exception" || metadata?.errorMessage) {
        // 需求 3.5: 错误状态
        buttonState.value = "error";
      } else if (progress?.status === "success" || metadata?.completedAt) {
        // 需求 3.4: 成功状态
        buttonState.value = "success";
      }

      // 2秒后恢复为正常状态
      setTimeout(() => {
        buttonState.value = "idle";
      }, 2000);
    } else if (newVal === true) {
      // 开始采集时重置状态
      buttonState.value = "collecting";
    }
  },
);

// 关键词标签（将字符串转换为数组）
const keywordTags = computed({
  get: () => {
    const keywords = props.modelValue.keywords || "";
    return keywords
      ? keywords
          .split(",")
          .map((k) => k.trim())
          .filter(Boolean)
      : [];
  },
  set: (value) => {
    const keywords = value.join(", ");
    emit("update:modelValue", { ...props.modelValue, keywords });
  },
});

// 关键词输入值（简化版）
const keywordInputValue = computed({
  get: () => props.modelValue.keywords || "",
  set: (value) => {
    emit("update:modelValue", { ...props.modelValue, keywords: value });
  },
});

/**
 * 处理关键词变化
 */
const handleKeywordChange = (value) => {
  emit("update:modelValue", { ...props.modelValue, keywords: value });
};

/**
 * 处理平台选择变化
 */
const handlePlatformsChange = (platforms) => {
  emit("update:modelValue", { ...props.modelValue, platforms });
};

/**
 * 检查平台是否被选中
 * @param {string} platformValue - 平台值
 * @returns {boolean} 是否选中
 */
const isPlatformSelected = (platformValue) => {
  return (formData.value.platforms || []).includes(platformValue);
};

/**
 * 切换平台选中状态
 * @param {string} platformValue - 平台值
 */
const togglePlatform = (platformValue) => {
  const currentPlatforms = formData.value.platforms || [];
  let newPlatforms;

  if (currentPlatforms.includes(platformValue)) {
    // 取消选中
    newPlatforms = currentPlatforms.filter((p) => p !== platformValue);
  } else {
    // 选中
    newPlatforms = [...currentPlatforms, platformValue];
  }

  handlePlatformsChange(newPlatforms);
};

/**
 * 获取平台emoji图标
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

// 关键词建议
const keywordSuggestions = ref([
  "热门",
  "科技",
  "娱乐",
  "体育",
  "财经",
  "时事",
  "教育",
  "健康",
  "旅游",
  "美食",
  "时尚",
  "汽车",
  "房产",
  "游戏",
  "动漫",
]);

// 采集方式选项
const collectionMethods = ref([
  {
    value: "auto",
    label: "自动选择",
    description: "根据平台自动选择最佳采集方式",
    icon: MagicStick,
    color: "#52c41a",
  },
  {
    value: "api",
    label: "API采集",
    description: "使用聚合数据API，速度快、稳定",
    icon: Connection,
    color: "#1890ff",
  },
  {
    value: "crawler",
    label: "爬虫采集",
    description: "网页爬虫直接采集，完全免费",
    icon: Monitor,
    color: "#fa8c16",
  },
  {
    value: "ai",
    label: "AI智能采集",
    description: "AI智能提取，内容更精准",
    icon: MagicStick,
    color: "#722ed1",
  },
]);

// 表单数据（使用computed实现v-model）
const formData = computed({
  get: () => ({
    ...props.modelValue,
    platforms: props.modelValue.platforms || [],
    strategy: props.modelValue.strategy || "auto",
    dateRange: props.modelValue.dateRange || null,
    mode: props.modelValue.mode || "trending",
    formats: props.modelValue.formats || ["title", "content"],
    useAIOptimization: props.modelValue.useAIOptimization || false,
  }),
  set: (value) => emit("update:modelValue", value),
});

// 高级选项数据
// 需求 2.4: 将 useAIOptimization 移至高级选项
const advancedOptionsData = computed({
  get: () => ({
    dateRange: formData.value.dateRange,
    mode: formData.value.mode,
    formats: formData.value.formats,
    useAIOptimization: formData.value.useAIOptimization,
  }),
  set: (value) => {
    emit("update:modelValue", { ...props.modelValue, ...value });
  },
});

// 表单验证规则
const rules = {
  platforms: [
    { required: true, message: "请选择至少一个采集平台", trigger: "change" },
  ],
  count: [
    { required: true, message: "请输入采集数量", trigger: "blur" },
    {
      type: "number",
      min: 1,
      max: 20,
      message: "采集数量应在1-20之间",
      trigger: "blur",
    },
  ],
};

/**
 * 获取采集方式
 * @returns {string} 采集方式
 */
const getMethodFromStrategy = () => {
  return formData.value.strategy || "auto";
};

/**
 * 获取采集方式标签文字 - 需求 4.1
 * @param {string} method - 采集方式
 * @returns {string} 标签文字
 */
const getMethodLabel = (method) => {
  const methodMap = {
    auto: "自动选择",
    api: "API采集",
    crawler: "爬虫采集",
    ai: "AI智能采集",
  };
  return methodMap[method] || "自动选择";
};

/**
 * 获取采集方式标签类型（颜色） - 需求 4.1
 * @param {string} method - 采集方式
 * @returns {string} 标签类型
 */
const getMethodTagType = (method) => {
  const typeMap = {
    auto: "success",
    api: "primary",
    crawler: "warning",
    ai: "info",
  };
  return typeMap[method] || "success";
};

/**
 * 获取采集方式图标 - 需求 4.1
 * @param {string} method - 采集方式
 * @returns {Component} 图标组件
 */
const getMethodIcon = (method) => {
  const iconMap = {
    auto: MagicStick,
    api: Connection,
    crawler: Monitor,
    ai: MagicStick,
  };
  return iconMap[method] || MagicStick;
};

/**
 * 获取采集方式颜色
 * @param {string} method - 采集方式
 * @returns {string} 颜色值
 */
const getMethodColor = (method) => {
  const colorMap = {
    auto: "#52c41a",
    api: "#1890ff",
    crawler: "#fa8c16",
    ai: "#722ed1",
  };
  return colorMap[method] || "#52c41a";
};

/**
 * 处理采集方式变化
 */
const handleMethodChange = (method) => {
  emit("update:modelValue", { ...props.modelValue, strategy: method });
};

/**
 * 打开采集方式选择对话框 - 需求 3.1, 4.2
 */
const openMethodDialog = () => {
  showMethodDialog.value = true;
};

/**
 * 处理采集方式确认 - 需求 3.4, 4.1
 * 简化模式下只接收 { type: string }，完整模式下接收完整数据
 * @param {Object} methodData - 选择的方式数据
 */
const handleMethodConfirm = (methodData) => {
  // 简化模式：只更新采集方式类型
  // 完整模式：更新采集方式、平台和关键词
  const updateData = {
    ...props.modelValue,
    strategy: methodData.type,
  };

  // 只有完整模式才会返回 platforms 和 keyword
  if (methodData.platforms) {
    updateData.platforms = methodData.platforms;
  }
  if (methodData.keyword) {
    updateData.keywords = methodData.keyword;
  }

  emit("update:modelValue", updateData);
  showMethodDialog.value = false;
};

/**
 * 处理采集方式取消 - 需求 3.5
 */
const handleMethodCancel = () => {
  showMethodDialog.value = false;
};

/**
 * 处理采集数量输入，确保值在1-100范围内
 */
const handleCountInput = (value) => {
  let num = parseInt(value, 10);
  if (isNaN(num) || num < 1) {
    num = 1;
  } else if (num > 20) {
    num = 20;
  }
  emit("update:modelValue", { ...props.modelValue, count: num });
};

/**
 * 处理URL验证状态变化
 */
const handleUrlValidationChange = (result) => {
  // URL验证结果处理
};

/**
 * 处理从URL采集
 */
const handleCollectFromUrl = (urls) => {
  emit("collect-from-url", urls);
};

/**
 * 处理开始采集
 */
const handleStartCollection = async () => {
  try {
    await formRef.value.validate();
    emit("start-collection");
  } catch (error) {
    log.error("表单验证失败:", error);
  }
};

/**
 * 处理停止采集
 */
const handleStopCollection = () => {
  emit("stop-collection");
};

/**
 * 验证表单
 * @returns {Promise<boolean>} 验证结果
 */
const validate = async () => {
  try {
    await formRef.value.validate();
    return true;
  } catch (error) {
    return false;
  }
};

// 暴露方法给父组件
defineExpose({
  validate,
  formRef,
  showMethodDialog,
  openMethodDialog,
});
</script>

<style scoped>
/* 需求 5.1: 白色背景和浅灰色边框 */
.collection-config {
  border-radius: 10px;
  border: 1px solid var(--collection-form-border, #e5e7eb);
  background: var(--collection-form-bg, #ffffff);
  box-shadow: var(--collection-form-shadow, 0 2px 12px rgba(0, 0, 0, 0.08));
  overflow: hidden;
  transition: all 0.3s ease;
}

.collection-config:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
}

.collection-config :deep(.el-card__header) {
  padding: 0;
  border-bottom: none;
}

.collection-config :deep(.el-card__body) {
  padding: 14px 16px;
  background: var(--collection-form-bg, #ffffff);
}

/* 需求 5.1: 优化卡片头部渐变色 */
.collection-config :deep(.unified-card-header.gradient-primary) {
  background: var(
    --collection-form-header-bg,
    linear-gradient(135deg, #667eea 0%, #764ba2 100%)
  );
}

.dark .collection-config {
  background: #1e293b;
  border-color: #334155;
}

/* 配置区块样式 */
.config-section {
  margin-bottom: 8px;
}

.config-section:last-child {
  margin-bottom: 0;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.section-header .el-icon {
  font-size: 16px;
  color: var(--el-color-primary);
}

/* 分隔线样式 */
.el-divider {
  margin: 16px 0;
}

.el-divider :deep(.el-divider__text) {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

/* 2x2 网格布局 - 固定宽度紧凑布局，为右侧浮动工具栏留出空间 */
.form-grid-2x2 {
  display: grid;
  grid-template-columns: 340px 180px;
  gap: 12px 20px;
  align-items: start;
}

/* 优化后的表单布局 - 解决重叠问题 */
.form-layout-optimized {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 全宽表单项（平台选择器） */
.form-item-full {
  margin-bottom: 0 !important;
  width: 100%;
}

.form-item-full :deep(.el-form-item__label) {
  padding-bottom: 4px;
  line-height: 1.4;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

/* ========== 美化版三列布局样式 ========== */
.form-row-enhanced {
  display: flex;
  gap: 16px;
  align-items: stretch;
  width: 100%;
  padding: 4px 0;
}

/* 字段卡片基础样式 */
.form-field-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 14px;
  background: var(--el-fill-color-lighter, #f5f7fa);
  border: 1px solid var(--el-border-color-lighter, #e4e7ed);
  border-radius: 10px;
  transition: all 0.25s ease;
}

.form-field-card:hover {
  border-color: var(--el-color-primary-light-5, #a0cfff);
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.1);
}

/* 字段标签样式 */
.field-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-secondary, #909399);
}

.field-label .label-icon {
  font-size: 14px;
  color: var(--el-color-primary, #409eff);
}

/* 必填标记 */
.required-mark::after {
  content: "*";
  color: var(--el-color-danger, #f56c6c);
  margin-left: 2px;
}

/* 采集方式卡片 */
.method-card {
  flex: 0 0 160px;
  min-width: 140px;
  cursor: pointer;
}

.method-card:hover {
  background: var(--el-color-primary-light-9, #ecf5ff);
}

.method-selector-enhanced {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.method-display {
  display: flex;
  align-items: center;
  gap: 8px;
}

.method-icon {
  font-size: 18px;
  transition: transform 0.2s ease;
}

.method-card:hover .method-icon {
  transform: scale(1.15);
}

.method-text {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary, #303133);
  white-space: nowrap;
}

.switch-btn {
  font-size: 12px;
  padding: 2px 6px;
  height: auto;
  opacity: 0.7;
  transition: all 0.2s ease;
}

.method-card:hover .switch-btn {
  opacity: 1;
}

.switch-btn .el-icon {
  transition: transform 0.3s ease;
}

.method-card:hover .switch-btn .el-icon {
  transform: rotate(180deg);
}

/* 关键词卡片 */
.keyword-card {
  flex: 1 1 auto;
  min-width: 180px;
  max-width: 400px;
}

.keyword-input-enhanced {
  width: 100%;
}

.keyword-input-enhanced :deep(.el-input__wrapper) {
  background: var(--el-bg-color, #ffffff);
  border-radius: 8px;
  box-shadow: none;
  border: 1px solid transparent;
  transition: all 0.2s ease;
}

.keyword-input-enhanced :deep(.el-input__wrapper:hover) {
  border-color: var(--el-color-primary-light-5, #a0cfff);
}

.keyword-input-enhanced :deep(.el-input__wrapper.is-focus) {
  border-color: var(--el-color-primary, #409eff);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.15);
}

.keyword-input-enhanced .input-icon {
  color: var(--el-text-color-placeholder, #a8abb2);
}

/* 采集数量卡片 */
.count-card {
  flex: 0 0 120px;
  min-width: 100px;
}

.count-input-enhanced {
  width: 100%;
}

.count-input-enhanced :deep(.el-input__wrapper) {
  background: var(--el-bg-color, #ffffff);
  border-radius: 8px;
  padding: 0 8px;
}

.count-input-enhanced :deep(.el-input-number__decrease),
.count-input-enhanced :deep(.el-input-number__increase) {
  background: transparent;
  border: none;
}

.count-input-enhanced :deep(.el-input__inner) {
  text-align: center;
  font-weight: 600;
  font-size: 15px;
  color: var(--el-color-primary, #409eff);
}

/* 响应式布局 */
@media (max-width: 768px) {
  .form-row-enhanced {
    flex-wrap: wrap;
    gap: 12px;
  }

  .method-card {
    flex: 0 0 100%;
  }

  .keyword-card {
    flex: 1 1 calc(60% - 6px);
    max-width: none;
  }

  .count-card {
    flex: 0 0 calc(40% - 6px);
  }
}

@media (max-width: 480px) {
  .form-row-enhanced {
    flex-direction: column;
    gap: 10px;
  }

  .method-card,
  .keyword-card,
  .count-card {
    flex: 0 0 100%;
    max-width: 100%;
  }
}

/* ========== 深色主题适配 ========== */
.dark .form-field-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

.dark .form-field-card:hover {
  background: rgba(64, 158, 255, 0.08);
  border-color: rgba(64, 158, 255, 0.3);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

.dark .field-label {
  color: var(--el-text-color-secondary, #a3a6ad);
}

.dark .field-label .label-icon {
  color: var(--el-color-primary-light-3, #79bbff);
}

.dark .method-card:hover {
  background: rgba(64, 158, 255, 0.12);
}

.dark .method-text {
  color: var(--el-text-color-primary, #e5eaf3);
}

.dark .keyword-input-enhanced :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.06);
  border-color: transparent;
}

.dark .keyword-input-enhanced :deep(.el-input__wrapper:hover) {
  border-color: rgba(64, 158, 255, 0.4);
  background: rgba(255, 255, 255, 0.08);
}

.dark .keyword-input-enhanced :deep(.el-input__wrapper.is-focus) {
  border-color: var(--el-color-primary, #409eff);
  background: rgba(255, 255, 255, 0.1);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2);
}

.dark .count-input-enhanced :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.06);
}

.dark .count-input-enhanced :deep(.el-input__inner) {
  color: var(--el-color-primary-light-3, #79bbff);
}

/* ========== 保留旧样式兼容性 ========== */
/* 三列布局行（采集方式 | 关键词 | 数量） - 使用Flexbox精确控制 */
.form-row-three-cols {
  display: flex !important;
  flex-wrap: nowrap !important;
  gap: 24px !important;
  align-items: flex-start !important;
  width: 100% !important;
  box-sizing: border-box !important;
  padding: 8px 0 !important;
}

.form-item-method {
  flex: 0 0 140px !important;
  width: 140px !important;
  max-width: 140px !important;
  min-width: 0 !important;
}

.form-item-keyword {
  flex: 1 1 auto !important;
  min-width: 120px !important;
  max-width: 320px !important;
  overflow: hidden !important;
}

.form-item-count {
  flex: 0 0 90px !important;
  width: 90px !important;
  max-width: 90px !important;
  min-width: 0 !important;
}

.form-item-method,
.form-item-keyword,
.form-item-count {
  margin-bottom: 0 !important;
  box-sizing: border-box !important;
}

.form-item-method :deep(.el-form-item__label),
.form-item-keyword :deep(.el-form-item__label),
.form-item-count :deep(.el-form-item__label) {
  padding-bottom: 6px !important;
  line-height: 1.4 !important;
  font-size: 13px !important;
  color: var(--el-text-color-regular);
  white-space: nowrap !important;
}

/* 必填标签样式 */
.required-label::before {
  content: "*";
  color: var(--el-color-danger);
  margin-right: 4px;
}

/* 关键词输入框 - 调整宽度 */
.form-item-keyword :deep(.el-form-item__content) {
  max-width: 320px !important;
}

.form-item-keyword :deep(.el-input) {
  width: 100% !important;
  max-width: 320px !important;
}

.form-item-keyword :deep(.el-input__wrapper) {
  max-width: 320px !important;
}

/* 采集数量输入框 */
.form-item-count :deep(.el-form-item__content) {
  width: 90px !important;
  max-width: 90px !important;
}

.form-item-count :deep(.el-input) {
  width: 90px !important;
  max-width: 90px !important;
}

.form-item-count :deep(.el-input__wrapper) {
  padding: 0 8px !important;
  max-width: 90px !important;
}

.form-item-count :deep(.el-input__inner) {
  text-align: center !important;
}

/* 响应式：小屏幕调整 */
@media (max-width: 768px) {
  .form-row-three-cols {
    flex-wrap: wrap !important;
    gap: 16px !important;
  }

  .form-item-method {
    flex: 0 0 100% !important;
    width: 100% !important;
    max-width: 100% !important;
  }

  .form-item-keyword {
    flex: 1 1 auto !important;
    max-width: none !important;
  }

  .form-item-keyword :deep(.el-form-item__content),
  .form-item-keyword :deep(.el-input),
  .form-item-keyword :deep(.el-input__wrapper) {
    max-width: none !important;
  }

  .form-item-count {
    flex: 0 0 100px !important;
    width: 100px !important;
    max-width: 100px !important;
  }
}

@media (max-width: 480px) {
  .form-row-three-cols {
    flex-direction: column !important;
    gap: 12px !important;
  }

  .form-item-method,
  .form-item-keyword,
  .form-item-count {
    flex: 0 0 100% !important;
    width: 100% !important;
    max-width: 100% !important;
  }

  .form-item-count :deep(.el-form-item__content) {
    width: 100% !important;
    max-width: 100% !important;
  }

  .form-item-count :deep(.el-input) {
    width: 100% !important;
    max-width: 100% !important;
  }
}

@media (max-width: 640px) {
  .form-layout-optimized {
    gap: 12px;
  }
}

.grid-item {
  margin-bottom: 0 !important;
  min-width: 0;
}

.grid-item :deep(.el-form-item__label) {
  padding-bottom: 4px;
  line-height: 1.4;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.grid-item :deep(.el-form-item__content) {
  line-height: 1;
}

.form-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  font-weight: 500;
}

/* 统一输入框高度 */
.grid-item :deep(.el-select),
.grid-item :deep(.el-input) {
  width: 100% !important;
}

/* 数字输入框 - 隐藏浏览器默认的上下箭头 */
.grid-item.grid-narrow :deep(.el-input input[type="number"]) {
  -moz-appearance: textfield;
}

.grid-item.grid-narrow
  :deep(.el-input input[type="number"]::-webkit-outer-spin-button),
.grid-item.grid-narrow
  :deep(.el-input input[type="number"]::-webkit-inner-spin-button) {
  -webkit-appearance: none;
  margin: 0;
}

/* 响应式：小屏幕单列 */
@media (max-width: 640px) {
  .form-grid-2x2 {
    grid-template-columns: 1fr;
    gap: 10px;
  }
}

/* 平台按钮组样式 - 自适应布局，最多5列 */
.platform-button-group {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  width: 100%;
}

.platform-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 6px 12px;
  border: 1px solid var(--el-border-color, #dcdfe6);
  border-radius: 16px;
  background: var(--el-fill-color-blank, #ffffff);
  color: var(--el-text-color-regular, #606266);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  outline: none;
  white-space: nowrap;
  flex-shrink: 0;
}

.platform-button:hover:not(.platform-button--disabled) {
  border-color: var(--el-color-primary, #409eff);
  color: var(--el-color-primary, #409eff);
  background: var(--el-color-primary-light-9, #ecf5ff);
}

.platform-button--selected {
  border-color: var(--el-color-primary, #409eff);
  background: var(--el-color-primary-light-9, #ecf5ff);
  color: var(--el-color-primary, #409eff);
  font-weight: 500;
}

.platform-button--selected:hover {
  background: var(--el-color-primary-light-8, #d9ecff);
}

.platform-button--disabled {
  opacity: 0.5;
  cursor: not-allowed;
  background: var(--el-fill-color-light, #f5f7fa);
}

.platform-emoji {
  font-size: 12px;
}

.platform-name {
  font-size: 12px;
}

/* 帮助图标 */
.help-icon {
  font-size: 14px;
  color: #909399;
  cursor: help;
  transition: all 0.3s ease;
  flex-shrink: 0;
}

.help-icon:hover {
  color: #409eff;
  transform: scale(1.1);
}

.form-hint {
  margin-top: 3px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  display: flex;
  align-items: center;
  gap: 3px;
}

/* 深色主题适配 - 需求 6.1 */
.dark .section-header {
  border-bottom-color: var(--collection-section-header-border, #475569);
  color: var(--collection-section-header-color, #e2e8f0);
}

.dark .section-header .el-icon {
  color: var(--collection-section-icon-color, #60a5fa);
}

/* 深色主题表单标签 */
.dark .form-label {
  color: var(--collection-text-secondary, #cbd5e1);
}

/* 深色主题网格布局 */
.dark .form-grid-2x2 {
  background: transparent;
}

.dark .grid-item {
  background: transparent;
}

.dark .grid-item :deep(.el-form-item__label) {
  color: var(--collection-text-secondary, #cbd5e1);
}

/* 深色主题卡片样式 - 需求 6.1 */
.dark .collection-config {
  background: var(--collection-form-bg, #1e293b);
  border-color: var(--collection-form-border, #334155);
  box-shadow: var(--collection-form-shadow, 0 2px 12px rgba(0, 0, 0, 0.3));
}

.dark .collection-config:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4);
}

.dark .collection-config :deep(.el-card__body) {
  background: var(--collection-form-bg, #1e293b) !important;
  background-color: var(--collection-form-bg, #1e293b) !important;
}

/* 深色主题表单背景 - 移除遮罩效果 */
.dark .collection-config :deep(.el-form) {
  background: transparent !important;
  background-color: transparent !important;
}

.dark .collection-config :deep(.el-form > *) {
  background: transparent !important;
  background-color: transparent !important;
}

/* 深色主题配置区块背景透明 */
.dark .collection-config :deep(.config-section) {
  background: transparent !important;
  background-color: transparent !important;
}

/* 深色主题表单项背景透明 */
.dark .collection-config :deep(.el-form-item) {
  background: transparent !important;
}

.dark .collection-config :deep(.el-form-item__content) {
  background: transparent !important;
}

/* 深色主题网格项背景透明 */
.dark .collection-config :deep(.form-grid-2x2) {
  background: transparent !important;
}

.dark .collection-config :deep(.grid-item) {
  background: transparent !important;
}

/* 深色主题卡片头部渐变 - 需求 6.1 */
.dark .collection-config :deep(.unified-card-header.gradient-primary) {
  background: var(
    --collection-form-header-bg,
    linear-gradient(135deg, #4c51bf 0%, #553c9a 100%)
  );
}

/* 深色主题头部按钮文字可见性 - 需求 3.1, 3.2, 3.3 */
.dark .unified-card-header .el-button--primary,
.dark .unified-card-header .el-button--primary span,
.dark .unified-card-header .el-button--danger,
.dark .unified-card-header .el-button--danger span {
  color: #ffffff !important;
}

.dark .unified-card-header .el-button--primary .el-icon,
.dark .unified-card-header .el-button--danger .el-icon {
  color: #ffffff !important;
}

/* 深色主题按钮加载状态 */
.dark .unified-card-header .el-button--primary.is-loading,
.dark .unified-card-header .el-button--primary.is-loading span {
  color: rgba(255, 255, 255, 0.8) !important;
}

/* 深色主题按钮禁用状态 */
.dark .unified-card-header .el-button--primary.is-disabled,
.dark .unified-card-header .el-button--primary.is-disabled span {
  color: rgba(255, 255, 255, 0.6) !important;
}

/* 需求 3.1, 3.2, 3.3: 采集按钮状态优化样式 */
.collection-button-wrapper {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.collection-start-button {
  min-width: 100px;
  transition: all 0.3s ease;
}

.collection-start-button.is-collecting {
  background: linear-gradient(90deg, #409eff 0%, #67c23a 100%);
  border-color: transparent;
  animation: collecting-pulse 1.5s ease-in-out infinite;
}

.collection-start-button .button-text {
  white-space: nowrap;
}

/* 需求 3.3: 采集进度百分比指示器 */
.collection-progress-indicator {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 42px;
  padding: 2px 8px;
  font-size: 12px;
  font-weight: 600;
  color: #ffffff;
  background: linear-gradient(135deg, #67c23a 0%, #409eff 100%);
  border-radius: 12px;
  animation: progress-glow 1.5s ease-in-out infinite;
}

/* 采集中脉冲动画 */
@keyframes collecting-pulse {
  0%,
  100% {
    box-shadow: 0 0 0 0 rgba(64, 158, 255, 0.4);
  }
  50% {
    box-shadow: 0 0 0 8px rgba(64, 158, 255, 0);
  }
}

/* 进度指示器发光动画 */
@keyframes progress-glow {
  0%,
  100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.85;
    transform: scale(1.02);
  }
}

/* 需求 3.4: 采集成功状态样式 */
.collection-start-button.is-success {
  background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%) !important;
  border-color: #67c23a !important;
  animation: success-pulse 0.5s ease-out;
}

/* 需求 3.5: 采集错误状态样式 */
.collection-start-button.is-error {
  background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%) !important;
  border-color: #f56c6c !important;
  animation: error-shake 0.5s ease-out;
}

/* 成功脉冲动画 */
@keyframes success-pulse {
  0% {
    transform: scale(1);
    box-shadow: 0 0 0 0 rgba(103, 194, 58, 0.7);
  }
  50% {
    transform: scale(1.05);
    box-shadow: 0 0 0 10px rgba(103, 194, 58, 0);
  }
  100% {
    transform: scale(1);
    box-shadow: 0 0 0 0 rgba(103, 194, 58, 0);
  }
}

/* 错误抖动动画 */
@keyframes error-shake {
  0%,
  100% {
    transform: translateX(0);
  }
  10%,
  30%,
  50%,
  70%,
  90% {
    transform: translateX(-2px);
  }
  20%,
  40%,
  60%,
  80% {
    transform: translateX(2px);
  }
}

/* 深色主题采集按钮样式 */
.dark .collection-start-button.is-collecting {
  background: linear-gradient(90deg, #3a8ee6 0%, #5daf34 100%);
}

.dark .collection-progress-indicator {
  background: linear-gradient(135deg, #5daf34 0%, #3a8ee6 100%);
}

/* 深色主题成功状态 */
.dark .collection-start-button.is-success {
  background: linear-gradient(135deg, #5daf34 0%, #73d13d 100%) !important;
  border-color: #5daf34 !important;
}

/* 深色主题错误状态 */
.dark .collection-start-button.is-error {
  background: linear-gradient(135deg, #e65c5c 0%, #f56c6c 100%) !important;
  border-color: #e65c5c !important;
}

/* 深色主题帮助图标 - 需求 6.5 */
.dark .help-icon {
  color: #94a3b8;
}

.dark .help-icon:hover {
  color: #60a5fa;
}

/* 深色主题表单提示 - 需求 6.4 */
.dark .form-hint {
  color: var(--form-hint-color, #94a3b8);
}

/* 深色主题分隔线 - 优化可见性 */
.dark .el-divider {
  border-color: var(--collection-divider-color, #475569);
  opacity: 0.8;
}

/* 深色主题配置区块 */
.dark .config-section {
  background: transparent;
}

/* 采集方式选项样式 */
.method-option {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 2px 0;
}

/* 采集方式选择器样式 - 需求 4.1, 4.2 */
.method-selector {
  display: flex;
  flex-direction: column;
  gap: 6px;
  width: 100%;
}

.method-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.25s ease;
  border-radius: 8px;
  border: 1px solid transparent;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.method-tag:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
}

.method-tag:active {
  transform: translateY(0);
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.1);
}

.method-tag-icon {
  font-size: 15px;
  transition: transform 0.2s ease;
}

.method-tag:hover .method-tag-icon {
  transform: scale(1.1);
}

/* 切换方式按钮样式 - 需求 4.2 */
.switch-method-btn {
  font-size: 12px;
  padding: 4px 8px;
  height: auto;
  border-radius: 6px;
  transition: all 0.2s ease;
  color: var(--el-color-primary);
}

.switch-method-btn:hover {
  background: var(--el-color-primary-light-9);
  transform: translateX(2px);
}

.switch-method-btn .el-icon {
  margin-right: 4px;
  transition: transform 0.2s ease;
}

.switch-method-btn:hover .el-icon {
  transform: rotate(180deg);
}

/* 深色主题采集方式选择器 */
.dark .method-selector {
  background: transparent;
}

.dark .method-tag {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.1);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
}

.dark .method-tag:hover {
  background: rgba(255, 255, 255, 0.12);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

/* 深色主题切换方式按钮 */
.dark .switch-method-btn {
  color: var(--el-color-primary-light-3);
}

.dark .switch-method-btn:hover {
  background: rgba(64, 158, 255, 0.15);
  color: var(--el-color-primary);
}

.method-icon-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 6px;
  flex-shrink: 0;
}

.method-icon-wrapper .el-icon {
  font-size: 14px;
}

.method-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

/* 深色主题采集方式选项 */
.dark .method-label {
  color: var(--el-text-color-primary);
}

/* 深色主题关键词输入框 */
.dark .keyword-input-styled :deep(.keyword-tags-container) {
  background: var(--el-fill-color-darker);
  border-color: var(--el-border-color-darker);
}

/* 深色主题平台按钮组 */
.dark .platform-button {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.15);
  color: var(--el-text-color-regular, #a3a6ad);
}

.dark .platform-button:hover:not(.platform-button--disabled) {
  border-color: var(--el-color-primary, #409eff);
  background: rgba(64, 158, 255, 0.15);
  color: var(--el-color-primary, #409eff);
}

.dark .platform-button--selected {
  border-color: var(--el-color-primary, #409eff);
  background: rgba(64, 158, 255, 0.2);
  color: var(--el-color-primary, #409eff);
}

.dark .platform-button--selected:hover {
  background: rgba(64, 158, 255, 0.25);
}

.dark .platform-button--disabled {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.08);
}
</style>

<!-- 全局样式，用于下拉框弹出层 -->
<style>
/* 采集方式选择器下拉框 */
.method-select-popper {
  min-width: 180px !important;
}

.method-select-popper .el-select-dropdown__item {
  padding: 8px 12px;
  height: auto;
}
</style>
