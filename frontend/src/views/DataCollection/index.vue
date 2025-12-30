<template>
  <div class="data-collection page-background">
    <!-- 主内容区域容器 -->
    <div class="data-collection-container">
      <!-- 左侧主内容区域 -->
      <div class="main-content-area">
        <!-- 需求 8.3: 返回创作中心入口 -->
        <ReturnToCreationCenter
          v-if="fromCreationCenter"
          source-page="data-collection"
          :result-data="{ collectedCount: pagination.total }"
        />

        <!-- 页面标题 - 使用统一的PageHeader组件 -->
        <PageHeader
          title="智能数据采集"
          subtitle="从各大平台采集热门内容和数据，支持多平台同步采集"
          :icon="TrendCharts"
          :stats="headerStats"
          compact
        />

        <!-- 采集配置表单 - 需求 3.1, 3.2, 3.3, 3.4, 3.5: 传递采集进度和元数据信息 -->
        <CollectionForm
          v-model="collectionForm"
          :collecting="collecting"
          :available-platforms="availablePlatforms"
          :collection-progress="collectionProgress"
          :collection-metadata="collectionMetadata"
          :service-status="serviceStatus"
          @start-collection="handleStartCollection"
          @stop-collection="stopCollection"
          @collect-from-url="handleCollectFromUrl"
        />

        <!-- 采集进度 - 增强版，支持采集方式信息显示 -->
        <CollectionProgress
          :visible="collecting || collectionProgress.status === 'success' || collectionProgress.status === 'exception'"
          :progress="collectionProgress"
          :platform-label="getPlatformLabel(collectionProgress.platform)"
          :duration="collectionMetadata.duration"
          :error-message="collectionMetadata.errorMessage"
          :success-message="collectionMetadata.successMessage"
          :completed-at="collectionMetadata.completedAt"
          :platform-progress="platformProgress"
          :method-used="methodUsed"
          :actual-cost="actualCost"
          :failure-reason="failureReason"
          :fallback-method="fallbackMethod"
          :method-progress="methodProgressData"
          :search-result-metadata="searchResultMetadata"
          @retry="handleStartCollection"
          @cancel="stopCollection"
          @switch-method="handleSwitchMethod"
        />

        <!-- 采集结果审核面板 - 需求 1.1, 1.2, 1.3, 5.1, 5.2, 5.3, 5.4, 5.5, 9.2 -->
        <CollectionResultPanel
          :visible="showResultPanel"
          :results="tempResults"
          :loading="retaining"
          :fallback-warning="searchResultMetadata.fallbackWarning"
          :keyword-search-supported="searchResultMetadata.keywordSearchSupported"
          :search-keywords="searchResultMetadata.searchKeywords"
          :platform-name="searchResultMetadata.platformName"
          @retain="handleRetainSelected"
          @retain-all="handleRetainAll"
          @discard="handleDiscardAll"
          @preview="viewData"
        />

        <!-- 最近采集卡片 - 需求 2.3, 4.1, 4.2, 4.3, 4.4, 4.5 -->
        <RecentCollectionCard
          v-if="showRecentCollectionCard"
          :items="recentCollectionItems"
          :max-items="5"
          :loading="loading"
          :total-count="pagination.total"
          :temp-results-count="tempResults.length"
          :has-temp-results="showResultPanel"
          @view="viewData"
          @delete="deleteData"
          @send-to-ai="handleSendToAI"
          @view-all="handleViewAllRecent"
          @view-temp-results="handleViewTempResults"
          @start-collection="handleStartCollection"
        />

        <!-- 采集历史 -->
        <CollectionHistory
          :data="collectionData"
          :loading="loading"
          :total="pagination.total"
          :filters="filters"
          :pagination="pagination"
          :available-platforms="availablePlatforms"
          @refresh="refreshData"
          @search="handleSearch"
          @view="viewData"
          @delete="deleteData"
          @batch-delete="handleBatchDelete"
          @filter-change="handleFilterChange"
          @page-change="handlePageChange"
        >
          <template #image="{ row }">
            <ImageDisplay
              mode="table"
              :data="row"
              @image-error="handleImageError"
              @retry-load="handleImageRetry"
            />
          </template>
        </CollectionHistory>

        <!-- 配置引导对话框 - 需求 1.4: 无配置时的采集阻止 -->
        <ConfigurationGuide
          v-model:visible="configGuideVisible"
          :service-status="serviceStatus"
          @close="configGuideVisible = false"
          @go-to-settings="configGuideVisible = false"
        />

        <!-- 数据详情对话框 - 使用 ContentDetailDialog 组件 -->
        <!-- Requirements: 3.1, 3.2, 3.3 - 查看按钮连接到内容详情弹窗 -->
        <ContentDetailDialog
          v-model:visible="dataDetailVisible"
          :item="currentData"
          @delete="handleDeleteFromDialog"
          @send-to-ai="handleSendToAI"
        />
      </div>
    </div>

    <!-- 右侧浮动工具栏 - Requirements 1.1, 1.2, 1.3, 1.4, 1.5 -->
    <FloatingToolbar
      @topic-click="handleTopicClick"
      @refresh="refreshData"
    />
  </div>
