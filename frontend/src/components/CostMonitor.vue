<template>
  <el-card class="cost-monitor-card" shadow="hover">
    <template #header>
      <div class="card-header">
        <h3>
          <el-icon><Money /></el-icon>
          成本监控
        </h3>
        <div class="header-actions">
          <el-select
            v-model="timeRange"
            size="small"
            style="width: 120px"
            class="dark-text-select"
            @change="loadCostData"
          >
            <el-option label="今日" value="today" />
            <el-option label="本周" value="week" />
            <el-option label="本月" value="month" />
          </el-select>
          <el-button
            size="small"
            text
            class="dark-text-button"
            :loading="loading"
            @click="loadCostData"
          >
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </div>
    </template>

    <!-- 成本概览 -->
    <div class="cost-overview">
      <div class="cost-stat-item">
        <div class="stat-label">总成本</div>
        <div class="stat-value primary">
          ¥{{ formatCost(costData.totalCost) }}
        </div>
        <div class="stat-detail">{{ costData.totalCalls || 0 }} 次调用</div>
      </div>

      <div class="cost-stat-item">
        <div class="stat-label">平均成本</div>
        <div class="stat-value success">
          ¥{{ formatCost(costData.avgCost) }}
        </div>
        <div class="stat-detail">每次调用</div>
      </div>

      <div class="cost-stat-item">
        <div class="stat-label">预算使用</div>
        <div class="stat-value" :class="getBudgetClass()">
          {{ costData.budgetUsage || 0 }}%
        </div>
        <div class="stat-detail">
          {{ getBudgetStatus() }}
        </div>
      </div>
    </div>

    <!-- 成本趋势图 -->
    <div class="cost-trend-section">
      <h4>成本趋势</h4>
      <div ref="trendChartRef" class="trend-chart">
        <div v-if="loading" class="chart-loading">
          <el-icon class="is-loading"><Loading /></el-icon>
          <p>加载中...</p>
        </div>
        <div
          v-else-if="!costTrend || costTrend.length === 0"
          class="chart-empty"
        >
          <el-icon><TrendCharts /></el-icon>
          <p>暂无趋势数据</p>
        </div>
      </div>
    </div>

    <!-- API调用统计 -->
    <div class="api-stats-section">
      <h4>API调用统计</h4>
      <div class="api-stats-list">
        <div
          v-for="service in apiStats"
          :key="service.name"
          class="api-stat-item"
        >
          <div class="api-info">
            <div class="api-name">{{ service.name }}</div>
            <div class="api-metrics">
              <span class="metric">
                <el-icon><Connection /></el-icon>
                {{ service.calls }} 次
              </span>
              <span class="metric cost">
                <el-icon><Money /></el-icon>
                ¥{{ formatCost(service.cost) }}
              </span>
            </div>
          </div>
          <el-progress
            :percentage="getServicePercentage(service.cost)"
            :color="getProgressColor(service.cost)"
            :show-text="false"
          />
        </div>
      </div>
    </div>

    <!-- 成本预警 -->
    <div v-if="alerts && alerts.length > 0" class="cost-alerts-section">
      <h4>
        <el-icon><Warning /></el-icon>
        成本预警
      </h4>
      <div class="alerts-list">
        <el-alert
          v-for="(alert, index) in alerts"
          :key="index"
          :title="alert.message"
          :type="getAlertType(alert.level)"
          :closable="false"
          show-icon
        />
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from "vue";
import { ElMessage } from "element-plus";
import {
  Money,
  Refresh,
  TrendCharts,
  Connection,
  Warning,
  Loading,
} from "@element-plus/icons-vue";
import api from "@/api";

// Props
const props = defineProps({
  autoRefresh: {
    type: Boolean,
    default: false,
  },
  refreshInterval: {
    type: Number,
    default: 60000, // 60秒
  },
});

// 响应式数据
const loading = ref(false);
const timeRange = ref("today");
const trendChartRef = ref(null);

// 成本数据
const costData = reactive({
  totalCost: 0,
  totalCalls: 0,
  avgCost: 0,
  budgetUsage: 0,
  budgetThreshold: 100,
});

// 成本趋势
const costTrend = ref([]);

// API统计
const apiStats = ref([]);

// 告警列表
const alerts = ref([]);

// 格式化成本
const formatCost = (cost) => {
  if (cost === undefined || cost === null) return "0.00";
  return Number(cost).toFixed(4);
};

// 获取预算状态类
const getBudgetClass = () => {
  const usage = costData.budgetUsage || 0;
  if (usage >= 100) return "danger";
  if (usage >= 80) return "warning";
  return "success";
};

// 获取预算状态文本
const getBudgetStatus = () => {
  const usage = costData.budgetUsage || 0;
  if (usage >= 100) return "已超预算";
  if (usage >= 80) return "接近预算";
  return "正常";
};

