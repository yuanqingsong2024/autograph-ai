<template>
  <div class="dashboard page-background">
    <div class="dashboard-content">
    <div class="dashboard-toolbar">
      <div class="dashboard-toolbar-copy">
        <h1>增长工作台</h1>
        <p>内容创作与 GEO 增长中心</p>
      </div>
    </div>

    <!-- 红框一：业务指标卡片 -->
    <div class="stats-row" v-loading="loading">
      <!-- 内容工作队列 -->
      <div class="stat-card stat-card-clickable" @click="router.push('/workspace')">
        <div class="stat-card-header">
          <el-icon class="stat-card-icon" style="color: var(--color-info)"><Document /></el-icon>
          <span class="stat-card-label">内容工作队列</span>
        </div>
        <div class="stat-card-value">
          {{ summary?.pending_publish?.available ? summary.pending_publish.value : '—' }}
        </div>
        <div class="stat-card-sub">
          <span class="stat-card-sub-text">
            {{ summary?.pending_publish?.available ? '待发布内容数' : getReasonText(summary?.pending_publish?.reason) }}
          </span>
        </div>
        <div class="stat-card-footer">
          <el-button type="primary" plain size="small" @click.stop="router.push('/workspace')">
            去发布
          </el-button>
        </div>
      </div>
      <!-- SEO 机会 -->
      <div class="stat-card stat-card-clickable" @click="router.push('/seo/keywords')">
        <div class="stat-card-header">
          <el-icon class="stat-card-icon" style="color: var(--color-success)"><Key /></el-icon>
          <span class="stat-card-label">SEO 机会</span>
        </div>
        <div class="stat-card-value">
          {{ summary?.keyword_opportunities?.available ? summary.keyword_opportunities.value : '—' }}
        </div>
        <div class="stat-card-sub">
          <span class="stat-card-sub-text">
            {{ summary?.keyword_opportunities?.available ? '本周关键词机会' : getReasonText(summary?.keyword_opportunities?.reason) }}
          </span>
        </div>
        <div class="stat-card-footer">
          <el-button type="success" plain size="small" @click.stop="router.push('/seo/keywords')">
            查看机会
          </el-button>
        </div>
      </div>
      <!-- GEO 可见性 -->
      <div class="stat-card stat-card-clickable" @click="router.push('/geo/dashboard')">
        <div class="stat-card-header">
          <el-icon class="stat-card-icon" style="color: var(--color-warning)"><TrendCharts /></el-icon>
          <span class="stat-card-label">GEO 可见性</span>
        </div>
        <div class="stat-card-value">
          {{ summary?.geo_average_score?.available ? summary.geo_average_score.value : '—' }}
        </div>
        <div class="stat-card-sub">
          <span class="stat-card-sub-text">
            {{ summary?.geo_average_score?.available ? 'GEO 平均分' : getReasonText(summary?.geo_average_score?.reason) }}
          </span>
        </div>
        <div class="stat-card-footer">
          <el-button type="warning" plain size="small" @click.stop="router.push('/geo/dashboard')">
            查看分析
          </el-button>
        </div>
      </div>
    </div>

    <!-- 红框二：快捷操作区 -->
    <PageCard title="快捷操作">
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
      <div class="quick-actions l-grid l-grid-gap-2 l-grid-cols-4 l-grid-desktop-4 l-grid-tablet-2 l-grid-mobile-2">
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
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Document,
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
  .l-grid-cols-4,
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
  width: 100%;
  min-height: 100%;
  padding: 12px 16px 16px;
  background-color: var(--surface-sunken);
  background-image: none;
}

.dashboard-content {
  width: 100%;
  padding: 24px 32px;
  box-sizing: border-box;
}

.dashboard-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 40px;
  margin-bottom: 16px;
}

.dashboard-toolbar-copy {
  min-width: 0;
}

.dashboard-toolbar h1 {
  margin: 0;
  font-size: 18px;
  line-height: 1.2;
  font-weight: 650;
  color: var(--color-text-primary, #111827);
}

.dashboard-toolbar p {
  margin: 2px 0 0;
  font-size: 12px;
  line-height: 1.4;
  color: var(--color-text-secondary, #6b7280);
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
  gap: 16px;
  margin: 0 0 16px;
  padding: 0;
  box-sizing: border-box;
  /* 确保没有右边距 */
  flex-shrink: 0;
}

/* 重置 page-background 和 dashboard-content 在 Dashboard 中的表现 */
.dashboard.page-background,
.dashboard-content {
  width: 100%;
  max-width: 100%;
  margin: 0;
  padding: 0;
}

.dashboard :deep(.overview-tab),
.dashboard :deep(.main-content-area) {
  width: 100%;
  max-width: 100%;
  margin: 0;
  padding: 0;
  box-sizing: border-box;
  flex: 1;
}

.dashboard-tabs {
  width: 100%;
  margin: 16px 0 0;
  padding: 0;

  :deep(.el-tabs__content),
  :deep(.el-tab-pane) {
    width: 100%;
    padding: 0;
    margin: 0;
  }
}

.stat-card {
  min-height: 108px;
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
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
  color: var(--text-secondary);
}

.stat-card-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.1;
}

.stat-card-sub {
  flex: 1;
}

.stat-card-sub-text {
  font-size: 11px;
  color: var(--text-muted);
}

.stat-card-footer {
  margin-top: 4px;
}

/* 快捷操作卡片 */
.quick-actions {
  margin-bottom: 16px;
}

.quick-action {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 12px 10px;
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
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
    color: var(--text-primary);
  }

  .quick-action-desc {
    font-size: 11px;
    color: var(--text-muted);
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
</style>
