<template>
  <el-dialog
    v-model="dialogVisible"
    title="选择采集方式"
    :width="dialogWidth"
    :close-on-click-modal="false"
    class="collection-method-dialog"
    @close="handleClose"
  >
    <div class="dialog-content">
      <!-- 采集方式选项 -->
      <div class="method-options">
        <div
          v-for="method in collectionMethods"
          :key="method.type"
          class="method-card"
          :class="{
            'is-selected': selectedMethod === method.type,
            'is-disabled': !isMethodAvailable(method.type),
          }"
          @click="selectMethod(method.type)"
          @mouseenter="hoveredMethod = method.type"
          @mouseleave="hoveredMethod = null"
        >
          <!-- 方式图标和标题 -->
          <div class="method-header">
            <div
              class="method-icon"
              :style="{
                backgroundColor: method.color + '20',
                color: method.color,
              }"
            >
              <el-icon :size="20">
                <component :is="method.icon" />
              </el-icon>
            </div>
            <div class="method-info">
              <h4 class="method-title">{{ method.title }}</h4>
              <span class="method-subtitle">{{ method.subtitle }}</span>
            </div>
            <!-- 状态标签 -->
            <div class="method-status">
              <el-tag
                v-if="!isMethodAvailable(method.type)"
                type="info"
                size="small"
              >
                未配置
              </el-tag>
              <el-tag v-else-if="method.isFree" type="success" size="small">
                免费
              </el-tag>
              <el-tag
                v-else-if="method.isRecommended"
                type="primary"
                size="small"
              >
                推荐
              </el-tag>
            </div>
          </div>

          <!-- 简要说明 -->
          <p class="method-description">{{ method.description }}</p>

          <!-- 服务统计信息 - 需求: 8.1, 8.2 -->
          <div v-if="getServiceStats(method.type)" class="service-stats">
            <div class="stats-row">
              <span class="stats-label">调用次数</span>
              <span class="stats-value">{{
                formatNumber(getServiceStats(method.type).totalCalls)
              }}</span>
            </div>
            <div v-if="!method.isFree" class="stats-row">
              <span class="stats-label">累计成本</span>
              <span class="stats-value">{{
                formatCost(getServiceStats(method.type).totalCost)
              }}</span>
            </div>
            <!-- 配额信息 - 需求: 8.2 -->
            <div
              v-if="getServiceStats(method.type).hasQuota"
              class="stats-row quota-row"
            >
              <span class="stats-label">配额使用</span>
              <div class="quota-info">
                <el-progress
                  :percentage="getQuotaPercentage(method.type)"
                  :stroke-width="6"
                  :color="
                    getQuotaPercentage(method.type) >= 80
                      ? '#f56c6c'
                      : getQuotaPercentage(method.type) >= 60
                        ? '#e6a23c'
                        : '#67c23a'
                  "
                  :show-text="false"
                  class="quota-progress"
                />
                <span class="quota-text">
                  {{ formatNumber(getServiceStats(method.type).quotaUsed) }} /
                  {{ formatNumber(getServiceStats(method.type).quotaLimit) }}
                </span>
              </div>
            </div>
          </div>

          <!-- 配额警告 - 需求: 8.3 -->
          <div v-if="isQuotaLow(method.type)" class="quota-warning">
            <el-icon><WarningFilled /></el-icon>
            <span
              >配额即将用尽，剩余
              {{ getServiceStats(method.type).quotaRemaining }} 次</span
            >
          </div>

          <!-- 配额用尽提示 - 需求: 8.4 -->
          <div v-if="isQuotaExhausted(method.type)" class="quota-exhausted">
            <el-icon><CircleCloseFilled /></el-icon>
            <span>配额已用尽，请充值或等待配额重置</span>
          </div>

          <!-- 选中指示器 -->
          <div v-if="selectedMethod === method.type" class="selected-indicator">
            <el-icon><Check /></el-icon>
          </div>

          <!-- 配置按钮 - 底部显示，不遮挡内容 -->
          <div v-if="!isMethodAvailable(method.type)" class="disabled-overlay">
            <el-button
              v-if="isQuotaExhausted(method.type)"
              type="warning"
              size="small"
              @click.stop="handleQuotaExhausted(method.type)"
            >
              <el-icon style="margin-right: 4px"><WarningFilled /></el-icon>
              充值配额
            </el-button>
            <el-button
              v-else
              type="primary"
              size="small"
              @click.stop="goToConfig(method.type)"
            >
              <el-icon style="margin-right: 4px"><Setting /></el-icon>
              前往配置
            </el-button>
          </div>
        </div>
      </div>

      <!-- 方式详情展示（悬停时显示） -->
      <transition name="fade">
        <div
          v-if="hoveredMethod && methodDetails[hoveredMethod]"
          class="method-details-panel"
        >
          <h5 class="details-title">
            <el-icon><InfoFilled /></el-icon>
            {{ getMethodTitle(hoveredMethod) }} - 详细特点
          </h5>
          <div class="details-grid">
            <div class="detail-item">
              <span class="detail-label">速度</span>
              <div class="detail-value">
                <el-rate
                  :model-value="methodDetails[hoveredMethod].speed"
                  disabled
                  :max="5"
                  size="small"
                />
              </div>
            </div>
            <div class="detail-item">
              <span class="detail-label">稳定性</span>
              <div class="detail-value">
                <el-rate
                  :model-value="methodDetails[hoveredMethod].stability"
                  disabled
                  :max="5"
                  size="small"
                />
              </div>
            </div>
            <div class="detail-item">
              <span class="detail-label">成本</span>
              <span
                class="detail-text"
                :class="methodDetails[hoveredMethod].costClass"
              >
                {{ methodDetails[hoveredMethod].costText }}
              </span>
            </div>
            <div class="detail-item">
              <span class="detail-label">适用平台</span>
              <span class="detail-text">{{
                methodDetails[hoveredMethod].platforms
              }}</span>
            </div>
          </div>
        </div>
      </transition>

      <!-- 平台选择区域 - 仅完整模式显示 -->
      <div v-if="showPlatformSelection" class="platform-selection">
        <div class="platform-selection-header">
          <span class="platform-selection-title">选择采集平台</span>
          <span v-if="selectedMethod" class="platform-count-badge">
            支持 {{ supportedPlatformCount }} 个平台
          </span>
          <el-tooltip
            content="选择要采集数据的平台（支持多选），平台列表根据采集方式自动过滤"
            placement="top"
          >
            <el-icon class="help-icon"><QuestionFilled /></el-icon>
          </el-tooltip>
        </div>
        <div class="platform-options">
          <el-checkbox-group
            v-model="selectedPlatformList"
            class="platform-checkbox-group"
          >
            <el-checkbox-button
              v-for="platform in filteredPlatforms"
              :key="platform.value"
              :value="platform.value"
            >
              <span class="platform-option-content">
                <span class="platform-icon">{{ platform.icon }}</span>
                <span class="platform-name">{{ platform.label }}</span>
              </span>
            </el-checkbox-button>
          </el-checkbox-group>
        </div>
        <div v-if="selectedPlatformList.length === 0" class="platform-hint">
          <el-icon><WarningFilled /></el-icon>
          <span>请至少选择一个平台</span>
        </div>
        <div
          v-if="selectedMethod && supportedPlatformCount < allPlatforms.length"
          class="platform-method-hint"
        >
          <el-icon><InfoFilled /></el-icon>
          <span
            >{{ getMethodTitle(selectedMethod) }}支持
            {{ supportedPlatformCount }}
            个平台，切换采集方式可获得更多平台选择</span
          >
        </div>
      </div>

      <!-- 关键词输入区域 - 仅完整模式显示 -->
      <div v-if="showKeywordInput" class="keyword-input-section">
        <div class="keyword-input-header">
          <span class="keyword-input-title">输入关键词</span>
          <el-tooltip
            content="输入要采集的关键词，多个关键词用逗号分隔"
            placement="top"
          >
            <el-icon class="help-icon"><QuestionFilled /></el-icon>
          </el-tooltip>
        </div>
        <el-input
          v-model="keywordInput"
          placeholder="请输入采集关键词"
          clearable
          class="keyword-input-field"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <div v-if="!keywordInput || !keywordInput.trim()" class="keyword-hint">
          <el-icon><WarningFilled /></el-icon>
          <span>请输入关键词后再确认采集</span>
        </div>
      </div>

      <!-- 记住选择选项 - 仅完整模式显示 -->
      <div v-if="showRememberChoice" class="remember-choice">
        <div class="remember-choice-left">
          <el-checkbox v-model="rememberChoice"> 记住我的选择 </el-checkbox>
          <el-tooltip content="下次采集时将自动使用此方式" placement="top">
            <el-icon class="help-icon"><QuestionFilled /></el-icon>
          </el-tooltip>
        </div>
        <!-- 需求: 5.4 - 提供"重新选择"按钮清除偏好 -->
        <el-button
          v-if="hasStoredPreference"
          type="info"
          size="small"
          link
          @click="handleClearPreference"
        >
          <el-icon><RefreshRight /></el-icon>
          重新选择
        </el-button>
      </div>

      <!-- 所有服务未配置提示 -->
      <el-alert
        v-if="!hasAnyServiceConfigured"
        title="未配置任何采集服务"
        type="warning"
        :closable="false"
        show-icon
        class="no-service-alert"
      >
        <template #default>
          <p>请先配置至少一个采集服务才能开始采集。</p>
          <el-button type="primary" size="small" @click="goToSettings">
            前往设置
          </el-button>
        </template>
      </el-alert>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleCancel">取消</el-button>
        <el-button
          type="primary"
          :disabled="!selectedMethod || !isMethodAvailable(selectedMethod)"
          @click="handleConfirm"
        >
          {{ confirmButtonText }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
/**
 * CollectionMethodDialog - 采集方式选择对话框组件
 *
 * 功能：
 * - 显示三种采集方式（API采集、爬虫采集、AI智能采集）
 * - 根据服务配置状态禁用未配置的选项
 * - 提供"记住我的选择"复选框
 * - 悬停显示各方式的详细特点
 *
 * 需求: 1.1, 1.2, 1.3, 4.1, 4.2
 */

import { createLogger } from "@/utils/logger";
const log = createLogger("CollectionMethodDialog");
import { ref, computed, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Check,
  InfoFilled,
  QuestionFilled,
  Connection,
  Monitor,
  MagicStick,
  RefreshRight,
  WarningFilled,
  CircleCloseFilled,
  Search,
  Setting,
} from "@element-plus/icons-vue";

/**
 * Props定义
 */
const props = defineProps({
  /** 对话框可见性 */
  visible: {
    type: Boolean,
    default: false,
  },
  /** 服务状态列表 */
  serviceStatus: {
    type: Array,
    default: () => [],
  },
  /** 已选平台 */
  selectedPlatforms: {
    type: Array,
    default: () => [],
  },
  /** 采集数量 */
  collectionCount: {
    type: Number,
    default: 20,
  },
  /** 默认选中的方式 */
  defaultMethod: {
    type: String,
    default: null,
  },
  /** 初始关键词 */
  initialKeyword: {
    type: String,
    default: "",
  },
  /**
   * 对话框显示模式
   * - 'simple': 简化模式，只显示采集方式选择卡片和详细特点面板
   * - 'full': 完整模式，包含平台选择、关键词输入、记住选择等完整功能
   * 需求: 5.1, 5.2
   */
  mode: {
    type: String,
    default: "full",
    validator: (value) => ["simple", "full"].includes(value),
  },
});

/**
 * Emits定义
 */
const emit = defineEmits({
  "update:visible": (visible) => typeof visible === "boolean",
  confirm: (method) => true,
  cancel: () => true,
  "preference-cleared": () => true,
});

const router = useRouter();

// 对话框可见性
const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit("update:visible", val),
});

