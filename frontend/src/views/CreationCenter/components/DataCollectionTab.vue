<template>
  <div class="data-collection-tab">
    <!-- 紧凑型采集表单 - 需求 6.1 -->
    <div class="collection-form compact-form">
      <!-- 当前采集方式提示 - 始终显示切换按钮 -->
      <div class="method-indicator">
        <el-tag
          size="small"
          :type="getMethodTagType(collectionMethod || 'auto')"
        >
          {{ getMethodLabel(collectionMethod || "auto") }}
        </el-tag>
        <el-button text size="small" @click="forceOpenMethodDialog">
          切换方式
        </el-button>
      </div>
      <div class="form-row">
        <el-button
          type="primary"
          size="small"
          class="full-page-btn entry-button advanced-entry"
          @click="handleGoToFullPage"
        >
          <el-icon><FullScreen /></el-icon>
          <span>数据采集</span>
          <span class="pro-badge">高级</span>
          <el-icon class="entry-arrow"><ArrowRight /></el-icon>
        </el-button>
        <el-divider direction="vertical" class="form-divider" />
        <!-- 平台按钮组 - 9个文章内容平台 -->
        <div
          class="platform-button-group"
          :class="{ 'is-disabled': isCollecting }"
        >
          <button
            v-for="platform in availablePlatforms"
            :key="platform.value"
            type="button"
            class="platform-button"
            :class="{
              'platform-button--selected': isPlatformSelected(platform.value),
              'platform-button--disabled': isCollecting,
            }"
            :disabled="isCollecting"
            @click="togglePlatform(platform.value)"
          >
            <span class="platform-emoji">{{ platform.emoji }}</span>
            <span class="platform-name">{{ platform.label }}</span>
          </button>
        </div>
        <el-input
          v-model="form.keyword"
          placeholder="输入关键词"
          class="keyword-input"
          :disabled="isCollecting"
          clearable
          @keyup.enter="handleStartCollection"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-button
          v-if="!isCollecting"
          type="primary"
          :disabled="!canStartCollection"
          @click="handleStartCollection"
        >
          <el-icon><VideoPlay /></el-icon>
          开始采集
        </el-button>
        <el-button v-else type="danger" @click="handleStopCollection">
          <el-icon><VideoPause /></el-icon>
          停止采集
        </el-button>
      </div>
    </div>

    <!-- 内联进度指示器 - 需求 6.2 -->
    <transition name="fade">
      <div v-if="isCollecting" class="collection-progress">
        <div class="progress-content">
          <el-progress
            :percentage="progress"
            :stroke-width="8"
            :show-text="false"
            :status="progressStatus"
          />
          <div class="progress-info">
            <span class="progress-text">
              <el-icon class="loading-icon"><Loading /></el-icon>
              正在采集
              {{ form.platform ? getPlatformLabel(form.platform) : "" }} 数据...
            </span>
            <span class="progress-count">已采集 {{ collectedCount }} 条</span>
          </div>
        </div>
      </div>
    </transition>

    <!-- 采集完成提示 - 需求 6.3, 8.1: 采集完成后显示"立即生成内容"按钮 -->
    <transition name="fade">
      <div v-if="showCompletionMessage" class="completion-message">
        <el-alert
          :title="`采集完成！成功采集 ${lastCollectedCount} 条数据`"
          type="success"
          :closable="true"
          @close="handleCloseCompletionMessage"
        >
          <template #default>
            <div class="completion-actions">
              <el-button size="small" @click="handleViewResults">
                <el-icon><View /></el-icon>
                查看结果
              </el-button>
              <!-- 需求 8.1: 采集完成后显示"立即生成内容"按钮 -->
              <el-button
                size="small"
                type="primary"
                class="next-step-btn pulse-animation"
                @click="handleGoToGeneration"
              >
                <el-icon><MagicStick /></el-icon>
                立即生成内容
                <el-icon class="arrow-icon"><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
        </el-alert>
      </div>
    </transition>

    <!-- 工作流引导提示 - 需求 8.1: 持续显示下一步入口 -->
    <transition name="fade">
      <div
        v-if="showNextStepGuide && !showCompletionMessage && !isCollecting"
        class="workflow-guide-hint"
      >
        <div class="guide-content">
          <el-icon class="guide-icon"><InfoFilled /></el-icon>
          <span class="guide-text">已完成数据采集，可以继续下一步</span>
          <el-button
            type="primary"
            size="small"
            class="guide-btn"
            @click="handleGoToGeneration"
          >
            <el-icon><MagicStick /></el-icon>
            立即生成内容
          </el-button>
          <el-button text size="small" @click="dismissNextStepGuide">
            稍后再说
          </el-button>
        </div>
      </div>
    </transition>

    <!-- 采集结果预览 - 需求 4.1: 显示最近5条采集结果 -->
    <div
      v-if="recentItems.length > 0 && !isCollecting"
      class="collection-results"
    >
      <div class="results-header">
        <span class="results-title">
          <el-icon><Document /></el-icon>
          最近采集
          <el-tag
            v-if="recentItems.length > maxRecentDisplay"
            type="info"
            size="small"
            class="total-tag"
          >
            共 {{ recentItems.length }} 条
          </el-tag>
        </span>
        <el-checkbox
          v-model="selectAll"
          :indeterminate="isIndeterminate"
          @change="handleSelectAll"
        >
          全选
        </el-checkbox>
      </div>
      <div class="results-list">
        <div
          v-for="item in displayedRecentItems"
          :key="item.id"
          :class="[
            'result-item',
            {
              selected: selectedIds.includes(item.id),
              'is-retained': retainedIds.has(item.id),
            },
          ]"
          @click="toggleSelect(item.id)"
        >
          <el-checkbox
            :model-value="selectedIds.includes(item.id)"
            @click.stop
            @change="toggleSelect(item.id)"
          />
          <div class="item-content">
            <el-tooltip :content="item.title" placement="top" :show-after="500">
              <span class="item-title">{{ item.title }}</span>
            </el-tooltip>
            <span class="item-meta">
              <el-tag size="small" :type="getPlatformTagType(item.platform)">
                {{ getPlatformLabel(item.platform) }}
              </el-tag>
              <span class="item-time">{{ item.time }}</span>
              <!-- 已保留状态标识 - Requirements 2.4 -->
              <el-tag
                v-if="retainedIds.has(item.id)"
                type="success"
                size="small"
                class="retained-tag"
              >
                已保留
              </el-tag>
            </span>
          </div>
          <!-- 操作按钮 - Requirements 1.1, 2.1 -->
          <div class="item-actions" @click.stop>
            <el-button
              type="primary"
              text
              size="small"
              @click="handleViewItem(item)"
            >
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button
              v-if="!retainedIds.has(item.id)"
              type="success"
              text
              size="small"
              :loading="retainingIds.has(item.id)"
              @click="handleRetainItem(item)"
            >
              <el-icon><Check /></el-icon>
              保留
            </el-button>
          </div>
        </div>
      </div>
      <!-- 发送到生成操作 - 需求 6.5 -->
      <div class="results-actions">
        <el-button
          type="primary"
          :disabled="!canSendToGeneration"
          @click="handleSendToGeneration"
        >
          <el-icon><Right /></el-icon>
          发送到AI生成 ({{ selectedIds.length }})
        </el-button>
        <!-- 查看全部链接 - 需求 4.4 -->
        <el-button text type="primary" @click="handleViewAllResults">
          <el-icon><ArrowRight /></el-icon>
          查看全部
        </el-button>
      </div>
    </div>

    <!-- 可折叠历史记录区域 - 需求 6.4, 2.3 -->
    <el-collapse v-model="historyExpanded" class="history-collapse">
      <el-collapse-item name="history">
        <template #title>
          <span class="history-title">
            <el-icon><Clock /></el-icon>
            采集历史
            <el-badge
              :value="historyCount"
              :max="99"
              class="history-badge"
              type="info"
            />
          </span>
        </template>
        <!-- 骨架屏：加载中 -->
        <div v-if="historyLoading" class="history-list">
          <SkeletonCard
            v-for="i in 5"
            :key="`history-skeleton-${i}`"
            :lines="2"
            :show-header="false"
          />
        </div>
        <div v-else-if="historyItems.length > 0" class="history-list">
          <div
            v-for="record in displayedHistoryItems"
            :key="record.id"
            class="history-item"
            @click="handleHistoryItemClick(record)"
          >
            <div class="history-item-main">
              <el-tag size="small" :type="getPlatformTagType(record.platform)">
                {{ getPlatformLabel(record.platform) }}
              </el-tag>
              <span class="history-keyword">{{ record.keyword }}</span>
            </div>
            <div class="history-item-meta">
              <span class="history-count">{{ record.count }}条</span>
              <span class="history-time">{{ record.time }}</span>
            </div>
          </div>
          <div v-if="historyCount > maxHistoryDisplay" class="history-more">
            <el-button text type="primary" @click="handleViewAllHistory">
              查看全部 {{ historyCount }} 条记录
              <el-icon><ArrowRight /></el-icon>
            </el-button>
          </div>
        </div>
        <el-empty v-else description="暂无采集历史" :image-size="60" />
      </el-collapse-item>
    </el-collapse>

    <!-- 采集方式选择对话框 - 需求 4.2 -->
    <!-- 使用简化模式 mode="simple"，只显示采集方式选择卡片和详细特点面板 -->
    <CollectionMethodDialog
      v-model:visible="showMethodDialog"
      mode="simple"
      :service-status="serviceStatus"
      :selected-platforms="form.platforms"
      :collection-count="20"
      :default-method="defaultCollectionMethod"
      :initial-keyword="form.keyword"
      @confirm="handleMethodConfirm"
      @cancel="showMethodDialog = false"
    />

    <!-- 内容详情对话框 - Requirements 1.1, 1.2 -->
    <ContentDetailDialog
      v-model:visible="showDetailDialog"
      :item="currentDetailItem"
      @close="handleDetailDialogClose"
    />
  </div>
