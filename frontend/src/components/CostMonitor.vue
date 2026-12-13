<template>
  <el-card class="cost-monitor-card" shadow="never">
    <template #header>
      <div class="unified-card-header gradient-primary">
        <h3 class="header-title">
          <el-icon><Money /></el-icon>
          成本监控
        </h3>
        <div class="header-actions">
          <el-select
            v-model="timeRange"
            size="small"
            class="glass-input"
            style="width: 120px"
            @change="loadCostData"
          >
            <el-option label="今日" value="today" />
            <el-option label="本周" value="week" />
            <el-option label="本月" value="month" />
          </el-select>
          <el-button
            size="small"
            class="glass-button"
            :loading="loading"
            @click="loadCostData"
          >
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
          <!-- A-G3：刷新按钮在加载中会置灰（el-button 的 loading 会同时 disabled），
               必须在**旁边**给可见原因，⛔ 不只靠 tooltip / 只靠转圈图标。 -->
          <span v-if="loading" class="refresh-reason" role="status">正在加载成本数据…</span>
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
      <div class="trend-chart-container">
        <!-- 加载状态 -->
        <div v-if="loadingTrend" class="chart-loading">
          <el-icon class="is-loading"><Loading /></el-icon>
          <p>加载中...</p>
        </div>

        <!-- 空状态 -->
        <div
          v-else-if="!costTrend || costTrend.length === 0"
          class="chart-empty"
        >
          <el-icon><TrendCharts /></el-icon>
          <p>暂无趋势数据</p>
        </div>

        <!-- 图表容器 -->
        <div v-else class="trend-chart-content">
          <v-chart class="chart" :option="trendOption" autoresize />
        </div>
      </div>
    </div>

    <!-- API调用统计 -->
    <div class="api-stats-section">
      <h4>API调用统计</h4>
      <!-- A-G2：无调用数据时给中文空状态文案，原先直接渲染空列表 = 标题下空白卡片 -->
      <div v-if="!apiStats || apiStats.length === 0" class="api-stats-empty">
        暂无调用数据
      </div>
      <div v-else class="api-stats-list">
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
            :stroke-width="6"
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
import { createLogger } from "@/utils/logger";
const log = createLogger("CostMonitor");
import { ref, reactive, onMounted, watch, computed, onScopeDispose } from "vue";
import { ElMessage } from "element-plus";
import {
  isUnauthenticatedError,
  isSessionExpiredError,
  markSessionExpired,
} from "@/utils/auth-expiry";
import {
  Money,
  Refresh,
  TrendCharts,
  Connection,
  Warning,
  Loading,
} from "@element-plus/icons-vue";
import api from "@/api";

// ECharts
import { use, graphic } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { BarChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
} from "echarts/components";
import VChart from "vue-echarts";

use([
  CanvasRenderer,
  BarChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
]);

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
/**
 * N4：趋势区独立加载标记。
 *
 * Why：原先三个请求（summary → trend → alerts）串行 await，趋势区一直挂着 `loading`，
 * 必须等 alerts 也回来才收敛 ⇒ 趋势区「加载中...」停留数秒才变「暂无趋势数据」。
 * 拆成「趋势请求自己落地即收敛」后，趋势区在自身请求返回的那一刻就出空态或图表。
 *
 * ⛔ 初值必须是 `true`，不能是 `false`。
 * Why：`loadCostData()` 是在 `onMounted` 里才调用的，而 Vue 的首次渲染早于
 * onMounted。若初值为 false，首帧 `costTrend` 还是 `[]` ⇒ 命中
 * `v-else-if="!costTrend || costTrend.length === 0"` ⇒ 先闪一帧「暂无趋势数据」，
 * 紧接着 onMounted 把 loadingTrend 翻成 true ⇒ 跳回「加载中...」⇒ 再变回空态。
 * 那是「空态 → 加载中 → 空态」的反向闪烁，与本卡要消灭的 N4 属同一缺陷族。
 * 首帧必然是「请求还没发出去」的状态，所以初值 true 才是这一刻的事实描述。
 */