</template>

<script setup>
/**
 * DataCollection - 数据采集主页面
 *
 * 使用组件化架构，将大型组件拆分为多个小型、职责单一的子组件
 */

import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from "vue";
import { useRoute, onBeforeRouteLeave } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  TrendCharts,
  VideoPlay,
  Refresh,
  Setting,
  QuestionFilled,
  Document,
  Folder,
  Loading,
} from "@element-plus/icons-vue";

// 导入轻量级组件 - 立即加载
import PageHeader from "@/components/PageHeader.vue";

// 导入composable
import { useDataCollection } from "@/composables/useDataCollection";
import { useCollectionMethod } from "@/composables/useCollectionMethod";

// 导入 workflow store - Requirements 2.1, 2.2, 2.3, 4.6
import { useWorkflowStore, DATA_CHANGE_EVENTS } from "@/stores/workflow";

// 直接导入子组件 - 确保组件正常加载
import CollectionForm from "./components/CollectionForm.vue";
import CollectionProgress from "./components/CollectionProgress.vue";
import CollectionHistory from "./components/CollectionHistory.vue";
import RecentCollectionCard from "./components/RecentCollectionCard.vue";
import ImageDisplay from "@/components/ImageDisplay.vue";
import ConfigurationGuide from "./components/ConfigurationGuide.vue";
// 需求 8.3: 返回创作中心入口组件
import ReturnToCreationCenter from "@/components/ReturnToCreationCenter.vue";
// 浮动工具栏组件 - Requirements 1.1, 1.2, 1.3, 1.4, 1.5
import FloatingToolbar from "./components/FloatingToolbar/index.vue";
// 采集结果审核面板 - 需求 5.1, 5.2, 5.3, 5.4, 5.5, 9.2
import CollectionResultPanel from "./components/CollectionResultPanel.vue";
// 内容详情弹窗 - Requirements: 3.1, 3.2, 3.3
import ContentDetailDialog from "./components/ContentDetailDialog.vue";

// 使用composable获取数据采集逻辑
const {
  collecting,
  loading,
  collectionForm,
  collectionProgress,
  collectionMetadata,
  platformProgress,
  filters,
  pagination,
  collectionData,
  selectedData,
  // 采集方式相关状态 - 需求 6.1, 6.2, 6.3, 6.4
  methodUsed,
  actualCost,
  failureReason,
  fallbackMethod,
  methodProgressData,
  // 搜索结果元数据 - 需求 1.4, 9.1, 9.2
  searchResultMetadata,
  // 临时结果保留相关状态 - 需求 5.1, 5.3, 5.4, 5.5, 9.2
  currentSessionId,
  tempResults,
  hasUnsavedResults: composableHasUnsavedResults,
  retaining,
  selectedTempIds,
  startCollection,
  stopCollection,
  loadCollectionData,
  deleteData,
  batchDelete,
  collectFromUrl,
  switchToFallbackMethod,
  // 临时结果保留相关方法 - 需求 5.3, 5.4, 5.5, 9.2
  retainSelected,
  retainAll,
  discardAll,
  toggleTempSelection,
  toggleAllTempSelection,
  checkUnsavedResults,
  setTempResults: composableSetTempResults,
  clearTempResults: composableClearTempResults,
} = useDataCollection();

