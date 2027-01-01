<template>
  <div class="analytics-tab">
    <!-- 顶部操作栏 -->
    <div class="tab-actions">
      <el-radio-group
        :model-value="trendPeriod"
        size="small"
        class="theme-radio-group"
        @change="handlePeriodChange"
      >
        <el-radio-button label="7d">近7天</el-radio-button>
        <el-radio-button label="30d">近30天</el-radio-button>
        <el-radio-button label="90d">近90天</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 核心指标卡片：与「概览」页签读同一份快照 ⇒ 同一时刻不可能出现两套数字 -->
    <div class="stats-grid">
      <div class="analytics-stat-card modern-card">
        <div
          class="trend-badge"
          :class="growth.contentGrowth > 0 ? 'trend-up' : 'trend-down'"
        >
          <el-icon><TrendCharts /></el-icon>
          {{ growth.contentGrowth > 0 ? "+" : ""
          }}{{ growth.contentGrowth || 0 }}%
        </div>
        <div class="card-body">
          <div class="icon-wrapper">
            <div class="stats-icon gradient-primary">
              <el-icon><Document /></el-icon>
            </div>
          </div>
          <h3 class="card-title">总生成内容</h3>
          <div class="stats-value">
            <span class="number">{{ stats.totalGeneratedContent || 0 }}</span>
            <span class="unit">篇</span>
          </div>
          <div class="stats-detail">来源：AI 生成记录总数</div>
        </div>
      </div>

      <div class="analytics-stat-card modern-card">
        <div class="card-body">
          <div class="icon-wrapper">
            <div class="stats-icon gradient-success">
              <el-icon><EditPen /></el-icon>
            </div>
          </div>
          <h3 class="card-title">总字数</h3>
          <div class="stats-value">
            <span class="number">{{
              (stats.totalGeneratedWords || 0).toLocaleString()
            }}</span>
            <span class="unit">字</span>
          </div>
          <div class="stats-detail">
            成功率: {{ (stats.successRate || 0).toFixed(1) }}%
          </div>
        </div>
      </div>

      <div class="analytics-stat-card modern-card">
        <div
          class="trend-badge"
          :class="(growth.publishedGrowth || 0) > 0 ? 'trend-up' : 'trend-down'"
        >
          <el-icon><TrendCharts /></el-icon>
          {{ (growth.publishedGrowth || 0) > 0 ? "+" : ""
          }}{{ growth.publishedGrowth || 0 }}%
        </div>
        <div class="card-body">
          <div class="icon-wrapper">
            <div class="stats-icon gradient-warning">
              <el-icon><Share /></el-icon>
            </div>
          </div>
          <h3 class="card-title">内容发布</h3>
          <div class="stats-value">
            <span class="number">{{ stats.totalPublishedContent || 0 }}</span>
            <span class="unit">次发布</span>
          </div>
          <div class="stats-detail">
            成功率: {{ (stats.publishSuccessRate || 0).toFixed(1) }}%
          </div>
        </div>
      </div>

      <div
        class="analytics-stat-card modern-card"
        data-testid="analytics-status-card"
      >
        <div class="trend-badge" :class="statusBadgeClass">
          <el-icon><CircleCheck /></el-icon>
          {{ statusBadgeText }}
        </div>
        <div class="card-body">
          <div class="icon-wrapper">
            <div
              class="stats-icon gradient-success"
              style="
                background: linear-gradient(135deg, #f6d365 0%, #fda085 100%);
              "
            >
              <el-icon><Setting /></el-icon>
            </div>
          </div>
          <h3 class="card-title">整体成功率</h3>
          <div class="stats-value">
            <span class="number">{{
              (stats.successRate || 0).toFixed(1)
            }}</span>
            <span class="unit">%</span>
          </div>
          <div class="stats-detail" data-testid="analytics-active-platforms">
            活跃: {{ stats.activePlatforms || 0 }} 个平台
          </div>
        </div>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="charts-grid">
      <!-- 发布趋势 -->
      <el-card shadow="hover" class="chart-card wide modern-card">
        <template #header>
          <div class="unified-card-header gradient-info compact">
            <h3 class="header-title">
              <el-icon><TrendCharts /></el-icon>
              发布趋势
            </h3>
          </div>
        </template>
        <div class="chart-container" data-testid="analytics-trend-container">
          <div
            v-if="publishTrendEmpty"
            class="chart-empty-state"
            data-testid="analytics-trend-empty"
          >
            <el-icon><TrendCharts /></el-icon>
            <p>暂无发布趋势数据</p>
            <span
              >近
              {{ periodLabel }}没有内容发布记录，发布后会显示每日发布量</span
            >
          </div>
          <v-chart v-else class="chart" :option="trendOption" autoresize />
        </div>
      </el-card>

      <!-- 平台占比 -->
      <el-card shadow="hover" class="chart-card modern-card">
        <template #header>
          <div class="unified-card-header gradient-success compact">
            <h3 class="header-title">
              <el-icon><PieChart /></el-icon>
              平台占比
            </h3>
          </div>
        </template>
        <div class="chart-container" data-testid="analytics-platform-container">
          <div
            v-if="platformDistribution.length === 0"
            class="chart-empty-state"
            data-testid="analytics-platform-empty"
          >
            <el-icon><PieChart /></el-icon>
            <p>暂无平台占比数据</p>
            <span>还没有任何发布记录，发布后这里会显示各平台占比</span>
          </div>
          <v-chart v-else class="chart" :option="platformOption" autoresize />
        </div>
      </el-card>

      <!-- 内容质量分布 -->
      <el-card shadow="hover" class="chart-card modern-card">
        <template #header>
          <div class="unified-card-header gradient-warning compact">
            <h3 class="header-title">
              <el-icon><Histogram /></el-icon>
              质量分布
            </h3>
          </div>
        </template>
        <div class="chart-container" data-testid="analytics-quality-container">
          <div
            v-if="qualityEmpty"
            class="chart-empty-state"
            data-testid="analytics-quality-empty"
          >
            <el-icon><Histogram /></el-icon>
            <p>暂无质量分布数据</p>
            <span>还没有带质量评分的生成内容</span>
          </div>
          <v-chart v-else class="chart" :option="qualityOption" autoresize />
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
/**
 * AnalyticsTab - 「深入分析」页签
 *
 * W3 口径统一：本组件**不再自己发请求**，全部数据来自 useDashboardData 单例
 * （与「概览」页签同一份快照）。改动前这里自己直连 HTTP 拉取 `/statistics/growth-stats`
 * —— 而后端该接口返回的是硬编码示例（12.5/8.3/15.7 + 2024-01 假日期序列），
 * 并且把「系统状态成功率」「活跃平台数」写死成常量在模板里，与概览卡片的
 * 真实 0.0% / 0 平台直接矛盾。
 */
import { computed } from "vue";
import {
  TrendCharts,
  PieChart,
  Histogram,
  Document,
  EditPen,
  Share,
  Setting,
  CircleCheck,
} from "@element-plus/icons-vue";

// ECharts
import { use, graphic } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { LineChart, PieChart as EPieChart, BarChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
  TitleComponent,
} from "echarts/components";
import VChart from "vue-echarts";
import { useDashboardData } from "../composables/useDashboardData";

use([
  CanvasRenderer,
  LineChart,
  EPieChart,
  BarChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  TitleComponent,
]);

const {
  stats,
  trend,
  trendPeriod,
  platformDistribution,
  qualityDistribution,
  setPeriod,
} = useDashboardData();

/** 平台饼图配色（仅决定颜色，不决定数据） */
const PLATFORM_COLORS = [
  "#ff6b6b",
  "#4ecdc4",
  "#45b7d1",
  "#f093fb",
  "#96ceb4",
  "#fad961",
];

const PERIOD_LABEL = { "7d": "7 天", "30d": "30 天", "90d": "90 天" };

const periodLabel = computed(() => PERIOD_LABEL[trendPeriod.value] || "7 天");

/** 增长率来自同一份快照的 stats（真实 SQL 计算；新账号周新增为 0 ⇒ 显示 0） */
const growth = computed(() => ({
  contentGrowth: stats.contentGrowth || 0,
  publishedGrowth: stats.publishGrowth || 0,
}));

/** 整体成功率的徽章：与数值同源，不再写死「正常」 */
const statusBadgeText = computed(() => {
  const rate = stats.successRate || 0;
  if (rate <= 0) return "无数据";
  return rate >= 95 ? "良好" : rate >= 80 ? "一般" : "偏低";
});

const statusBadgeClass = computed(() => {
  const rate = stats.successRate || 0;
  if (rate <= 0) return "trend-neutral";
  return rate >= 95 ? "trend-up" : "trend-down";
});

/** 空态判定：序列全 0 时不画空图 */
const publishTrendEmpty = computed(
  () => (trend.value?.totals?.publishing || 0) === 0,
);

const qualityEmpty = computed(() => {
  const q = qualityDistribution;
  return (q.high || 0) + (q.medium || 0) + (q.low || 0) === 0;
});

/** 发布趋势图配置：X 轴与曲线同源（同一个 trend.dates / trend.publishing） */
const trendOption = computed(() => {
  const dates = trend.value?.dates || [];
  const publishing = trend.value?.publishing || [];
  const isDark = document.documentElement.classList.contains("dark");
  const textColor = isDark ? "#e2e8f0" : "#333";

  return {
    tooltip: { trigger: "axis" },
    grid: { left: "3%", right: "4%", bottom: "3%", containLabel: true },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: dates.map((date) => {
        const [, month, day] = String(date).split("-");
        return month && day ? `${Number(month)}/${Number(day)}` : String(date);
      }),
      axisLabel: { color: textColor },
    },
    yAxis: {
      type: "value",
      minInterval: 1,
      axisLabel: { color: textColor },
      splitLine: { show: true, lineStyle: { opacity: 0.1 } },
    },
    series: [
      {
        name: "发布量",
        type: "line",
        data: publishing,
        smooth: true,
        showSymbol: false,
        symbolSize: 8,
        lineStyle: { width: 3, color: "#4facfe" },
        areaStyle: {
          opacity: 0.8,
          color: new graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(79, 172, 254, 0.4)" },
            { offset: 1, color: "rgba(79, 172, 254, 0.05)" },
          ]),
        },
        itemStyle: { color: "#4facfe" },
        emphasis: {
          scale: 1.5,
          itemStyle: {
            shadowBlur: 10,
            shadowColor: "rgba(79, 172, 254, 0.5)",
          },
        },
      },
    ],
  };
});

