<template>
  <div class="hot-topics-panel">
    <div
      v-if="warning || status === 'degraded' || status === 'mock'"
      class="source-warning"
    >
      {{
        warning ||
        (status === "mock"
          ? "当前显示示例话题"
          : "当前显示缓存数据，实时数据暂不可用")
      }}
    </div>
    <!-- 头部操作栏 -->
    <div class="analysis-toolbar">
      <button
        class="analyze-btn"
        :disabled="analysisStatus === 'loading' || !hasTopics"
        @click="handleAnalyze"
      >
        {{ analysisStatus === "loading" ? "AI 分析中..." : "AI 分析热点" }}
      </button>
      <span v-if="analysisStatus === 'completed'" class="analysis-status"
        >分析完成</span
      >
      <span v-else-if="analysisStatus === 'partial'" class="analysis-status"
        >分析部分完成</span
      >
      <span v-else-if="analysisStatus === 'unavailable'" class="analysis-status"
        >分析暂不可用</span
      >
    </div>
    <div v-if="analysis" class="analysis-result">
      <strong>SEO/GEO 建议</strong>
      <p v-if="analysis.summary">{{ analysis.summary }}</p>
      <p v-if="analysis.seo_title">SEO 标题：{{ analysis.seo_title }}</p>
      <ul>
        <li
          v-for="item in [
            ...analysis.seo_keywords,
            ...analysis.geo_suggestions,
          ]"
          :key="item"
        >
          {{ item }}
        </li>
      </ul>
      <div v-if="analysis.source_items.length" class="analysis-sources">
        来源：<a
          v-for="source in analysis.source_items"
          :key="source.url"
          :href="source.url"
          target="_blank"
          >{{ source.title }}</a
        >
      </div>
      <button class="create-btn" @click="handleCreateFromTopic">
        使用此热点创作
      </button>
    </div>
    <button
      v-else-if="hasTopics"
      class="create-btn"
      @click="handleCreateFromTopic"
    >
      使用此热点创作
    </button>
    <div class="header-bar">
      <div class="platform-filter">
        <el-select
          v-model="selectedPlatform"
          placeholder="全部平台"
          size="small"
          clearable
          class="platform-select"
        >
          <el-option
            v-for="platform in platforms"
            :key="platform.value"
            :label="platform.label"
            :value="platform.value"
          >
            <span class="platform-option">
              <span
                class="platform-dot"
                :style="{ background: platform.color }"
              ></span>
              {{ platform.label }}
            </span>
          </el-option>
        </el-select>
      </div>
      <button
        class="refresh-btn"
        :class="{ 'is-loading': loading || isBackgroundRefreshing }"
        :disabled="loading || isBackgroundRefreshing"
        :title="isBackgroundRefreshing ? '正在后台刷新...' : '刷新'"
        @click="handleRefresh"
      >
        <el-icon class="refresh-icon"><Refresh /></el-icon>
      </button>
    </div>

    <!-- 加载状态 - 只在无缓存数据时显示骨架屏 -->
    <div v-if="loading && !hasTopics" class="loading-state">
      <div v-for="i in 5" :key="i" class="topic-skeleton">
        <div class="skeleton-rank"></div>
        <div class="skeleton-content">
          <div class="skeleton-title"></div>
          <div class="skeleton-meta"></div>
        </div>
      </div>
    </div>

    <!-- 错误状态 -->
    <div v-else-if="error" class="error-state">
      <el-icon class="error-icon"><WarningFilled /></el-icon>
      <p class="error-text">{{ error }}</p>
      <button class="retry-btn" @click="handleRefresh">
        <el-icon><Refresh /></el-icon>
        重试
      </button>
    </div>

    <!-- 空状态 -->
    <div v-else-if="!hasTopics" class="empty-state">
      <el-icon class="empty-icon"><TrendCharts /></el-icon>
      <p class="empty-text">暂无热门话题</p>
      <button class="retry-btn" @click="handleRefresh">
        <el-icon><Refresh /></el-icon>
        刷新
      </button>
    </div>

    <!-- 话题列表 -->
    <!-- 后台刷新时显示轻量级指示器（刷新按钮旋转），不阻塞内容显示 -->
    <div
      v-else
      class="topics-list"
      :class="{ 'is-refreshing': isBackgroundRefreshing }"
    >
      <div
        v-for="(topic, index) in filteredTopics"
        :key="topic.id"
        class="topic-item"
        @click.stop="handleTopicClick(topic)"
      >
        <!-- 排名 - 前3名视觉区分 -->
        <div class="topic-rank" :class="getRankClass(index)">
          {{ index + 1 }}
        </div>

        <!-- 话题内容 -->
        <div class="topic-content">
          <div class="topic-title">{{ topic.title }}</div>
          <div class="topic-meta">
            <!-- 平台标签 -->
            <span
              class="topic-platform"
              :style="{ color: getPlatformColor(topic.platform) }"
            >
              {{ getPlatformLabel(topic.platform) }}
            </span>
            <!-- 热度指数 -->
            <span class="topic-heat">
              <el-icon v-if="topic.trend === 'up'" class="trend-up"
                ><Top
              /></el-icon>
              <el-icon v-else-if="topic.trend === 'down'" class="trend-down"
                ><Bottom
              /></el-icon>
              {{ formatHeat(topic.heatIndex) }}
            </span>
          </div>
        </div>

        <!-- 查看详情按钮 -->
        <div class="topic-actions">
          <button
            v-if="hasContent(topic)"
            class="view-btn"
            title="查看详情"
            @click.stop="handleViewDetail(topic)"
          >
            <el-icon><View /></el-icon>
          </button>
          <a
            v-if="topic.url"
            class="link-btn"
            :href="topic.url"
            target="_blank"
            title="打开原文"
            @click.stop
          >
            <el-icon><Link /></el-icon>
          </a>
        </div>
      </div>
    </div>

    <!-- 话题详情弹窗 -->
    <el-dialog
      v-model="detailDialogVisible"
      :title="currentTopic?.title || '话题详情'"
      width="600px"
      class="topic-detail-dialog"
      append-to-body
      destroy-on-close
    >
      <div v-if="currentTopic" class="topic-detail">
        <div class="detail-header">
          <span
            class="detail-platform"
            :style="{ color: getPlatformColor(currentTopic.platform) }"
          >
            {{ getPlatformLabel(currentTopic.platform) }}
          </span>
          <span class="detail-heat">
            热度: {{ formatHeat(currentTopic.heatIndex) }}
          </span>
        </div>
        <div class="detail-content">
          {{
            currentTopic.description || currentTopic.content || "暂无详细内容"
          }}
        </div>
        <div v-if="currentTopic.url" class="detail-footer">
          <a :href="currentTopic.url" target="_blank" class="detail-link">
            <el-icon><Link /></el-icon>
            查看原文
          </a>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="detailDialogVisible = false">关闭</el-button>
          <el-button type="primary" @click="handleUseTopicFromDetail">
            使用此话题
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 底部提示 -->
    <div v-if="hasTopics" class="footer-tip">
      <span class="tip-text">点击话题可快速填充到采集表单</span>
    </div>
  </div>
