<template>
  <div class="ai-trend-chart">
    <!-- 头部：标题 + 天数切换 -->
    <div class="ai-trend-chart__header">
      <h3 class="ai-trend-chart__title">趋势</h3>
      <el-select
        :model-value="days"
        size="small"
        style="width: 108px"
        data-testid="trend-days-select"
        @update:model-value="onDaysChange"
      >
        <el-option label="7 天" :value="7" />
        <el-option label="28 天" :value="28" />
        <el-option label="90 天" :value="90" />
      </el-select>
    </div>

    <p class="ai-trend-chart__scope">
      仅统计自有模型接口回答，不代表消费端收录。引用率按自有域名来源及人工复核结果计算，不等于带来源回答占比；网页搜索仅提供线索。
      旧版提示采样保留历史，不参与本次趋势对比。
    </p>
    <!-- comparison 五态状态条 -->
    <div
      v-if="trend && comparisonView"
      :data-testid="`trend-comparison-${trend.comparison}`"
      class="ai-trend-chart__comparison"
      :class="`ai-trend-chart__comparison--${comparisonView.kind}`"
    >
      <span
        v-if="comparisonView.kind === 'warn'"
        class="ai-trend-chart__comparison-icon"
        aria-hidden="true"
        >⚠</span
      >
      {{ comparisonView.text }}
    </div>

    <!-- 采集模型变化标注（额外可见提示，非第 6 个 comparison 状态） -->
    <div
      v-if="modelChanged"
      :data-testid="TREND_MODEL_CHANGE_TESTID"
      class="ai-trend-chart__model-change"
      role="note"
    >
      {{ TREND_MODEL_CHANGE_NOTE }}
    </div>

    <!-- 变化数字（仅 comparable 且 change 非 null 显示；其余 — ） -->
    <div class="ai-trend-chart__delta" data-testid="trend-delta">
      <template v-if="trend">
        <span
          v-for="item in deltaItems"
          :key="item.key"
          class="ai-trend-chart__delta-item"
          :data-testid="`trend-delta-${item.key}`"
        >
          <span class="ai-trend-chart__delta-label">{{ item.label }}</span>
          <span class="ai-trend-chart__delta-value" :class="item.direction">
            {{ item.text }}
          </span>
        </span>
      </template>
    </div>

    <!-- 图区 -->
    <div class="ai-trend-chart__body">
      <el-skeleton
        v-if="loading"
        :rows="6"
        animated
        data-testid="trend-loading"
      />
      <el-alert
        v-else-if="error"
        :title="error"
        type="error"
        class="ai-trend-chart__error"
      >
        <template #default>
          <el-button size="small" @click="$emit('retry')">重试</el-button>
        </template>
      </el-alert>
      <div
        v-else-if="trend && isNoData"
        class="ai-trend-chart__empty"
        data-testid="trend-empty"
      >
        <div class="ai-trend-chart__empty-frame" aria-hidden="true">
          <span class="ai-trend-chart__empty-axis" />
          <span class="ai-trend-chart__empty-axis" />
        </div>
        <div class="ai-trend-chart__empty-text">暂无趋势数据</div>
        <div class="ai-trend-chart__empty-source">
          {{ SOURCE_MARK_AI_ANSWER }}
        </div>
      </div>
      <v-chart
        v-else-if="trend && trend.runs.length"
        class="ai-trend-chart__chart"
        :option="chartOption"
        autoresize
      />
      <div v-else class="ai-trend-chart__empty" data-testid="trend-empty">
        <div class="ai-trend-chart__empty-text">暂无趋势数据</div>
        <div class="ai-trend-chart__empty-source">
          {{ SOURCE_MARK_AI_ANSWER }}
        </div>
      </div>
    </div>

    <!-- 图例与口径说明 -->
    <div class="ai-trend-chart__legend" data-testid="trend-legend">
      <span class="ai-trend-chart__legend-item">
        <span
          class="ai-trend-chart__legend-line ai-trend-chart__legend-line--mention"
        />提及率(自有模型 API)
      </span>
      <span class="ai-trend-chart__legend-item">
        <span
          class="ai-trend-chart__legend-line ai-trend-chart__legend-line--citation"
        />引用率
      </span>
      <span class="ai-trend-chart__legend-item">
        <span class="ai-trend-chart__legend-dot--hollow" />空心点 = 完成率低于
        90% 门禁
      </span>
    </div>
    <p class="ai-trend-chart__footnote">
      指标为各问题×引擎单元（cell）均权，非全体样本合并；品牌型问题不计入趋势；失败/无答案计入覆盖率（分母），不计为未提及。
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { LineChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
} from "echarts/components";
import VChart from "vue-echarts";
import type { TrendData } from "@/api/modules/aiVisibility";
import {
  COVERAGE_MIN,
  SOURCE_MARK_AI_ANSWER,
  TREND_COMPARISON_VIEWS,
  TREND_MODEL_CHANGE_NOTE,
  TREND_MODEL_CHANGE_TESTID,
  hasTrendModelChange,
  trendChangeText,
  formatShortTime,
} from "@/views/GEO/aiVisibilityConstants";