/** 平台占比图：与「平台分布」饼图同一个数组 ⇒ 两处占比必然一致 */
const platformOption = computed(() => {
  const data = platformDistribution.value.map((item, index) => ({
    value: item.value,
    name: item.name,
    itemStyle: {
      color: PLATFORM_COLORS[index % PLATFORM_COLORS.length],
    },
  }));
  const isDark = document.documentElement.classList.contains("dark");
  const textColor = isDark ? "#e2e8f0" : "#333";

  return {
    tooltip: { trigger: "item" },
    legend: { bottom: "0%", textStyle: { color: textColor } },
    series: [
      {
        name: "平台分布",
        type: "pie",
        radius: ["40%", "70%"],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: isDark ? "#1e293b" : "#fff",
          borderWidth: 2,
        },
        label: { show: false, position: "center" },
        emphasis: {
          label: {
            show: true,
            fontSize: 20,
            fontWeight: "bold",
            color: textColor,
          },
        },
        data,
      },
    ],
  };
});

/** 质量分布图：来自 /statistics/content 的 quality 分组计数 */
const qualityOption = computed(() => {
  const q = qualityDistribution;
  const isDark = document.documentElement.classList.contains("dark");
  const textColor = isDark ? "#e2e8f0" : "#333";

  return {
    tooltip: { trigger: "item" },
    xAxis: {
      type: "category",
      data: ["高质量", "中等", "一般"],
      axisLabel: { color: textColor },
    },
    yAxis: {
      type: "value",
      minInterval: 1,
      axisLabel: { color: textColor },
      splitLine: { show: true, lineStyle: { opacity: 0.1 } },
    },
    series: [
      {
        data: [
          {
            value: q.high || 0,
            itemStyle: {
              color: "#10b981",
              borderRadius: [4, 4, 0, 0],
            },
          },
          {
            value: q.medium || 0,
            itemStyle: {
              color: "#f59e0b",
              borderRadius: [4, 4, 0, 0],
            },
          },
          {
            value: q.low || 0,
            itemStyle: {
              color: "#ef4444",
              borderRadius: [4, 4, 0, 0],
            },
          },
        ],
        type: "bar",
        barWidth: "40%",
        showBackground: true,
        backgroundStyle: { color: "rgba(180, 180, 180, 0.1)" },
      },
    ],
  };
});