/**
 * 模式相关计算属性
 * 需求: 1.2, 1.3, 1.4, 2.2, 2.3, 2.4
 */

/** 是否为简化模式 */
const isSimpleMode = computed(() => props.mode === "simple");

/** 是否显示平台选择区域 - 仅完整模式显示 */
const showPlatformSelection = computed(() => !isSimpleMode.value);

/** 是否显示关键词输入区域 - 仅完整模式显示 */
const showKeywordInput = computed(() => !isSimpleMode.value);

/** 是否显示记住选择区域 - 仅完整模式显示 */
const showRememberChoice = computed(() => !isSimpleMode.value);

/**
 * 对话框宽度 - 根据模式调整
 * 需求: 1.1 - 简化模式使用较小宽度(680px)，完整模式保持现有宽度(780px)
 */
const dialogWidth = computed(() => (isSimpleMode.value ? "680px" : "780px"));

/**
 * 确认按钮文案 - 根据模式调整
 * 需求: 3.3 - 简化模式显示"确认选择"，完整模式显示"确认采集"
 */
const confirmButtonText = computed(() =>
  isSimpleMode.value ? "确认选择" : "确认采集",
);

// 选中的采集方式
const selectedMethod = ref(null);

// 悬停的方式
const hoveredMethod = ref(null);

