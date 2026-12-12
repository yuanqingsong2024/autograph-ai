<template>
  <div class="dashboard page-background">
    <div class="page-track">
    <div class="dashboard-toolbar">
      <div class="dashboard-toolbar-copy">
        <h1>增长工作台</h1>
        <p>内容创作与 GEO 增长中心</p>
      </div>
      <div class="dashboard-toolbar-actions">
        <el-select v-model="timeRange" size="small" style="width: 100px" @change="handleTimeRangeChange">
          <el-option
            v-for="opt in timeRangeOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </el-select>
        <el-tooltip content="指标说明">
          <el-button size="small" circle @click="showMetricHelp = true">
            <el-icon><QuestionFilled /></el-icon>
          </el-button>
        </el-tooltip>
      </div>
    </div>

    <!-- 试用引导（新用户首次访问） -->
    <PageCard v-if="showOnboarding" class="onboarding-card" title="🚀 快速开始">
      <div class="onboarding-content">
        <p class="onboarding-desc">选择你的第一个任务，15 分钟内完成一次有价值的分析</p>
        <div class="onboarding-options">
          <div class="onboarding-option" @click="startCitabilityScore">
            <div class="option-icon">
              <el-icon><Aim /></el-icon>
            </div>
            <div class="option-content">
              <h4>测一篇可引用性</h4>
              <p>评估内容被 AI 引用摘句的潜力</p>
            </div>
            <el-icon class="option-arrow"><ArrowRight /></el-icon>
          </div>
          <div class="onboarding-divider">
            <span>或</span>
          </div>
          <div class="onboarding-option" @click="startWebsiteAudit">
            <div class="option-icon warning">
              <el-icon><Search /></el-icon>
            </div>
            <div class="option-content">
              <h4>审计我的网站</h4>
              <p>发现 SEO 问题并获得修复优先级</p>
            </div>
            <el-icon class="option-arrow"><ArrowRight /></el-icon>
          </div>
        </div>
        <div class="onboarding-example">
          <el-tag size="small" effect="plain" @click="tryWithExample">试用示例</el-tag>
          <span>或粘贴你自己的 URL 开始</span>
        </div>
      </div>
    </PageCard>

    <!-- 快捷操作：作为首页唯一任务入口 -->
    <PageCard class="quick-actions-card" title="快捷操作">
      <template #actions>
        <el-button type="primary" size="small" @click="handleRefresh" :loading="loading">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
        <!-- A-G3：刷新按钮置灰（loading 态）时必须**旁边**有可见原因，⛔ 不只靠 tooltip -->
        <span v-if="loading" class="refresh-reason" role="status">正在刷新数据…</span>
        <el-button type="primary" size="small" @click="goToCreationCenter">
          <el-icon><EditPen /></el-icon>
          开始创作
        </el-button>
      </template>
      <div class="quick-actions l-grid l-grid-gap-2 l-grid-cols-4 l-grid-desktop-4 l-grid-tablet-2 l-grid-mobile-2 compact-actions" data-testid="quick-actions">
        <!-- 关键词研究 -->
        <button type="button" role="button" class="quick-action" data-action="keyword-research" aria-label="关键词研究" @click="router.push('/seo/keywords')">
          <el-icon class="quick-action-icon"><Key /></el-icon>
          <span class="quick-action-title">关键词研究</span>
          <span class="quick-action-desc">发现增长机会</span>
        </button>
        <!-- AI 内容创作 -->
        <button type="button" role="button" class="quick-action" data-action="ai-content-creation" aria-label="AI 内容创作" @click="goToCreationCenter">
          <el-icon class="quick-action-icon"><EditPen /></el-icon>
          <span class="quick-action-title">AI 内容创作</span>
          <span class="quick-action-desc">批量生成内容</span>
        </button>
        <!-- GEO 优化评分 -->
        <button type="button" role="button" class="quick-action" data-action="geo-optimization" aria-label="GEO 优化评分" @click="router.push('/geo/dashboard')">
          <el-icon class="quick-action-icon"><TrendCharts /></el-icon>
          <span class="quick-action-title">GEO 评分</span>
          <span class="quick-action-desc">分析可见性</span>
        </button>
        <!-- 发布与追踪 -->
        <button type="button" role="button" class="quick-action" data-action="publish-tracking" aria-label="发布与追踪" @click="router.push('/workspace')">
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

    <!-- 指标说明对话框 -->
    <el-dialog v-model="showMetricHelp" title="指标说明" width="500px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="待发布内容">
          排队等待发布的内容数量，包括草稿和待审核内容
        </el-descriptions-item>
        <el-descriptions-item label="SEO 机会">
          系统发现的 SEO 优化建议数量，按优先级排列
        </el-descriptions-item>
        <el-descriptions-item label="GEO 可见性">
          内容在生成式搜索引擎中的可见性评分（0-100）
        </el-descriptions-item>
        <el-descriptions-item label="快捷操作">
          一键直达常用功能，减少页面跳转
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button type="primary" @click="showMetricHelp = false">知道了</el-button>
      </template>
    </el-dialog>

    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  Key,
  TrendCharts,
  EditPen,
  Promotion,
  Refresh,
  Aim,
  Search,
  ArrowRight,
  QuestionFilled,
} from "@element-plus/icons-vue";
import PageCard from "@/components/PageCard.vue";
import OverviewTab from "./components/OverviewTab.vue";
import AnalyticsTab from "./components/AnalyticsTab.vue";
import RecommendationPanel from "@/components/RecommendationPanel.vue";
import { useDashboardData } from "./composables/useDashboardData";
import api from "@/api";
import type { DashboardSummary } from "@/api/modules/dashboard";

