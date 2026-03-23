<template>
  <div class="monitoring-dashboard">
    <div class="dashboard-header">
      <h2>性能监控仪表板</h2>
      <div class="dashboard-controls">
        <el-select v-model="timeRange" @change="refreshData">
          <el-option label="最近1小时" value="1h" />
          <el-option label="最近24小时" value="24h" />
          <el-option label="最近7天" value="7d" />
          <el-option label="最近30天" value="30d" />
        </el-select>
        <el-button :loading="loading" @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div class="dashboard-grid">
      <!-- Core Web Vitals -->
      <div class="dashboard-card">
        <h3>Core Web Vitals</h3>
        <div class="metrics-grid">
          <div class="metric-item" :class="getMetricStatus('lcp')">
            <div class="metric-label">LCP</div>
            <div class="metric-value">{{ formatMetric(metrics.lcp) }}ms</div>
            <div class="metric-trend" :class="getTrendClass(trends.lcp)">
              <el-icon
                ><ArrowUp v-if="trends.lcp > 0" /><ArrowDown v-else
              /></el-icon>
              {{ Math.abs(trends.lcp) }}%
            </div>
          </div>
          <div class="metric-item" :class="getMetricStatus('fid')">
            <div class="metric-label">FID</div>
            <div class="metric-value">{{ formatMetric(metrics.fid) }}ms</div>
            <div class="metric-trend" :class="getTrendClass(trends.fid)">
              <el-icon
                ><ArrowUp v-if="trends.fid > 0" /><ArrowDown v-else
              /></el-icon>
              {{ Math.abs(trends.fid) }}%
            </div>
          </div>
          <div class="metric-item" :class="getMetricStatus('cls')">
            <div class="metric-label">CLS</div>
            <div class="metric-value">{{ formatMetric(metrics.cls, 3) }}</div>
            <div class="metric-trend" :class="getTrendClass(trends.cls)">
              <el-icon
                ><ArrowUp v-if="trends.cls > 0" /><ArrowDown v-else
              /></el-icon>
              {{ Math.abs(trends.cls) }}%
            </div>
          </div>
        </div>
      </div>

      <!-- 性能图表 -->
      <div class="dashboard-card chart-card">
        <h3>性能趋势</h3>
        <div ref="performanceChart" class="chart-container"></div>
      </div>

      <!-- 错误统计 -->
      <div class="dashboard-card">
        <h3>错误统计</h3>
        <div class="error-stats">
          <div class="error-item">
            <span class="error-type">JavaScript 错误</span>
            <span class="error-count">{{ errorStats.javascript }}</span>
          </div>
          <div class="error-item">
            <span class="error-type">网络错误</span>
            <span class="error-count">{{ errorStats.network }}</span>
          </div>
          <div class="error-item">
            <span class="error-type">资源错误</span>
            <span class="error-count">{{ errorStats.resource }}</span>
          </div>
          <div class="error-item">
            <span class="error-type">Promise 错误</span>
            <span class="error-count">{{ errorStats.promise }}</span>
          </div>
        </div>
      </div>

      <!-- 用户行为 -->
      <div class="dashboard-card">
        <h3>用户行为</h3>
        <div class="behavior-stats">
          <div class="behavior-item">
            <div class="behavior-label">页面浏览量</div>
            <div class="behavior-value">{{ behaviorStats.pageViews }}</div>
          </div>
          <div class="behavior-item">
            <div class="behavior-label">平均会话时长</div>
            <div class="behavior-value">
              {{ formatDuration(behaviorStats.avgSessionDuration) }}
            </div>
          </div>
          <div class="behavior-item">
            <div class="behavior-label">跳出率</div>
            <div class="behavior-value">
              {{ formatPercentage(behaviorStats.bounceRate) }}
            </div>
          </div>
          <div class="behavior-item">
            <div class="behavior-label">交互次数</div>
            <div class="behavior-value">{{ behaviorStats.interactions }}</div>
          </div>
        </div>
      </div>

      <!-- 实时监控 -->
      <div class="dashboard-card">
        <h3>实时监控</h3>
        <div class="realtime-stats">
          <div class="realtime-item">
            <div class="realtime-label">在线用户</div>
            <div class="realtime-value">{{ realtimeStats.activeUsers }}</div>
          </div>
          <div class="realtime-item">
            <div class="realtime-label">当前页面加载</div>
            <div class="realtime-value">{{ realtimeStats.currentLoads }}</div>
          </div>
          <div class="realtime-item">
            <div class="realtime-label">错误率</div>
            <div
              class="realtime-value"
              :class="{ 'error-high': realtimeStats.errorRate > 0.05 }"
            >
              {{ formatPercentage(realtimeStats.errorRate) }}
            </div>
          </div>
        </div>
      </div>

      <!-- 资源分析 -->
      <div class="dashboard-card chart-card">
        <h3>资源分析</h3>
        <div ref="resourceChart" class="chart-container"></div>
      </div>
    </div>

    <!-- 详细数据表格 -->
    <div class="dashboard-table">
      <el-tabs v-model="activeTab">
        <el-tab-pane label="性能数据" name="performance">
          <el-table :data="performanceData" style="width: 100%">
            <el-table-column prop="timestamp" label="时间" width="180">
              <template #default="{ row }">
                {{ formatTimestamp(row.timestamp) }}
              </template>
            </el-table-column>
            <el-table-column prop="url" label="页面" />
            <el-table-column prop="lcp" label="LCP (ms)" width="100" />
            <el-table-column prop="fid" label="FID (ms)" width="100" />
            <el-table-column prop="cls" label="CLS" width="100">
              <template #default="{ row }">
                {{ row.cls?.toFixed(3) }}
              </template>
            </el-table-column>
            <el-table-column
              prop="loadTime"
              label="加载时间 (ms)"
              width="120"
            />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="错误日志" name="errors">
          <el-table :data="errorData" style="width: 100%">
            <el-table-column prop="timestamp" label="时间" width="180">
              <template #default="{ row }">
                {{ formatTimestamp(row.timestamp) }}
              </template>
            </el-table-column>
            <el-table-column prop="type" label="类型" width="120">
              <template #default="{ row }">
                <el-tag :type="getErrorTagType(row.type)">{{
                  row.type
                }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="message" label="错误信息" />
            <el-table-column prop="url" label="页面" width="200" />
            <el-table-column label="操作" width="100">
              <template #default="{ row }">
                <el-button size="small" @click="showErrorDetail(row)"
                  >详情</el-button
                >
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="用户行为" name="behavior">
          <el-table :data="behaviorData" style="width: 100%">
            <el-table-column prop="timestamp" label="时间" width="180">
              <template #default="{ row }">
                {{ formatTimestamp(row.timestamp) }}
              </template>
            </el-table-column>
            <el-table-column prop="sessionId" label="会话ID" width="200" />
            <el-table-column prop="eventType" label="事件类型" width="120" />
            <el-table-column prop="url" label="页面" />
            <el-table-column prop="details" label="详情" />
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 错误详情对话框 -->
    <el-dialog v-model="errorDetailVisible" title="错误详情" width="80%">
      <div v-if="selectedError" class="error-detail">
        <div class="error-info">
          <h4>基本信息</h4>
          <p><strong>类型:</strong> {{ selectedError.type }}</p>
          <p><strong>消息:</strong> {{ selectedError.message }}</p>
          <p>
            <strong>时间:</strong>
            {{ formatTimestamp(selectedError.timestamp) }}
          </p>
          <p><strong>页面:</strong> {{ selectedError.url }}</p>
        </div>

        <div v-if="selectedError.stack" class="error-stack">
          <h4>堆栈跟踪</h4>
          <pre>{{ selectedError.stack }}</pre>
        </div>

        <div v-if="selectedError.context" class="error-context">
          <h4>上下文信息</h4>
          <pre>{{ JSON.stringify(selectedError.context, null, 2) }}</pre>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("MonitoringDashboard");
import { ref, reactive, onMounted, onUnmounted, nextTick } from "vue";
import * as echarts from "echarts";
import { PERFORMANCE_CONFIG } from "@/config/monitoring";

// 响应式数据
const loading = ref(false);
const timeRange = ref("24h");
const activeTab = ref("performance");
const errorDetailVisible = ref(false);
const selectedError = ref(null);

// 图表引用
const performanceChart = ref(null);
const resourceChart = ref(null);
let performanceChartInstance = null;
let resourceChartInstance = null;

// 监控数据
const metrics = reactive({
  lcp: 0,
  fid: 0,
  cls: 0,
});

const trends = reactive({
  lcp: 0,
  fid: 0,
  cls: 0,
});

const errorStats = reactive({
  javascript: 0,
  network: 0,
  resource: 0,
  promise: 0,
});

const behaviorStats = reactive({
  pageViews: 0,
  avgSessionDuration: 0,
  bounceRate: 0,
  interactions: 0,
});

const realtimeStats = reactive({
  activeUsers: 0,
  currentLoads: 0,
  errorRate: 0,
});

const performanceData = ref([]);
const errorData = ref([]);
const behaviorData = ref([]);

// 定时器
let refreshTimer = null;

// 生命周期
onMounted(() => {
  initCharts();
  loadData();
  startAutoRefresh();
});

onUnmounted(() => {
  stopAutoRefresh();
  destroyCharts();
});

// 方法
const initCharts = async () => {
  await nextTick();

  if (performanceChart.value) {
    performanceChartInstance = echarts.init(performanceChart.value);
    updatePerformanceChart();
  }

  if (resourceChart.value) {
    resourceChartInstance = echarts.init(resourceChart.value);
    updateResourceChart();
  }
};

const destroyCharts = () => {
  if (performanceChartInstance) {
    performanceChartInstance.dispose();
    performanceChartInstance = null;
  }

  if (resourceChartInstance) {
    resourceChartInstance.dispose();
    resourceChartInstance = null;
  }
};

const updatePerformanceChart = () => {
  if (!performanceChartInstance) return;

  const option = {
    title: {
      text: "Core Web Vitals 趋势",
    },
    tooltip: {
      trigger: "axis",
    },
    legend: {
      data: ["LCP", "FID", "CLS"],
    },
    xAxis: {
      type: "category",
      data: generateTimeLabels(),
    },
    yAxis: [
      {
        type: "value",
        name: "时间 (ms)",
        position: "left",
      },
      {
        type: "value",
        name: "CLS",
        position: "right",
        max: 1,
      },
    ],
    series: [
      {
        name: "LCP",
        type: "line",
        data: generateMockData(24, 1000, 4000),
        yAxisIndex: 0,
      },
      {
        name: "FID",
        type: "line",
        data: generateMockData(24, 50, 300),
        yAxisIndex: 0,
      },
      {
        name: "CLS",
        type: "line",
        data: generateMockData(24, 0, 0.5),
        yAxisIndex: 1,
      },
    ],
  };

  performanceChartInstance.setOption(option);
};

const updateResourceChart = () => {
  if (!resourceChartInstance) return;

  const option = {
    title: {
      text: "资源类型分布",
    },
    tooltip: {
      trigger: "item",
    },
    series: [
      {
        name: "资源大小",
        type: "pie",
        radius: "50%",
        data: [
          { value: 1048, name: "JavaScript" },
          { value: 735, name: "CSS" },
          { value: 580, name: "图片" },
          { value: 484, name: "字体" },
          { value: 300, name: "其他" },
        ],
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: "rgba(0, 0, 0, 0.5)",
          },
        },
      },
    ],
  };

  resourceChartInstance.setOption(option);
};

