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
                @update:model-value="$emit('update:trend-period', $event)"
              >
                <el-option label="7天" value="7d" />
                <el-option label="30天" value="30d" />
                <el-option label="90天" value="90d" />
              </el-select>
            </div>
          </div>
        </template>
        <div ref="trendChartRef" class="chart-container">
          <div class="chart-placeholder">
            <el-icon><TrendCharts /></el-icon>
            <p>数据趋势图表</p>
          </div>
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
        <div ref="platformChartRef" class="chart-container">
          <div class="chart-placeholder">
            <el-icon><Share /></el-icon>
            <p>平台分布图表</p>
          </div>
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
import { ref, onMounted, nextTick, watch, computed } from "vue";
import { TrendCharts, Share } from "@element-plus/icons-vue";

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
const emit = defineEmits({
  /** 更新趋势周期 */
  "update:trend-period": (period) => typeof period === "string",
});

// 图表引用
const trendChartRef = ref();
const platformChartRef = ref();

/**
 * 获取最近7天日期 - 使用computed优化性能
 * @returns {string[]} 日期数组
 */
const last7Days = computed(() => {
  const days = [];
  for (let i = 6; i >= 0; i--) {
    const date = new Date();
    date.setDate(date.getDate() - i);
    days.push(
      date.toLocaleDateString("zh-CN", { month: "numeric", day: "numeric" }),
    );
  }
  return days;
});

/**
 * 生成趋势数据 - 使用computed优化性能
 * @returns {number[]} 数据数组
 */
const trendData = computed(() => {
  return Array.from({ length: 7 }, () => Math.floor(Math.random() * 80) + 40);
});

/**
 * 渲染趋势图表
 */
const renderTrendChart = () => {
  if (!trendChartRef.value) return;

  const days = last7Days.value;
  const dataCollectionData = trendData.value;
  const aiGenerationData = trendData.value;
  const publishingData = trendData.value;
  
  // 检测是否为深色主题
  const isDark = document.documentElement.classList.contains('dark');
  const bgColor = isDark ? '#1e293b' : 'linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%)';
  const borderColor = isDark ? '#334155' : '#e2e8f0';
  const gridColor = isDark ? '#334155' : '#e5e7eb';
  const legendBg = isDark ? '#0f172a' : 'white';
  const textColor = isDark ? '#e2e8f0' : 'inherit';

  const chartHTML = `
    <div class="trend-chart-wrapper" style="padding: 20px 20px 16px; background: ${bgColor}; display: flex; flex-direction: column; height: 100%; min-height: 320px;">
      <div style="display: flex; justify-content: space-between; align-items: end; flex: 1; min-height: 240px; border-bottom: 3px solid ${borderColor}; padding: 0 15px; position: relative;">
        <!-- 网格线 -->
        <div style="position: absolute; top: 0; left: 15px; right: 15px; height: 100%; display: flex; flex-direction: column; justify-content: space-between; pointer-events: none;">
          <div style="border-top: 1px dashed ${gridColor}; width: 100%;"></div>
          <div style="border-top: 1px dashed ${gridColor}; width: 100%;"></div>
          <div style="border-top: 1px dashed ${gridColor}; width: 100%;"></div>
          <div style="border-top: 1px dashed ${gridColor}; width: 100%;"></div>
        </div>
        
        ${days
          .map(
            (day, index) => `
          <div style="display: flex; flex-direction: column; align-items: center; flex: 1; position: relative; z-index: 1; height: 100%; justify-content: flex-end;">
            <div style="display: flex; align-items: end; gap: 4px; margin-bottom: 16px;">
              <div style="width: 16px; background: linear-gradient(180deg, #4facfe 0%, #00f2fe 100%); border-radius: 4px 4px 2px 2px; height: ${Math.round(dataCollectionData[index] * 1.8)}px; box-shadow: 0 2px 8px rgba(79, 172, 254, 0.3); transition: all 0.3s ease; cursor: pointer;" onmouseover="this.style.transform='translateY(-4px)'; this.style.boxShadow='0 4px 12px rgba(79, 172, 254, 0.5)'" onmouseout="this.style.transform='translateY(0)'; this.style.boxShadow='0 2px 8px rgba(79, 172, 254, 0.3)'"></div>
              <div style="width: 16px; background: linear-gradient(180deg, #f093fb 0%, #f5576c 100%); border-radius: 4px 4px 2px 2px; height: ${Math.round(aiGenerationData[index] * 1.8)}px; box-shadow: 0 2px 8px rgba(240, 147, 251, 0.3); transition: all 0.3s ease; cursor: pointer;" onmouseover="this.style.transform='translateY(-4px)'; this.style.boxShadow='0 4px 12px rgba(240, 147, 251, 0.5)'" onmouseout="this.style.transform='translateY(0)'; this.style.boxShadow='0 2px 8px rgba(240, 147, 251, 0.3)'"></div>
              <div style="width: 16px; background: linear-gradient(180deg, #4ecdc4 0%, #44a08d 100%); border-radius: 4px 4px 2px 2px; height: ${Math.round(publishingData[index] * 1.8)}px; box-shadow: 0 2px 8px rgba(78, 205, 196, 0.3); transition: all 0.3s ease; cursor: pointer;" onmouseover="this.style.transform='translateY(-4px)'; this.style.boxShadow='0 4px 12px rgba(78, 205, 196, 0.5)'" onmouseout="this.style.transform='translateY(0)'; this.style.boxShadow='0 2px 8px rgba(78, 205, 196, 0.3)'"></div>
            </div>
            <span class="chart-day-label" style="font-size: 13px; font-weight: 600; color: ${textColor};">${day}</span>
          </div>
        `,
          )
          .join("")}
      </div>
      <div style="display: flex; justify-content: center; gap: 24px; margin-top: 12px; padding: 10px 12px; background: ${legendBg}; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,${isDark ? '0.2' : '0.05'}); flex-shrink: 0;">
        <div class="quick-action-item" style="display: flex; align-items: center; gap: 8px; padding: 6px 12px; border-radius: 6px; transition: all 0.2s ease; cursor: pointer;" onmouseover="this.style.background='rgba(79, 172, 254, 0.1)'" onmouseout="this.style.background='transparent'">
          <div style="width: 16px; height: 16px; background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); border-radius: 4px; box-shadow: 0 2px 6px rgba(79, 172, 254, 0.3);"></div>
          <span class="quick-action-text" style="font-size: 13px; font-weight: 600; color: ${textColor};">数据采集</span>
        </div>
        <div class="quick-action-item" style="display: flex; align-items: center; gap: 8px; padding: 6px 12px; border-radius: 6px; transition: all 0.2s ease; cursor: pointer;" onmouseover="this.style.background='rgba(240, 147, 251, 0.1)'" onmouseout="this.style.background='transparent'">
          <div style="width: 16px; height: 16px; background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); border-radius: 4px; box-shadow: 0 2px 6px rgba(240, 147, 251, 0.3);"></div>
          <span class="quick-action-text" style="font-size: 13px; font-weight: 600; color: ${textColor};">AI生成</span>
        </div>
        <div class="quick-action-item" style="display: flex; align-items: center; gap: 8px; padding: 6px 12px; border-radius: 6px; transition: all 0.2s ease; cursor: pointer;" onmouseover="this.style.background='rgba(78, 205, 196, 0.1)'" onmouseout="this.style.background='transparent'">
          <div style="width: 16px; height: 16px; background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%); border-radius: 4px; box-shadow: 0 2px 6px rgba(78, 205, 196, 0.3);"></div>
          <span class="quick-action-text" style="font-size: 13px; font-weight: 600; color: ${textColor};">内容发布</span>
        </div>
      </div>
    </div>
  `;

  trendChartRef.value.innerHTML = chartHTML;
};