// 使用采集方式管理composable - 需求 1.5
const {
  serviceStatus,
  hasAnyServiceConfigured,
  loadServiceStatus,
  initialize: initializeCollectionMethod,
} = useCollectionMethod();

// 使用 workflow store - Requirements 2.1, 2.2, 2.3, 4.6
const workflowStore = useWorkflowStore();
const route = useRoute();

// 事件订阅取消函数
let unsubscribeCollectionUpdate = null;

// 数据详情对话框
const dataDetailVisible = ref(false);
const currentData = ref(null);

// 需求 5.7, 9.2: 使用 composable 中的临时结果状态
// hasUnsavedResults 来自 composable，用于离开提示
const hasUnsavedResults = computed(() => composableHasUnsavedResults.value);

// 需求 9.2: 是否显示采集结果审核面板
// 当有临时结果且采集完成时显示
const showResultPanel = computed(() => {
  const hasResults = tempResults.value && tempResults.value.length > 0;
  // [DEBUG] showResultPanel 计算 - 需求 3.1 诊断
  console.log('[DEBUG] showResultPanel 计算:', {
    hasResults,
    tempResults_length: tempResults.value?.length,
    tempResults_is_array: Array.isArray(tempResults.value),
    tempResults_value: tempResults.value,
    collecting: collecting.value,
    // 检查 tempResults 是否是响应式的
    tempResults_type: typeof tempResults,
    tempResults_value_type: typeof tempResults.value
  });
  return hasResults;
});

// 监听 tempResults 变化，自动滚动到结果面板
// 当采集完成后有临时结果时，自动滚动到结果面板让用户审核
watch(
  () => tempResults.value.length,
  async (newLength, oldLength) => {
    // 只在从 0 变为有值时滚动（即新采集完成时）
    if (newLength > 0 && oldLength === 0) {
      // 使用 nextTick 确保 DOM 已更新
      await nextTick();
      // 额外延迟确保面板动画完成
      setTimeout(() => {
        const resultPanelElement = document.querySelector('.collection-result-panel');
        if (resultPanelElement) {
          resultPanelElement.scrollIntoView({ behavior: 'smooth', block: 'start' });
          console.log('[DEBUG] 自动滚动到采集结果审核面板');
        }
      }, 200);
    }
  }
);

// 是否从创作中心跳转过来 - Requirements 2.3, 4.6
const fromCreationCenter = computed(() => route.query.from === 'creation-center');

// 配置引导对话框状态 - 需求 1.5
const configGuideVisible = ref(false);