const loadData = async () => {
  loading.value = true;

  try {
    // 模拟数据加载
    await new Promise((resolve) => setTimeout(resolve, 1000));

    // 更新指标
    metrics.lcp = 2340;
    metrics.fid = 85;
    metrics.cls = 0.12;

    // 更新趋势
    trends.lcp = -5.2;
    trends.fid = 12.8;
    trends.cls = -8.1;

    // 更新错误统计
    errorStats.javascript = 23;
    errorStats.network = 8;
    errorStats.resource = 5;
    errorStats.promise = 12;

    // 更新行为统计
    behaviorStats.pageViews = 1547;
    behaviorStats.avgSessionDuration = 245000;
    behaviorStats.bounceRate = 0.34;
    behaviorStats.interactions = 892;

    // 更新实时统计
    realtimeStats.activeUsers = 47;
    realtimeStats.currentLoads = 12;
    realtimeStats.errorRate = 0.023;

    // 更新表格数据
    performanceData.value = generateMockPerformanceData();
    errorData.value = generateMockErrorData();
    behaviorData.value = generateMockBehaviorData();
  } catch (error) {
    log.error("Failed to load monitoring data:", error);
  } finally {
    loading.value = false;
  }
};

const refreshData = () => {
  loadData();
  updatePerformanceChart();
  updateResourceChart();
};