</template>

<script setup>
/**
 * DataCollectionTab - 数据采集标签页组件
 * 紧凑布局，支持快速采集和发送到生成
 * 
 * 优化内容：
 * - 为所有按钮添加涟漪点击效果
 *
 * 实现需求:
 * - 6.1: 紧凑型采集表单（平台选择器、关键词输入、开始/停止按钮）
 * - 6.2: 内联进度指示器
 * - 6.3: 采集完成提示
 * - 6.4: 可折叠历史记录区域
 * - 6.5: 发送到AI生成操作
 * - 2.3: 最多显示5条最近记录
 * - 采集方式选择功能集成
 *
 * @component
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("DataCollectionTab");
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Search,
  VideoPlay,
  VideoPause,
  Loading,
  View,
  MagicStick,
  Document,
  Right,
  MoreFilled,
  Clock,
  ArrowRight,
  TrendCharts,
  Refresh,
  Setting,
  QuestionFilled,
  FullScreen,
  InfoFilled,
  Check,
} from "@element-plus/icons-vue";
import { useWorkflowStore } from "@/stores/workflow";
import { useCollectionMethod } from "@/composables/useCollectionMethod";
import CollectionMethodDialog from "@/views/DataCollection/components/CollectionMethodDialog.vue";
import ContentDetailDialog from "@/views/DataCollection/components/ContentDetailDialog.vue";
import api from "@/api";
import { useRipple } from "@/composables/useRipple";
import { applyStaggerAnimation } from "@/composables/useStaggerAnimation";
import SkeletonCard from "@/components/SkeletonCard.vue";

const emit = defineEmits(["collection-complete", "send-to-generation"]);
const router = useRouter();
const workflowStore = useWorkflowStore();

// 采集方式管理
const {
  serviceStatus,
  selectedMethod,
  loadServiceStatus,
  loadPreference,
  initialize: initCollectionMethod,
} = useCollectionMethod();

// 采集方式选择对话框
const showMethodDialog = ref(false);
const defaultCollectionMethod = ref(null);

// 最大显示数量常量 - 需求 2.3
const maxRecentDisplay = 5;
const maxHistoryDisplay = 5;

// 统一平台列表 - 9个文章内容平台
const availablePlatforms = ref([
  { value: "weibo", label: "微博", emoji: "🔥" },
  { value: "zhihu", label: "知乎", emoji: "💡" },
  { value: "baidu", label: "百度", emoji: "🔍" },
  { value: "36kr", label: "36氪", emoji: "📱" },
  { value: "huxiu", label: "虎嗅", emoji: "🐯" },
  { value: "sspai", label: "少数派", emoji: "📲" },
  { value: "ithome", label: "IT之家", emoji: "💻" },
  { value: "wallstreetcn", label: "华尔街见闻", emoji: "📈" },
  { value: "cls", label: "财联社", emoji: "💹" },
]);

// 表单数据
const form = ref({
  platforms: ["weibo"],
  keyword: "",
});

// 采集方式
const collectionMethod = ref("auto");

// 采集状态
const isCollecting = ref(false);
const progress = ref(0);
const collectedCount = ref(0);
const lastCollectedCount = ref(0);
const showCompletionMessage = ref(false);

// 选择状态
const selectedIds = ref([]);
const selectAll = ref(false);

// 最近采集项目
const recentItems = ref([]);

// 历史记录
const historyExpanded = ref([]);
const historyCount = ref(0);
const historyItems = ref([]);
const historyLoading = ref(false);
const historyLoaded = ref(false);

// 工作流引导状态 - 需求 8.1
const showNextStepGuide = ref(false);

// 内容详情对话框状态 - Requirements 1.1, 1.2
const showDetailDialog = ref(false);
const currentDetailItem = ref(null);

// 保留状态追踪 - Requirements 2.1, 2.4
const retainedIds = ref(new Set());
const retainingIds = ref(new Set());

// 计算属性
const canStartCollection = computed(() => {
  return (
    form.value.platforms &&
    form.value.platforms.length > 0 &&
    form.value.keyword.trim()
  );
});

const canSendToGeneration = computed(() => {
  return selectedIds.value.length > 0;
});

const isIndeterminate = computed(() => {
  return (
    selectedIds.value.length > 0 &&
    selectedIds.value.length < recentItems.value.length
  );
});

const progressStatus = computed(() => {
  if (progress.value >= 100) return "success";
  return "";
});

// 显示的最近项目（最多5条）- 需求 2.3
const displayedRecentItems = computed(() => {
  return recentItems.value.slice(0, maxRecentDisplay);
});

// 显示的历史记录（最多5条）- 需求 2.3
const displayedHistoryItems = computed(() => {
  return historyItems.value.slice(0, maxHistoryDisplay);
});

/**
 * 获取平台标签
 */