// 可用平台 - 增强版，包含状态指示、颜色和采集方式支持信息
// 需求 4.3, 14.1, 14.2, 14.3: 标注每个平台支持的采集方式
// 专注于文章内容平台，移除视频/图片平台（抖音、B站、小红书、快手）
const availablePlatforms = ref([
  { 
    label: "微博", 
    value: "weibo", 
    icon: "weibo",
    color: "#ff8200",
    available: true,
    badge: "热门",
    badgeType: "danger",
    // 采集方式支持信息
    supportsApi: true,
    supportsCrawler: true,
    supportsAi: true,
    recommendedMethod: "crawler"
  },
  { 
    label: "知乎", 
    value: "zhihu", 
    icon: "zhihu",
    color: "#0084ff",
    available: true,
    badge: "推荐",
    badgeType: "primary",
    supportsApi: true,
    supportsCrawler: true,
    supportsAi: true,
    recommendedMethod: "crawler"
  },
  { 
    label: "百度", 
    value: "baidu", 
    icon: "baidu",
    color: "#2932e1",
    available: true,
    // 百度热搜：RSSHub 不支持，仅 API 和 AI 可用
    supportsApi: true,
    supportsCrawler: false,
    supportsAi: true,
    recommendedMethod: "api"
  },
  { 
    label: "36氪", 
    value: "36kr", 
    icon: "36kr",
    color: "#0078ff",
    available: true,
    badge: "科技",
    badgeType: "primary",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler"
  },
  { 
    label: "虎嗅", 
    value: "huxiu", 
    icon: "huxiu",
    color: "#ff6600",
    available: true,
    badge: "商业",
    badgeType: "warning",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler"
  },
  { 
    label: "少数派", 
    value: "sspai", 
    icon: "sspai",
    color: "#da282a",
    available: true,
    badge: "数码",
    badgeType: "danger",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler"
  },
  { 
    label: "IT之家", 
    value: "ithome", 
    icon: "ithome",
    color: "#d32f2f",
    available: true,
    badge: "科技",
    badgeType: "danger",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler"
  },
  { 
    label: "华尔街见闻", 
    value: "wallstreetcn", 
    icon: "wallstreetcn",
    color: "#1a73e8",
    available: true,
    badge: "财经",
    badgeType: "primary",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler"
  },
  { 
    label: "财联社", 
    value: "cls", 
    icon: "cls",
    color: "#c41230",
    available: true,
    badge: "财经",
    badgeType: "danger",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler"
  },
]);

// 页面头部统计数据
const headerStats = computed(() => [
  {
    value: pagination.value.total || 0,
    label: "总采集数",
    icon: Document,
    type: "success",
  },
  {
    value: availablePlatforms.value.length,
    label: "可用平台",
    icon: Folder,
    type: "primary",
  },
  {
    value: collecting.value ? "采集中" : "就绪",
    label: "采集状态",
    icon: collecting.value ? Loading : VideoPlay,
    type: collecting.value ? "warning" : "info",
  },
]);

// 是否显示最近采集卡片 - 需求 4.1
// 在紧凑模式下或数据较少时显示
const showRecentCollectionCard = computed(() => {
  // 当数据量较少（<=5条）或在特定视图模式下显示紧凑卡片
  return pagination.value.total <= 5 || fromCreationCenter.value;
});

// 最近采集项目 - 需求 4.2, 4.3
// 获取最近5条采集记录用于紧凑卡片显示
const recentCollectionItems = computed(() => {
  return collectionData.value.slice(0, 5).map(item => ({
    ...item,
    status: item.status || 'success'
  }));
});

/**
 * 获取平台标签
 */
const getPlatformLabel = (platformValue) => {
  if (!platformValue) return "未知平台";

  const platform = availablePlatforms.value.find(
    (p) => p.value === platformValue,
  );
  if (platform) return platform.label;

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
  };

  return labelMap[platformValue] || platformValue || "未知平台";
};

/**
 * 格式化日期
 */
const formatDate = (dateString) => {
  if (!dateString) return "-";
  const date = new Date(dateString);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
};

/**
 * 处理开始采集
 * 需求 1.5: IF 所有采集服务均未配置 THEN Data_Collection_System SHALL 提示用户前往设置页面配置API密钥
 * 关键词验证: 如果未输入关键词，显示提示信息
 */
const handleStartCollection = async () => {
  try {
    // 关键词验证：检查是否输入了关键词
    const keywords = collectionForm.value.keywords;
    const hasKeywords = keywords && typeof keywords === 'string' && keywords.trim().length > 0;
    
    if (!hasKeywords) {
      ElMessage.warning("未输入关键词");
      return;
    }
    
    // 需求 1.5: 检查是否有任何服务已配置
    // 如果所有服务都未配置，显示配置引导对话框
    if (!hasAnyServiceConfigured.value) {
      configGuideVisible.value = true;
      return;
    }
    
    await startCollection();
  } catch (error) {
    console.error("采集失败:", error);
  }
};