const startAutoRefresh = () => {
  refreshTimer = setInterval(() => {
    loadData();
  }, 30000); // 30秒自动刷新
};

const stopAutoRefresh = () => {
  if (refreshTimer) {
    clearInterval(refreshTimer);
    refreshTimer = null;
  }
};

const getMetricStatus = (metric) => {
  const value = metrics[metric];
  const thresholds = PERFORMANCE_CONFIG.thresholds[metric];

  if (value <= thresholds.good) return "good";
  if (value <= thresholds.needsImprovement) return "needs-improvement";
  return "poor";
};

const getTrendClass = (trend) => {
  return trend > 0 ? "trend-up" : "trend-down";
};

const formatMetric = (value, decimals = 0) => {
  return value?.toFixed(decimals) || "0";
};

const formatDuration = (ms) => {
  const minutes = Math.floor(ms / 60000);
  const seconds = Math.floor((ms % 60000) / 1000);
  return `${minutes}:${seconds.toString().padStart(2, "0")}`;
};

const formatPercentage = (value) => {
  return `${(value * 100).toFixed(1)}%`;
};

const formatTimestamp = (timestamp) => {
  return new Date(timestamp).toLocaleString();
};

const getErrorTagType = (type) => {
  const typeMap = {
    javascript: "danger",
    network: "warning",
    resource: "info",
    promise: "danger",
  };
  return typeMap[type] || "info";
};