// 记住选择
const rememberChoice = ref(false);

// 关键词输入
const keywordInput = ref("");

// 采集方式配置
const collectionMethods = [
  {
    type: "api",
    title: "API采集",
    subtitle: "聚合数据API",
    description:
      "使用聚合数据API快速获取热搜数据，速度快、数据稳定，适合批量采集。",
    icon: Connection,
    color: "#1890ff",
    serviceName: "juhe",
    isRecommended: true,
    isFree: false,
    // 配额信息（如果有配额限制）
    hasQuota: true,
    quotaLimit: 10000, // 每月配额限制
  },
  {
    type: "crawler",
    title: "爬虫采集",
    subtitle: "网页爬虫",
    description: "使用网页爬虫直接采集平台数据，完全免费，支持更多平台。",
    icon: Monitor,
    color: "#fa8c16",
    serviceName: "crawler",
    isRecommended: false,
    isFree: true,
    hasQuota: false,
  },
  {
    type: "ai",
    title: "AI智能采集",
    subtitle: "Jina Reader",
    description: "使用AI智能提取网页内容，支持任意URL，内容提取更精准。",
    icon: MagicStick,
    color: "#52c41a",
    serviceName: "jina_reader",
    isRecommended: false,
    isFree: true,
    hasQuota: false,
  },
];

// 方式详情（悬停时显示）
const methodDetails = {
  api: {
    speed: 5,
    stability: 5,
    costText: "约0.01元/次",
    costClass: "cost-low",
    platforms: "微博、知乎、百度（3个平台）",
  },
  crawler: {
    speed: 3,
    stability: 3,
    costText: "免费",
    costClass: "cost-free",
    platforms:
      "微博、知乎、36氪、虎嗅、少数派、IT之家、华尔街见闻、财联社（8个平台）",
  },
  ai: {
    speed: 4,
    stability: 4,
    costText: "免费",
    costClass: "cost-free",
    platforms: "微博、知乎、百度（3个平台）",
  },
};

// 所有平台列表 - 专注于文章内容平台
const allPlatforms = [
  { value: "weibo", label: "微博", icon: "🔥" },
  { value: "zhihu", label: "知乎", icon: "💡" },
  { value: "baidu", label: "百度", icon: "🔍" },
  { value: "36kr", label: "36氪", icon: "📱" },
  { value: "huxiu", label: "虎嗅", icon: "🐯" },
  { value: "sspai", label: "少数派", icon: "📲" },
  { value: "ithome", label: "IT之家", icon: "💻" },
  { value: "wallstreetcn", label: "华尔街见闻", icon: "📈" },
  { value: "cls", label: "财联社", icon: "💹" },
];