/** 周期切换：与「概览」共用同一个 trendPeriod（改一处，两处同步） */
const handlePeriodChange = (period) => {
  setPeriod(period);
};
</script>

<style lang="scss" scoped>
.analytics-tab {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* A-G1：整体入场动画只在首次加载播（原来每次进「深入分析」都 0.6s 淡入发白）。
   无入场时元素保持静态完全可见（keyframes 自带 opacity 1 收尾，不设 base opacity:0）。 */
html:not(.page-intro-played) .analytics-tab {
  animation: slideInFade 0.6s ease-out;
}

@keyframes slideInFade {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.tab-actions {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 4px;
}

/* Theme radio group styling */
.theme-radio-group {
  :deep(.el-radio-button__inner) {
    border-radius: 8px;
    margin: 0 4px;
    border: 1px solid var(--el-border-color);
    box-shadow: none !important;
    background: var(--el-bg-color);
    transition: all 0.3s;

    &:hover {
      color: var(--el-color-primary);
    }
  }

  :deep(.el-radio-button:first-child .el-radio-button__inner),
  :deep(.el-radio-button:last-child .el-radio-button__inner) {
    border-radius: 8px;
  }

  :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
    background: var(--el-color-primary);
    border-color: var(--el-color-primary);
    color: white;
    box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3) !important;
  }
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(220px, 280px));
  gap: var(--spacing-card-gap, 16px);
  justify-content: start;
}

