<template>
  <div class="dashboard page-background">
    <div class="dashboard-toolbar">
      <div class="dashboard-toolbar-copy">
        <h1>仪表盘</h1>
        <p>系统状态与常用操作</p>
      </div>
      <el-button size="small" @click="refresh">
        <span class="ti ti-refresh"></span>
        刷新
      </el-button>
    </div>

    <!-- 统计卡片（l-grid 响应式网格：桌面3/平板2/移动1） -->
    <!-- 业务指标：待发布内容 / 本周关键词机会 / GEO 平均分，无数据时显示「—」并注明未接入 -->
    <div
      data-testid="stats-grid"
      class="stats-grid l-grid l-grid-cols-3 l-grid-desktop-3 l-grid-tablet-2 l-grid-mobile-1"
    >
      <StatCard
        value="—"
        label="待发布内容"
        icon="ti-file-text"
        type="blue"
        sub-text="未接入"
      />
      <StatCard
        value="—"
        label="本周关键词机会"
        icon="ti-key"
        type="green"
        sub-text="未接入"
      />
      <StatCard
        value="—"
        label="GEO 平均分"
        icon="ti-chart-line"
        type="purple"
        sub-text="未接入"
      />
    </div>

    <!-- 快捷操作 -->
    <PageCard title="快捷操作" icon="ti lightning">
      <template #actions>
        <el-button type="primary" size="small" @click="goToCreationCenter">
          <span class="ti ti-plus"></span>
          新建内容
        </el-button>
      </template>
      <!-- 快捷操作（l-grid 响应式网格：桌面4/平板2/移动2，每项为键盘可达按钮） -->
      <div
        data-testid="quick-actions"
        class="quick-actions l-grid l-grid-cols-4 l-grid-desktop-4 l-grid-tablet-2 l-grid-mobile-2"
      >
        <button
          type="button"
          role="button"
          class="quick-action"
          aria-label="AI 创作"
          @click="goToCreationCenter"
        >
          <span class="ti ti-pencil" aria-hidden="true"></span>
          <span>AI 创作</span>
        </button>
        <button
          type="button"
          role="button"
          class="quick-action"
          aria-label="SEO 分析"
          @click="goToSeoAnalyze"
        >
          <span class="ti ti-search" aria-hidden="true"></span>
          <span>SEO 分析</span>
        </button>
        <button
          type="button"
          role="button"
          class="quick-action"
          aria-label="GEO 优化"
          @click="goToGeoDashboard"
        >
          <span class="ti ti-sparkles" aria-hidden="true"></span>
          <span>GEO 优化</span>
        </button>
        <button
          type="button"
          role="button"
          class="quick-action"
          aria-label="AI 监控"
          @click="goToGeoMonitor"
        >
          <span class="ti ti-robot" aria-hidden="true"></span>
          <span>AI 监控</span>
        </button>
      </div>
    </PageCard>

    <!-- 推荐内容与分析：次级内容收进标签，避免首屏纵向堆叠 -->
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
import { ref } from "vue";
import { useRouter } from "vue-router";
import StatCard from "@/components/StatCard.vue";
import PageCard from "@/components/PageCard.vue";
import OverviewTab from "./components/OverviewTab.vue";
import AnalyticsTab from "./components/AnalyticsTab.vue";
import RecommendationPanel from "@/components/RecommendationPanel.vue";
import { ElMessage } from "element-plus";

const router = useRouter();

const activeTab = ref("overview");

function refresh() {
  // 数据源未接入时禁用刷新，显示 tooltip
  ElMessage.info("数据源未接入");
}

// 快捷操作跳转
function goToCreationCenter() {
  router.push("/creation-center");
}

function goToSeoAnalyze() {
  router.push("/seo/analyze");
}

function goToGeoDashboard() {
  router.push("/geo/dashboard");
}

function goToGeoMonitor() {
  router.push("/geo/monitor");
}

function handleTopicClick(topic: { id: string; title?: string }) {
  ElMessage.info(`已选择话题: ${topic.title || topic.id}`);
}
</script>

<style scoped lang="scss">
.dashboard {
  width: 100%;
  min-height: 100%;
  padding: 12px 16px 16px;
  background-color: var(--surface-sunken);
  background-image: none;
}

.dashboard-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 40px;
  margin-bottom: 12px;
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

/* 统计卡片与快捷操作的网格统一交给 l-grid 响应式体系，此处仅做间隙收尾 */
.stats-grid,
.quick-actions {
  margin-bottom: 12px;
}

.quick-action {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px;
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  cursor: pointer;
  font-family: inherit;
  color: inherit;
  transition:
    background-color 0.2s ease,
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.15s ease;

  .ti {
    font-size: 24px;
    color: var(--action-accent);
  }

  span:last-child {
    font-size: 12px;
    color: var(--text-body);
  }

  &:hover {
    background: var(--surface-sunken);
    border-color: var(--action-accent);
    box-shadow: 0 2px 8px var(--color-shadow-light);
    transform: translateY(-1px);

    .ti {
      color: var(--action-accent);
    }
  }

  &:active {
    transform: scale(0.98);
  }

  &:focus-visible {
    outline: 2px solid var(--action-accent);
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
</style>