const showErrorDetail = (error) => {
  selectedError.value = error;
  errorDetailVisible.value = true;
};

// 辅助函数
const generateTimeLabels = () => {
  const labels = [];
  const now = new Date();
  for (let i = 23; i >= 0; i--) {
    const time = new Date(now.getTime() - i * 60 * 60 * 1000);
    labels.push(time.getHours() + ":00");
  }
  return labels;
};

const generateMockData = (count, min, max) => {
  return Array.from({ length: count }, () =>
    Math.floor(Math.random() * (max - min) + min),
  );
};

const generateMockPerformanceData = () => {
  return Array.from({ length: 20 }, (_, i) => ({
    timestamp: Date.now() - i * 60000,
    url: `/page-${i + 1}`,
    lcp: Math.floor(Math.random() * 3000 + 1000),
    fid: Math.floor(Math.random() * 200 + 50),
    cls: Math.random() * 0.3,
    loadTime: Math.floor(Math.random() * 2000 + 500),
  }));
};

const generateMockErrorData = () => {
  const types = ["javascript", "network", "resource", "promise"];
  return Array.from({ length: 15 }, (_, i) => ({
    timestamp: Date.now() - i * 120000,
    type: types[Math.floor(Math.random() * types.length)],
    message: `Error message ${i + 1}`,
    url: `/page-${Math.floor(Math.random() * 10) + 1}`,
    stack: `Error stack trace ${i + 1}`,
    context: { userId: `user-${i}`, sessionId: `session-${i}` },
  }));
};

const generateMockBehaviorData = () => {
  const events = ["click", "scroll", "pageView", "formSubmit"];
  return Array.from({ length: 25 }, (_, i) => ({
    timestamp: Date.now() - i * 30000,
    sessionId: `session-${Math.floor(i / 5)}`,
    eventType: events[Math.floor(Math.random() * events.length)],
    url: `/page-${Math.floor(Math.random() * 5) + 1}`,
    details: `Event details ${i + 1}`,
  }));
};
</script>

<style scoped>
.monitoring-dashboard {
  padding: 20px;
  background: #f5f7fa;
  min-height: 100vh;
}

.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 20px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.dashboard-header h2 {
  margin: 0;
  color: #303133;
}

.dashboard-controls {
  display: flex;
  gap: 12px;
  align-items: center;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

.dashboard-card {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.dashboard-card h3 {
  margin: 0 0 16px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.chart-card {
  grid-column: span 2;
}

.chart-container {
  height: 300px;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.metric-item {
  text-align: center;
  padding: 16px;
  border-radius: 6px;
  border: 2px solid transparent;
}

.metric-item.good {
  background: #f0f9ff;
  border-color: #10b981;
}

.metric-item.needs-improvement {
  background: #fffbeb;
  border-color: #f59e0b;
}

.metric-item.poor {
  background: #fef2f2;
  border-color: #ef4444;
}

.metric-label {
  font-size: 12px;
  color: #6b7280;
  margin-bottom: 4px;
}

.metric-value {
  font-size: 24px;
  font-weight: 600;
  color: #111827;
  margin-bottom: 4px;
}

.metric-trend {
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
}

.trend-up {
  color: #ef4444;
}

.trend-down {
  color: #10b981;
}

.error-stats,
.behavior-stats,
.realtime-stats {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.error-item,
.behavior-item,
.realtime-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f3f4f6;
}

.error-item:last-child,
.behavior-item:last-child,
.realtime-item:last-child {
  border-bottom: none;
}

.error-type,
.behavior-label,
.realtime-label {
  color: #6b7280;
  font-size: 14px;
}

.error-count,
.behavior-value,
.realtime-value {
  font-weight: 600;
  color: #111827;
}

.error-high {
  color: #ef4444 !important;
}

.dashboard-table {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.error-detail {
  max-height: 60vh;
  overflow-y: auto;
}

.error-info,
.error-stack,
.error-context {
  margin-bottom: 20px;
}

.error-info h4,
.error-stack h4,
.error-context h4 {
  margin: 0 0 10px 0;
  color: #303133;
}

.error-stack pre,
.error-context pre {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 4px;
  font-size: 12px;
  overflow-x: auto;
}

@media (max-width: 768px) {
  .dashboard-grid {
    grid-template-columns: 1fr;
  }

  .chart-card {
    grid-column: span 1;
  }

  .metrics-grid {
    grid-template-columns: 1fr;
  }

  .dashboard-header {
    flex-direction: column;
    gap: 16px;
    align-items: stretch;
  }
}
</style>