</template>

<script setup>
/**
 * HotTopicsPanel - 热门话题面板共享组件
 *
 * 显示各平台热门话题，可用于浮动工具栏弹出面板
 * - 显示热门话题列表带平台和热度指数
 * - 前3名显示视觉区分的排名
 * - 点击将话题关键词填充到采集表单
 * - 刷新按钮功能
 * - 查看详情功能
 *
 * @component
 */

import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import {
  Refresh,
  TrendCharts,
  Top,
  Bottom,
  WarningFilled,
  View,
  Link,
} from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { useHotTopics } from "@/views/CreationCenter/composables/useHotTopics";
import { useWorkflowStore } from "@/stores/workflow";

const emit = defineEmits(["topic-click", "close-panel"]);

// 使用工作流 store
const workflowStore = useWorkflowStore();
const router = useRouter();

// 使用热门话题 composable
const {
  topics,
  loading,
  error,
  hasTopics,
  isBackgroundRefreshing,
  status,
  warning,
  fetchTopics,
  refreshTopics,
  analyzeTopic,
  buildTopicDraftSeed,
  analysisStatus,
  analysis,
} = useHotTopics();

// 选中的平台过滤
const selectedPlatform = ref("");

// 防止重复点击的标志
const isProcessingClick = ref(false);

// 话题详情弹窗
const detailDialogVisible = ref(false);
const currentTopic = ref(null);