const getPlatformLabel = (platformValue) => {
  const labelMap = {
    weibo: "微博",
    zhihu: "知乎",
    baidu: "百度",
    "36kr": "36氪",
    huxiu: "虎嗅",
    sspai: "少数派",
    ithome: "IT之家",
    wallstreetcn: "华尔街见闻",
    cls: "财联社",
    // 保留旧平台映射以兼容历史数据
    douyin: "抖音",
    xiaohongshu: "小红书",
    bilibili: "B站",
    toutiao: "今日头条",
  };
  return labelMap[platformValue] || platformValue || "未知";
};

/**
 * 获取平台标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger' | ''
 * 注意: 返回 undefined 而不是空字符串，让组件使用默认样式
 */
const getPlatformTagType = (platform) => {
  const typeMap = {
    weibo: "danger",
    zhihu: "info",
    douyin: "warning",
    xiaohongshu: "success",
    bilibili: "info",
  };
  return typeMap[platform] || "info";
};

/**
 * 检查平台是否被选中
 * @param {string} platformValue - 平台值
 * @returns {boolean} 是否选中
 */
const isPlatformSelected = (platformValue) => {
  return (form.value.platforms || []).includes(platformValue);
};

/**
 * 切换平台选中状态
 * @param {string} platformValue - 平台值
 */
const togglePlatform = (platformValue) => {
  if (isCollecting.value) return;

  const currentPlatforms = form.value.platforms || [];

  if (currentPlatforms.includes(platformValue)) {
    // 取消选中
    form.value.platforms = currentPlatforms.filter((p) => p !== platformValue);
  } else {
    // 选中
    form.value.platforms = [...currentPlatforms, platformValue];
  }
};

/**
 * 获取采集方式标签
 */
const getMethodLabel = (method) => {
  const labelMap = {
    api: "API采集",
    crawler: "爬虫采集",
    ai: "AI智能采集",
    auto: "自动选择",
  };
  return labelMap[method] || method;
};

/**
 * 获取采集方式标签类型
 * Element Plus el-tag type 只接受: 'success' | 'info' | 'warning' | 'danger'
 */
const getMethodTagType = (method) => {
  const typeMap = {
    api: "info",
    crawler: "warning",
    ai: "success",
    auto: "info",
  };
  return typeMap[method] || "info";
};

/**
 * 打开采集方式选择对话框
 */
const openMethodDialog = () => {
  if (!canStartCollection.value) {
    ElMessage.warning("请选择平台并输入关键词");
    return;
  }
  showMethodDialog.value = true;
};

/**
 * 强制打开采集方式选择对话框（不检查条件）
 */
const forceOpenMethodDialog = () => {
  showMethodDialog.value = true;
};

/**
 * 处理采集方式确认 - 需求 4.2
 * 简化模式下只接收 { type: string }，完整模式下接收完整数据
 * @param {Object} methodData - 选择的方式数据
 */
const handleMethodConfirm = (methodData) => {
  // 简化模式：只更新采集方式类型，不触发采集
  collectionMethod.value = methodData.type;

  // 只有完整模式才会返回 platforms 和 keyword
  // 如果弹窗返回了平台选择，更新表单中的平台（支持多选）
  if (methodData.platforms && methodData.platforms.length > 0) {
    form.value.platforms = [...methodData.platforms];
  }
  // 如果弹窗返回了关键词，更新表单中的关键词
  if (methodData.keyword && methodData.keyword.trim()) {
    form.value.keyword = methodData.keyword.trim();
  }
  showMethodDialog.value = false;

  // 简化模式下只切换采集方式，不自动开始采集
  // 完整模式下（有 platforms 和 keyword）才开始采集
  if (methodData.platforms && methodData.keyword) {
    startCollection();
  }
  // 简化模式下显示成功提示
  else {
    ElMessage.success(`已切换到${getMethodLabel(methodData.type)}`);
  }
};

