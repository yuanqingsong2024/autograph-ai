<template>
  <div class="seo-dashboard page-background">
    <div class="page-track page-track--wide">
      <div class="dashboard-container">
        <div class="main-content-area">
          <!-- 页面头部 -->
          <PageHeader
            title="SEO 仪表盘"
            subtitle="全面的 SEO 表现分析、竞品对比和优化建议"
            :icon="TrendCharts"
            :stats="headerStats"
            :compact="true"
          />

          <!-- 概览统计卡片 -->
          <div class="overview-section">
            <div class="stats-grid">
              <!-- 总内容数 -->
              <el-card class="stat-card" shadow="hover">
                <div class="stat-content">
                  <div class="stat-icon content-icon">
                    <el-icon><Document /></el-icon>
                  </div>
                  <div class="stat-info">
                    <span class="stat-value">{{ overview.total_content }}</span>
                    <span class="stat-label">总内容数</span>
                  </div>
                </div>
              </el-card>

              <!-- 平均 SEO 评分 -->
              <el-card class="stat-card" shadow="hover">
                <div class="stat-content">
                  <div
                    class="stat-icon score-icon"
                    :class="getScoreClass(overview.avg_seo_score)"
                  >
                    <el-icon><TrendCharts /></el-icon>
                  </div>
                  <div class="stat-info">
                    <span class="stat-value">{{
                      overview.avg_seo_score.toFixed(1)
                    }}</span>
                    <span class="stat-label">平均评分</span>
                  </div>
                </div>
              </el-card>

              <!-- 高质量内容 -->
              <el-card class="stat-card" shadow="hover">
                <div class="stat-content">
                  <div class="stat-icon high-icon">
                    <el-icon><CircleCheck /></el-icon>
                  </div>
                  <div class="stat-info">
                    <span class="stat-value">{{
                      overview.high_quality_count
                    }}</span>
                    <span class="stat-label">高质量 (80+)</span>
                  </div>
                </div>
              </el-card>

              <!-- 待优化内容 -->
              <el-card class="stat-card" shadow="hover">
                <div class="stat-content">
                  <div class="stat-icon low-icon">
                    <el-icon><Warning /></el-icon>
                  </div>
                  <div class="stat-info">
                    <span class="stat-value">{{
                      overview.low_quality_count
                    }}</span>
                    <span class="stat-label">待优化 (&lt;60)</span>
                  </div>
                </div>
              </el-card>
            </div>
          </div>

          <!-- 主要内容区域 -->
          <div class="main-grid">
            <!-- 左侧：趋势和分布 -->
            <div class="left-section">
              <!-- SEO 评分趋势 -->
              <el-card class="trend-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span>SEO 评分趋势</span>
                    <el-radio-group v-model="trendPeriod" size="small">
                      <el-radio-button value="7d">近7天</el-radio-button>
                      <el-radio-button value="30d">近30天</el-radio-button>
                    </el-radio-group>
                  </div>
                </template>
                <div class="trend-chart">
                  <!-- B-S7：用真实 ECharts 折线图替换开发占位文案 -->
                  <SeoTrendChart :trend="trend" :period="trendPeriod" />
                </div>
              </el-card>

              <!-- 评分分布 -->
              <el-card class="distribution-card" shadow="hover">
                <template #header>
                  <span>评分分布</span>
                </template>
                <div class="distribution-bars">
                  <!-- B-G2：评分分布空态给中文说明，避免「空白卡片」 -->
                  <el-empty
                    v-if="!distribution.length"
                    description="暂无评分分布数据"
                    :image-size="60"
                  />
                  <template v-else>
                    <div
                      v-for="item in distribution"
                      :key="item.range"
                      class="distribution-item"
                    >
                      <span class="range-label">{{ item.range }}</span>
                      <el-progress
                        :percentage="item.percentage"
                        :stroke-width="12"
                        :show-text="false"
                      />
                      <span class="range-count">{{ item.count }}篇</span>
                    </div>
                  </template>
                </div>
              </el-card>
            </div>

            <!-- 右侧：告警和竞品 -->
            <div class="right-section">
              <!-- SEO 告警 -->
              <el-card class="alerts-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span>待处理事项</span>
                    <el-badge :value="alerts.length" type="warning">
                      <el-icon><Bell /></el-icon>
                    </el-badge>
                  </div>
                </template>
                <div v-if="alerts.length" class="alerts-list">
                  <div
                    v-for="alert in alerts"
                    :key="alert.id"
                    class="alert-item"
                    :class="`alert-${alert.severity}`"
                  >
                    <el-icon class="alert-icon">
                      <Warning v-if="alert.severity === 'high'" />
                      <InfoFilled v-else />
                    </el-icon>
                    <div class="alert-content">
                      <span class="alert-message">{{ alert.message }}</span>
                      <span v-if="alert.content_title" class="alert-source">
                        来源: {{ alert.content_title }}
                      </span>
                    </div>
                    <el-tag
                      :type="getAlertTagType(alert.severity)"
                      size="small"
                    >
                      {{ getAlertLabel(alert.type) }}
                    </el-tag>
                  </div>
                </div>
                <el-empty v-else description="暂无告警" :image-size="60" />
              </el-card>

              <!-- 竞品概览 -->
              <el-card class="competitors-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span>竞品分析</span>
                    <el-button size="small" text @click="goToCompetitors">
                      查看全部
                      <el-icon><ArrowRight /></el-icon>
                    </el-button>
                  </div>
                </template>
                <div class="competitor-overview">
                  <div class="competitor-stats">
                    <div class="competitor-stat">
                      <span class="stat-value">{{
                        competitorOverview.total_competitors
                      }}</span>
                      <span class="stat-label">竞品总数</span>
                    </div>
                    <div class="competitor-stat">
                      <span class="stat-value">{{
                        competitorOverview.analyzed_this_week
                      }}</span>
                      <span class="stat-label">本周分析</span>
                    </div>
                    <div class="competitor-stat">
                      <span class="stat-value">{{
                        competitorOverview.avg_domain_authority.toFixed(1)
                      }}</span>
                      <span class="stat-label">平均 DA</span>
                    </div>
                  </div>
                  <div
                    v-if="competitorOverview.top_competitor"
                    class="top-competitor"
                  >
                    <span class="top-label">最强竞品</span>
                    <div class="top-info">
                      <span class="top-name">{{
                        competitorOverview.top_competitor.name
                      }}</span>
                      <span class="top-da"
                        >DA
                        {{
                          competitorOverview.top_competitor.domain_authority
                        }}</span
                      >
                    </div>
                  </div>
                </div>
              </el-card>

              <!-- 热门关键词 -->
              <el-card class="keywords-card" shadow="hover">
                <template #header>
                  <div class="card-header">
                    <span>热门关键词</span>
                    <el-button size="small" text @click="goToKeywords">
                      关键词研究
                      <el-icon><ArrowRight /></el-icon>
                    </el-button>
                  </div>
                </template>
                <div class="keywords-list">
                  <!-- B-G2：热门关键词空态给中文说明，避免「空白卡片」 -->
                  <el-empty
                    v-if="!topKeywords.length"
                    description="暂无热门关键词"
                    :image-size="60"
                  />
                  <template v-else>
                    <div
                      v-for="(kw, index) in topKeywords"
                      :key="index"
                      class="keyword-item"
                    >
                      <span class="keyword-rank">{{ index + 1 }}</span>
                      <span class="keyword-text">{{ kw.keyword }}</span>
                      <div class="keyword-meta">
                        <el-tag size="small" type="info"
                          >{{ kw.count }} 篇</el-tag
                        >
                        <span class="keyword-score">{{
                          kw.avg_score.toFixed(1)
                        }}</span>
                      </div>
                    </div>
                  </template>
                </div>
              </el-card>
            </div>
          </div>
        </div>

        <!-- 系统监控 -->
        <div class="system-monitor-section">
          <SystemMonitor />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from "vue";