// 选中的平台列表
const selectedPlatformList = ref([]);

// 各采集方式支持的平台 - 专注于文章内容平台
// 注意：需要与后端 RSSHub 支持的平台保持同步
// RSSHub 当前支持：weibo, zhihu, 36kr, huxiu, sspai, ithome, wallstreetcn, cls, v2ex
// API (聚合数据) 支持：weibo, zhihu, baidu
// AI (Jina Reader) 支持：weibo, zhihu, baidu
const methodPlatformSupport = {
  api: ["weibo", "zhihu", "baidu"],
  crawler: [
    "weibo",
    "zhihu",
    "36kr",
    "huxiu",
    "sspai",
    "ithome",
    "wallstreetcn",
    "cls",
  ],
  ai: ["weibo", "zhihu", "baidu"],
};

/**
 * 根据选中的采集方式过滤可用平台列表
 * 当选择采集方式后，只显示该方式支持的平台
 */
const filteredPlatforms = computed(() => {
  if (!selectedMethod.value) {
    return allPlatforms;
  }
  const supportedPlatforms = methodPlatformSupport[selectedMethod.value] || [];
  return allPlatforms.filter((p) => supportedPlatforms.includes(p.value));
});

/**
 * 获取当前采集方式支持的平台数量
 */
const supportedPlatformCount = computed(() => {
  if (!selectedMethod.value) return allPlatforms.length;
  return methodPlatformSupport[selectedMethod.value]?.length || 0;
});

/**
 * 检查平台是否可用（根据选中的采集方式）
 * @param {string} platformValue - 平台值
 * @returns {boolean} 是否可用
 */
const isPlatformAvailable = (platformValue) => {
  if (!selectedMethod.value) return true;
  const supportedPlatforms = methodPlatformSupport[selectedMethod.value] || [];
  return supportedPlatforms.includes(platformValue);
};

/**
 * 检查采集方式是否可用
 * @param {string} methodType - 采集方式类型
 * @returns {boolean} 是否可用
 */
const isMethodAvailable = (methodType) => {
  const method = collectionMethods.find((m) => m.type === methodType);
  if (!method) return false;

  const service = props.serviceStatus.find(
    (s) => s.name === method.serviceName,
  );
  if (!service?.configured) return false;

  // 需求: 8.4 - 配额用尽时禁用该采集方式
  if (method.hasQuota && isQuotaExhausted(methodType)) {
    return false;
  }

  return true;
};

/**
 * 获取服务统计信息
 * 需求: 8.1 - 显示各服务的调用次数统计
 * @param {string} methodType - 采集方式类型
 * @returns {Object} 统计信息
 */
const getServiceStats = (methodType) => {
  const method = collectionMethods.find((m) => m.type === methodType);
  if (!method) return null;

  const service = props.serviceStatus.find(
    (s) => s.name === method.serviceName,
  );
  if (!service) return null;

  return {
    totalCalls: service.totalCalls || 0,
    totalCost: service.totalCost || 0,
    // 配额信息
    quotaLimit: method.quotaLimit || null,
    quotaUsed: service.totalCalls || 0,
    quotaRemaining: method.quotaLimit
      ? Math.max(0, method.quotaLimit - (service.totalCalls || 0))
      : null,
    hasQuota: method.hasQuota || false,
  };
};

/**
 * 获取配额使用百分比
 * 需求: 8.2 - 显示已用配额和剩余配额
 * @param {string} methodType - 采集方式类型
 * @returns {number} 使用百分比 (0-100)
 */
const getQuotaPercentage = (methodType) => {
  const stats = getServiceStats(methodType);
  if (!stats || !stats.hasQuota || !stats.quotaLimit) return 0;
  return Math.min(100, Math.round((stats.quotaUsed / stats.quotaLimit) * 100));
};

/**
 * 检查配额是否即将用尽（低于20%）
 * 需求: 8.3 - 配额即将用尽（低于20%）时显示配额警告
 * @param {string} methodType - 采集方式类型
 * @returns {boolean} 是否即将用尽
 */
const isQuotaLow = (methodType) => {
  const stats = getServiceStats(methodType);
  if (!stats || !stats.hasQuota || !stats.quotaLimit) return false;
  const remainingPercentage = (stats.quotaRemaining / stats.quotaLimit) * 100;
  return remainingPercentage > 0 && remainingPercentage <= 20;
};

/**
 * 检查配额是否已用尽
 * 需求: 8.4 - 配额已用尽时禁用该采集方式
 * @param {string} methodType - 采集方式类型
 * @returns {boolean} 是否已用尽
 */
const isQuotaExhausted = (methodType) => {
  const stats = getServiceStats(methodType);
  if (!stats || !stats.hasQuota || !stats.quotaLimit) return false;
  return stats.quotaRemaining <= 0;
};

/**
 * 格式化数字显示
 * @param {number} num - 数字
 * @returns {string} 格式化后的字符串
 */
const formatNumber = (num) => {
  if (num >= 10000) {
    return (num / 10000).toFixed(1) + "万";
  }
  if (num >= 1000) {
    return (num / 1000).toFixed(1) + "k";
  }
  return num.toString();
};

/**
 * 格式化成本显示
 * @param {number} cost - 成本
 * @returns {string} 格式化后的字符串
 */