/**
 * 开始采集 - 需求 6.1
 * @param {boolean} skipValidation - 是否跳过验证（用于快速采集按钮）
 */
const handleStartCollection = async (skipValidation = false) => {
  // 如果是快速采集（skipValidation=true），直接弹出对话框让用户填写
  if (skipValidation === true) {
    showMethodDialog.value = true;
    return;
  }

  // 关键词验证：检查是否输入了关键词
  const hasKeyword = form.value.keyword && form.value.keyword.trim().length > 0;
  if (!hasKeyword) {
    ElMessage.warning("未输入关键词");
    return;
  }

  // 平台验证：检查是否选择了平台
  const hasPlatforms = form.value.platforms && form.value.platforms.length > 0;
  if (!hasPlatforms) {
    ElMessage.warning("请选择至少一个采集平台");
    return;
  }

  // 检查是否有保存的偏好
  const savedPreference = localStorage.getItem("collection_method_preference");
  if (savedPreference) {
    try {
      const pref = JSON.parse(savedPreference);
      if (pref.rememberChoice && pref.defaultMethod) {
        collectionMethod.value = pref.defaultMethod;
        startCollection();
        return;
      }
    } catch (e) {
      // 忽略解析错误
    }
  }

  // 没有保存的偏好，显示选择对话框
  openMethodDialog();
};

/**
 * 实际执行采集
 */
const startCollection = async () => {
  isCollecting.value = true;
  progress.value = 0;
  collectedCount.value = 0;
  showCompletionMessage.value = false;

  // 更新 store 状态
  workflowStore.updateCollectionState({
    isCollecting: true,
    form: { ...form.value },
  });

  try {
    // 验证参数
    if (!form.value.platforms || form.value.platforms.length === 0) {
      ElMessage.warning("请选择采集平台");
      isCollecting.value = false;
      return;
    }
    if (!form.value.keyword || !form.value.keyword.trim()) {
      ElMessage.warning("未输入关键词");
      isCollecting.value = false;
      return;
    }

    // 调用实际API，传递采集方式
    // keywords 需要转换为数组格式
    const keywordsArray = form.value.keyword
      .trim()
      .split(/[,，\s]+/)
      .filter((k) => k);
    const response = await api.dataCollection.collect({
      platforms: form.value.platforms,
      keywords: keywordsArray,
      max_count: 10,
      source_type: collectionMethod.value,
    });

    // 检查 API 响应状态
    const apiStatus = response?.status;
    const responseData = response?.data || response;

    // 如果 API 返回错误状态，显示错误信息
    if (apiStatus === "error") {
      const errorMsg = response?.message || "数据采集失败";
      const errors = responseData?.errors || [];
      const errorDetail = errors.length > 0 ? errors.join("; ") : "";

      ElMessage.warning(
        errorDetail
          ? `${errorMsg}: ${errorDetail}`
          : `${errorMsg}，请检查 API 配置或尝试其他采集方式`,
      );
      progress.value = 0;
      collectedCount.value = 0;
      showCompletionMessage.value = false;
      return;
    }

    // 采集完成 - 使用真实 API 响应数据
    const count = responseData?.collected_count || 0;
    const items = responseData?.items || [];

    collectedCount.value = count;
    lastCollectedCount.value = count;
    progress.value = 100;

    // 处理空结果情况
    if (count === 0 || items.length === 0) {
      ElMessage.warning(
        "采集完成，但未获取到任何数据。请检查 API 配置是否正确，或尝试使用爬虫采集方式",
      );
      progress.value = 0;
      collectedCount.value = 0;
      showCompletionMessage.value = false;
      return;
    }

    // 使用 API 返回的真实数据更新最近采集列表
    // 将 API 返回的数据映射到 recentItems 格式
    const newItems = items.map((item, index) => ({
      id: item.id || Date.now() + index,
      title:
        item.title ||
        item.content?.substring(0, 50) ||
        `${form.value.keyword} - 采集结果`,
      platform: item.source || item.platform || form.value.platform,
      time: "刚刚",
      keyword: form.value.keyword,
      content: item.content,
      url: item.url,
      author: item.author,
    }));
    // 将新采集的数据添加到列表前面
    recentItems.value = [...newItems, ...recentItems.value].slice(0, 20);

    // 更新历史计数
    historyCount.value++;

    // 采集结果列表项 Stagger 渐入动画
    nextTick(() => {
      applyStaggerAnimation('.data-collection-tab .result-item', {
        type: 'fade',
        delay: 0.04,
        maxItems: 5,
      });
    });

    // 采集完成后刷新历史记录列表
    historyLoaded.value = false;
    if (historyExpanded.value.includes("history")) {
      await loadHistory();
    }

    // 显示完成消息
    showCompletionMessage.value = true;

    // 更新 store
    workflowStore.updateCollectionState({
      isCollecting: false,
      recentItems: recentItems.value,
    });

    // 更新管道计数
    workflowStore.pipelineCounts.collected++;

    // 获取新采集的项目用于事件通知
    const collectedItems = recentItems.value.slice(0, count);
    const collectedIds = collectedItems.map((item) => item.id);

    // 广播数据变更事件 - Requirements 2.1, 2.2
    workflowStore.notifyCollectionComplete({
      count,
      ids: collectedIds,
      items: collectedItems,
      platform: form.value.platform,
      keyword: form.value.keyword,
    });

    emit("collection-complete", { count, items: collectedItems });

    ElMessage.success(`采集完成！成功采集 ${count} 条数据`);
  } catch (error) {
    log.error("采集失败:", error);
    // 显示详细的错误信息
    const errorMsg =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      "未知错误";
    ElMessage.error(`采集失败: ${errorMsg}`);
    progress.value = 0;
    collectedCount.value = 0;
    showCompletionMessage.value = false;
  } finally {
    isCollecting.value = false;
    workflowStore.updateCollectionState({ isCollecting: false });
  }
};

/**
 * 停止采集 - 需求 6.1
 */
const handleStopCollection = () => {
  isCollecting.value = false;
  progress.value = 0;
  collectedCount.value = 0;
  workflowStore.updateCollectionState({ isCollecting: false });
  ElMessage.warning("采集已停止");
};