const router = useRouter();

const activeTab = ref("overview");
const loading = ref(false);
const summary = ref<DashboardSummary | null>(null);
const showOnboarding = ref(true); // 默认显示引导，后续可对接用户状态

// 数据缓存
const CACHE_KEY = 'dashboard_summary_cache';
const CACHE_TTL = 5 * 60 * 1000; // 5 分钟缓存
interface CacheEntry {
  data: DashboardSummary;
  timestamp: number;
}

function getCachedData(): DashboardSummary | null {
  try {
    const cached = localStorage.getItem(CACHE_KEY);
    if (!cached) return null;
    const entry: CacheEntry = JSON.parse(cached);
    if (Date.now() - entry.timestamp < CACHE_TTL) {
      return entry.data;
    }
    return null;
  } catch {
    return null;
  }
}

function setCachedData(data: DashboardSummary) {
  try {
    const entry: CacheEntry = { data, timestamp: Date.now() };
    localStorage.setItem(CACHE_KEY, JSON.stringify(entry));
  } catch {
    // 忽略存储错误
  }
}

// 时间范围选择
/* A-G3：页眉口径必须与下方数据默认口径一致。
   改前：页眉 `timeRange` 默认 `'30d'`，而趋势/深入分析用的 `useDashboardData.trendPeriod`
   默认 `'7d'` ⇒ 页眉写「近 30 天」、下面趋势写「近 7 天」，同一屏两套口径。
   现在页眉选择器**直接读写** `useDashboardData.trendPeriod`（同一个 ref，不是两份状态同步），
   ⇒ 结构上不可能再出现两套口径；默认值也就等于趋势默认的「近 7 天」。 */
const timeRangeOptions = [
  { label: '近 7 天', value: '7d' },
  { label: '近 30 天', value: '30d' },
  { label: '近 90 天', value: '90d' },
];

// 与页眉同源的趋势周期（概览趋势图 / 深入分析都读它）
const { trendPeriod, setPeriod: setTrendPeriod } = useDashboardData();

const timeRange = computed<'7d' | '30d' | '90d'>({
  get: () => (trendPeriod.value as '7d' | '30d' | '90d'),
  set: (value) => setTrendPeriod(value),
});

function handleTimeRangeChange() {
  // timeRange 的 setter 已经把口径写进同一份 trendPeriod，这里只需重拉页眉汇总
  // 清空缓存并重新获取
  localStorage.removeItem(CACHE_KEY);
  fetchSummary(true);
  ElMessage.success('正在加载新时间范围数据...');
}