const formatCost = (cost) => {
  if (cost === 0) return "免费";
  return "¥" + cost.toFixed(2);
};

/**
 * 检查是否有任何服务已配置
 */
const hasAnyServiceConfigured = computed(() => {
  return collectionMethods.some((method) => isMethodAvailable(method.type));
});

/**
 * 检查是否有存储的偏好设置
 * 需求: 5.4 - 用于显示"重新选择"按钮
 */
const hasStoredPreference = computed(() => {
  try {
    const stored = localStorage.getItem("collection_method_preference");
    if (stored) {
      const preference = JSON.parse(stored);
      return preference && preference.rememberChoice === true;
    }
  } catch (e) {
    // 忽略解析错误
  }
  return false;
});

/**
 * 获取方式标题
 * @param {string} methodType - 采集方式类型
 * @returns {string} 标题
 */
const getMethodTitle = (methodType) => {
  const method = collectionMethods.find((m) => m.type === methodType);
  return method?.title || "";
};

/**
 * 选择采集方式
 * @param {string} methodType - 采集方式类型
 */
const selectMethod = (methodType) => {
  if (isMethodAvailable(methodType)) {
    selectedMethod.value = methodType;
  }
};

/**
 * 前往配置页面
 * 根据不同的采集方式跳转到对应的配置页面
 * @param {string} methodType - 采集方式类型
 */
const goToConfig = (methodType) => {
  dialogVisible.value = false;

  // 根据采集方式类型跳转到对应的配置区域
  const configSectionMap = {
    api: "juhe", // API采集 -> 聚合数据配置
    crawler: "crawler", // 爬虫采集 -> 爬虫配置
    ai: "jina", // AI智能采集 -> Jina Reader配置
  };

  const section = configSectionMap[methodType] || "api-config";
  router.push(`/settings?tab=api-config&section=${section}`);
};

/**
 * 前往设置页面
 */
const goToSettings = () => {
  dialogVisible.value = false;
  router.push("/settings?tab=api-config");
};

/**
 * 处理配额用尽
 * 需求: 8.4 - 配额已用尽时提示用户充值或等待配额重置
 * @param {string} methodType - 采集方式类型
 */
const handleQuotaExhausted = (methodType) => {
  const method = collectionMethods.find((m) => m.type === methodType);
  if (!method) return;

  // 显示提示信息
  ElMessage.warning({
    message: `${method.title}配额已用尽，请前往服务商官网充值或等待下月配额重置`,
    duration: 5000,
  });
};

/**
 * 清除偏好设置
 * 需求: 5.4 - 提供"重新选择"按钮清除保存的偏好
 */
const handleClearPreference = () => {
  try {
    // 清除本地存储
    localStorage.removeItem("collection_method_preference");

    // 重置UI状态
    rememberChoice.value = false;

    // 自动选择第一个可用的方式
    const firstAvailable = collectionMethods.find((m) =>
      isMethodAvailable(m.type),
    );
    selectedMethod.value = firstAvailable?.type || null;

    // 触发事件通知父组件
    emit("preference-cleared");
  } catch (e) {
    log.warn("清除偏好失败:", e);
  }
};

/**
 * 处理确认
 * 需求: 3.3, 5.1, 5.2 - 根据模式返回不同的数据结构
 * - 简化模式：只验证采集方式选择，返回 { type: selectedMethod }
 * - 完整模式：验证采集方式、平台、关键词，返回完整数据
 */
const handleConfirm = () => {
  if (!selectedMethod.value || !isMethodAvailable(selectedMethod.value)) {
    ElMessage.warning("请选择一个可用的采集方式");
    return;
  }

  // 简化模式：只返回采集方式类型
  if (isSimpleMode.value) {
    emit("confirm", {
      type: selectedMethod.value,
    });
    dialogVisible.value = false;
    return;
  }

  // 完整模式：验证平台和关键词
  if (selectedPlatformList.value.length === 0) {
    ElMessage.warning("请至少选择一个采集平台");
    return;
  }

  // 验证关键词
  if (!keywordInput.value || !keywordInput.value.trim()) {
    ElMessage.warning("请输入采集关键词");
    return;
  }

  // 如果勾选了"记住我的选择"，保存偏好到本地存储
  if (rememberChoice.value) {
    try {
      const preferenceData = {
        defaultMethod: selectedMethod.value,
        rememberChoice: true,
        savedAt: new Date().toISOString(),
      };
      localStorage.setItem(
        "collection_method_preference",
        JSON.stringify(preferenceData),
      );
    } catch (e) {
      log.warn("保存偏好到本地存储失败:", e);
    }
  }

  emit("confirm", {
    type: selectedMethod.value,
    platforms: selectedPlatformList.value,
    keyword: keywordInput.value.trim(),
    rememberChoice: rememberChoice.value,
  });
  dialogVisible.value = false;
};

/**
 * 处理取消
 */
const handleCancel = () => {
  emit("cancel");
  dialogVisible.value = false;
};

/**
 * 处理关闭
 */
const handleClose = () => {
  emit("cancel");
};

/**
 * 从本地存储加载偏好设置
 * 需求: 5.3 - 打开对话框时加载保存的偏好
 * @returns {Object|null} 偏好设置对象或null
 */