import { useRouter } from "vue-router";
import {
  TrendCharts,
  Document,
  CircleCheck,
  Warning,
  Bell,
  InfoFilled,
  ArrowRight,
} from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import SystemMonitor from "@/components/SystemMonitor.vue";
import SeoTrendChart from "./components/SeoTrendChart.vue";
import { seoDashboard } from "@/api/modules/seo";

const router = useRouter();

// 数据状态
const loading = ref(true);
// B-S7：trendPeriod 显式限定为 SeoTrendChart 的 period 联合类型，避免模板里 as 断言
const trendPeriod = ref<"7d" | "30d">("7d");

// SEO 概览数据
const overview = reactive({
  total_content: 0,
  avg_seo_score: 0,
  high_quality_count: 0,
  medium_quality_count: 0,
  low_quality_count: 0,
  improved_this_week: 0,
  declined_this_week: 0,
});

const trend = ref<any[]>([]);
const topKeywords = ref<any[]>([]);
const distribution = ref<any[]>([]);
const alerts = ref<any[]>([]);
const competitorOverview = reactive({
  total_competitors: 0,
  analyzed_this_week: 0,
  avg_domain_authority: 0,
  top_competitor: null as any,
});

// 头部统计
const headerStats = computed(() => [
  { value: overview.total_content, label: "总内容", type: "primary" },
  {
    value: overview.avg_seo_score.toFixed(1),
    label: "平均评分",
    type: "success",
  },
  {
    value: competitorOverview.total_competitors,
    label: "竞品数",
    type: "warning",
  },
]);