/* === 新版高级指标卡片样式 === */
.analytics-stat-card {
  padding: 20px;
  border-radius: 16px;
  height: 100%;
  min-height: 180px;
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
  cursor: default;
  backdrop-filter: blur(10px);
  background: var(--stats-card-bg, rgba(255, 255, 255, 0.8));
  border: 1px solid var(--stats-card-border, rgba(229, 231, 235, 0.6));
  box-shadow:
    0 4px 6px -1px rgba(0, 0, 0, 0.05),
    0 2px 4px -1px rgba(0, 0, 0, 0.03);
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);

  &:hover {
    transform: translateY(-5px);
    background: var(--stats-card-bg-hover, rgba(255, 255, 255, 0.95));
    box-shadow:
      0 20px 25px -5px rgba(0, 0, 0, 0.1),
      0 10px 10px -5px rgba(0, 0, 0, 0.04);
    border-color: var(--stats-card-border-hover, rgba(79, 70, 229, 0.3));

    &::before {
      opacity: 0.8;
      height: 6px;
    }
  }

  &::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: var(--card-gradient, linear-gradient(135deg, #4facfe, #00f2fe));
    transition: all 0.3s ease;
    z-index: 1;
  }

  &:nth-child(2)::before {
    background: var(
      --card-gradient,
      linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)
    );
  }

  &:nth-child(3)::before {
    background: var(
      --card-gradient,
      linear-gradient(135deg, #fad961 0%, #f76b1c 100%)
    );
  }

  .trend-badge {
    position: absolute;
    right: 16px;
    top: 16px;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    padding: 4px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
    z-index: 10;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);

    &.trend-up {
      background: #d1fae5;
      color: #047857;
      .dark & {
        background: rgba(6, 95, 70, 0.5);
        color: #34d399;
      }
    }
    &.trend-down {
      background: #fee2e2;
      color: #b91c1c;
      .dark & {
        background: rgba(153, 27, 27, 0.5);
        color: #f87171;
      }
    }
    &.trend-neutral {
      background: #f3f4f6;
      color: #4b5563;
      .dark & {
        background: rgba(55, 65, 81, 0.5);
        color: #9ca3af;
      }
    }
  }

  .card-body {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex: 1;
    text-align: center;
    padding: 8px;
    z-index: 2;
  }

  .icon-wrapper {
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 16px;
  }

  .stats-icon {
    width: 52px;
    height: 52px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-size: 24px;
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
    transition: transform 0.3s;

    .analytics-stat-card:hover & {
      transform: scale(1.1) rotate(5deg);
    }

    &.gradient-primary {
      background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    }
    &.gradient-success {
      background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
    }
    &.gradient-warning {
      background: linear-gradient(135deg, #fad961 0%, #f76b1c 100%);
    }
  }

  .card-title {
    margin: 0 0 8px 0;
    font-size: 15px;
    font-weight: 600;
    color: #4b5563;
    .dark & {
      color: #cbd5e1;
    }
  }

  .stats-value {
    display: flex;
    align-items: baseline;
    gap: 4px;
    margin-bottom: 12px;

    .number {
      font-size: 36px;
      font-weight: 800;
      line-height: 1;
      letter-spacing: -1px;
      color: #111827;
      .dark & {
        color: #f8fafc;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
      }
    }

    .unit {
      font-size: 13px;
      font-weight: 500;
      color: #9ca3af;
      .dark & {
        color: #94a3b8;
      }
    }
  }

  .stats-detail {
    font-size: 13px;
    font-weight: 500;
    padding-top: 12px;
    width: 100%;
    color: #6b7280;
    border-top: 1px solid rgba(0, 0, 0, 0.04);
    .dark & {
      color: #94a3b8;
      border-top-color: rgba(255, 255, 255, 0.06);
    }
  }

  /* 深色模式属性 */
  .dark & {
    --stats-card-bg: rgba(30, 41, 59, 0.7);
    --stats-card-bg-hover: rgba(30, 41, 59, 0.9);
    --stats-card-border: rgba(71, 85, 105, 0.4);
    --stats-card-border-hover: rgba(96, 165, 250, 0.4);
  }
}