/**
 * 渲染平台分布图表
 */
const renderPlatformChart = () => {
  if (!platformChartRef.value) return;

  const platformData = [
    { name: "微博", value: 35, color: "#ff6b6b" },
    { name: "微信", value: 30, color: "#4ecdc4" },
    { name: "抖音", value: 25, color: "#45b7d1" },
    { name: "其他", value: 10, color: "#96ceb4" },
  ];

  const total = platformData.reduce((sum, item) => sum + item.value, 0);
  let currentAngle = 0;
  
  // 检测是否为深色主题
  const isDark = document.documentElement.classList.contains('dark');
  const strokeColor = isDark ? '#1e293b' : 'white';
  const legendBg = isDark ? '#0f172a' : '#f8f9fa';
  const legendHoverBg = isDark ? '#1e293b' : '#e9ecef';
  const textColor = isDark ? '#e2e8f0' : 'inherit';

  const chartHTML = `
    <div class="platform-chart-wrapper" style="height: 300px; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 16px;">
      <div style="position: relative; width: 200px; height: 200px; margin-bottom: 16px;">
        <svg width="200" height="200" style="transform: rotate(-90deg); filter: drop-shadow(0 6px 12px rgba(0, 0, 0, ${isDark ? '0.3' : '0.15'}));">
          ${platformData
            .map((item) => {
              const percentage = (item.value / total) * 100;
              const angle = (item.value / total) * 360;
              const x1 = 100 + 80 * Math.cos((currentAngle * Math.PI) / 180);
              const y1 = 100 + 80 * Math.sin((currentAngle * Math.PI) / 180);
              const x2 =
                100 + 80 * Math.cos(((currentAngle + angle) * Math.PI) / 180);
              const y2 =
                100 + 80 * Math.sin(((currentAngle + angle) * Math.PI) / 180);
              const largeArc = angle > 180 ? 1 : 0;

              const path = `M 100 100 L ${x1} ${y1} A 80 80 0 ${largeArc} 1 ${x2} ${y2} Z`;
              currentAngle += angle;

              return `<path d="${path}" fill="${item.color}" stroke="${strokeColor}" stroke-width="4" style="transition: all 0.3s ease; cursor: pointer;" onmouseover="this.style.opacity='0.85'" onmouseout="this.style.opacity='1'"></path>`;
            })
            .join("")}
        </svg>
      </div>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; width: 100%; max-width: 280px;">
        ${platformData
          .map(
            (item) => `
          <div style="display: flex; align-items: center; gap: 10px; padding: 8px 12px; background: ${legendBg}; border-radius: 8px; transition: all 0.2s ease;" onmouseover="this.style.background='${legendHoverBg}'" onmouseout="this.style.background='${legendBg}'">
            <div style="width: 14px; height: 14px; background: ${item.color}; border-radius: 50%; box-shadow: 0 2px 4px rgba(0,0,0,0.1);"></div>
            <span class="platform-name" style="font-size: 13px; font-weight: 500; color: ${textColor};">${item.name}</span>
            <span class="platform-value" style="font-size: 13px; margin-left: auto; font-weight: 600; color: ${textColor};">${item.value}%</span>
          </div>
        `,
          )
          .join("")}
      </div>
    </div>
  `;

  platformChartRef.value.innerHTML = chartHTML;
};

