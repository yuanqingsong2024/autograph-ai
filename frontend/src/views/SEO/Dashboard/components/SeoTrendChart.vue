<template>
  <div class="trend-chart">
    <!-- B-S7 / B-G2：真实图表替换占位文案；空态给明确中文文案 -->
    <div v-if="empty" class="chart-empty-state" data-testid="trend-empty-state">
      <el-icon class="chart-icon"><DataLine /></el-icon>
      <p>暂无评分趋势数据</p>
      <span class="chart-hint"
        >{{ periodLabel }}暂无内容评分记录，先去「SEO 内容分析」或「AI
        优化」跑一次</span
      >
    </div>
    <v-chart v-else class="chart" :option="option" autoresize />
  </div>
</template>

<script setup lang="ts">
/**
 * SeoTrendChart - SEO 评分趋势折线图
 *
 * B-S7：把开发占位文案「评分趋势图表 / 集成 ECharts 或 Chart.js 显示」换成真实 ECharts 折线图。
 * 空态只走中文一套「暂无评分趋势数据」，避免出现英文 No Data / 占位提示。
 */
import { computed } from "vue";
import { DataLine } from "@element-plus/icons-vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { LineChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import VChart from "vue-echarts";

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent]);

interface TrendPoint {
  date: string;
  avg_score: number;
  content_count: number;
}

const props = defineProps<{
  trend: TrendPoint[];
  period: "7d" | "30d";
}>();

const periodLabel = computed(() =>
  props.period === "7d" ? "近 7 天" : "近 30 天",
);

const empty = computed(() => !props.trend || props.trend.length === 0);

const option = computed(() => ({
  grid: { left: 40, right: 20, top: 20, bottom: 30 },
  tooltip: {
    trigger: "axis",
    formatter: (params: any) => {
      const p = Array.isArray(params) ? params[0] : params;
      const point = props.trend[p.dataIndex];
      const count = point?.content_count ?? 0;
      return `${p.axisValue}<br/>平均评分 ${p.data}<br/>内容数 ${count} 篇`;
    },
  },
  xAxis: {
    type: "category",
    data: props.trend.map((t) => t.date),
    axisLabel: {
      color: "#6b7280",
      fontSize: 11,
    },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: 100,
    axisLabel: { color: "#6b7280", fontSize: 11 },
    splitLine: { lineStyle: { color: "#e5e7eb" } },
  },
  series: [
    {
      type: "line",
      smooth: true,
      symbol: "circle",
      symbolSize: 6,
      data: props.trend.map((t) => t.avg_score),
      lineStyle: { color: "#1a73e8", width: 2 },
      itemStyle: { color: "#1a73e8" },
      areaStyle: {
        color: {
          type: "linear",
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: "rgba(26, 115, 232, 0.25)" },
            { offset: 1, color: "rgba(26, 115, 232, 0.02)" },
          ],
        },
      },
    },
  ],
}));
</script>

<style scoped>
.trend-chart {
  height: 220px;
  width: 100%;
}

.chart {
  width: 100%;
  height: 100%;
}

.chart-empty-state {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
}

.chart-empty-state .chart-icon {
  font-size: 40px;
  color: var(--el-text-color-placeholder);
  margin-bottom: 4px;
}

.chart-empty-state p {
  margin: 0;
  font-size: 14px;
  color: var(--el-text-color-primary);
}

.chart-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  padding: 0 24px;
  text-align: center;
}
</style>