// 平台配置 - 专注于文章内容平台
const platforms = [
  { value: "weibo", label: "微博", color: "#ff8200" },
  { value: "zhihu", label: "知乎", color: "#0084ff" },
  { value: "baidu", label: "百度", color: "#2932e1" },
  { value: "36kr", label: "36氪", color: "#0078ff" },
  { value: "huxiu", label: "虎嗅", color: "#ff6600" },
  { value: "sspai", label: "少数派", color: "#da282a" },
  { value: "ithome", label: "IT之家", color: "#d32f2f" },
  { value: "wallstreetcn", label: "华尔街见闻", color: "#1a73e8" },
  { value: "cls", label: "财联社", color: "#c41230" },
];

// 过滤后的话题列表
const filteredTopics = computed(() => {
  if (!selectedPlatform.value) return topics.value;
  return topics.value.filter(
    (topic) => topic.platform === selectedPlatform.value,
  );
});

/**
 * 获取排名样式类 - 前3名视觉区分
 * @param {number} index - 排名索引
 */
const getRankClass = (index) => {
  if (index === 0) return "rank-1";
  if (index === 1) return "rank-2";
  if (index === 2) return "rank-3";
  return "";
};

/**
 * 获取平台标签
 * @param {string} platform - 平台标识
 */
const getPlatformLabel = (platform) => {
  const config = platforms.find((p) => p.value === platform);
  return config?.label || platform;
};

/**
 * 获取平台颜色
 * @param {string} platform - 平台标识
 */
const getPlatformColor = (platform) => {
  const config = platforms.find((p) => p.value === platform);
  return config?.color || "#666";
};

/**
 * 格式化热度指数
 * @param {number} heat - 热度值
 */
const formatHeat = (heat) => {
  if (heat >= 10000) {
    return (heat / 10000).toFixed(1) + "万";
  }
  if (heat >= 1000) {
    return (heat / 1000).toFixed(1) + "k";
  }
  return heat.toString();
};

/**
 * 处理话题点击
 * 点击将话题关键词填充到采集表单
 * @param {Object} topic - 话题对象
 */
const handleTopicClick = (topic) => {
  // 防止重复点击
  if (isProcessingClick.value) {
    return;
  }
  isProcessingClick.value = true;

  // 使用 workflow store 设置采集关键词并切换到采集标签页
  workflowStore.setCollectionKeyword(topic.title, topic.platform);

  // 显示提示消息（只在这里显示一次，父组件不再重复显示）
  ElMessage.success(`已填充关键词: ${topic.title}`);

  // 发出事件通知父组件（不再显示提示，避免重复）
  emit("topic-click", topic);
  emit("close-panel");

  // 延迟重置标志，防止快速重复点击
  setTimeout(() => {
    isProcessingClick.value = false;
  }, 500);
};

/**
 * 处理刷新
 */
const handleRefresh = async () => {
  await refreshTopics();
};

const handleAnalyze = async () => {
  const target = filteredTopics.value[0] || topics.value[0];
  if (target) await analyzeTopic(target);
};

const handleCreateFromTopic = async () => {
  const target = filteredTopics.value[0] || topics.value[0];
  if (!target) return;
  const currentAnalysis = analysis.value;
  workflowStore.setTopicDraftSeed(buildTopicDraftSeed(target, currentAnalysis));
  await router.push({ path: "/creation-center", query: { tab: "generation" } });
  emit("close-panel");
};

/**
 * 检查话题是否有详细内容
 * @param {Object} topic - 话题对象
 */
const hasContent = (topic) => {
  return !!(topic.description || topic.content);
};

/**
 * 处理查看详情
 * @param {Object} topic - 话题对象
 */
const handleViewDetail = (topic) => {
  currentTopic.value = topic;
  detailDialogVisible.value = true;
};

/**
 * 从详情弹窗使用话题
 */
const handleUseTopicFromDetail = () => {
  if (currentTopic.value) {
    handleTopicClick(currentTopic.value);
    detailDialogVisible.value = false;
  }
};

// 组件挂载时获取话题
onMounted(() => {
  fetchTopics();
});
</script>

<style scoped>
/**
 * HotTopicsPanel 样式
 * 
 * 为浮动工具栏弹出面板优化的热门话题样式
 */

