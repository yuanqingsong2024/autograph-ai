<template>
  <div class="charts-section">
    <div class="chart-row">
      <!-- 数据趋势图 -->
      <el-card class="chart-card" shadow="hover">
        <template #header>
          <div class="unified-card-header gradient-info compact">
            <h3 class="header-title">
              <el-icon><TrendCharts /></el-icon>
              数据趋势
            </h3>
            <div class="header-actions">
              <el-select
                :model-value="trendPeriod"
                size="small"
                style="width: 120px"
                class="theme-select"
                @update:model-value="$emit('update:trend-period', $event)"
              >
                <el-option label="7天" value="7d" />
                <el-option label="30天" value="30d" />
                <el-option label="90天" value="90d" />
              </el-select>
            </div>
          </div>
        </template>
        <div class="chart-container" data-testid="trend-chart-container">
          <!-- 空态：没有任何真实记录时不画曲线，也不编造示例数据 -->
          <div v-if="trendEmpty" class="chart-empty-state" data-testid="trend-empty-state">
            <el-icon><TrendCharts /></el-icon>
            <p>暂无数据趋势数据</p>
            <span>近 {{ periodLabel }}没有数据采集、AI 生成或内容发布记录</span>
          </div>
          <template v-else>
            <v-chart class="chart" :option="trendOption" autoresize />
            <p v-if="trend.truncated" class="chart-note" data-testid="trend-truncated-note">
              仅统计最近 {{ trendLimitHint }} 条记录
            </p>
          </template>
        </div>
      </el-card>

      <!-- 平台分布图 -->
      <el-card class="chart-card" shadow="hover">
        <template #header>
          <div class="unified-card-header gradient-success compact">
            <h3 class="header-title">
              <el-icon><Share /></el-icon>
              平台分布
            </h3>
            <div class="header-actions">
              <!-- 文案与饼图共用同一个数组 ⇒ 「0 个平台」时不可能还有饼图 -->
              <el-tag size="small" type="info" data-testid="platform-count">
                {{ platformDistribution.length }} 个平台
              </el-tag>
            </div>
          </div>
        </template>
        <div class="chart-container" data-testid="platform-chart-container">
          <div
            v-if="platformDistribution.length === 0"
            class="chart-empty-state"
            data-testid="platform-empty-state"
          >
            <el-icon><Share /></el-icon>
            <p>暂无平台分布数据</p>
            <span>还没有任何发布记录，发布后这里会显示各平台的发布占比</span>
          </div>
          <v-chart v-else class="chart" :option="platformOption" autoresize />
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
/**
 * ChartsSection - 仪表板图表区域组件
 *
 * @component
 * @example
 * <ChartsSection
 *   :stats="statsData"
 *   :trend-period="period"
 *   @update:trend-period="handlePeriodChange"
 * />
 */
import { computed } from "vue";
import { TrendCharts, Share } from "@element-plus/icons-vue";
import { useAppStore } from "@/stores/app";

// ECharts
import { use, graphic } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { LineChart, PieChart } from "echarts/charts";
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
  PieChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  TitleComponent,
]);

const appStore = useAppStore();

/** 趋势聚合上限（与 DashboardStatsService 的 TREND_MAX_PAGES × TREND_PAGE_SIZE 对应） */
const TREND_LIMIT_ROWS = 200;

/** 平台饼图配色（仅决定颜色，不决定数据；数据全部来自真实发布记录） */
const PLATFORM_COLORS = ["#ff6b6b", "#4ecdc4", "#45b7d1", "#f093fb", "#96ceb4", "#fad961"];

/**
 * Props定义
 *
 * 所有序列都由父组件（OverviewTab → useDashboardData 单例）注入：
 * 本组件不持有任何数据源，也不生成任何数据 ⇒ 不可能与概览卡片/深入分析出现口径差异。
 */
const props = defineProps({
  /** 统计数据对象（仅用于空态判断，不再作为图表数据来源） */
  stats: {
    type: Object,
    required: true,
    default: () => ({}),
  },
  /** 真实按日趋势序列（来自 DashboardStatsService.buildTrend） */
  trend: {
    type: Object,
    default: () => ({
      dates: [],
      collection: [],
      generation: [],
      publishing: [],
      totals: { collection: 0, generation: 0, publishing: 0 },
      truncated: false,
    }),
  },
  /** 真实平台分布序列（来自 /publishing/stats 的平台分组计数） */
  platformDistribution: {
    type: Array,
    default: () => [],
  },
  /** 趋势周期 */
  trendPeriod: {
    type: String,
    default: "7d",
  },
});

/**
 * Emits定义
 */
defineEmits({
  /** 更新趋势周期 */
  "update:trend-period": (period) => typeof period === "string",
});

const PERIOD_LABEL = { "7d": "7 天", "30d": "30 天", "90d": "90 天" };

/** 周期中文标签（空态文案里用） */
const periodLabel = computed(() => PERIOD_LABEL[props.trendPeriod] || "7 天");

