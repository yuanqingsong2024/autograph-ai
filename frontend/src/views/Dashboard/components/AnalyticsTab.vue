<template>
  <div class="analytics-tab">
    <!-- 顶部操作栏 -->
    <div class="tab-actions">
      <el-radio-group v-model="period" size="small" @change="fetchData">
        <el-radio-button label="7d">近7天</el-radio-button>
        <el-radio-button label="30d">近30天</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 核心指标卡片 -->
    <div class="stats-grid">
      <el-card shadow="hover" class="stat-card">
        <template #header>
          <div class="card-header">
            <span>总生成内容</span>
            <el-tag size="small" type="primary">篇</el-tag>
          </div>
        </template>
        <div class="stat-value">{{ stats.basic?.total_content || 0 }}</div>
        <div class="stat-footer">
          <span>较上周</span>
          <span v-if="growth.contentGrowth > 0" class="trend-up"
            >+{{ growth.contentGrowth }}%</span
          >
          <span v-else class="trend-down">{{ growth.contentGrowth }}%</span>
        </div>
      </el-card>

      <el-card shadow="hover" class="stat-card">
        <template #header>
          <div class="card-header">
            <span>总字数</span>
            <el-tag size="small" type="success">字</el-tag>
          </div>
        </template>
        <div class="stat-value">
          {{ (stats.basic?.total_words || 0).toLocaleString() }}
        </div>
        <div class="stat-footer">
          <span>平均每篇 {{ stats.basic?.avg_words || 0 }} 字</span>
        </div>
      </el-card>

      <el-card shadow="hover" class="stat-card">
        <template #header>
          <div class="card-header">
            <span>发布成功率</span>
            <el-tag size="small" type="warning">%</el-tag>
          </div>
        </template>
        <div class="stat-value">
          {{
            calculateSuccessRate(
              stats.basic?.published_count,
              stats.basic?.total_content,
            )
          }}%
        </div>
        <div class="stat-footer">
          <span>已发布 {{ stats.basic?.published_count || 0 }} 篇</span>
        </div>
      </el-card>
    </div>

    <!-- 图表区域 -->
    <div class="charts-grid">
      <!-- 趋势图 -->
      <el-card shadow="hover" class="chart-card wide">
        <template #header>
          <div class="card-header">
            <h3>
              <el-icon><TrendCharts /></el-icon> 发布趋势
            </h3>
          </div>
        </template>
        <div class="chart-container">
          <v-chart class="chart" :option="trendOption" autoresize />
        </div>
      </el-card>

      <!-- 平台占比 -->
      <el-card shadow="hover" class="chart-card">
        <template #header>
          <div class="card-header">
            <h3>
              <el-icon><PieChart /></el-icon> 平台占比
            </h3>
          </div>
        </template>
        <div class="chart-container">
          <v-chart class="chart" :option="platformOption" autoresize />
        </div>
      </el-card>

      <!-- 内容质量分布 -->
      <el-card shadow="hover" class="chart-card">
        <template #header>
          <div class="card-header">
            <h3>
              <el-icon><Histogram /></el-icon> 质量分布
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
import { ref, onMounted, computed, watch } from "vue";
import { TrendCharts, PieChart, Histogram } from "@element-plus/icons-vue";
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
    console.error("Failed to fetch statistics:", error);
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
    grid: { left: "3%", right: "4%", bottom: "3%", containLabel: true },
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
                { offset: 0, color: "#67C23A" },
                { offset: 1, color: "#409eff" }, // 渐变绿到蓝
              ]),
              borderRadius: [4, 4, 0, 0]
            },
          },
          {
            value: q.medium_quality,
            itemStyle: {
              color: new graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: "#E6A23C" },
                { offset: 1, color: "#f56c6c" }, 
              ]),
              borderRadius: [4, 4, 0, 0]
            },
          },
          {
            value: q.low_quality,
            itemStyle: {
              color: "#F56C6C",
              borderRadius: [4, 4, 0, 0]
            },
          },
        ],
        type: "bar",
        barWidth: '40%',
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
  gap: 20px;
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
  margin-bottom: 10px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}

/* === 统一卡片样式 (Glassmorphism) === */
.stat-card,
.chart-card {
  border-radius: 16px;
  overflow: hidden;
  backdrop-filter: blur(10px);
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid rgba(229, 231, 235, 0.6);
  background: rgba(255, 255, 255, 0.8);
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);

  &:hover {
    transform: translateY(-2px);
    background: rgba(255, 255, 255, 0.95);
    box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
    border-color: rgba(79, 70, 229, 0.3);
  }

  :deep(.el-card__header) {
    border-bottom: 1px solid rgba(0, 0, 0, 0.05);
    background: rgba(255, 255, 255, 0.5);
    padding: 16px 20px;
  }

  :deep(.el-card__body) {
    background: transparent;
  }

  /* 深色模式适配 */
  .dark & {
    background: rgba(30, 41, 59, 0.7);
    border-color: rgba(71, 85, 105, 0.4);
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);

    :deep(.el-card__header) {
      border-bottom-color: rgba(255, 255, 255, 0.05);
      background: rgba(30, 41, 59, 0.5);
      color: #e2e8f0;
    }

    &:hover {
      background: rgba(30, 41, 59, 0.9);
      border-color: rgba(96, 165, 250, 0.4);
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);
    }
  }
}

.stat-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-weight: 600;
    color: #374151;
    .dark & { color: #e2e8f0; }
  }
  .stat-value {
    font-size: 32px;
    font-weight: 800; /* 加粗 */
    margin: 16px 0;
    background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
    color: #2563eb; /* 降级 */
    
    .dark & {
      background: linear-gradient(135deg, #60a5fa 0%, #93c5fd 100%);
      -webkit-background-clip: text;
      background-clip: text;
      -webkit-text-fill-color: transparent;
      color: #60a5fa;
    }
  }
  .stat-footer {
    display: flex;
    justify-content: space-between;
    font-size: 13px;
    color: #6b7280;
    font-weight: 500;
    .dark & { color: #94a3b8; }

    .trend-up {
      color: #10b981;
      font-weight: 600;
    }
    .trend-down {
      color: #ef4444;
      font-weight: 600;
    }
  }
}

.charts-grid {
  display: grid;
  grid-template-columns: 2fr 1fr 1fr;
  gap: 20px;

  .chart-card {
    min-height: 420px; /* 稍微增加高度 */
    display: flex;
    flex-direction: column;

    &.wide {
      grid-column: 1 / 2;
    }
    
    .card-header h3 {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0;
      font-size: 16px;
      
      .el-icon {
        color: #6366f1; /* 统一图标颜色 */
        .dark & { color: #818cf8; }
      }
    }
  }
}

.chart-container {
  height: 340px;
  width: 100%;
}

.chart {
  height: 100%;
  width: 100%;
}

/* 适配移动端 */
@media (max-width: 1200px) {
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