// 获取服务成本百分比
const getServicePercentage = (cost) => {
  if (!costData.totalCost || costData.totalCost === 0) return 0;
  return Math.min(100, (cost / costData.totalCost) * 100);
};

// 获取进度条颜色
const getProgressColor = (cost) => {
  const percentage = getServicePercentage(cost);
  if (percentage >= 50) return "#f56c6c";
  if (percentage >= 30) return "#e6a23c";
  return "#67c23a";
};

// 获取告警类型
const getAlertType = (level) => {
  const typeMap = {
    critical: "error",
    warning: "warning",
    info: "info",
  };
  return typeMap[level] || "info";
};

// 渲染趋势图表
const renderTrendChart = () => {
  if (
    !trendChartRef.value ||
    !costTrend.value ||
    costTrend.value.length === 0
  ) {
    return;
  }

  const maxCost = Math.max(...costTrend.value.map((d) => d.cost), 1);
  const chartHeight = 180;

  const chartHTML = `
    <div style="height: ${chartHeight + 60}px; padding: 16px; background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);">
      <div style="display: flex; justify-content: space-between; align-items: end; height: ${chartHeight}px; border-bottom: 2px solid #e2e8f0; padding: 0 10px; position: relative;">
        <!-- 网格线 -->
        <div style="position: absolute; top: 0; left: 10px; right: 10px; height: 100%; display: flex; flex-direction: column; justify-content: space-between; pointer-events: none;">
          <div style="border-top: 1px dashed #e5e7eb; width: 100%;"></div>
          <div style="border-top: 1px dashed #e5e7eb; width: 100%;"></div>
          <div style="border-top: 1px dashed #e5e7eb; width: 100%;"></div>
        </div>
        
        ${costTrend.value
          .map((item, index) => {
            const height = (item.cost / maxCost) * (chartHeight - 20);
            const date = new Date(item.date);
            const label = `${date.getMonth() + 1}/${date.getDate()}`;
            return `
          <div style="display: flex; flex-direction: column; align-items: center; flex: 1; position: relative; z-index: 1;">
            <div 
              style="width: 20px; background: linear-gradient(180deg, #f093fb 0%, #f5576c 100%); border-radius: 4px 4px 2px 2px; height: ${height}px; box-shadow: 0 2px 8px rgba(240, 147, 251, 0.3); transition: all 0.3s ease; cursor: pointer;" 
              onmouseover="this.style.transform='translateY(-4px)'; this.style.boxShadow='0 4px 12px rgba(240, 147, 251, 0.5)'; this.nextElementSibling.style.display='block'" 
              onmouseout="this.style.transform='translateY(0)'; this.style.boxShadow='0 2px 8px rgba(240, 147, 251, 0.3)'; this.nextElementSibling.style.display='none'"
            ></div>
            <div style="display: none; position: absolute; bottom: 100%; background: rgba(0,0,0,0.8); color: white; padding: 4px 8px; border-radius: 4px; font-size: 12px; white-space: nowrap; margin-bottom: 8px;">
              ¥${item.cost.toFixed(4)}<br>${item.calls} 次
            </div>
            <span style="font-size: 11px; font-weight: 600; margin-top: 8px;">${label}</span>
          </div>
        `;
          })
          .join("")}
      </div>
      <div style="text-align: center; margin-top: 12px; font-size: 12px; color: #64748b;">
        <span style="font-weight: 600;">总计: ¥${costData.totalCost.toFixed(4)}</span>
        <span style="margin-left: 16px;">平均: ¥${costData.avgCost.toFixed(4)}/次</span>
      </div>
    </div>
  `;

  trendChartRef.value.innerHTML = chartHTML;
};

// 加载成本数据
const loadCostData = async () => {
  try {
    loading.value = true;

    // 获取成本汇总
    const summaryResponse = await api.cost.getSummary({
      time_range: timeRange.value,
    });

    if (summaryResponse && summaryResponse.data) {
      const { summary, by_service } = summaryResponse.data;

      // 更新成本数据
      costData.totalCost = summary.total_cost || 0;
      costData.totalCalls = summary.total_calls || 0;
      costData.avgCost = summary.average_cost_per_call || 0;

      // 更新API统计
      apiStats.value = Object.entries(by_service || {}).map(
        ([name, stats]) => ({
          name: getServiceDisplayName(name),
          calls: stats.calls || 0,
          cost: stats.cost || 0,
        }),
      );
    }

    // 获取成本趋势
    const trendResponse = await api.cost.getTrend({
      days:
        timeRange.value === "today" ? 7 : timeRange.value === "week" ? 7 : 30,
    });

    if (trendResponse && trendResponse.data) {
      costTrend.value = trendResponse.data.trend || [];

      // 渲染图表
      setTimeout(() => {
        renderTrendChart();
      }, 100);
    }

    // 获取告警
    const alertsResponse = await api.cost.getAlerts();

    if (alertsResponse && alertsResponse.data) {
      alerts.value = alertsResponse.data.alerts || [];

      // 更新预算使用率
      const config = alertsResponse.data.config || {};
      const threshold =
        timeRange.value === "today"
          ? config.daily_threshold
          : config.monthly_threshold;

      if (threshold && threshold > 0) {
        costData.budgetThreshold = threshold;
        costData.budgetUsage = Math.round(
          (costData.totalCost / threshold) * 100,
        );
      }
    }
  } catch (error) {
    console.error("加载成本数据失败:", error);
    ElMessage.error("加载成本数据失败");
  } finally {
    loading.value = false;
  }
};