/** 趋势窗口内的真实记录总数（0 ⇒ 空态，不画空曲线） */
const trendRecordCount = computed(() => {
  const totals = props.trend?.totals || {};
  return (
    (totals.collection || 0) + (totals.generation || 0) + (totals.publishing || 0)
  );
});

const trendEmpty = computed(() => trendRecordCount.value === 0);

/** 截断提示里的记录条数上限（与 service 的 TREND_MAX_PAGES × TREND_PAGE_SIZE 对应） */
const trendLimitHint = TREND_LIMIT_ROWS;

/**
 * X 轴标签：直接来自真实序列的日期键（YYYY-MM-DD → M/D），
 * 不再在组件内「按今天往前数 7 天」另造一套日期，避免轴与数据不同源。
 */
const dateLabels = computed(() =>
  (props.trend?.dates || []).map((date) => {
    const [, month, day] = String(date).split("-");
    return month && day ? `${Number(month)}/${Number(day)}` : String(date);
  }),
);

/**
 * 趋势图配置
 */
const trendOption = computed(() => {
  const isDark =
    appStore.isDark || document.documentElement.classList.contains("dark");
  const textColor = isDark ? "#cbd5e1" : "#475569";
  const splitLineColor = isDark ? "#334155" : "#e5e7eb";

  return {
    backgroundColor: "transparent",
    tooltip: {
      trigger: "axis",
      backgroundColor: isDark ? "#1e293b" : "#ffffff",
      borderColor: isDark ? "#334155" : "#e2e8f0",
      textStyle: {
        color: textColor,
      },
      axisPointer: {
        type: "line",
        lineStyle: {
          color: isDark ? "#475569" : "#cbd5e1",
          type: "dashed",
        },
      },
    },
    legend: {
      data: ["数据采集", "AI生成", "内容发布"],
      bottom: 8,
      icon: "circle",
      textStyle: {
        color: textColor,
      },
    },
    grid: {
      left: "3%",
      right: "4%",
      bottom: 56,
      top: "10%",
      containLabel: true,
    },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: dateLabels.value,
      axisLine: {
        lineStyle: {
          color: splitLineColor,
        },
      },
      axisLabel: {
        color: textColor,
      },
    },
    yAxis: {
      type: "value",
      splitLine: {
        lineStyle: {
          color: splitLineColor,
          type: "dashed",
        },
      },
      axisLabel: {
        color: textColor,
      },
    },
    series: [
      {
        name: "数据采集",
        type: "line",
        smooth: true,
        showSymbol: false,
        symbolSize: 8,
        lineStyle: {
          width: 3,
          color: "#4facfe",
        },
        areaStyle: {
          opacity: 0.8,
          color: new graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(79, 172, 254, 0.4)" },
            { offset: 1, color: "rgba(79, 172, 254, 0.05)" },
          ]),
        },
        itemStyle: {
          color: "#4facfe",
        },
        emphasis: {
          scale: 1.5,
          itemStyle: {
            shadowBlur: 10,
            shadowColor: "rgba(79, 172, 254, 0.5)",
          },
        },
        data: props.trend.collection || [],
      },
      {
        name: "AI生成",
        type: "line",
        smooth: true,
        showSymbol: false,
        symbolSize: 8,
        lineStyle: {
          width: 3,
          color: "#f093fb",
        },
        areaStyle: {
          opacity: 0.8,
          color: new graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(240, 147, 251, 0.4)" },
            { offset: 1, color: "rgba(240, 147, 251, 0.05)" },
          ]),
        },
        itemStyle: {
          color: "#f093fb",
        },
        emphasis: {
          scale: 1.5,
          itemStyle: {
            shadowBlur: 10,
            shadowColor: "rgba(240, 147, 251, 0.5)",
          },
        },
        data: props.trend.generation || [],
      },
      {
        name: "内容发布",
        type: "line",
        smooth: true,
        showSymbol: false,
        symbolSize: 8,
        lineStyle: {
          width: 3,
          color: "#4ecdc4",
        },
        areaStyle: {
          opacity: 0.8,
          color: new graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(78, 205, 196, 0.4)" },
            { offset: 1, color: "rgba(78, 205, 196, 0.05)" },
          ]),
        },
        itemStyle: {
          color: "#4ecdc4",
        },
        emphasis: {
          scale: 1.5,
          itemStyle: {
            shadowBlur: 10,
            shadowColor: "rgba(78, 205, 196, 0.5)",
          },
        },
        data: props.trend.publishing || [],
      },
    ],
  };
});

/**
 * 平台分布图配置
 */