/**
 * 全选/取消全选
 */
const handleSelectAll = (val) => {
  if (val) {
    selectedIds.value = displayedRecentItems.value.map((item) => item.id);
  } else {
    selectedIds.value = [];
  }
};

/**
 * 切换选择
 */
const toggleSelect = (id) => {
  const index = selectedIds.value.indexOf(id);
  if (index > -1) {
    selectedIds.value.splice(index, 1);
  } else {
    selectedIds.value.push(id);
  }
  selectAll.value =
    selectedIds.value.length === displayedRecentItems.value.length;
};

/**
 * 发送到AI生成 - 需求 6.5
 */
const handleSendToGeneration = () => {
  if (!canSendToGeneration.value) {
    ElMessage.warning("请先选择要发送的数据");
    return;
  }

  // 使用 store 传递数据
  workflowStore.passDataToGeneration(selectedIds.value, true);

  emit("send-to-generation", selectedIds.value);
  ElMessage.success(`已将 ${selectedIds.value.length} 条数据发送到AI生成`);

  // 清空选择
  selectedIds.value = [];
  selectAll.value = false;
};

/**
 * 查看结果
 */
const handleViewResults = () => {
  router.push({
    path: "/content-library",
    query: { type: "collected" },
  });
};

/**
 * 查看单个采集项详情 - Requirements 1.1, 1.2
 * @param {Object} item - 采集结果项
 */
const handleViewItem = (item) => {
  // 转换数据格式以匹配 ContentDetailDialog 的期望格式
  currentDetailItem.value = {
    id: item.id,
    title: item.title,
    content: item.content || "",
    source: item.platform || item.source,
    source_url: item.url || item.source_url,
    author: item.author,
    created_at: item.created_at || item.time,
    images: item.images || [],
    featured_image: item.featured_image || null,
    status: "success",
  };
  showDetailDialog.value = true;
};

/**
 * 关闭详情对话框 - Requirements 1.3
 * 保持选择状态不变
 */
const handleDetailDialogClose = () => {
  showDetailDialog.value = false;
  // 不清除 currentDetailItem，保持选择状态
};

/**
 * 保留单个采集项 - Requirements 2.1, 2.2, 2.3
 * @param {Object} item - 采集结果项
 */
const handleRetainItem = async (item) => {
  // 检查是否已保留
  if (retainedIds.value.has(item.id)) {
    ElMessage.warning("该内容已保留");
    return;
  }

  // 设置正在保留状态
  retainingIds.value.add(item.id);

  try {
    // 调用保留 API
    await api.dataCollection.retain({
      sessionId: item.sessionId || "default",
      itemIds: [item.id],
      retainAll: false,
    });

    // 更新已保留状态
    retainedIds.value.add(item.id);

    // 显示成功通知 - Requirements 2.2
    ElMessage.success("内容已保留到内容库");
  } catch (error) {
    log.error("保留失败:", error);
    // 显示错误通知 - Requirements 2.3
    const errorMsg =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      "保留失败，请重试";
    ElMessage.error(errorMsg);
  } finally {
    // 清除正在保留状态
    retainingIds.value.delete(item.id);
  }
};

/**
 * 开始生成 - 需求 8.1: 采集完成后显示"立即生成内容"按钮
 */
const handleGoToGeneration = () => {
  // 选择最近采集的数据
  if (recentItems.value.length > 0) {
    const latestItem = recentItems.value[0];
    workflowStore.passDataToGeneration([latestItem.id], true);
  } else {
    workflowStore.switchTab("generation");
  }

  // 隐藏引导提示
  showNextStepGuide.value = false;
  showCompletionMessage.value = false;

  ElMessage.success("已跳转到AI生成，开始创作内容");
};

/**
 * 关闭完成消息并显示持续引导
 */
const handleCloseCompletionMessage = () => {
  showCompletionMessage.value = false;
  // 显示持续的下一步引导
  showNextStepGuide.value = true;
};

/**
 * 关闭下一步引导提示
 */
const dismissNextStepGuide = () => {
  showNextStepGuide.value = false;
  workflowStore.hideWorkflowGuide();
};

/**
 * 查看全部采集结果 - 需求 4.4
 */
const handleViewAllResults = () => {
  router.push({
    path: "/content-library",
    query: { type: "collected" },
  });
};

/**
 * 进入完整页面 - 需求 4.5, 2.3, 4.6
 */
const handleGoToFullPage = () => {
  // 使用新的导航上下文系统 - Requirements 2.3, 4.6
  workflowStore.prepareNavigateToFullPage("data-collection", {
    form: { ...form.value },
    selectedIds: selectedIds.value,
    recentItems: recentItems.value,
  });

  router.push({
    path: "/data-collection",
    query: { from: "creation-center" },
  });
};

/**
 * 加载历史记录 - 懒加载 - 需求 6.4
 */
const loadHistory = async () => {
  if (historyLoaded.value) return;

  historyLoading.value = true;
  try {
    const response = await api.dataCollection.getList({
      page: 1,
      size: 10,
    });

    const items = response?.items || response?.data?.items || [];
    historyItems.value = items.map((item) => ({
      id: item.id,
      keyword: item.title || item.keyword || "未知关键词",
      platform: item.source || item.platform || "weibo",
      count: item.count || 1,
      time: formatTime(item.created_at || item.createdAt),
    }));

    historyCount.value =
      response?.total || response?.data?.total || items.length;
    historyLoaded.value = true;
  } catch (error) {
    log.error("加载历史记录失败:", error);
    // 加载失败时显示空状态
    historyItems.value = [];
    historyCount.value = 0;
    historyLoaded.value = true;
  } finally {
    historyLoading.value = false;
    // 历史列表项 Stagger 渐入动画
    nextTick(() => {
      applyStaggerAnimation('.data-collection-tab .history-item', {
        type: 'fade',
        delay: 0.04,
        maxItems: 15,
      });
    });
  }
};

/**
 * 格式化时间
 */