use([
  CanvasRenderer,
  LineChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
]);

const BRAND_PURPLE = "#667eea";
const AUX_PURPLE = "#764ba2";

const props = defineProps<{
  trend: TrendData | null;
  loading?: boolean;
  error?: string | null;
  days?: number;
}>();

const emit = defineEmits<{
  "update:days": [days: number];
  retry: [];
}>();

const comparisonView = computed(() => {
  if (!props.trend) return null;
  return (
    TREND_COMPARISON_VIEWS[props.trend.comparison] ??
    TREND_COMPARISON_VIEWS.no_data
  );
});

const isNoData = computed(() => {
  if (!props.trend) return false;
  if (props.trend.comparison === "no_data") return true;
  return props.trend.runs.length === 0;
});

/**
 * 相邻采样模型变化判定（按时间升序，与图表 x 轴一致）。
 * 独立于 5 种 comparison 状态的额外可见提示。
 */
const modelChanged = computed(() => {
  const runs = (props.trend?.runs ?? [])
    .slice()
    .sort(
      (a, b) =>
        new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
    );
  return hasTrendModelChange(runs);
});

interface DeltaItem {
  key: string;
  label: string;
  text: string;
  direction: string;
}

const deltaItems = computed<DeltaItem[]>(() => {
  if (!props.trend) return [];
  const comparison = props.trend.comparison;
  const build = (
    key: string,
    label: string,
    change: number | null,
  ): DeltaItem => {
    const text = trendChangeText(comparison, change);
    if (text === null) {
      return { key, label, text: "—", direction: "neutral" };
    }
    const up = (change ?? 0) > 0;
    return { key, label, text, direction: up ? "up" : "down" };
  };
  return [
    build("mentions", "提及率变化", props.trend.mentions.change),
    build("citations", "引用率变化", props.trend.citations.change),
  ];
});

function onDaysChange(value: number): void {
  emit("update:days", value);
}

interface ChartPoint {
  value: number | null;
  symbol: string;
  symbolSize: number;
  itemStyle: { color: string; borderColor?: string; borderWidth?: number };
}

/** 完成率 < 90% 的点 → 空心圆（透明底 + 品牌色描边）；≥90% → 实心圆 */
function buildPoints(
  runs: TrendData["runs"],
  rateKey: "mention_rate" | "citation_rate",
  color: string,
): ChartPoint[] {
  return runs.map((r) => {
    const rate = r[rateKey];
    const value = rate === null || !Number.isFinite(rate) ? null : rate;
    const hollow =
      rate !== null &&
      r.coverage.expected > 0 &&
      r.coverage.answered / r.coverage.expected < COVERAGE_MIN;
    return {
      value,
      symbol: "circle",
      symbolSize: 8,
      itemStyle: hollow
        ? { color: "transparent", borderColor: color, borderWidth: 2 }
        : { color },
    };
  });
}