const platformOption = computed(() => {
  const isDark =
    appStore.isDark || document.documentElement.classList.contains("dark");
  const textColor = isDark ? "#cbd5e1" : "#475569";

  // 真实平台分布（/publishing/stats 的 platform 分组计数）：空数组 ⇒ 模板走空态，不传假饼图
  const data = props.platformDistribution.map((item, index) => ({
    value: item.value,
    name: item.name,
    itemStyle: { color: PLATFORM_COLORS[index % PLATFORM_COLORS.length] },
  }));

  return {
    backgroundColor: "transparent",
    tooltip: {
      trigger: "item",
      backgroundColor: isDark ? "#1e293b" : "#ffffff",
      borderColor: isDark ? "#334155" : "#e2e8f0",
      textStyle: {
        color: textColor,
      },
    },
    legend: {
      bottom: 8,
      left: "center",
      textStyle: {
        color: textColor,
      },
    },
    series: [
      {
        name: "平台分布",
        type: "pie",
        radius: ["40%", "70%"],
        center: ["50%", "45%"],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: isDark ? "#1e293b" : "#fff",
          borderWidth: 2,
        },
        label: {
          show: false,
          position: "center",
        },
        emphasis: {
          label: {
            show: true,
            fontSize: "20",
            fontWeight: "bold",
            color: textColor,
          },
        },
        labelLine: {
          show: false,
        },
        data: data,
      },
    ],
  };
});
</script>

<style lang="scss" scoped>
/* 图表区域 - 内边距由父容器 .dashboard 统一控制 */
.charts-section {
  padding: 0;
  margin: 0 !important;
  margin-bottom: 0 !important;

  .chart-row {
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: var(--section-gap, 16px);
    margin-bottom: 0 !important;

    /* 移除所有图表卡片的下边距 - 间距由 grid gap 统一控制 */
    > .chart-card {
      margin-bottom: 0 !important;
    }
  }

  .chart-card {
    /* === 布局属性 - 主题无关，使用CSS变量 === */
    border-radius: 16px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    backdrop-filter: blur(10px);
    transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);

    /* === 颜色属性 - 浅色主题 === */
    background: rgba(255, 255, 255, 0.8);
    border: 1px solid rgba(229, 231, 235, 0.6);
    box-shadow:
      0 4px 6px -1px rgba(0, 0, 0, 0.05),
      0 2px 4px -1px rgba(0, 0, 0, 0.03);

    &:hover {
      transform: translateY(-2px);
      background: rgba(255, 255, 255, 0.95);
      box-shadow:
        0 20px 25px -5px rgba(0, 0, 0, 0.1),
        0 10px 10px -5px rgba(0, 0, 0, 0.04);
      border-color: rgba(79, 70, 229, 0.3);
    }

    :deep(.el-card__header) {
      padding: 0;
      border-bottom: 1px solid rgba(0, 0, 0, 0.05);
      background: rgba(255, 255, 255, 0.5);
      flex-shrink: 0;
    }

    :deep(.el-card__body) {
      padding: 0;
      flex: 1;
      display: flex;
      flex-direction: column;
      /* 修复 Safari 下高度塌陷问题 */
      min-height: 0;
      background: transparent;
    }

    .dark & {
      background: rgba(30, 41, 59, 0.7);
      border-color: rgba(71, 85, 105, 0.4);
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);

      :deep(.el-card__header) {
        border-bottom-color: rgba(255, 255, 255, 0.05);
        background: rgba(30, 41, 59, 0.5);
      }

      &:hover {
        background: rgba(30, 41, 59, 0.9);
        border-color: rgba(96, 165, 250, 0.4);
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);
      }
    }
  }

  .chart-container {
    position: relative;
    height: 360px;
    display: flex;
    flex-direction: column;
    padding: 16px 16px 8px;
  }

  .chart {
    height: 100%;
    width: 100%;
  }

  /* 空态：与「最近活动」空态同一视觉语言（居中图标 + 一句说明） */
  .chart-empty-state {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 6px;
    text-align: center;
    padding: 24px 16px;
    color: var(--text-secondary);

    .el-icon {
      font-size: 32px;
      opacity: 0.45;
    }

    p {
      margin: 0;
      font-size: 14px;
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

  /* 截断提示：数据确实存在但只按最近 N 条聚合时明示，避免读者误当全量 */
  .chart-note {
    margin: 0;
    padding: 0 4px 4px;
    font-size: 11px;
    color: var(--text-muted, var(--text-secondary));
  }
}

/* 主题适配的选择器样式 */
.theme-select {
  :deep(.el-input__inner) {
    font-weight: 700;
    font-size: 14px;
    color: var(--el-text-color-regular);
  }

  .dark & :deep(.el-input__inner) {
    color: #e2e8f0;
  }

  :deep(.el-input__wrapper) {
    background-color: var(--el-bg-color);
    box-shadow: 0 0 0 1px var(--el-border-color) inset;
    transition: all 0.3s ease;

    &:hover {
      box-shadow: 0 0 0 1px var(--el-color-primary) inset;
    }

    &.is-focus {
      box-shadow: 0 0 0 1px var(--el-color-primary) inset !important;
    }
  }

  .dark & :deep(.el-input__wrapper) {
    background-color: #334155;
    box-shadow: 0 0 0 1px #475569 inset;

    &:hover {
      box-shadow: 0 0 0 1px #60a5fa inset;
    }
  }
}

// 响应式设计
@media (max-width: 1024px) {
  .charts-section .chart-row {
    grid-template-columns: 1fr;
  }
}

/* 响应式断点 */
@media (max-width: 768px) {
  .charts-section {
    padding: 0;
  }
}

@media (max-width: 480px) {
  .charts-section {
    padding: 0;
  }
}
</style>