// 方法
function getScoreClass(score: number): string {
  if (score >= 80) return "score-excellent";
  if (score >= 60) return "score-good";
  return "score-poor";
}

function getAlertTagType(severity: string): string {
  const types: Record<string, string> = {
    high: "danger",
    medium: "warning",
    low: "info",
  };
  return types[severity] || "info";
}

function getAlertLabel(type: string): string {
  const labels: Record<string, string> = {
    score_low: "低分",
    no_keywords: "缺关键词",
    keyword_stuffed: "关键词堆砌",
    duplicate: "内容重复",
  };
  return labels[type] || type;
}

function goToCompetitors() {
  router.push("/seo/competitors");
}

function goToKeywords() {
  router.push("/seo/keywords");
}

// 加载数据
async function loadData() {
  loading.value = true;
  try {
    // B-G2 根因：原实现用 Promise.all，四个接口里**任何一个**失败（例如
    // competitor-overview 500）都会让整个 try 走 catch，于是「评分分布」「热门关键词」
    // 明明有数据也保持空态 —— 走查看到的「有数据时不展示」正是这个连带失败。
    // 改 allSettled：每张卡片只依赖自己那个接口，互不拖累。
    const [overviewRes, alertsRes, competitorRes, distributionRes] =
      await Promise.allSettled([
        seoDashboard.getOverview(),
        seoDashboard.getAlerts(5),
        seoDashboard.getCompetitorOverview(),
        seoDashboard.getScoreDistribution(),
      ]);

    const unwrap = (settled: PromiseSettledResult<any>) =>
      settled.status === "fulfilled" ? settled.value : null;

    const ov = unwrap(overviewRes);
    if (ov?.success || ov?.code === 200) {
      Object.assign(overview, ov.data?.overview || ov.data || {});
      trend.value = ov.data?.trend || [];
      topKeywords.value = ov.data?.top_keywords || [];
    }

    const al = unwrap(alertsRes);
    if (al?.success || al?.code === 200) {
      alerts.value = al.data?.alerts || [];
    }

    const comp = unwrap(competitorRes);
    if (comp?.success || comp?.code === 200) {
      Object.assign(competitorOverview, comp.data || {});
    }

    const dist = unwrap(distributionRes);
    if (dist?.success || dist?.code === 200) {
      distribution.value = dist.data?.distribution || [];
    }
  } catch (error) {
    console.error("加载 SEO 仪表盘数据失败:", error);
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  loadData();
});
</script>

<style scoped lang="scss">
.seo-dashboard {
  min-height: 100vh;
  padding: var(--page-padding, 12px);
}

/* B-M1：横幅副标题改深色字（浅色卡片底上的 muted 灰几乎看不清） */
.seo-dashboard :deep(.header-subtitle),
.seo-dashboard :deep(.header-subtitle-compact) {
  color: #1f2937;
  opacity: 1;
}

.dashboard-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
}