const loadLocalPreference = () => {
  try {
    const stored = localStorage.getItem("collection_method_preference");
    if (stored) {
      const preference = JSON.parse(stored);
      // 验证偏好数据有效性
      if (preference && preference.defaultMethod && preference.rememberChoice) {
        return preference;
      }
    }
  } catch (e) {
    log.warn("加载本地偏好失败:", e);
  }
  return null;
};

// 监听visible变化，重置状态
watch(
  () => props.visible,
  (newVal) => {
    if (newVal) {
      // 需求: 5.3 - 打开对话框时加载保存的偏好，预选上次选择的采集方式
      const localPreference = loadLocalPreference();

      // 优先使用props传入的defaultMethod，其次使用本地存储的偏好
      if (props.defaultMethod && isMethodAvailable(props.defaultMethod)) {
        selectedMethod.value = props.defaultMethod;
        // 如果有本地偏好且记住选择，设置rememberChoice
        if (localPreference?.rememberChoice) {
          rememberChoice.value = true;
        }
      } else if (
        localPreference?.defaultMethod &&
        isMethodAvailable(localPreference.defaultMethod)
      ) {
        // 使用本地存储的偏好
        selectedMethod.value = localPreference.defaultMethod;
        rememberChoice.value = localPreference.rememberChoice || false;
      } else {
        // 自动选择第一个可用的方式
        const firstAvailable = collectionMethods.find((m) =>
          isMethodAvailable(m.type),
        );
        selectedMethod.value = firstAvailable?.type || null;
        rememberChoice.value = false;
      }
      hoveredMethod.value = null;

      // 初始化平台选择 - 使用props传入的平台或默认选择微博
      if (props.selectedPlatforms && props.selectedPlatforms.length > 0) {
        selectedPlatformList.value = [...props.selectedPlatforms];
      } else {
        selectedPlatformList.value = ["weibo"];
      }

      // 初始化关键词 - 使用props传入的关键词
      keywordInput.value = props.initialKeyword || "";
    }
  },
);

// 监听采集方式变化，过滤不支持的平台
watch(selectedMethod, (newMethod) => {
  if (newMethod) {
    const supportedPlatforms = methodPlatformSupport[newMethod] || [];
    // 过滤掉不支持的平台
    selectedPlatformList.value = selectedPlatformList.value.filter((p) =>
      supportedPlatforms.includes(p),
    );
    // 如果过滤后为空，默认选择第一个支持的平台
    if (
      selectedPlatformList.value.length === 0 &&
      supportedPlatforms.length > 0
    ) {
      selectedPlatformList.value = [supportedPlatforms[0]];
    }
  }
});

// 暴露方法给父组件
defineExpose({
  selectedMethod,
  rememberChoice,
});
</script>

<style scoped>
.collection-method-dialog :deep(.el-dialog__header) {
  padding: 16px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-bg-color) 100%
  );
}

.collection-method-dialog :deep(.el-dialog__title) {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

/* 关闭按钮更明显 */
.collection-method-dialog :deep(.el-dialog__headerbtn) {
  width: 36px;
  height: 36px;
  top: 12px;
  right: 12px;
  font-size: 20px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  transition: all 0.2s ease;
}

.collection-method-dialog :deep(.el-dialog__headerbtn:hover) {
  background: var(--el-color-danger-light-9);
}

.collection-method-dialog :deep(.el-dialog__headerbtn .el-dialog__close) {
  color: var(--el-text-color-regular);
  font-weight: bold;
}

.collection-method-dialog :deep(.el-dialog__headerbtn:hover .el-dialog__close) {
  color: var(--el-color-danger);
}

.collection-method-dialog :deep(.el-dialog__body) {
  padding: 16px 20px;
}

.collection-method-dialog :deep(.el-dialog) {
  border-radius: 16px;
  overflow: hidden;
}

.dialog-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 采集方式选项 */
.method-options {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.method-card {
  position: relative;
  padding: 10px;
  border: 2px solid var(--el-border-color);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  background: var(--el-bg-color);
  display: flex;
  flex-direction: column;
  min-height: auto;
}

.method-card:hover:not(.is-disabled) {
  border-color: var(--el-color-primary-light-3);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.1);
  transform: translateY(-4px);
}

.method-card.is-selected {
  border-color: var(--el-color-primary);
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-bg-color) 100%
  );
  box-shadow: 0 4px 16px rgba(64, 158, 255, 0.15);
}

.method-card.is-disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.method-header {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-bottom: 6px;
}

.method-icon {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06);
}

.method-icon .el-icon {
  font-size: 16px !important;
}

.method-info {
  flex: 1;
  min-width: 0;
}