const formatTime = (dateStr) => {
  if (!dateStr) return "未知时间";
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now - date;

  if (diff < 60000) return "刚刚";
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`;
  if (diff < 172800000) return "昨天";

  return date.toLocaleDateString("zh-CN", { month: "short", day: "numeric" });
};

/**
 * 历史记录项点击 - 打开详情对话框查看内容
 * Requirements: 1.1 点击列表项打开内容详情弹窗
 */
const handleHistoryItemClick = (record) => {
  // 直接打开详情对话框，不再填充关键词
  currentDetailItem.value = record;
  showDetailDialog.value = true;
};

/**
 * 查看全部历史
 */
const handleViewAllHistory = () => {
  router.push({
    path: "/content-library",
    query: { type: "collected" },
  });
};

/**
 * 显示热门话题
 */
const handleShowTrending = () => {
  ElMessage.info("热门话题功能开发中...");
};

/**
 * 刷新数据
 */
const refreshData = () => {
  loadHistory();
  ElMessage.success("数据已刷新");
};

/**
 * 打开采集设置
 */
const handleOpenSettings = () => {
  router.push({
    path: "/settings",
    query: { section: "data-collection-api" },
  });
};

/**
 * 显示帮助文档
 */
const handleShowHelp = () => {
  ElMessage.info("帮助文档功能开发中...");
};

// 监听历史记录展开状态，懒加载
watch(historyExpanded, (newVal) => {
  if (newVal.includes("history") && !historyLoaded.value) {
    loadHistory();
  }
});

// 监听 store 中的关键词变化（用于热门话题点击填充）
watch(
  () => workflowStore.collectionState.form.keyword,
  (newKeyword) => {
    if (newKeyword && newKeyword !== form.value.keyword) {
      form.value.keyword = newKeyword;
    }
  },
);

// 监听 store 中的平台变化（用于热门话题点击填充）
watch(
  () => workflowStore.collectionState.form.platform,
  (newPlatform) => {
    if (newPlatform && newPlatform !== form.value.platform) {
      form.value.platform = newPlatform;
    }
  },
);

// 初始化
onMounted(async () => {
  // 从 store 恢复状态
  const savedState = workflowStore.collectionState;
  if (savedState.form) {
    form.value = { ...form.value, ...savedState.form };
  }
  if (savedState.recentItems?.length > 0) {
    recentItems.value = savedState.recentItems;
  }
  if (savedState.selectedIds?.length > 0) {
    selectedIds.value = savedState.selectedIds;
  }

  // 初始化历史计数 - 从API获取真实数据
  try {
    const response = await api.dataCollection.getList({ page: 1, size: 1 });
    historyCount.value = response?.total || response?.data?.total || 0;
  } catch (e) {
    log.warn("获取历史记录数量失败:", e);
    historyCount.value = 0;
  }

  // 注册主要操作回调 (需求 4.5)
  workflowStore.registerPrimaryAction("collection", handleStartCollection);

  // 初始化采集方式服务状态
  try {
    await initCollectionMethod();
    // 加载保存的偏好
    const savedPreference = localStorage.getItem(
      "collection_method_preference",
    );
    if (savedPreference) {
      const pref = JSON.parse(savedPreference);
      if (pref.defaultMethod) {
        defaultCollectionMethod.value = pref.defaultMethod;
      }
    }
  } catch (e) {
    log.warn("初始化采集方式服务失败:", e);
  }

  // 应用涟漪效果到所有按钮
  const { addRipple } = useRipple();
  nextTick(() => {
    const buttons = document.querySelectorAll('.data-collection-tab .el-button, .data-collection-tab .platform-button');
    buttons.forEach(button => {
      if (!button.classList.contains('ripple-container')) {
        button.classList.add('ripple-container');
        button.addEventListener('click', addRipple);
      }
    });
  });
});

// 组件卸载时保存状态
onUnmounted(() => {
  workflowStore.updateCollectionState({
    form: { ...form.value },
    recentItems: recentItems.value,
    selectedIds: selectedIds.value,
  });

  // 注销主要操作回调
  workflowStore.unregisterPrimaryAction("collection");
});
</script>

<style lang="scss" scoped>
.data-collection-tab {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 4px;
}

.total-tag {
  margin-left: 8px;
}

/* 表单分隔线和完整功能按钮 */
.form-divider {
  height: 24px;
  margin: 0 4px;
}

/* 入口按钮增强样式 - 高级功能入口 - 放大醒目版 */
.full-page-btn.entry-button.advanced-entry {
  flex-shrink: 0;
  padding: 12px 24px 12px 20px;
  border-radius: 28px;
  border: none;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
  color: #fff;
  font-weight: 700;
  font-size: 15px;
  gap: 8px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow:
    0 4px 15px rgba(102, 126, 234, 0.4),
    0 0 0 3px rgba(102, 126, 234, 0.1);
  animation: advanced-glow 2.5s ease-in-out infinite;
  position: relative;
  overflow: hidden;
  min-height: 44px;

  /* 闪光扫过效果 */
  &::before {
    content: "";
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(
      90deg,
      transparent,
      rgba(255, 255, 255, 0.35),
      transparent
    );
    transition: left 0.6s ease;
  }

  /* 边框光晕 */
  &::after {
    content: "";
    position: absolute;
    inset: -2px;
    border-radius: 30px;
    background: linear-gradient(135deg, #667eea, #764ba2, #f093fb, #667eea);
    background-size: 300% 300%;
    animation: border-flow 3s ease infinite;
    z-index: -1;
    opacity: 0.6;
  }

  &:hover {
    background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 50%, #ed64a6 100%);
    transform: translateY(-3px) scale(1.05);
    box-shadow:
      0 8px 30px rgba(102, 126, 234, 0.5),
      0 0 0 4px rgba(102, 126, 234, 0.15);

    &::before {
      left: 100%;
    }

    &::after {
      opacity: 0.9;
    }
  }

  &:active {
    transform: translateY(-1px) scale(1.02);
  }

  .pro-badge {
    display: inline-flex;
    align-items: center;
    padding: 3px 10px;
    margin-left: 6px;
    font-size: 11px;
    font-weight: 800;
    background: rgba(255, 255, 255, 0.3);
    border-radius: 12px;
    letter-spacing: 1px;
    text-transform: uppercase;
    backdrop-filter: blur(4px);
    border: 1px solid rgba(255, 255, 255, 0.2);
  }

  .entry-arrow {
    font-size: 18px;
    margin-left: 6px;
    transition: transform 0.3s ease;
  }

  &:hover .entry-arrow {
    transform: translateX(5px);
    animation: arrow-bounce 0.6s ease infinite;
  }
}

/* 高级按钮呼吸发光动画 */
@keyframes advanced-glow {
  0%,
  100% {
    box-shadow:
      0 4px 15px rgba(102, 126, 234, 0.4),
      0 0 0 3px rgba(102, 126, 234, 0.1);
  }
  50% {
    box-shadow:
      0 6px 25px rgba(118, 75, 162, 0.5),
      0 0 0 5px rgba(118, 75, 162, 0.15);
  }
}

/* 边框流动动画 */
@keyframes border-flow {
  0% {
    background-position: 0% 50%;
  }
  50% {
    background-position: 100% 50%;
  }
  100% {
    background-position: 0% 50%;
  }
}

/* 箭头弹跳动画 */
@keyframes arrow-bounce {
  0%,
  100% {
    transform: translateX(5px);
  }
  50% {
    transform: translateX(8px);
  }
}

/* 旧动画保留兼容 */
@keyframes subtle-glow {
  0%,
  100% {
    box-shadow: 0 2px 8px rgba(var(--el-color-primary-rgb), 0.35);
  }
  50% {
    box-shadow: 0 4px 16px rgba(var(--el-color-primary-rgb), 0.5);
  }
}

/* 紧凑表单 - 需求 6.1 - 与 AIGenerationTab/PublishingTab 样式一致 */
.compact-form {
  .method-indicator {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
    padding: 6px 10px;
    background: var(--el-fill-color-light);
    border-radius: 6px;
    font-size: 13px;
  }

  .form-row {
    display: flex;
    gap: 12px;
    align-items: center;
  }

  /* 平台按钮组 - 紧凑排列 */
  .platform-button-group {
    flex: 0 0 auto;
    max-width: 480px;
  }

  /* 关键词输入 */
  .keyword-input {
    flex: 1;
    min-width: 150px;
    max-width: 200px;
  }

  .el-button {
    flex-shrink: 0;
  }
}

.platform-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-icon {
  font-size: 14px;
}

/* 平台按钮组样式 - 紧凑flex布局 */
.platform-button-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;

  &.is-disabled {
    opacity: 0.7;
    pointer-events: none;
  }
}

.platform-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 3px;
  padding: 4px 8px;
  border: 1px solid var(--el-border-color, #dcdfe6);
  border-radius: 14px;
  background: var(--el-fill-color-blank, #ffffff);
  color: var(--el-text-color-regular, #606266);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  outline: none;
  white-space: nowrap;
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
  font-size: 13px;
}

.platform-name {
  font-size: 12px;
}

/* 进度指示器 - 需求 6.2 */
.collection-progress {
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
}

.progress-content {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.progress-text {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.progress-count {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-color-primary);
}

.loading-icon {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

/* 完成消息 - 需求 6.3, 8.1 */
.completion-message {
  .completion-actions {
    display: flex;
    gap: 8px;
    margin-top: 8px;
  }

  /* 下一步按钮样式 - 需求 8.1 */
  .next-step-btn {
    position: relative;

    .arrow-icon {
      margin-left: 4px;
      transition: transform 0.2s ease;
    }

    &:hover .arrow-icon {
      transform: translateX(3px);
    }
  }
}

/* 脉冲动画 - 需求 8.1 */
.pulse-animation {
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0% {
    box-shadow: 0 0 0 0 rgba(var(--el-color-primary-rgb), 0.4);
  }
  70% {
    box-shadow: 0 0 0 8px rgba(var(--el-color-primary-rgb), 0);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(var(--el-color-primary-rgb), 0);
  }
}

/* 工作流引导提示 - 需求 8.1 */
.workflow-guide-hint {
  padding: 12px 16px;
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-color-success-light-9) 100%
  );
  border-radius: 8px;
  border: 1px solid var(--el-color-primary-light-7);
}

.guide-content {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.guide-icon {
  font-size: 18px;
  color: var(--el-color-primary);
}

.guide-text {
  font-size: 14px;
  color: var(--el-text-color-primary);
  flex: 1;
  min-width: 200px;
}

.guide-btn {
  flex-shrink: 0;
}

/* 采集结果 */
.collection-results {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
  background: var(--el-bg-color);
}

.results-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: var(--el-fill-color-lighter);
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.results-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.results-list {
  max-height: 220px;
  overflow-y: auto;
}

.result-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 16px;
  cursor: pointer;
  transition: background 0.2s;
  border-bottom: 1px solid var(--el-border-color-extra-light);

  &:last-child {
    border-bottom: none;
  }

  &:hover {
    background: var(--el-fill-color-light);
  }

  &.selected {
    background: var(--el-color-primary-light-9);
  }
}

.item-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
  overflow: hidden;
  min-width: 0;
}

.item-title {
  font-size: 14px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

/* 已保留标签 - Requirements 2.4 */
.retained-tag {
  margin-left: 4px;
  animation: retained-badge-appear 0.3s ease-out;
}

@keyframes retained-badge-appear {
  0% {
    opacity: 0;
    transform: scale(0.8);
  }
  100% {
    opacity: 1;
    transform: scale(1);
  }
}

/* 操作按钮区域 - Requirements 1.1, 2.1 */
.item-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
  opacity: 0;
  transition: opacity 0.2s ease;
}

.result-item:hover .item-actions {
  opacity: 1;
}

/* 查看/保留按钮hover效果 - Requirements 2.4 */
.item-actions .el-button {
  padding: 4px 8px;
  border-radius: 6px;
  transition: all 0.2s ease;
}

.item-actions .el-button:hover {
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

/* 查看按钮hover效果 */
.item-actions .el-button--primary:hover {
  background: var(--el-color-primary-light-9);
}

/* 保留按钮hover效果 */
.item-actions .el-button--success:hover {
  background: var(--el-color-success-light-9);
}

/* 已保留状态的结果项样式 - Requirements 2.4 */
.result-item.is-retained {
  background: var(--el-color-success-light-9);
  border-left: 3px solid var(--el-color-success);
}

.result-item.is-retained:hover {
  background: var(--el-color-success-light-8);
}

.item-source {
  font-size: 12px;
}

.item-time {
  color: var(--el-text-color-secondary);
}

.results-actions {
  display: flex;
  gap: 12px;
  padding: 12px 16px;
  border-top: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-lighter);
  /* 不要完全靠右，避免被悬浮侧边栏遮挡 */
  justify-content: flex-start;
}

/* 历史记录折叠 - 需求 6.4 */
.history-collapse {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;

  :deep(.el-collapse-item__header) {
    background: var(--el-fill-color-lighter);
    border: none;
    padding: 12px 16px;
    height: auto;
    line-height: 1.5;
  }

  :deep(.el-collapse-item__wrap) {
    border: none;
  }

  :deep(.el-collapse-item__content) {
    padding: 0;
  }

  :deep(.el-collapse-item__arrow) {
    margin-right: 0;
  }
}

.history-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  font-size: 14px;
}

.history-badge {
  margin-left: 4px;
}

.history-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 24px;
  color: var(--el-text-color-secondary);
}

.history-list {
  max-height: 250px;
  overflow-y: auto;
}

.history-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  border-bottom: 1px solid var(--el-border-color-extra-light);
  cursor: pointer;
  transition: background 0.2s;

  &:last-child {
    border-bottom: none;
  }

  &:hover {
    background: var(--el-fill-color-light);
  }
}

.history-item-main {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.history-keyword {
  font-size: 14px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-item-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.history-count {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-color-primary);
}

.history-time {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.history-more {
  padding: 8px 16px;
  text-align: center;
  border-top: 1px solid var(--el-border-color-extra-light);
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition:
    opacity 0.3s ease,
    transform 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

/* 深色主题适配 */
.dark {
  /* 深色主题平台按钮组 */
  .platform-button {
    background: rgba(255, 255, 255, 0.05);
    border-color: rgba(255, 255, 255, 0.15);
    color: var(--el-text-color-regular, #a3a6ad);
  }

  .platform-button:hover:not(.platform-button--disabled) {
    border-color: var(--el-color-primary, #409eff);
    background: rgba(64, 158, 255, 0.15);
    color: var(--el-color-primary, #409eff);
  }

  .platform-button--selected {
    border-color: var(--el-color-primary, #409eff);
    background: rgba(64, 158, 255, 0.2);
    color: var(--el-color-primary, #409eff);
  }

  .platform-button--selected:hover {
    background: rgba(64, 158, 255, 0.25);
  }

  .platform-button--disabled {
    background: rgba(255, 255, 255, 0.03);
    border-color: rgba(255, 255, 255, 0.08);
  }

  .full-page-btn.entry-button.advanced-entry {
    background: linear-gradient(135deg, #7c3aed 0%, #a855f7 50%, #ec4899 100%);
    box-shadow:
      0 4px 20px rgba(124, 58, 237, 0.5),
      0 0 0 3px rgba(124, 58, 237, 0.2);

    &::after {
      background: linear-gradient(135deg, #7c3aed, #a855f7, #ec4899, #7c3aed);
      opacity: 0.7;
    }

    &:hover {
      background: linear-gradient(
        135deg,
        #6d28d9 0%,
        #9333ea 50%,
        #db2777 100%
      );
      box-shadow:
        0 8px 35px rgba(124, 58, 237, 0.6),
        0 0 0 5px rgba(124, 58, 237, 0.25);
    }

    .pro-badge {
      background: rgba(255, 255, 255, 0.25);
      border-color: rgba(255, 255, 255, 0.3);
    }
  }

  .collection-progress {
    background: var(--el-fill-color-darker);
    border-color: var(--el-border-color-darker);
  }

  .collection-results {
    background: var(--el-bg-color-overlay);
    border-color: var(--el-border-color-darker);
  }

  .results-header,
  .results-actions {
    background: var(--el-fill-color-dark);
    border-color: var(--el-border-color-darker);
  }

  .result-item {
    border-color: var(--el-border-color-darker);

    &:hover {
      background: var(--el-fill-color-darker);
    }

    &.selected {
      background: rgba(var(--el-color-primary-rgb), 0.15);
    }

    /* 深色主题下操作按钮始终可见 */
    .item-actions {
      opacity: 0.7;
    }

    &:hover .item-actions {
      opacity: 1;
    }
  }

  /* 深色主题查看/保留按钮hover效果 - Requirements 2.4 */
  .item-actions .el-button:hover {
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
  }

  .item-actions .el-button--primary:hover {
    background: rgba(64, 158, 255, 0.2);
  }

  .item-actions .el-button--success:hover {
    background: rgba(103, 194, 58, 0.2);
  }

  /* 深色主题已保留状态样式 - Requirements 2.4 */
  .result-item.is-retained {
    background: rgba(103, 194, 58, 0.1);
    border-left: 3px solid var(--el-color-success);
  }

  .result-item.is-retained:hover {
    background: rgba(103, 194, 58, 0.15);
  }

  /* 深色主题已保留标签 */
  .retained-tag {
    background: rgba(103, 194, 58, 0.2);
    border-color: rgba(103, 194, 58, 0.3);
  }

  .history-collapse {
    border-color: var(--el-border-color-darker);

    :deep(.el-collapse-item__header) {
      background: var(--el-fill-color-dark);
    }
  }

  .history-item {
    border-color: var(--el-border-color-darker);

    &:hover {
      background: var(--el-fill-color-darker);
    }
  }
}

/* 响应式布局 */
@media (max-width: 768px) {
  .compact-form .form-row {
    flex-wrap: wrap;
  }

  .compact-form .platform-button-group {
    width: 100%;
    min-width: auto;
  }

  .compact-form .keyword-input {
    width: 100%;
    flex: 1 1 100%;
    min-width: auto;
    max-width: none;
  }

  .compact-form .el-button {
    width: 100%;
  }

  .results-actions {
    flex-direction: column;
  }

  .history-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .history-item-meta {
    width: 100%;
    justify-content: space-between;
  }
}

/* ==================== 交互动效优化 ==================== */

/* 按钮涟漪效果容器 */
.el-button.ripple-container,
.platform-button.ripple-container {
  position: relative;
  overflow: hidden;
}
</style>