const loadingTrend = ref(true);
const timeRange = ref("today");

// N6 卸载守卫：组件卸载（effect scope 销毁）后返回的请求不再弹 toast，
// 避免用户快速切页时的竞态误报。必须在 setup 同步阶段注册。
let isDisposed = false;
onScopeDispose(() => {
  isDisposed = true;
});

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
  if (percentage >= 50) return "#ef4444"; // var(--error)
  if (percentage >= 30) return "#f59e0b"; // var(--warning)
  return "#10b981"; // var(--success)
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

// ECharts 趋势图配置
const trendOption = computed(() => {
  const isDark = document.documentElement.classList.contains("dark");
  const textColor = isDark ? "#e2e8f0" : "#374151";
  const axisColor = isDark ? "#475569" : "#cbd5e1";

  return {
    backgroundColor: "transparent",
    tooltip: {
      trigger: "axis",
      backgroundColor: isDark ? "#1e293b" : "#ffffff",
      borderColor: isDark ? "#334155" : "#e2e8f0",
      textStyle: { color: textColor },
      formatter: (params) => {
        const item = params[0];
        const dataItem = costTrend.value[item.dataIndex];
        return `
          <div style="font-weight:bold;margin-bottom:4px;">${item.name}</div>
          <div>成本: ¥${item.value}</div>
          <div style="font-size:12px;opacity:0.8">调用: ${dataItem?.calls || 0}次</div>
        `;
      },
    },
    grid: {
      left: "3%",
      right: "4%",
      bottom: "3%",
      top: "15%",
    },
    xAxis: {
      type: "category",
      data: costTrend.value.map((item) => {
        const date = new Date(item.date);
        return `${date.getMonth() + 1}/${date.getDate()}`;
      }),
      axisLine: { lineStyle: { color: axisColor } },
      axisLabel: { color: textColor },
      axisTick: { show: false },
    },
    yAxis: {
      type: "value",
      splitLine: {
        lineStyle: {
          type: "dashed",
          color: axisColor,
          opacity: 0.3,
        },
      },
      axisLabel: { color: textColor },
    },
    series: [
      {
        name: "成本",
        type: "bar",
        barWidth: "40%",
        data: costTrend.value.map((item) => item.cost),
        itemStyle: {
          borderRadius: [4, 4, 0, 0],
          color: new graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "#f59e0b" },
            { offset: 1, color: "#fcd34d" },
          ]),
        },
        emphasis: {
          itemStyle: {
            color: new graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: "#d97706" },
              { offset: 1, color: "#fbbf24" },
            ]),
          },
        },
      },
    ],
  };
});