// 指标说明弹窗
const showMetricHelp = ref(false);

// 示例 URL
const EXAMPLE_URL = 'https://example.com';

// 试用引导方法
function startCitabilityScore() {
  router.push('/geo/citability');
}

function startWebsiteAudit() {
  router.push('/seo/website-audit');
}

function tryWithExample() {
  // 跳转到 Citability 页面并预填示例 URL
  router.push({
    path: '/geo/citability',
    query: { url: EXAMPLE_URL }
  });
}

// 获取 Dashboard 数据
async function fetchSummary(forceRefresh = false) {
  // 非强制刷新时，先尝试缓存
  if (!forceRefresh) {
    const cached = getCachedData();
    if (cached) {
      summary.value = cached;
      return;
    }
  }

  loading.value = true;
  try {
    const res = await api.dashboard.getSummary({ force_refresh: forceRefresh });
    if (res.data?.data) {
      summary.value = res.data.data;
      setCachedData(res.data.data);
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
  max-width: 100%;
  min-width: 0;
  align-self: stretch;
  min-height: 100%;
  padding: 0;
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
  max-width: none;
  margin: 0;
  justify-content: stretch;
}

.dashboard-content {
  /* width owned by outer .page-track */
  width: 100%;
  margin: 0;
  padding: 0;
  box-sizing: border-box;
  overflow: hidden;
}

.dashboard-toolbar {
  justify-content: flex-start;
  text-align: left;
  margin-bottom: 20px;
  position: relative;
  z-index: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.dashboard-toolbar-copy {
  min-width: 0;
}

.dashboard-toolbar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* A-G3：刷新按钮置灰时的可见原因（⛔ 不只靠 tooltip） */
.refresh-reason {
  font-size: 12px;
  line-height: 1.2;
  color: var(--dashboard-text-secondary);
  white-space: nowrap;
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
    justify-content: flex-start;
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
  align-items: flex-start;
  text-align: left;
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
  color: var(--text-secondary);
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
    color: var(--text-secondary);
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
  padding: 0 !important;
  background: var(--dashboard-bg) !important;
  box-sizing: border-box;
}

.dashboard-content,
.dashboard .dashboard-content,
.dashboard .quick-actions-card,
.dashboard .dashboard-tabs {
  /* Do not re-assert 1180 — .page-track is the single width source */
  width: 100%;
  max-width: none;
  min-width: 0;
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
  color: var(--text-secondary) !important;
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
    padding: 0 !important;
  }
}

/* 试用引导样式 */
.onboarding-card {
  margin-bottom: 16px;
}

.onboarding-content {
  padding: 8px 0;
}

.onboarding-desc {
  margin: 0 0 20px 0;
  font-size: 14px;
  color: var(--text-secondary);
}

.onboarding-options {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.onboarding-option {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 20px;
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    border-color: var(--action-primary);
    background: var(--surface-sunken);
    transform: translateY(-2px);
    box-shadow: 0 4px 12px color-mix(in srgb, var(--action-primary) 15%, transparent);
  }

  .option-icon {
    width: 48px;
    height: 48px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, var(--action-primary), var(--action-primary-active));
    border-radius: 12px;
    color: var(--el-color-white);
    font-size: 24px;

    &.warning {
      background: linear-gradient(135deg, var(--color-warning), var(--color-warning-dark));
    }
  }

  .option-content {
    flex: 1;

    h4 {
      margin: 0 0 4px 0;
      font-size: 16px;
      font-weight: 600;
      color: var(--text-primary);
    }

    p {
      margin: 0;
      font-size: 13px;
      color: var(--text-secondary);
    }
  }

  .option-arrow {
    font-size: 20px;
    color: var(--text-muted);
  }
}

.onboarding-divider {
  display: flex;
  align-items: center;
  gap: 16px;
  color: var(--text-muted);
  font-size: 13px;

  &::before,
  &::after {
    content: '';
    flex: 1;
    height: 1px;
    background: var(--border-subtle);
  }
}

.onboarding-example {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 16px;
  font-size: 13px;
  color: var(--text-muted);

  .el-tag {
    cursor: pointer;
  }
}
</style>
