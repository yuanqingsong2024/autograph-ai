<template>
  <div class="dashboard page-background">
    <div class="dashboard-toolbar">
      <div class="dashboard-toolbar-copy">
        <h1>增长工作台</h1>
        <p>内容创作与 GEO 增长中心</p>
      </div>
    </div>

    <!-- 快捷操作：作为首页唯一任务入口 -->
    <PageCard class="quick-actions-card" title="快捷操作">
      <template #actions>
        <el-button type="primary" size="small" @click="handleRefresh" :loading="loading">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
        <el-button type="primary" size="small" @click="goToCreationCenter">
          <el-icon><EditPen /></el-icon>
          开始创作
        </el-button>
      </template>
      <div class="quick-actions l-grid l-grid-gap-2 l-grid-cols-4 l-grid-desktop-4 l-grid-tablet-2 l-grid-mobile-2 compact-actions">
        <!-- 关键词研究 -->
        <button type="button" role="button" class="quick-action" aria-label="关键词研究" @click="router.push('/seo/keywords')">
          <el-icon class="quick-action-icon"><Key /></el-icon>
          <span class="quick-action-title">关键词研究</span>
          <span class="quick-action-desc">发现增长机会</span>
        </button>
        <!-- AI 内容创作 -->
        <button type="button" role="button" class="quick-action" aria-label="AI 内容创作" @click="goToCreationCenter">
          <el-icon class="quick-action-icon"><EditPen /></el-icon>
          <span class="quick-action-title">AI 内容创作</span>
          <span class="quick-action-desc">批量生成内容</span>
        </button>
        <!-- GEO 优化评分 -->
        <button type="button" role="button" class="quick-action" aria-label="GEO 优化评分" @click="router.push('/geo/dashboard')">
          <el-icon class="quick-action-icon"><TrendCharts /></el-icon>
          <span class="quick-action-title">GEO 评分</span>
          <span class="quick-action-desc">分析可见性</span>
        </button>
        <!-- 发布与追踪 -->
        <button type="button" role="button" class="quick-action" aria-label="发布与追踪" @click="router.push('/workspace')">
          <el-icon class="quick-action-icon"><Promotion /></el-icon>
          <span class="quick-action-title">发布追踪</span>
          <span class="quick-action-desc">管理发布流程</span>
        </button>
      </div>
    </PageCard>

    <!-- 推荐内容与分析 -->
    <el-tabs v-model="activeTab" class="dashboard-tabs">
      <el-tab-pane label="概览" name="overview">
        <OverviewTab v-if="activeTab === 'overview'" />
      </el-tab-pane>
      <el-tab-pane label="深入分析" name="analytics">
        <AnalyticsTab v-if="activeTab === 'analytics'" />
      </el-tab-pane>
      <el-tab-pane label="热门话题" name="topics">
        <RecommendationPanel
          title="热门话题"
          type="trending"
          :limit="8"
          :show-filters="false"
          class="recommendation-panel"
          @topic-click="handleTopicClick"
        />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Key,
  TrendCharts,
  EditPen,
  Promotion,
  Refresh,
} from "@element-plus/icons-vue";
import PageCard from "@/components/PageCard.vue";
import OverviewTab from "./components/OverviewTab.vue";
import AnalyticsTab from "./components/AnalyticsTab.vue";
import RecommendationPanel from "@/components/RecommendationPanel.vue";
import api from "@/api";
import type { DashboardSummary } from "@/api/modules/dashboard";

const router = useRouter();

const activeTab = ref("overview");
const loading = ref(false);
const summary = ref<DashboardSummary | null>(null);

// 无数据文案映射
const REASON_TEXT: Record<string, string> = {
  gsc_not_configured: "连接 GSC 或配置关键词数据",
  no_completed_audit: "完成一次 GEO 分析",
  database_error: "数据获取失败，请稍后重试",
};

function getReasonText(reason?: string): string {
  if (!reason) return "暂无数据";
  return REASON_TEXT[reason] || "暂无数据";
}

// 获取 Dashboard 数据
async function fetchSummary(forceRefresh = false) {
  loading.value = true;
  try {
    const res = await api.dashboard.getSummary({ force_refresh: forceRefresh });
    if (res.data?.data) {
      summary.value = res.data.data;
    }
  } catch (e) {
    console.error("获取 Dashboard 数据失败", e);
    ElMessage.error("获取数据失败，请稍后重试");
  } finally {
    loading.value = false;
  }
}

function handleRefresh() {
  fetchSummary(true);
  ElMessage.success("正在刷新数据...");
}

function goToCreationCenter() {
  router.push("/creation-center");
}