/**
 * 初始化图表
 */
const initCharts = async () => {
  await nextTick();
  renderTrendChart();
  renderPlatformChart();
};

// 监听趋势周期变化
watch(
  () => props.trendPeriod,
  () => {
    renderTrendChart();
  },
);

onMounted(() => {
  initCharts();
});
</script>

<style lang="scss" scoped>
/* 图表区域 - 内边距由父容器 .dashboard 统一控制 (Requirements 1.4, 2.1) */
.charts-section {
  padding: 0;
  margin: 0 !important; /* 间距由父容器统一控制 */
  margin-bottom: 0 !important;

  .chart-row {
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: var(--section-gap, 16px); /* 使用统一间距变量 */
    margin-bottom: 0 !important; /* 移除下边距 */

    /* 移除所有图表卡片的下边距 - 间距由 grid gap 统一控制 */
    > .chart-card {
      margin-bottom: 0 !important;
    }
  }

  .chart-card {
    border-radius: 16px;
    border: 1px solid #e5e7eb;
    overflow: hidden;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    transition: box-shadow 0.3s ease;
    display: flex;
    flex-direction: column;

    &:hover {
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
    }

    :deep(.el-card__header) {
      padding: 0;
      border-bottom: 1px solid #f0f0f0;
      flex-shrink: 0;
    }

    :deep(.el-card__body) {
      padding: 0;
      flex: 1;
      display: flex;
      flex-direction: column;
    }

    :deep(.el-card__header) {
      .dark & {
        border-bottom-color: #334155;
      }
    }

    .dark & {
      background: #1e293b;
      border-color: #334155;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);

      &:hover {
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
      }
    }
  }

  .chart-container {
    position: relative;
    min-height: 320px;
    height: 100%;
    display: flex;
    flex-direction: column;

    .chart-placeholder {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      height: 320px;
      color: #4a4a4a;

      .el-icon {
        font-size: 48px;
        margin-bottom: 12px;
      }

      p {
        margin: 0;
        font-size: 14px;
      }
    }

    /* 确保图表内容填满容器 */
    > div {
      flex: 1;
      display: flex;
      flex-direction: column;
    }
  }
}

/* 下拉框深色文字 */
.dark-text-select {
  :deep(.el-input__inner) {
    color: #0f0f0f !important;
    font-weight: 700 !important;
    font-size: 14px !important;
  }

  :deep(.el-input__wrapper) {
    background-color: #ffffff !important;
    border: 2px solid #e5e7eb !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06) !important;
    transition: all 0.3s ease !important;

    &:hover {
      border-color: #667eea !important;
      box-shadow: 0 4px 12px rgba(102, 126, 234, 0.15) !important;
    }
  }

  :deep(.el-select__caret) {
    color: #0f0f0f !important;
    font-weight: bold !important;
  }

  :deep(.el-select__wrapper.is-focused) {
    border-color: #667eea !important;
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2) !important;
  }
}

// 响应式设计
@media (max-width: 1024px) {
  .charts-section .chart-row {
    grid-template-columns: 1fr;
  }
}

/* 响应式断点 - 内边距由父容器 .dashboard 统一控制 (Requirements 1.4, 2.3) */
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