/**
 * 处理从URL采集
 */
const handleCollectFromUrl = async (urls) => {
  try {
    await collectFromUrl(urls);
  } catch (error) {
    console.error("URL采集失败:", error);
  }
};

/**
 * 处理切换采集方式 - 需求 6.3
 */
const handleSwitchMethod = async (method) => {
  try {
    await switchToFallbackMethod(method);
  } catch (error) {
    console.error("切换采集方式失败:", error);
  }
};

/**
 * 处理保留选中的采集结果 - 需求 5.3, 9.2
 * @param {Array<number>} ids - 要保留的项目ID列表
 */
const handleRetainSelected = async (ids) => {
  try {
    const result = await retainSelected(ids);
    if (result.success) {
      // 保留成功后刷新采集历史
      await loadCollectionData();
    }
  } catch (error) {
    console.error("保留选中结果失败:", error);
  }
};

/**
 * 处理保留全部采集结果 - 需求 5.4, 9.2
 */
const handleRetainAll = async () => {
  try {
    const result = await retainAll();
    if (result.success) {
      // 保留成功后刷新采集历史
      await loadCollectionData();
    }
  } catch (error) {
    console.error("保留全部结果失败:", error);
  }
};

/**
 * 处理丢弃全部采集结果 - 需求 5.5, 9.2
 */
const handleDiscardAll = async () => {
  try {
    // discardAll 方法内部已经有确认对话框，这里传 false 避免重复确认
    const result = await discardAll(false);
    if (result.success) {
      ElMessage.info(`已丢弃 ${result.discardedCount} 条采集结果`);
    }
  } catch (error) {
    console.error("丢弃结果失败:", error);
  }
};

/**
 * 刷新数据
 * 需求 5.7, 9.2: 刷新数据列表
 * 注意：不再自动清除临时结果，由用户通过保留/丢弃操作来管理
 */
const refreshData = async () => {
  await loadCollectionData();
};

/**
 * 处理话题点击 - Requirements 1.3
 * 将话题关键词填充到采集表单
 * @param {Object} topic - 话题对象
 */
const handleTopicClick = (topic) => {
  if (topic && topic.title) {
    // 填充关键词到采集表单（使用 keywords 字段，与 useDataCollection composable 一致）
    collectionForm.value.keywords = topic.title;
    
    // 如果话题有平台信息，也设置平台（platforms 是数组）
    if (topic.platform) {
      const platformExists = availablePlatforms.value.find(p => p.value === topic.platform);
      if (platformExists && platformExists.available) {
        collectionForm.value.platforms = [topic.platform];
      }
    }
    
    // 显示成功提示
    ElMessage.success(`已填充关键词: ${topic.title}`);
  }
};

/**
 * 处理设置变更 - Requirements 2.3
 * 将设置变更应用到采集表单
 * @param {Object} settings - 设置对象
 */
const handleSettingsChange = (settings) => {
  if (settings) {
    // 应用默认平台设置（settings.defaultPlatform 是单个值，需要转换为数组）
    if (settings.defaultPlatform) {
      // 检查平台是否可用
      const platformExists = availablePlatforms.value.find(p => p.value === settings.defaultPlatform);
      if (platformExists && platformExists.available) {
        collectionForm.value.platforms = [settings.defaultPlatform];
      }
    }
    // 应用默认采集数量（确保是有效数字）
    if (settings.defaultCount && typeof settings.defaultCount === 'number') {
      collectionForm.value.count = Math.min(Math.max(settings.defaultCount, 1), 100);
    }
    // 应用采集方式偏好（strategy 字段与 useDataCollection composable 一致）
    if (settings.preferredMethod) {
      collectionForm.value.strategy = settings.preferredMethod;
    }
    
    // 显示设置已应用的提示
    ElMessage.success('采集设置已应用');
  }
};



