<template>
  <div class="system-monitor">
    <el-card class="monitor-card" shadow="hover">
      <template #header>
        <div class="monitor-header">
          <div class="monitor-header-left">
            <span class="monitor-title">系统监控</span>
            <span class="monitor-subtitle"
              >服务调用 · 成本 · 告警 · 系统资源</span
            >
          </div>
          <div class="monitor-header-actions">
            <el-select
              v-model="costPeriod"
              size="small"
              style="width: 110px"
              @change="loadCost"
            >
              <el-option label="今日" value="day" />
              <el-option label="本月" value="month" />
            </el-select>
            <el-button size="small" :loading="loading" @click="loadAll">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <div v-loading="loading" class="monitor-body">
        <!-- 概览卡片 -->
        <div class="overview-grid">
          <div class="overview-item">
            <div class="ov-label">CPU 使用率</div>
            <!--
              B-G1：同一 CPU 指标全站只出现一次、口径一致。
              缺陷：文字走 toFixed(1)（1.1%）而 el-progress 默认 show-text 走 Math.round（1%），
              同一卡片并列两个数字，用户无法判断哪个是真的。
              修复：文字统一一位小数；进度条只表达长度（show-text=false），不再输出第二个数字。
            -->
            <div class="ov-value">{{ cpuPercentLabel }}</div>
            <el-progress
              :percentage="cpuPercentRounded"
              :show-text="false"
              :stroke-width="6"
              :color="
                system.cpu && system.cpu.percent_total > 80
                  ? '#e74c3c'
                  : '#2ecc71'
              "
            />
          </div>
          <div class="overview-item">
            <div class="ov-label">内存使用</div>
            <div class="ov-value">
              {{ system.memory ? Math.round(system.memory.percent) : "-" }}%
            </div>
            <el-progress
              :percentage="
                system.memory ? Math.round(system.memory.percent) : 0
              "
              :stroke-width="6"
              :color="
                system.memory && system.memory.percent > 85
                  ? '#e74c3c'
                  : '#2ecc71'
              "
            />
          </div>
          <div class="overview-item">
            <div class="ov-label">磁盘使用</div>
            <div class="ov-value">
              {{ system.disk ? Math.round(system.disk.percent) : "-" }}%
            </div>
            <el-progress
              :percentage="system.disk ? Math.round(system.disk.percent) : 0"
              :stroke-width="6"
              :color="
                system.disk && system.disk.percent > 85 ? '#e74c3c' : '#2ecc71'
              "
            />
          </div>
          <div class="overview-item">
            <div class="ov-label">
              {{ costPeriod === "month" ? "本月成本" : "今日成本" }}
            </div>
            <div class="ov-value">
              {{ cost.total_cost != null ? `¥${cost.total_cost}` : "-" }}
            </div>
            <div v-if="cost.percentage != null" class="ov-sub">
              预算 {{ cost.percentage }}%
            </div>
            <div v-else class="ov-sub">-</div>
          </div>
        </div>

        <!-- 服务调用表格 -->
        <div class="section">
          <h4 class="section-title">服务调用统计</h4>
          <!-- B-G2：只用一套中文空态文案，避免英文 No Data / 中文并存的二层空态 -->
          <el-table
            v-if="serviceRows.length"
            :data="serviceRows"
            size="small"
            border
          >
            <el-table-column
              prop="service"
              label="服务"
              width="130"
              show-overflow-tooltip
            />
            <el-table-column
              prop="endpoint"
              label="端点"
              min-width="160"
              show-overflow-tooltip
            />
            <el-table-column prop="total" label="调用数" width="90" />
            <el-table-column label="成功率" width="90">
              <template #default="{ row }">
                <el-tag
                  :type="
                    row.successRate > 90
                      ? 'success'
                      : row.successRate > 60
                        ? 'warning'
                        : 'danger'
                  "
                  size="small"
                >
                  {{ row.successRate }}%
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="avgDuration" label="平均耗时" width="100" />
            <el-table-column prop="totalCost" label="成本" width="100" />
          </el-table>
          <el-empty v-else description="暂无服务调用数据" :image-size="60" />
        </div>

        <!-- 告警列表 -->
        <div class="section">
          <h4 class="section-title">最近告警</h4>
          <el-empty
            v-if="!loading && alerts.length === 0"
            description="暂无告警"
            :image-size="60"
          />
          <el-table v-else :data="alerts" size="small" border>
            <el-table-column label="级别" width="100">
              <template #default="{ row }">
                <el-tag :type="getAlertType(row.level)" size="small">{{
                  getAlertLevelLabel(row.level)
                }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="message"
              label="消息"
              min-width="220"
              show-overflow-tooltip
            />
            <el-table-column label="时间" width="160">
              <template #default="{ row }">{{
                formatTime(row.created_at || row.timestamp)
              }}</template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
