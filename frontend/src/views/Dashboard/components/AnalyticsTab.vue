<template>
  <div class="analytics-tab">
    <!-- 顶部操作栏 -->
    <div class="tab-actions">
      <el-radio-group
        v-model="period"
        size="small"
        class="theme-radio-group"
        @change="fetchData"
      >
        <el-radio-button label="7d">近7天</el-radio-button>
        <el-radio-button label="30d">近30天</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 核心指标卡片 -->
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
            <span class="number">{{ stats.basic?.total_content || 0 }}</span>
            <span class="unit">篇</span>
          </div>
          <div class="stats-detail">较上周趋势分析</div>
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
              (stats.basic?.total_words || 0).toLocaleString()
            }}</span>
            <span class="unit">字</span>
          </div>
          <div class="stats-detail">
            平均每篇 {{ stats.basic?.avg_words || 0 }} 字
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
            <span class="number">{{ stats.basic?.published_count || 0 }}</span>
            <span class="unit">次发布</span>
          </div>
          <div class="stats-detail">
            成功率:
            {{
              calculateSuccessRate(
                stats.basic?.published_count,
                stats.basic?.total_content,
              )
            }}%
          </div>
        </div>
      </div>

      <div class="analytics-stat-card modern-card">
        <div class="trend-badge trend-up">
          <el-icon><CircleCheck /></el-icon>
          正常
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
          <h3 class="card-title">系统状态</h3>
          <div class="stats-value">
            <span class="number">98.5</span>
            <span class="unit">%</span>
          </div>
          <div class="stats-detail">
            活跃: {{ stats.activePlatforms || 4 }} 个平台
          </div>
        </div>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="charts-grid">
      <!-- 趋势图 -->
      <el-card shadow="hover" class="chart-card wide modern-card">
        <template #header>
          <div class="unified-card-header gradient-info compact">
            <h3 class="header-title">
              <el-icon><TrendCharts /></el-icon>
              发布趋势
            </h3>
          </div>
        </template>
        <div class="chart-container">
          <v-chart class="chart" :option="trendOption" autoresize />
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
        <div class="chart-container">
          <v-chart class="chart" :option="platformOption" autoresize />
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
        <div class="chart-container">
          <v-chart class="chart" :option="qualityOption" autoresize />
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("AnalyticsTab");
import { ref, onMounted, computed, watch } from "vue";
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
import axios from "axios";
import { apiConfig } from "@/config/api";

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

const props = defineProps({
  active: Boolean,
});

const period = ref("7d");
const stats = ref({});
const growth = ref({});
const loading = ref(false);

const fetchData = async () => {
  loading.value = true;
  try {
    const [contentRes, growthRes] = await Promise.all([
      axios.get(apiConfig.statistics.content, {
        params: { period: period.value },
      }),
      axios.get(apiConfig.statistics.growth),
    ]);

    if (
      contentRes.data.code === 200 ||
      contentRes.data.status === "success" ||
      contentRes.data.success
    ) {
      stats.value = contentRes.data.data;
    }
    if (growthRes.data.code === 200) {
      growth.value = growthRes.data.data;
    }
  } catch (error) {
    log.error("Failed to fetch statistics:", error);
  } finally {
    loading.value = false;
  }
};

const calculateSuccessRate = (published, total) => {
  if (!total) return 0;
  return Math.round((published / total) * 100);
};

// Chart Options
const trendOption = computed(() => {
  const trendData = stats.value.trend || [];
  const isDark = document.documentElement.classList.contains("dark");
  const textColor = isDark ? "#e2e8f0" : "#333";

  return {
    tooltip: { trigger: "axis" },
    grid: { left: "3%", right: "4%", bottom: "3%" },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: trendData.map((item) => item.date),
      axisLabel: { color: textColor },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: textColor },
      splitLine: { show: true, lineStyle: { opacity: 0.1 } },
    },
    series: [
      {
        name: "生成量",
        type: "line",
        data: trendData.map((item) => item.count),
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
      {
        name: "字数(百)",
        type: "line",
        data: trendData.map((item) => Math.round(item.words / 100)),
        smooth: true,
        showSymbol: false, // 保持风格一致
        symbolSize: 8,
        lineStyle: { width: 3, color: "#43e97b" },
        itemStyle: { color: "#43e97b" },
        areaStyle: {
          opacity: 0.8,
          color: new graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(67, 233, 123, 0.4)" },
            { offset: 1, color: "rgba(67, 233, 123, 0.05)" },
          ]),
        },
      },
    ],
  };
});

const platformOption = computed(() => {
  const platformData = stats.value.by_platform || {};
  const data = Object.keys(platformData).map((key) => ({
    value: platformData[key],
    name: key,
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
        data: data.length ? data : [{ value: 0, name: "无数据" }],
      },
    ],
  };
});

const qualityOption = computed(() => {
  const q = stats.value.quality || {};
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
      axisLabel: { color: textColor },
      splitLine: { show: true, lineStyle: { opacity: 0.1 } },
    },
    series: [
      {
        data: [
          {
            value: q.high_quality,
            itemStyle: {
              color: new graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: '#10b981' },
                { offset: 1, color: '#10b981' },
              ]),
              borderRadius: [4, 4, 0, 0],
            },
          },
          {
            value: q.medium_quality,
            itemStyle: {
              color: new graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: '#f59e0b' },
                { offset: 1, color: '#f59e0b' },
              ]),
              borderRadius: [4, 4, 0, 0],
            },
          },
          {
            value: q.low_quality,
            itemStyle: {
              color: '#ef4444',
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

// Watch 'active' prop to fetch data when tab becomes active
watch(
  () => props.active,
  (newVal) => {
    if (newVal && !stats.value.basic) {
      fetchData();
    }
  },
  { immediate: true },
);

onMounted(() => {
  // Initial fetch if active
  if (props.active) {
    fetchData();
  }
});
</script>

<style lang="scss" scoped>
.analytics-tab {
  display: flex;
  flex-direction: column;
  gap: 24px;
  animation: slideInFade 0.6s ease-out; /* 整体入场动画 */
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