.method-title {
  margin: 0 0 1px 0;
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.method-subtitle {
  font-size: 10px;
  color: var(--el-text-color-secondary);
}

.method-status {
  flex-shrink: 0;
}

.method-status :deep(.el-tag) {
  border-radius: 4px;
  padding: 0 6px;
  height: 18px;
  line-height: 16px;
  font-size: 10px;
}

.method-description {
  margin: 0;
  font-size: 10px;
  color: var(--el-text-color-secondary);
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 选中指示器 */
.selected-indicator {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--el-color-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 6px rgba(64, 158, 255, 0.4);
  animation: scaleIn 0.2s ease-out;
}

@keyframes scaleIn {
  from {
    transform: scale(0);
    opacity: 0;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}

/* 配置按钮区域 - 不再使用遮罩，改为底部按钮 */
.disabled-overlay {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--el-border-color-lighter);
  display: flex;
  justify-content: center;
}

.disabled-overlay .el-button {
  font-weight: 500;
  font-size: 11px;
  padding: 4px 12px;
  height: 24px;
  border-radius: 4px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  border: 1px solid var(--el-color-primary-light-5);
}

.disabled-overlay .el-button:hover {
  background: var(--el-color-primary-light-8);
  color: var(--el-color-primary);
}

.disabled-overlay .el-button--warning {
  background: var(--el-color-warning-light-9);
  color: var(--el-color-warning);
  border-color: var(--el-color-warning-light-5);
}

.disabled-overlay .el-button--warning:hover {
  background: var(--el-color-warning-light-8);
}

.dark .disabled-overlay {
  border-top-color: var(--el-border-color-darker);
}

.dark .disabled-overlay .el-button {
  background: rgba(64, 158, 255, 0.1);
}

.dark .disabled-overlay .el-button--warning {
  background: rgba(230, 162, 60, 0.1);
}

/* 方式详情面板 */
.method-details-panel {
  padding: 10px 12px;
  background: linear-gradient(
    135deg,
    var(--el-fill-color-light) 0%,
    var(--el-bg-color) 100%
  );
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.details-title {
  margin: 0 0 8px 0;
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  display: flex;
  align-items: center;
  gap: 5px;
}

.details-title .el-icon {
  color: var(--el-color-primary);
  font-size: 14px;
}

.details-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.detail-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 5px 8px;
  background: var(--el-bg-color);
  border-radius: 5px;
}

.detail-label {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  min-width: 40px;
}

.detail-value {
  flex: 1;
}

.detail-value :deep(.el-rate) {
  height: 14px;
}

.detail-value :deep(.el-rate__icon) {
  font-size: 12px !important;
  margin-right: 2px;
}

.detail-text {
  font-size: 11px;
  font-weight: 600;
}

.cost-free {
  color: var(--el-color-success);
}

.cost-low {
  color: var(--el-color-primary);
}

.cost-high {
  color: var(--el-color-warning);
}

/* 平台选择区域 */
.platform-selection {
  padding: 10px 12px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
}

.platform-selection-header {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-bottom: 8px;
}

.platform-selection-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.platform-options {
  margin-bottom: 2px;
}

.platform-checkbox-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.platform-checkbox-group :deep(.el-checkbox-button) {
  border-radius: 6px;
  overflow: hidden;
}

.platform-checkbox-group :deep(.el-checkbox-button__inner) {
  padding: 4px 10px;
  border-radius: 6px;
  border: 1px solid var(--el-border-color);
  font-size: 12px;
}

.platform-checkbox-group
  :deep(.el-checkbox-button.is-checked .el-checkbox-button__inner) {
  background: var(--el-color-primary);
  border-color: var(--el-color-primary);
  color: #fff;
  box-shadow: 0 2px 6px rgba(64, 158, 255, 0.3);
}

.platform-checkbox-group
  :deep(.el-checkbox-button.is-disabled .el-checkbox-button__inner) {
  opacity: 0.5;
  cursor: not-allowed;
}

.platform-option-content {
  display: flex;
  align-items: center;
  gap: 3px;
}

.platform-icon {
  font-size: 12px;
}

.platform-name {
  font-size: 12px;
}

.platform-hint {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 6px;
  padding: 5px 8px;
  background: var(--el-color-warning-light-9);
  border-radius: 5px;
  font-size: 11px;
  color: var(--el-color-warning-dark-2);
}

.platform-hint .el-icon {
  font-size: 12px;
}

/* 平台数量徽章 */
.platform-count-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  border-radius: 10px;
  font-size: 10px;
  font-weight: 500;
  margin-left: auto;
  margin-right: 4px;
}

/* 采集方式平台提示 */
.platform-method-hint {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 6px;
  padding: 5px 8px;
  background: var(--el-color-info-light-9);
  border-radius: 5px;
  font-size: 10px;
  color: var(--el-text-color-secondary);
}

.platform-method-hint .el-icon {
  font-size: 12px;
  color: var(--el-color-info);
}

.dark .platform-count-badge {
  background: rgba(64, 158, 255, 0.15);
}

.dark .platform-method-hint {
  background: rgba(144, 147, 153, 0.15);
}

/* 关键词输入区域 */
.keyword-input-section {
  padding: 10px 12px;
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
}

.keyword-input-header {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-bottom: 8px;
}

.keyword-input-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.keyword-input-field {
  width: 100%;
}

.keyword-input-field :deep(.el-input__wrapper) {
  border-radius: 6px;
}

.keyword-input-field :deep(.el-input__inner) {
  font-size: 13px;
}

.keyword-hint {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 6px;
  padding: 5px 8px;
  background: var(--el-color-warning-light-9);
  border-radius: 5px;
  font-size: 11px;
  color: var(--el-color-warning-dark-2);
}

.keyword-hint .el-icon {
  font-size: 12px;
}

/* 深色主题适配 - 关键词输入 */
.dark .keyword-input-section {
  background: var(--el-bg-color-overlay);
  border-color: var(--el-border-color-darker);
}

.dark .keyword-hint {
  background: rgba(230, 162, 60, 0.1);
}

/* 深色主题适配 - 平台选择 */
.dark .platform-selection {
  background: var(--el-bg-color-overlay);
  border-color: var(--el-border-color-darker);
}

.dark .platform-hint {
  background: rgba(230, 162, 60, 0.1);
}

/* 记住选择 */
.remember-choice {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 0;
  border-top: 1px solid var(--el-border-color-lighter);
  margin-top: 2px;
}

.remember-choice-left {
  display: flex;
  align-items: center;
  gap: 6px;
}

.remember-choice-left :deep(.el-checkbox__label) {
  font-size: 12px;
  color: var(--el-text-color-regular);
}

.help-icon {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  cursor: help;
  transition: color 0.2s;
}

.help-icon:hover {
  color: var(--el-color-primary);
}

/* 无服务提示 */
.no-service-alert {
  margin-top: 6px;
  border-radius: 8px;
}

.no-service-alert p {
  margin: 0 0 8px 0;
  font-size: 12px;
}

/* 对话框底部 */
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding-top: 4px;
}