// 加载成本数据
const loadCostData = async () => {
  try {
    loading.value = true;
    loadingTrend.value = true;

    // 收集各子请求的失败原因（不依赖 reject 值非空，避免 reject() 无参时被吞）
    // 注意：本文件是纯 JS 的 <script setup>（无 lang="ts"），不要写 TS 类型标注，
    // 否则 vue 编译器会报 "Missing initializer in const declaration" 使整个 SFC 解析失败。
    const failures = [];

    // N4：趋势区必须**自己的请求落地即收敛**，不能等其它请求。
    //
    // Why 不能只改成 Promise.allSettled：那仍要等三个请求**全部 settle** 才往下走，
    // 趋势区的收敛时机依旧被最慢的那个（alerts）拖着 ⇒ 用户仍看到「加载中...」数秒
    // 才变「暂无趋势数据」，缺陷形态没变，只是从「串行等待」变成「并行等齐」。
    // 所以趋势区单独挂自己的 finally：谁先回来谁先收敛。
    const trendTask = api.cost
      .getTrend({
        days:
          timeRange.value === "today" ? 7 : timeRange.value === "week" ? 7 : 30,
      })
      .then((trendResponse) => {
        costTrend.value = trendResponse?.data?.trend || [];
      })
      .catch((error) => {
        // 失败也要收敛到空态（不允许永远停在「加载中...」）
        failures.push(error);
      })
      .finally(() => {
        if (!isDisposed) loadingTrend.value = false;
      });

    const summaryTask = api.cost
      .getSummary({ time_range: timeRange.value })
      .then((summaryResponse) => {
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
      })
      .catch((error) => {
        failures.push(error);
      });

    const alertsTask = api.cost
      .getAlerts()
      .then((alertsResponse) => {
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
      })
      .catch((error) => {
        failures.push(error);
      });

    // 三个子任务各自 catch，因此这里 await 不会因单个失败提前 reject
    // （否则未完成的兄弟 promise 会变成 unhandled rejection）。
    await Promise.all([trendTask, summaryTask, alertsTask]);

    // 任一子请求失败仍按原口径报错（不因并行化而吞掉失败）
    if (failures.length > 0) {
      throw failures[0];
    }
  } catch (error) {
    // N6：区分「认证未就绪/会话过期」与「真故障」，且卸载后不弹。
    // - 已卸载 ⇒ 竞态误报，仅记日志，不弹 toast。
    // - 401 且请求没带 token ⇒ 进入首帘认证态尚未就绪，静默（不弹「加载成本数据失败」）。
    // - 401 但带了 token ⇒ token 确实失效，由 client.ts 拦截器走登录页常驻横幅，此处不重复弹。
    // - 其余（500/网络断开）⇒ 真故障，仍弹错误提示，不静默吞掉。
    if (isUnauthenticatedError(error) || isSessionExpiredError(error)) {
      if (isSessionExpiredError(error)) {
        // 兜底：拦截器已 markSessionExpired，这里幂等再标一次确保横幅出现
        markSessionExpired();
      }
      log.error("加载成本数据：认证未就绪/会话过期（401）", error);
    } else if (!isDisposed) {
      log.error("加载成本数据失败:", error);
      ElMessage.error("加载成本数据失败");
    } else {
      log.error("加载成本数据失败（组件已卸载，静默）", error);
    }
  } finally {
    if (!isDisposed) {
      loading.value = false;
      // 兜底：任何路径都不允许趋势区停在「加载中...」
      loadingTrend.value = false;
    }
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
  overflow: hidden;
  backdrop-filter: blur(10px);
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid rgba(229, 231, 235, 0.6);
  background: rgba(255, 255, 255, 0.8);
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
  }

  :deep(.el-card__body) {
    padding: 24px;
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
    }

    &:hover {
      background: rgba(30, 41, 59, 0.9);
      border-color: rgba(96, 165, 250, 0.4);
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);
    }
  }
}

/* 内部玻璃面板样式 */
.cost-stat-item,
.trend-chart-container,
.api-stat-item {
  background: rgba(255, 255, 255, 0.4);
  backdrop-filter: blur(4px);
  border: 1px solid rgba(0, 0, 0, 0.03);

  .dark & {
    background: rgba(0, 0, 0, 0.2);
    border-color: rgba(255, 255, 255, 0.05);
  }
}