.analysis-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
}
.analyze-btn {
  padding: 6px 12px;
  border: 1px solid var(--el-color-primary);
  border-radius: 6px;
  color: var(--el-color-primary);
  background: transparent;
  cursor: pointer;
}
.analyze-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.analysis-status {
  font-size: 12px;
  color: var(--color-text-secondary, #909399);
}
.analysis-result {
  padding: 10px;
  border-radius: 8px;
  background: rgba(64, 158, 255, 0.06);
  font-size: 12px;
}
.analysis-result ul {
  margin: 6px 0;
  padding-left: 18px;
}
.analysis-sources {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.analysis-sources a {
  color: var(--el-color-primary);
}

.source-warning {
  padding: 8px 10px;
  border-radius: 6px;
  background: #fff7e6;
  color: #b26a00;
  font-size: 12px;
}

.hot-topics-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 头部操作栏 */
.header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.platform-filter {
  flex: 1;
}

.platform-select {
  width: 100%;
}

.platform-select :deep(.el-input__wrapper) {
  border-radius: 8px;
  background: rgba(0, 0, 0, 0.02);
  box-shadow: none;
  border: 1px solid rgba(0, 0, 0, 0.06);
}

.platform-select :deep(.el-input__wrapper:hover) {
  border-color: rgba(0, 0, 0, 0.12);
}

.platform-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

/* 刷新按钮 */
.refresh-btn {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.02);
  border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 8px;
  color: var(--color-text-secondary, #909399);
  cursor: pointer;
  transition: all 0.2s ease;
  flex-shrink: 0;
}

.refresh-btn:hover:not(:disabled) {
  background: rgba(0, 0, 0, 0.04);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

.refresh-btn:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.refresh-btn.is-loading .refresh-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

/* 加载骨架屏 */
.loading-state {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.topic-skeleton {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: rgba(0, 0, 0, 0.02);
  border-radius: 10px;
}

.skeleton-rank {
  width: 20px;
  height: 20px;
  background: rgba(0, 0, 0, 0.08);
  border-radius: 4px;
  animation: skeleton-pulse 1.5s ease-in-out infinite;
}

.skeleton-content {
  flex: 1;
}

.skeleton-title {
  height: 14px;
  background: rgba(0, 0, 0, 0.08);
  border-radius: 4px;
  margin-bottom: 6px;
  animation: skeleton-pulse 1.5s ease-in-out infinite;
}

.skeleton-meta {
  height: 10px;
  width: 60%;
  background: rgba(0, 0, 0, 0.06);
  border-radius: 4px;
  animation: skeleton-pulse 1.5s ease-in-out infinite;
}

@keyframes skeleton-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

/* 错误状态 */
.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px 16px;
  text-align: center;
}

.error-icon {
  font-size: 32px;
  color: #ef4444;
  margin-bottom: 8px;
}

.error-text {
  font-size: 13px;
  color: var(--color-text-secondary, #909399);
  margin: 0 0 12px;
}

/* 空状态 */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px 16px;
  text-align: center;
}

.empty-icon {
  font-size: 32px;
  color: var(--color-text-secondary, #909399);
  opacity: 0.5;
  margin-bottom: 8px;
}

.empty-text {
  font-size: 13px;
  color: var(--color-text-secondary, #909399);
  margin: 0 0 12px;
}

/* 重试按钮 */
.retry-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  background: transparent;
  border: 1px solid rgba(0, 0, 0, 0.1);
  border-radius: 6px;
  color: var(--color-text-secondary, #606266);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.retry-btn:hover {
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

/* 话题列表 */
.topics-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 320px;
  overflow-y: auto;
  transition: opacity 0.2s ease;
}

.topics-list.is-refreshing {
  opacity: 0.6;
  pointer-events: none;
}

/* 话题项 */
.topic-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  background: rgba(0, 0, 0, 0.02);
  border: 1px solid rgba(0, 0, 0, 0.04);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.topic-item:hover {
  background: rgba(0, 0, 0, 0.04);
  border-color: rgba(0, 0, 0, 0.08);
  transform: translateX(-2px);
}

/* 排名 - 前3名视觉区分 */
.topic-rank {
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  color: var(--color-text-secondary, #909399);
  background: rgba(0, 0, 0, 0.05);
  border-radius: 4px;
  flex-shrink: 0;
}

/* 前3名视觉区分 */
.topic-rank.rank-1 {
  color: white;
  background: linear-gradient(135deg, #ff6b6b, #ee5a5a);
  box-shadow: 0 2px 6px rgba(238, 90, 90, 0.3);
}

.topic-rank.rank-2 {
  color: white;
  background: linear-gradient(135deg, #ffa94d, #ff922b);
  box-shadow: 0 2px 6px rgba(255, 146, 43, 0.3);
}

.topic-rank.rank-3 {
  color: white;
  background: linear-gradient(135deg, #ffd43b, #fab005);
  box-shadow: 0 2px 6px rgba(250, 176, 5, 0.3);
}

/* 话题内容 */
.topic-content {
  flex: 1;
  min-width: 0;
}

/* 话题操作按钮 */
.topic-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  opacity: 0;
  transition: opacity 0.2s ease;
  flex-shrink: 0;
}

.topic-item:hover .topic-actions {
  opacity: 1;
}

.view-btn,
.link-btn {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.04);
  border: none;
  border-radius: 4px;
  color: var(--color-text-secondary, #909399);
  cursor: pointer;
  transition: all 0.2s ease;
  text-decoration: none;
  font-size: 12px;
}

.view-btn:hover,
.link-btn:hover {
  background: var(--el-color-primary-light-9, #ecf5ff);
  color: var(--el-color-primary);
}

.topic-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-primary, #303133);
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.topic-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
  font-size: 11px;
}

/* 平台标签 */
.topic-platform {
  font-weight: 500;
}

/* 热度指数 */
.topic-heat {
  display: flex;
  align-items: center;
  gap: 2px;
  color: var(--color-text-secondary, #909399);
}

.trend-up {
  color: #ef4444;
}

.trend-down {
  color: #22c55e;
}

/* 底部提示 */
.footer-tip {
  padding-top: 8px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  text-align: center;
}

.tip-text {
  font-size: 11px;
  color: var(--color-text-secondary, #909399);
}

/* ==================== 暗色主题 ==================== */

:global(.dark) .platform-select :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .platform-select :deep(.el-input__wrapper:hover) {
  border-color: rgba(255, 255, 255, 0.15);
}

:global(.dark) .refresh-btn {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.08);
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .refresh-btn:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.06);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

:global(.dark) .topic-skeleton {
  background: rgba(255, 255, 255, 0.03);
}

:global(.dark) .skeleton-rank,
:global(.dark) .skeleton-title {
  background: rgba(255, 255, 255, 0.08);
}

:global(.dark) .skeleton-meta {
  background: rgba(255, 255, 255, 0.06);
}

:global(.dark) .error-icon {
  color: #f87171;
}

:global(.dark) .error-text,
:global(.dark) .empty-text {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .empty-icon {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .retry-btn {
  border-color: rgba(255, 255, 255, 0.1);
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .retry-btn:hover {
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

:global(.dark) .topic-item {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.06);
}

:global(.dark) .topic-item:hover {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.1);
}

:global(.dark) .topic-rank {
  background: rgba(255, 255, 255, 0.08);
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .topic-title {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .topic-heat {
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .footer-tip {
  border-top-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .tip-text {
  color: var(--color-text-secondary, #a3a6ad);
}

/* 暗色主题 - 操作按钮 */
:global(.dark) .view-btn,
:global(.dark) .link-btn {
  background: rgba(255, 255, 255, 0.04);
  color: var(--color-text-secondary, #a3a6ad);
}

:global(.dark) .view-btn:hover,
:global(.dark) .link-btn:hover {
  background: rgba(64, 158, 255, 0.15);
  color: var(--el-color-primary);
}

/* 话题详情弹窗样式 */
.topic-detail {
  padding: 8px 0;
}

.detail-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
}

.detail-platform {
  font-weight: 500;
  font-size: 13px;
}

.detail-heat {
  font-size: 12px;
  color: var(--color-text-secondary, #909399);
}

.detail-content {
  font-size: 14px;
  line-height: 1.8;
  color: var(--color-text-primary, #303133);
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 300px;
  overflow-y: auto;
}

.detail-footer {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
}

.detail-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--el-color-primary);
  text-decoration: none;
  font-size: 13px;
}

.detail-link:hover {
  text-decoration: underline;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

:global(.dark) .detail-header {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

:global(.dark) .detail-content {
  color: var(--color-text-primary, #e5eaf3);
}

:global(.dark) .detail-footer {
  border-top-color: rgba(255, 255, 255, 0.08);
}

/* 滚动条样式 */
.topics-list::-webkit-scrollbar {
  width: 4px;
}

.topics-list::-webkit-scrollbar-track {
  background: transparent;
}

.topics-list::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.1);
  border-radius: 2px;
}

.topics-list::-webkit-scrollbar-thumb:hover {
  background: rgba(0, 0, 0, 0.2);
}

:global(.dark) .topics-list::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.1);
}

:global(.dark) .topics-list::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.2);
}
</style>