.dialog-footer .el-button {
  min-width: 90px;
  border-radius: 8px;
  height: 36px;
  font-size: 13px;
}

.dialog-footer .el-button--primary {
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 深色主题适配 */
.dark .collection-method-dialog :deep(.el-dialog__header) {
  background: linear-gradient(
    135deg,
    rgba(64, 158, 255, 0.1) 0%,
    var(--el-bg-color-overlay) 100%
  );
}

.dark .collection-method-dialog :deep(.el-dialog__headerbtn) {
  background: var(--el-fill-color-darker);
}

.dark .collection-method-dialog :deep(.el-dialog__headerbtn:hover) {
  background: rgba(245, 108, 108, 0.2);
}

.dark .collection-method-dialog :deep(.el-dialog__headerbtn .el-dialog__close) {
  color: var(--el-text-color-secondary);
}

.dark .method-card {
  background: var(--el-bg-color-overlay);
  border-color: var(--el-border-color-darker);
}

.dark .method-card:hover:not(.is-disabled) {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3);
}

.dark .method-card.is-selected {
  background: linear-gradient(
    135deg,
    rgba(64, 158, 255, 0.15) 0%,
    var(--el-bg-color-overlay) 100%
  );
  border-color: var(--el-color-primary);
}

.dark .method-details-panel {
  background: var(--el-bg-color-overlay);
  border-color: var(--el-border-color-darker);
}

.dark .method-icon {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

/* 服务统计信息 - 需求: 8.1, 8.2 */
.service-stats {
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px dashed var(--el-border-color-lighter);
}

.stats-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2px;
  font-size: 10px;
}

.stats-row:last-child {
  margin-bottom: 0;
}

.stats-label {
  color: var(--el-text-color-secondary);
}

.stats-value {
  font-weight: 600;
  color: var(--el-text-color-primary);
}

/* 配额信息 */
.quota-row {
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
}

.quota-info {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
}

.quota-progress {
  flex: 1;
}

.quota-progress :deep(.el-progress-bar__outer) {
  border-radius: 3px;
}

.quota-progress :deep(.el-progress-bar__inner) {
  border-radius: 3px;
}

.quota-text {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
  font-weight: 500;
}

/* 配额警告 - 需求: 8.3 */
.quota-warning {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  padding: 8px 12px;
  background: var(--el-color-warning-light-9);
  border-radius: 8px;
  font-size: 12px;
  color: var(--el-color-warning-dark-2);
  border: 1px solid var(--el-color-warning-light-5);
}

.quota-warning .el-icon {
  font-size: 15px;
  flex-shrink: 0;
}

/* 配额用尽提示 - 需求: 8.4 */
.quota-exhausted {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  padding: 8px 12px;
  background: var(--el-color-danger-light-9);
  border-radius: 8px;
  font-size: 12px;
  color: var(--el-color-danger-dark-2);
  border: 1px solid var(--el-color-danger-light-5);
}

.quota-exhausted .el-icon {
  font-size: 15px;
  flex-shrink: 0;
}

/* 深色主题适配 - 服务统计 */
.dark .service-stats {
  border-top-color: var(--el-border-color-darker);
}

.dark .quota-warning {
  background: rgba(230, 162, 60, 0.1);
}

.dark .quota-exhausted {
  background: rgba(245, 108, 108, 0.1);
}

/* 响应式适配 */
@media (max-width: 850px) {
  .collection-method-dialog :deep(.el-dialog) {
    width: 95% !important;
    max-width: 780px;
  }
}

@media (max-width: 720px) {
  /* 简化模式在小屏幕上的适配 */
  .collection-method-dialog :deep(.el-dialog) {
    width: 95% !important;
    max-width: 680px;
  }
}

@media (max-width: 768px) {
  .method-options {
    grid-template-columns: 1fr;
  }

  .method-card {
    min-height: auto;
  }

  .details-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 500px) {
  .details-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 600px) {
  .collection-method-dialog :deep(.el-dialog__body) {
    padding: 16px;
  }

  .method-card {
    padding: 16px;
  }

  .dialog-footer .el-button {
    min-width: 80px;
  }
}
</style>