const chartOption = computed(() => {
  const trend = props.trend;
  const runs = (trend?.runs ?? [])
    .slice()
    .sort(
      (a, b) =>
        new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
    );
  const dates = runs.map((r) => formatShortTime(r.created_at).slice(0, 5));

  const mentionPoints = buildPoints(runs, "mention_rate", BRAND_PURPLE);
  const citationPoints = buildPoints(runs, "citation_rate", AUX_PURPLE);

  return {
    grid: { bottom: 56, left: 48, right: 24, containLabel: true },
    tooltip: {
      trigger: "axis",
      formatter: (
        params: Array<{
          axisValue: string;
          seriesName: string;
          value: number | null | undefined;
          dataIndex: number;
        }>,
      ) => {
        const idx = params?.[0]?.dataIndex ?? 0;
        const run = runs[idx];
        if (!run) return "";
        const lines = params
          .map(
            (p) =>
              `${p.seriesName}: ${p.value === null || p.value === undefined ? "暂无数据" : `${p.value}%`}`,
          )
          .join("<br/>");
        const coveragePct =
          run.coverage.expected > 0
            ? Math.round((run.coverage.answered / run.coverage.expected) * 100)
            : null;
        const coverageLine =
          coveragePct === null
            ? "完成率：无期望样本"
            : `完成率 ${coveragePct}%（门禁 90%）${coveragePct < 90 ? "，低于 90% 门禁，该点仅作参考" : ""}`;
        return `${params[0]?.axisValue ?? ""}<br/>${lines}<br/>${coverageLine}<br/>无答案 ${run.coverage.no_answer} · 失败 ${run.coverage.failed}`;
      },
    },
    legend: {
      bottom: 8,
      data: ["提及率(自有模型 API)", "引用率"],
      textStyle: { fontSize: 12 },
    },
    xAxis: {
      type: "category",
      data: dates,
      boundaryGap: false,
      axisLine: { lineStyle: { color: "rgba(128,128,128,0.4)" } },
    },
    yAxis: {
      type: "value",
      min: 0,
      max: 100,
      interval: 25,
      axisLabel: { formatter: "{value}%" },
      splitLine: { lineStyle: { color: "rgba(128,128,128,0.15)" } },
    },
    series: [
      {
        name: "提及率(自有模型 API)",
        type: "line",
        smooth: true,
        connectNulls: true,
        data: mentionPoints,
        lineStyle: { color: BRAND_PURPLE, width: 2 },
      },
      {
        name: "引用率",
        type: "line",
        smooth: true,
        connectNulls: true,
        data: citationPoints,
        lineStyle: { color: AUX_PURPLE, width: 2 },
      },
    ],
  };
});
</script>

<style scoped lang="scss">
.ai-trend-chart__scope {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 1.6;
}

.ai-trend-chart {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ai-trend-chart__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.ai-trend-chart__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary, var(--el-text-color-primary));
}

.ai-trend-chart__comparison {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 13px;

  &--warn {
    background: rgba(245, 158, 11, 0.1);
    color: #b45309;
    border: 1px solid rgba(245, 158, 11, 0.35);
  }

  &--info {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
    border: 1px solid var(--el-border-color-lighter);
  }

  &--empty {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
    border: 1px solid var(--el-border-color-lighter);
  }
}

.ai-trend-chart__comparison-icon {
  font-size: 14px;
  flex-shrink: 0;
}

.ai-trend-chart__model-change {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 13px;
  background: rgba(118, 75, 162, 0.1);
  color: #6b3fa0;
  border: 1px solid rgba(118, 75, 162, 0.35);
}

.ai-trend-chart__delta {
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
  min-height: 22px;
}

.ai-trend-chart__delta-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}

.ai-trend-chart__delta-label {
  color: var(--el-text-color-secondary);
}

.ai-trend-chart__delta-value {
  font-weight: 600;
  color: var(--el-text-color-primary);

  &.up {
    color: #667eea;
  }

  &.down {
    color: #b45309;
  }

  &.neutral {
    color: var(--el-text-color-secondary);
  }
}

.ai-trend-chart__body {
  min-height: 360px;
  position: relative;
}

.ai-trend-chart__chart {
  width: 100%;
  height: 360px;
}

.ai-trend-chart__error {
  margin: 0;
}

.ai-trend-chart__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 360px;
  border: 1px dashed var(--el-border-color-lighter);
  border-radius: 12px;
}

.ai-trend-chart__empty-frame {
  position: relative;
  width: 240px;
  height: 120px;
  opacity: 0.35;

  .ai-trend-chart__empty-axis {
    position: absolute;
    background: var(--el-border-color);
  }

  .ai-trend-chart__empty-axis:nth-child(1) {
    left: 0;
    bottom: 0;
    width: 100%;
    height: 1px;
  }

  .ai-trend-chart__empty-axis:nth-child(2) {
    left: 0;
    bottom: 0;
    width: 1px;
    height: 100%;
  }
}

.ai-trend-chart__empty-text {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.ai-trend-chart__empty-source {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-trend-chart__legend {
  display: flex;
  gap: 20px;
  flex-wrap: wrap;
  align-items: center;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-trend-chart__legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.ai-trend-chart__legend-line {
  display: inline-block;
  width: 18px;
  height: 2px;
  border-radius: 1px;

  &--mention {
    background: #667eea;
  }

  &--citation {
    background: #764ba2;
  }
}

.ai-trend-chart__legend-dot--hollow {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  border: 2px solid var(--el-text-color-secondary);
  background: transparent;
}

.ai-trend-chart__footnote {
  margin: 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--el-text-color-secondary);
}
</style>