.cost-overview {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 24px;

  .cost-stat-item {
    padding: 20px;
    border-radius: 12px;
    text-align: center;
    transition: all 0.3s ease;

    &:hover {
      transform: translateY(-2px);
      background: rgba(255, 255, 255, 0.6);
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
      .dark & {
        background: rgba(255, 255, 255, 0.05);
      }
    }

    .stat-label {
      font-size: 13px;
      color: #6b7280;
      margin-bottom: 10px;
      font-weight: 700;
      letter-spacing: 0.5px;
      text-transform: uppercase;
      .dark & {
        color: #94a3b8;
      }
    }

    .stat-value {
      font-size: 28px;
      font-weight: 800;
      margin-bottom: 6px;
      line-height: 1.2;
      background: transparent !important;

      &.primary {
        color: #3b82f6;
        .dark & {
          color: #60a5fa;
        }
      }
      &.success {
        color: #10b981;
        .dark & {
          color: #34d399;
        }
      }
      &.warning {
        color: #f59e0b;
        .dark & {
          color: #fbbf24;
        }
      }
      &.danger {
        color: #ef4444;
        .dark & {
          color: #f87171;
        }
      }
    }

    .stat-detail {
      font-size: 12px;
      color: #9ca3af;
      font-weight: 600;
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

.trend-chart-container {
  min-height: 240px;
  border-radius: 12px;
  overflow: hidden;
  position: relative;
  padding: 16px;
}

.trend-chart-content,
.chart {
  width: 100%;
  height: 240px;
}

.chart-loading,
.chart-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 240px;
  color: #9ca3af;

  .el-icon {
    font-size: 48px;
    margin-bottom: 12px;
    opacity: 0.5;
  }

  p {
    margin: 0;
    font-size: 14px;
  }
}

/* A-G2：API 调用统计无数据时的中文空状态文案样式 */
.api-stats-empty {
  padding: 24px 16px;
  text-align: center;
  font-size: 13px;
  color: var(--text-secondary, #6b7280);
}

.api-stats-list {
  display: flex;
  flex-direction: column;
  gap: 12px;

  .api-stat-item {
    padding: 12px 16px;
    border-radius: 12px;
    transition: all 0.2s ease;

    &:hover {
      background: rgba(255, 255, 255, 0.6);
      transform: translateX(4px);
      .dark & {
        background: rgba(255, 255, 255, 0.05);
      }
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
          color: #6b7280;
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

/* 玻璃拟态输入框和按钮 */
.glass-input {
  :deep(.el-input__wrapper) {
    /* A-G3：原 rgba(255,255,255,0.5) 半透明白 + 共享规则给的 #fff 文字
       ⇒ 白字叠近白底。这里改实心白底，并把内部文字/图标显式压成深色。 */
    background: #ffffff !important;
    backdrop-filter: blur(8px);
    box-shadow: none !important;
    border: 1px solid #ffffff !important;

    .dark & {
      background: rgba(0, 0, 0, 0.3) !important;
      border-color: rgba(255, 255, 255, 0.1) !important;
    }
  }

  :deep(.el-input__inner) {
    color: #1f2937 !important;

    .dark & {
      color: #e2e8f0 !important;
    }
  }

  :deep(.el-select__caret),
  :deep(.el-input__suffix .el-icon) {
    color: #6b7280 !important;

    .dark & {
      color: #94a3b8 !important;
    }
  }
}

.glass-button {
  /* A-G3：原为半透明白 `rgba(255,255,255,0.5)`，压在深色渐变头部上会被染成灰调，
     看起来像"禁用态"（QA 复验：「成本监控 刷新 置灰且无原因」）。
     改为实心白底 + 深色字，与 `.unified-card-header .header-actions .el-button`
     共享口径一致：正常态是可点的实心按钮，只有加载中才变灰并给可见原因。 */
  background: #ffffff !important;
  backdrop-filter: blur(8px) !important;
  border: 1px solid #ffffff !important;
  color: #1f2937 !important;

  .dark & {
    background: rgba(0, 0, 0, 0.3) !important;
    border-color: rgba(255, 255, 255, 0.1) !important;
    color: #e2e8f0 !important;
  }

  &:hover {
    background: #f8f9ff !important;
    border-color: #f8f9ff !important;
    color: #3b82f6 !important;
    .dark & {
      background: rgba(59, 130, 246, 0.2) !important;
      color: #60a5fa !important;
    }
  }
}

/* A-G3：刷新置灰时的可见原因（放在按钮旁边） */
.refresh-reason {
  font-size: 12px;
  line-height: 1.2;
  color: #ffffff;
  opacity: 0.92;
  white-space: nowrap;
}

@media (max-width: 768px) {
  .cost-overview {
    grid-template-columns: 1fr;
  }
}
</style>