.charts-grid {
  display: grid;
  grid-template-columns: 2fr 1fr 1fr;
  gap: 20px;

  .chart-card {
    border-radius: 16px;
    overflow: visible;
    backdrop-filter: blur(10px);
    transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
    background: rgba(255, 255, 255, 0.8);
    border: 1px solid rgba(229, 231, 235, 0.6);
    box-shadow:
      0 4px 6px -1px rgba(0, 0, 0, 0.05),
      0 2px 4px -1px rgba(0, 0, 0, 0.03);

    &.wide {
      grid-column: 1 / 2;
    }

    &:hover {
      transform: translateY(-2px);
      background: rgba(255, 255, 255, 0.95);
      box-shadow:
        0 20px 25px -5px rgba(0, 0, 0, 0.1),
        0 10px 10px -5px rgba(0, 0, 0, 0.04);
      border-color: rgba(79, 70, 229, 0.3);
    }

    .dark & {
      background: rgba(30, 41, 59, 0.7);
      border-color: rgba(71, 85, 105, 0.4);
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);

      &:hover {
        background: rgba(30, 41, 59, 0.9);
        border-color: rgba(96, 165, 250, 0.4);
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);
      }
    }

    :deep(.el-card__header) {
      padding: 0;
      border-bottom: none;
    }

    :deep(.el-card__body) {
      padding: 0;
      background: transparent;
    }
  }
}

.chart-container {
  height: 400px;
  width: 100%;
  padding: 16px;
  box-sizing: border-box;
  overflow: visible;
}

.chart {
  height: 100%;
  width: 100%;
}

/* 空态：无真实数据时不画空图，给一句明确说明 */
.chart-empty-state {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  text-align: center;
  padding: 24px;
  color: var(--text-secondary);

  .el-icon {
    font-size: 36px;
    opacity: 0.45;
  }

  p {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: var(--text-primary);
  }

  span {
    font-size: 12px;
    line-height: 1.5;
    color: var(--text-muted, var(--text-secondary));
    max-width: 320px;
  }
}

/* 适配移动端 */
@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(220px, 280px));
  }
  .charts-grid {
    grid-template-columns: 1fr 1fr;
    .wide {
      grid-column: 1 / -1;
    }
  }
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
  .charts-grid {
    grid-template-columns: 1fr;
  }
}
</style>