/**
 * SystemMonitor - 系统监控面板
 *
 * @description 展示后端真实监控数据（服务调用指标 / 成本摘要 / 告警 / 系统资源）
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("SystemMonitor");
import { ref, reactive, computed, onMounted } from "vue";
import { Refresh } from "@element-plus/icons-vue";
import { monitoring } from "@/api/modules/monitoringApi";
import { formatCpuPercent, cpuBarPercent } from "@/utils/cpu-metric";

const loading = ref(false);
const costPeriod = ref("month");
const system = ref({});
const cost = reactive({});
const alerts = ref([]);
const metricMap = ref({});

const serviceRows = computed(() => {
  return Object.values(metricMap.value || {}).map((m) => ({
    service: m.service_name,
    endpoint: m.endpoint,
    total: m.total_calls,
    successRate: (m.success_rate * 100).toFixed(1),
    avgDuration: `${(m.average_duration * 1000).toFixed(0)}ms`,
    totalCost: m.total_cost != null ? `¥${m.total_cost}` : "-",
  }));
});

// B-G1：CPU 使用率口径统一走 utils/cpu-metric（唯一格式化入口）——
// 文字一位小数、进度条只取条宽，不再各自 toFixed/Math.round 造出两个数字。
const cpuPercentLabel = computed(() =>
  formatCpuPercent(system.value?.cpu?.percent_total),
);
const cpuPercentRounded = computed(() =>
  cpuBarPercent(system.value?.cpu?.percent_total),
);

const getAlertType = (level) => {
  const map = {
    critical: "danger",
    warning: "warning",
    info: "info",
    error: "danger",
  };
  return map[String(level).toLowerCase()] || "info";
};

// B-G1：告警级别中文标签，避免直接渲染英文 level
const getAlertLevelLabel = (level) => {
  const map = {
    critical: "严重",
    warning: "警告",
    info: "信息",
    error: "错误",
  };
  return map[String(level).toLowerCase()] || level;
};

const formatTime = (t) => {
  if (!t) return "-";
  try {
    return new Date(t).toLocaleString();
  } catch {
    return String(t);
  }
};

async function loadMetrics() {
  const res = await monitoring.metrics();
  if (res?.success) metricMap.value = res.metrics || {};
}

async function loadCost() {
  const res = await monitoring.costSummary(costPeriod.value);
  if (res?.success) Object.assign(cost, res.summary || {});
}

async function loadAlerts() {
  const res = await monitoring.alerts(10);
  if (res?.success) alerts.value = res.alerts || [];
}

async function loadSystem() {
  const res = await monitoring.systemInfo();
  if (res?.success) system.value = res.system;
}

async function loadAll() {
  loading.value = true;
  try {
    await Promise.all([loadMetrics(), loadCost(), loadAlerts(), loadSystem()]);
  } catch (err) {
    log.error("加载系统监控数据失败:", err);
  } finally {
    loading.value = false;
  }
}

onMounted(loadAll);
</script>

<style scoped>
.system-monitor {
  width: 100%;
}

.monitor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.monitor-header-left {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.monitor-title {
  font-weight: 600;
  font-size: 15px;
}

.monitor-subtitle {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.monitor-header-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.monitor-body {
  min-height: 200px;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.overview-item {
  padding: 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-fill-color-lighter);
}

.ov-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 6px;
}

.ov-value {
  font-size: 20px;
  font-weight: 600;
  margin-bottom: 6px;
}

.ov-sub {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.section {
  margin-top: 16px;
}

.section-title {
  margin-bottom: 8px;
  font-size: 14px;
  color: var(--el-text-color-primary);
}

@media (max-width: 768px) {
  .overview-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
