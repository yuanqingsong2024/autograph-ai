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
        <div class="chart-container">
          <v-chart class="chart" :option="trendOption" autoresize />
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
              <el-tag size="small" type="info"
                >{{ stats.activePlatforms || 3 }} 个平台</el-tag
              >
            </div>
          </div>
        </template>
        <div class="chart-container">
          <v-chart class="chart" :option="platformOption" autoresize />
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

/**
 * Props定义
 */
const props = defineProps({
  /** 统计数据对象 */
  stats: {
    type: Object,
    required: true,
    default: () => ({
      activePlatforms: 3,
    }),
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

/**
 * 获取最近日期 - 用于X轴
 */
const dateLabels = computed(() => {
  const days = [];
  const count = props.trendPeriod === "90d" ? 12 : 7; // 简单模拟，实际项目应根据真实数据或日期计算
  for (let i = count - 1; i >= 0; i--) {
    const date = new Date();
    date.setDate(date.getDate() - i);
    days.push(
      date.toLocaleDateString("zh-CN", { month: "numeric", day: "numeric" }),
    );
  }
  return days;
});

/**
 * 模拟趋势数据
 */
const trendData = computed(() => {
  const count = dateLabels.value.length;
  return {
    collection: Array.from(
      { length: count },
      () => Math.floor(Math.random() * 50) + 30,
    ),
    generation: Array.from(
      { length: count },
      () => Math.floor(Math.random() * 40) + 20,
    ),
    publish: Array.from(
      { length: count },
      () => Math.floor(Math.random() * 30) + 10,
    ),
  };
});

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
        data: trendData.value.collection,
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
        data: trendData.value.generation,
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
        data: trendData.value.publish,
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

  const data = [
    { value: 35, name: "微博", itemStyle: { color: "#ff6b6b" } },
    { value: 30, name: "微信", itemStyle: { color: "#4ecdc4" } },
    { value: 25, name: "抖音", itemStyle: { color: "#45b7d1" } },
    { value: 10, name: "其他", itemStyle: { color: "#96ceb4" } },
  ];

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