// 获取服务显示名称
const getServiceDisplayName = (service) => {
  const nameMap = {
    juhe: "聚合数据API",
    jina: "Jina Reader",
    dify: "Dify智能体",
  };
  return nameMap[service] || service;
};

// 监听时间范围变化
watch(timeRange, () => {
  loadCostData();
});

// 组件挂载
onMounted(() => {
  loadCostData();

  // 自动刷新
  if (props.autoRefresh) {
    setInterval(() => {
      loadCostData();
    }, props.refreshInterval);
  }
});
</script>

<style lang="scss" scoped>
.cost-monitor-card {
  border-radius: 16px;
  border: 1px solid #e5e7eb;
  overflow: hidden;

  :deep(.el-card__header) {
    padding: 20px 24px;
    background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
    border-bottom: 1px solid #e5e7eb;
  }

  :deep(.el-card__body) {
    padding: 24px;
  }

  .dark & {
    background: #1e293b;
    border-color: #334155;

    :deep(.el-card__header) {
      background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
      border-bottom-color: #334155;
    }
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;

  h3 {
    margin: 0;
    font-size: 18px;
    font-weight: 600;
    color: #1f2937;
    display: flex;
    align-items: center;
    gap: 8px;

    .dark & {
      color: #e2e8f0;
    }
  }

  .header-actions {
    display: flex;
    gap: 12px;
    align-items: center;
  }
}

.cost-overview {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 24px;

  .cost-stat-item {
    padding: 16px;
    background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
    border-radius: 12px;
    border: 1px solid #e5e7eb;
    text-align: center;
    transition: all 0.3s ease;

    &:hover {
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    }

    .dark & {
      background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
      border-color: #334155;
    }

    .stat-label {
      font-size: 13px;
      color: #64748b;
      margin-bottom: 8px;
      font-weight: 500;

      .dark & {
        color: #94a3b8;
      }
    }

    .stat-value {
      font-size: 24px;
      font-weight: 700;
      margin-bottom: 4px;

      &.primary {
        color: #3b82f6;
      }

      &.success {
        color: #10b981;
      }

      &.warning {
        color: #f59e0b;
      }

      &.danger {
        color: #ef4444;
      }
    }

    .stat-detail {
      font-size: 12px;
      color: #94a3b8;

      .dark & {
        color: #64748b;
      }
    }
  }
}

.cost-trend-section,
.api-stats-section,
.cost-alerts-section {
  margin-bottom: 24px;

  &:last-child {
    margin-bottom: 0;
  }

  h4 {
    margin: 0 0 16px 0;
    font-size: 15px;
    font-weight: 600;
    color: #374151;
    display: flex;
    align-items: center;
    gap: 6px;

    .dark & {
      color: #e2e8f0;
    }
  }
}

.trend-chart {
  min-height: 240px;
  border-radius: 12px;
  overflow: hidden;
  background: #f8f9fa;

  .dark & {
    background: #0f172a;
  }

  .chart-loading,
  .chart-empty {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 240px;
    color: #94a3b8;

    .el-icon {
      font-size: 48px;
      margin-bottom: 12px;
    }

    p {
      margin: 0;
      font-size: 14px;
    }
  }
}

.api-stats-list {
  display: flex;
  flex-direction: column;
  gap: 12px;

  .api-stat-item {
    padding: 12px 16px;
    background: #f8f9fa;
    border-radius: 8px;
    border: 1px solid #e5e7eb;

    .dark & {
      background: #0f172a;
      border-color: #334155;
    }

    .api-info {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;

      .api-name {
        font-size: 14px;
        font-weight: 600;
        color: #374151;

        .dark & {
          color: #e2e8f0;
        }
      }

      .api-metrics {
        display: flex;
        gap: 16px;
        font-size: 13px;

        .metric {
          display: flex;
          align-items: center;
          gap: 4px;
          color: #64748b;

          .dark & {
            color: #94a3b8;
          }

          &.cost {
            color: #f59e0b;
            font-weight: 600;
          }
        }
      }
    }
  }
}

.alerts-list {
  display: flex;
  flex-direction: column;
  gap: 8px;

  :deep(.el-alert) {
    border-radius: 8px;
  }
}

@media (max-width: 768px) {
  .cost-overview {
    grid-template-columns: 1fr;
  }

  .card-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;

    .header-actions {
      width: 100%;
      justify-content: space-between;
    }
  }
}
</style>