/**
 * 处理搜索
 */
const handleSearch = () => {
  pagination.currentPage = 1;
  loadCollectionData();
};

/**
 * 查看数据详情
 */
const viewData = async (row) => {
  currentData.value = row;
  dataDetailVisible.value = true;
};

/**
 * 处理批量删除
 */
const handleBatchDelete = async (ids) => {
  await batchDelete(ids);
};

/**
 * 处理从详情弹窗删除 - Requirements: 3.1, 3.2, 3.3
 * @param {Object} item - 要删除的记录
 */
const handleDeleteFromDialog = async (item) => {
  if (item && item.id) {
    await deleteData(item);
    dataDetailVisible.value = false;
    currentData.value = null;
  }
};

/**
 * 处理发送到AI生成 - 需求 4.4
 * @param {Object} item - 采集记录
 */
const handleSendToAI = (item) => {
  if (item) {
    // 将数据传递到AI生成页面
    ElMessage.success(`已将"${item.title}"发送到AI生成`);
    // 可以通过 workflow store 或路由跳转实现
    workflowStore.setSelectedContent(item);
  }
};

/**
 * 处理查看全部最近采集 - 需求 4.3
 * 滚动到完整的采集历史列表
 */
const handleViewAllRecent = () => {
  // 滚动到采集历史区域
  const historyElement = document.querySelector('.collection-history');
  if (historyElement) {
    historyElement.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
};

/**
 * 处理查看临时结果 - 需求 2.3
 * 滚动到采集结果审核面板
 */
const handleViewTempResults = () => {
  // 滚动到采集结果审核面板
  const resultPanelElement = document.querySelector('.collection-result-panel');
  if (resultPanelElement) {
    resultPanelElement.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
};

/**
 * 处理筛选条件变化
 */
const handleFilterChange = (newFilters) => {
  Object.assign(filters.value, newFilters);
};

/**
 * 处理分页变化
 */
const handlePageChange = (newPagination) => {
  Object.assign(pagination.value, newPagination);
  loadCollectionData();
};

/**
 * 图片错误处理
 */
const handleImageError = (event) => {
  console.warn("图片加载失败:", event);
};

/**
 * 图片重试处理
 */
const handleImageRetry = () => {
  ElMessage.info("正在重新加载图片...");
};

/**
 * 需求 5.7, 9.2: 未保留结果离开提示 - beforeunload 事件处理函数
 * 当用户关闭浏览器标签页或刷新页面时，如果有未保留的临时结果，显示确认提示
 * @param {BeforeUnloadEvent} event - beforeunload 事件对象
 */
const handleBeforeUnload = (event) => {
  // 使用 composable 的 checkUnsavedResults 方法检查是否有未保留的结果
  if (checkUnsavedResults()) {
    // 标准的 beforeunload 处理方式
    const message = '您有未保留的采集结果，确定要离开吗？离开后数据将丢失。';
    event.preventDefault();
    // 现代浏览器会忽略自定义消息，但仍需设置 returnValue
    event.returnValue = message;
    return message;
  }
};

/**
 * 需求 5.7, 9.2: 设置临时采集结果
 * 当采集完成后，将结果存储到临时状态中
 * 使用 composable 中的方法
 * @param {string} sessionId - 会话ID
 * @param {Array} results - 采集结果数组
 */
const setTempResults = (sessionId, results) => {
  composableSetTempResults(sessionId, results);
};

/**
 * 需求 5.7, 9.2: 清除临时采集结果
 * 当用户保留或丢弃结果后，清除临时状态
 * 使用 composable 中的方法
 */
const clearTempResults = () => {
  composableClearTempResults();
};

/**
 * 需求 5.7, 9.2: Vue Router 导航守卫
 * 当用户在应用内导航离开页面时，如果有未保留的临时结果，显示确认对话框
 */
onBeforeRouteLeave(async (to, from, next) => {
  // 使用 composable 的 checkUnsavedResults 方法检查是否有未保留的结果
  if (checkUnsavedResults()) {
    try {
      await ElMessageBox.confirm(
        '您有未保留的采集结果，确定要离开吗？离开后数据将丢失。',
        '离开确认',
        {
          confirmButtonText: '确定离开',
          cancelButtonText: '留在此页',
          type: 'warning',
          customClass: 'unsaved-results-confirm-dialog'
        }
      );
      // 用户确认离开，丢弃临时结果（不显示确认对话框，因为已经确认过了）
      await discardAll(false);
      next();
    } catch {
      // 用户取消离开
      next(false);
    }
  } else {
    next();
  }
});

// 生命周期钩子
onMounted(async () => {
  // 加载采集数据
  refreshData();
  
  // 需求 5.7: 添加 beforeunload 事件监听器
  window.addEventListener('beforeunload', handleBeforeUnload);
  
  // 需求 1.5: 初始化采集方式服务状态，用于检查服务配置
  try {
    await initializeCollectionMethod();
  } catch (error) {
    console.warn("初始化采集方式服务状态失败:", error);
  }
  
  // Requirements 2.1, 2.2: 订阅数据变更事件，实现与创作中心的数据同步
  unsubscribeCollectionUpdate = workflowStore.subscribeToDataChange(
    DATA_CHANGE_EVENTS.COLLECTION_COMPLETE,
    (event) => {
      // 当创作中心完成采集时，刷新独立页面的数据
      console.log('收到采集完成事件:', event);
      refreshData();
    }
  );
  
  // Requirements 2.3, 4.6: 应用从创作中心传递的导航上下文
  if (fromCreationCenter.value && workflowStore.hasNavigationContext()) {
    workflowStore.applyNavigationContext('data-collection');
    
    // 获取传递的上下文数据
    const navContext = workflowStore.getNavigationContext();
    if (navContext.context?.form) {
      // 应用表单数据
      Object.assign(collectionForm.value, navContext.context.form);
    }
    
    // 显示来源提示
    ElMessage.info('已从创作中心继承工作上下文');
  }
});

onBeforeUnmount(() => {
  // 需求 5.7: 移除 beforeunload 事件监听器
  window.removeEventListener('beforeunload', handleBeforeUnload);
  
  if (collecting.value) {
    stopCollection();
  }
  
  // 取消事件订阅
  if (unsubscribeCollectionUpdate) {
    unsubscribeCollectionUpdate();
  }
});
</script>

<style scoped>
/* 
 * DataCollection 页面布局
 * 使用统一页面布局系统 (unified-page-layout.css)
 * Requirements: 1.1, 1.2, 1.3
 */
.data-collection {
  min-height: 100vh;
  width: 100%;
  position: relative;
  /* 背景由 page-background.css 统一管理 */
}

.data-collection-container {
  width: 100%;
  max-width: var(--page-container-max-width, none);
  padding: var(--page-top-spacing, 12px) var(--page-side-spacing, 12px);
  /* 工具栏悬浮，不占用内容区域空间 */
  box-sizing: border-box;
}

.main-content-area {
  display: flex;
  flex-direction: column;
  gap: 0;
  width: 100%;
}

/* 
 * 浮动工具栏样式已移至 unified-page-layout.css
 * 使用统一的 .floating-toolbar 类
 * Requirements: 4.1, 4.2, 4.3
 */

/* 移动端适配 - 浮动工具栏样式已移至 unified-page-layout.css */
</style>

<!-- 非scoped样式，用于应用全局浮动工具栏样式 -->
<style>
/* 
 * 浮动工具栏使用全局样式 (unified-page-layout.css)
 * 此处不需要额外定义，样式由全局CSS提供
 * Requirements: 4.1, 4.2, 4.3
 */
</style>