.main-content-area {
  max-width: none;
  margin-left: 0;
  margin-right: 0;
  padding-left: 0;
  padding-right: 0;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: var(--page-gap, 12px);
}

/* 概览统计 */
.overview-section {
  margin-bottom: 8px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.stat-card {
  position: relative;
  overflow: hidden;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  background: var(--el-bg-color);
  box-shadow:
    0 1px 2px rgba(60, 64, 67, 0.08),
    0 2px 6px rgba(60, 64, 67, 0.06);
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;

  &:hover {
    transform: translateY(-2px);
    box-shadow:
      0 2px 5px rgba(60, 64, 67, 0.12),
      0 6px 12px rgba(60, 64, 67, 0.1);
  }

  :deep(.el-card__body) {
    display: flex;
    align-items: stretch;
    box-sizing: border-box;
    min-height: 104px;
    padding: 14px 16px;
  }
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  min-width: 0;
}

.stat-icon {
  display: flex;
  flex: 0 0 40px;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: #e8f0fe;

  .el-icon {
    font-size: 22px;
    color: #1a73e8;
  }

  &.content-icon {
    background: #e8f0fe;

    .el-icon {
      color: var(--el-color-primary);
    }
  }

  &.score-icon.score-excellent,
  &.high-icon {
    background: #e6f4ea;

    .el-icon {
      color: var(--color-success);
    }
  }

  &.score-icon.score-good {
    background: #fef7e0;

    .el-icon {
      color: var(--color-warning);
    }
  }

  &.score-icon.score-poor,
  &.low-icon {
    background: #fce8e6;

    .el-icon {
      color: var(--color-danger);
    }
  }
}

.stat-info {
  display: flex;
  min-width: 0;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 4px;
}

.stat-value {
  color: var(--el-text-color-primary);
  font-size: 30px;
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -0.02em;
}

.stat-label {
  overflow: visible;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.3;
  white-space: normal;
}

/* 主要网格 */
.main-grid {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 16px;
}

.left-section,
.right-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 趋势图表 */
.trend-card {
  border-radius: var(--radius-sm, 10px);
}

.chart-placeholder {
  height: 200px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);

  .chart-icon {
    font-size: 48px;
    color: var(--el-text-color-placeholder);
    margin-bottom: 8px;
  }

  .chart-hint {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

/* 评分分布 */
.distribution-card {
  border-radius: var(--radius-sm, 10px);
}

.distribution-item {
  display: grid;
  grid-template-columns: 60px 1fr 60px;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;

  &:last-child {
    margin-bottom: 0;
  }
}

.range-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.range-count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-align: right;
}

/* 告警 */
.alerts-card {
  border-radius: var(--radius-sm, 10px);
}

.alerts-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.alert-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  border-radius: var(--radius-sm, 8px);

  &.alert-high {
    background: var(--el-color-danger-light-9);
  }

  &.alert-medium {
    background: var(--el-color-warning-light-9);
  }

  &.alert-low {
    background: var(--el-fill-color-light);
  }
}

.alert-icon {
  font-size: 18px;
  margin-top: 2px;

  .alert-high & {
    color: var(--el-color-danger);
  }
  .alert-medium & {
    color: var(--el-color-warning);
  }
  .alert-low & {
    color: var(--el-color-info);
  }
}

.alert-content {
  flex: 1;
}

.alert-message {
  display: block;
  font-size: 13px;
  color: var(--el-text-color-primary);
}

.alert-source {
  display: block;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
}

/* 竞品 */
.competitors-card {
  border-radius: var(--radius-sm, 10px);
}

.competitor-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.competitor-stat {
  text-align: center;
}

.top-competitor {
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.top-label {
  display: block;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}

.top-name {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.top-da {
  display: block;
  font-size: 12px;
  color: var(--el-color-primary);
}

/* 关键词 */
.keywords-card {
  border-radius: var(--radius-sm, 10px);
}

.keywords-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.keyword-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
}

.keyword-rank {
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-color-primary);
  color: var(--el-color-white);
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
}

.keyword-text {
  flex: 1;
  font-size: 13px;
  color: var(--el-text-color-primary);
}

.keyword-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.keyword-score {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-color-success);
}

/* 响应式 */
@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .main-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