function handleTopicClick(topic: { id: string; title?: string }) {
  ElMessage.info(`已选择话题: ${topic.title || topic.id}`);
}

// 挂载时获取数据
onMounted(() => {
  fetchSummary();
});
</script>

<style scoped lang="scss">
/* l-grid 基础网格系统 - 使用 !important 确保覆盖全局样式 */
.l-grid {
  display: grid !important;
  gap: 8px !important;
}

.l-grid-cols-3 {
  grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
}

.l-grid-cols-4 {
  grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
}

/* 响应式 */
@media (max-width: 1024px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    column-gap: 8px !important;
  }

  .l-grid-cols-4 {
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
  }
  .l-grid-cols-3 {
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
  }
}

@media (max-width: 768px) {
  .quick-actions-card {
    max-width: none;
    margin-bottom: 12px;
  }

  .dashboard {
    padding: 16px 12px 24px;
  }

  .dashboard-tabs {
    margin-top: 20px;
  }

  .l-grid-cols-3 {
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
  }
}

@media (max-width: 480px) {
  .stats-grid {
    grid-template-columns: 1fr !important;
  }

  .l-grid-cols-4,
  .l-grid-cols-3 {
    grid-template-columns: 1fr !important;
  }
}

.dashboard {
  --dashboard-bg: var(--surface-sunken);
  --dashboard-card-bg: var(--surface-card);
  --dashboard-text: var(--text-primary);
  --dashboard-text-secondary: var(--text-secondary);
  --dashboard-text-muted: var(--text-muted);
  --dashboard-border: var(--border-subtle);
  --dashboard-accent: var(--action-primary);
  width: 100%;
  max-width: none;
  min-width: 0;
  align-self: stretch;
  min-height: 100%;
  padding: 32px 24px 32px;
  box-sizing: border-box;
  background-color: var(--dashboard-bg);
  background-image: none;
  overflow-x: hidden;
}

.dashboard .page-card {
  margin-bottom: 12px;
}

.dashboard .page-card .card-body {
  padding: 12px 14px;
}

.dashboard .quick-actions {
  width: 100%;
  max-width: 960px;
  margin: 0 auto;
  justify-content: center;
}

.dashboard-content {
  width: 100%;
  margin: 0 auto;
  padding: 0;
  box-sizing: border-box;
  overflow: hidden;
}

.dashboard-toolbar {
  justify-content: center;
  text-align: center;
  margin-bottom: 20px;
  position: relative;
  z-index: 0;
}

.dashboard-toolbar-copy {
  min-width: 0;
}

.dashboard-toolbar h1 {
  margin: 0;
  font-size: 18px;
  line-height: 1.2;
  font-weight: 650;
  color: var(--dashboard-text);
}

.dashboard-toolbar p {
  margin: 2px 0 0;
  font-size: 12px;
  line-height: 1.4;
  color: var(--dashboard-text-secondary);
}

.overview-tab,
.main-content-area {
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.stats-row {
  display: flex;
  width: 100%;
  max-width: none;
  gap: 12px;
  margin: 0 0 12px;
  padding: 0;
  box-sizing: border-box;
  /* 确保没有右边距 */
  flex-shrink: 0;
}

.dashboard.page-background,
.dashboard-content {
  display: block;
  width: 100%;
  max-width: none;
  min-width: 0;
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.dashboard :deep(.overview-tab),
.dashboard :deep(.main-content-area) {
  width: 100%;
  max-width: none;
  min-width: 0;
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.dashboard-tabs {
  width: 100%;
  margin: 16px 0 0;
  padding: 0;

  :deep(.el-tabs__nav-scroll) {
    display: flex;
    justify-content: center;
  }

  :deep(.el-tabs__content),
  :deep(.el-tab-pane) {
    width: 100%;
    padding: 0;
    margin: 0;
  }
}

.stat-card {
  min-height: 108px;
  background: var(--dashboard-card-bg);
  border: 1px solid var(--dashboard-border);
  border-radius: 10px;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 2px;
}

.stat-card.stat-card-clickable {
  cursor: pointer;
  transition: border-color 0.2s, box-shadow 0.2s;

  &:hover {
    border-color: var(--action-primary);
    box-shadow: 0 2px 8px var(--color-shadow-light);
  }
}

.stat-card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stat-card-icon {
  font-size: 16px;
}

.stat-card-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-regular);
}

.stat-card-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--el-text-color-primary);
  line-height: 1.1;
}

.stat-card-sub {
  flex: 1;
}

.stat-card-sub-text {
  font-size: 11px;
  color: var(--el-text-color-regular);
}

.stat-card-footer {
  margin-top: 4px;
}

.quick-actions-card {
  width: 100%;
  max-width: none;
  margin: 0 0 16px;
  overflow: visible;
}

.quick-actions-card :deep(.page-card-body),
.quick-actions-card :deep(.el-card__body) {
  overflow: visible;
}
.compact-actions {
  .quick-action {
    min-height: 64px;
    padding: 10px 12px;
  }
}

.quick-action {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 10px 8px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--radius-md);
  cursor: pointer;
  font-family: inherit;
  color: inherit;
  transition: border-color 0.2s, box-shadow 0.2s, transform 0.15s;
  min-height: 64px;

  .quick-action-icon {
    font-size: 20px;
    color: var(--action-primary);
    margin-bottom: 2px;
  }

  .quick-action-title {
    font-size: 12px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }

  .quick-action-desc {
    font-size: 11px;
    color: var(--el-text-color-regular);
  }

  &:hover {
    border-color: var(--action-primary);
    box-shadow: 0 2px 8px var(--color-shadow-light);
    transform: translateY(-1px);

    .quick-action-icon {
      color: var(--action-primary);
    }
  }

  &:active {
    transform: scale(0.98);
  }

  &:focus-visible {
    outline: 2px solid var(--action-primary);
    outline-offset: 2px;
  }
}

.dashboard-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 12px;
  }

  :deep(.el-tabs__nav-wrap::after) {
    height: 1px;
    background-color: var(--border-subtle);
  }

  :deep(.el-tabs__item) {
    font-size: 14px;
    height: 40px;
    line-height: 40px;
    color: var(--text-body);

    &.is-active {
      color: var(--action-accent);
      font-weight: 600;
    }

    &:hover {
      color: var(--action-accent);
    }
  }
}

.dashboard-bottom {
  margin-bottom: 16px;
}

@media (prefers-reduced-motion: reduce) {
  .quick-action {
    transition: none;
    transform: none;
  }
}
@media (min-width: 1200px) {
  .dashboard .stats-grid,
  .dashboard .quick-actions {
    max-width: none;
  }
}

@media (max-width: 1199px) {
  .dashboard .stats-grid,
  .dashboard .quick-actions {
    gap: 8px;
  }
}

@media (max-width: 767px) {
  .dashboard .stats-grid,
  .dashboard .quick-actions {
    gap: 8px;
  }

  .dashboard .stat-card {
    padding: 10px 12px;
  }

  .dashboard .quick-action {
    min-height: 72px;
    padding: 10px 6px;
  }
}
/* Dashboard 主题统一收口：此处是唯一最终覆盖层 */
.dashboard {
  --dashboard-bg: var(--surface-sunken);
  --dashboard-card-bg: var(--surface-card);
  --dashboard-text: var(--text-primary);
  --dashboard-text-secondary: var(--text-secondary);
  --dashboard-text-muted: var(--text-muted);
  --dashboard-border: var(--border-subtle);
  --dashboard-accent: var(--action-primary);
  width: 100% !important;
  max-width: none !important;
  min-width: 0 !important;
  padding: 32px 24px 32px !important;
  background: var(--dashboard-bg) !important;
  box-sizing: border-box;
}

.dashboard-content,
.dashboard .dashboard-content,
.dashboard .quick-actions-card,
.dashboard .dashboard-tabs {
  width: 100% !important;
  max-width: none !important;
  min-width: 0 !important;
  margin-left: 0;
  margin-right: 0;
  box-sizing: border-box;
}

.dashboard .quick-actions-card {
  margin-bottom: 16px;
  overflow: visible;
}

.dashboard .stat-card,
.dashboard .quick-action {
  background: var(--dashboard-card-bg) !important;
  border-color: var(--dashboard-border) !important;
  color: var(--dashboard-text) !important;
}

.dashboard .dashboard-toolbar h1,
.dashboard .stat-card-value,
.dashboard .quick-action-title {
  color: var(--dashboard-text) !important;
}

.dashboard .dashboard-toolbar p,
.dashboard .stat-card-label,
.dashboard .stat-card-sub-text,
.dashboard .quick-action-desc {
  color: var(--dashboard-text-secondary) !important;
}

.dashboard .dashboard-tabs :deep(.el-tabs__item) {
  color: var(--dashboard-text-secondary) !important;
}

.dashboard .dashboard-tabs :deep(.el-tabs__item.is-active),
.dashboard .dashboard-tabs :deep(.el-tabs__item:hover) {
  color: var(--dashboard-accent) !important;
}

@media (max-width: 768px) {
  .dashboard {
    padding: 16px 12px 24px !important;
  }
}
</style>
