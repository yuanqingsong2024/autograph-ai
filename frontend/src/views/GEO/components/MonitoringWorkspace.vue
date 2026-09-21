<template>
  <div class="monitoring-workspace">
    <!-- 监测计划 -->
    <el-card shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <span>监测计划</span>
          <el-button type="primary" size="small" @click="openScheduleDialog">
            新建计划
          </el-button>
        </div>
      </template>
      <el-empty v-if="schedules.length === 0" description="暂无监测计划（先发布资产）" />
      <el-table v-else :data="schedules" size="small">
        <el-table-column prop="id" label="#" width="50" />
        <el-table-column prop="asset_version_id" label="资产版本" width="100" />
        <el-table-column prop="baseline_run_id" label="基线 Run" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="scheduleStatusTag(row.status)" size="small">
              {{ scheduleStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="next_run_at" label="下次执行" width="160">
          <template #default="{ row }">
            <span v-if="row.next_run_at">{{ formatDateTime(row.next_run_at) }}</span>
            <span v-else class="text-muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'active'"
              link
              type="primary"
              size="small"
              :loading="triggering === row.id"
              @click="triggerRetest(row)"
            >
              触发复测
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 五指标 -->
    <el-card shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <span>可见度指标</span>
          <div class="card-actions">
            <el-select
              v-model="sourceFilter"
              placeholder="来源"
              clearable
              size="small"
              style="width: 180px"
            >
              <el-option
                v-for="(label, value) in SOURCE_LABELS"
                :key="value"
                :label="label"
                :value="value"
              />
            </el-select>
            <el-button size="small" :loading="loadingMetrics" @click="loadMetrics">
              加载
            </el-button>
          </div>
        </div>
      </template>
      <el-empty
        v-if="!metrics"
        description="未测量——请选择基线 Run 并触发采样"
      />
      <el-row v-else :gutter="16" class="metrics-row">
        <el-col
          v-for="(meta, name) in METRIC_META"
          :key="name"
          :xs="12"
          :sm="8"
          :md="8"
          :lg="4"
          class="metrics-col"
        >
          <div class="metric-card" :class="{ 'metric-card--unmeasured': !metrics.metrics[name]?.measured }">
            <div class="metric-card__label">{{ meta.label }}</div>
            <div class="metric-card__value">
              <template v-if="metrics.metrics[name]?.measured">
                {{ formatMetric(name, metrics.metrics[name]?.value) }}
              </template>
              <template v-else>
                <span class="metric-card__unmeasured">未测量</span>
              </template>
            </div>
            <div class="metric-card__meta">
              分子 {{ metrics.metrics[name]?.numerator ?? 0 }} / 分母 {{ metrics.metrics[name]?.denominator ?? 0 }}
              <span v-if="metrics.metrics[name]?.excluded">
                · 排除 {{ metrics.metrics[name]?.excluded }}
              </span>
            </div>
          </div>
        </el-col>
      </el-row>
      <div v-if="metrics" class="metrics-delta">
        <el-divider />
        <div class="delta-title">与基线对比</div>
        <div v-if="metrics.delta" class="delta-grid">
          <div
            v-for="(meta, name) in METRIC_META"
            :key="name"
            class="delta-item"
          >
            <span class="delta-label">{{ meta.label }}</span>
            <span
              v-if="metrics.delta[name] !== null && metrics.delta[name] !== undefined"
              class="delta-value"
              :class="deltaClass(metrics.delta[name])"
            >
              {{ formatDelta(metrics.delta[name]) }}
            </span>
            <span v-else class="delta-value delta-value--na">未测量</span>
          </div>
        </div>
        <div v-else class="text-muted">需要同时提供基线与复测 Run 才能计算变化量</div>
      </div>
    </el-card>

    <!-- 报告 -->
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>报告导出</span>
          <div class="card-actions">
            <el-button
              size="small"
              type="primary"
              :loading="creatingReport"
              @click="createReport('json')"
            >
              导出 JSON
            </el-button>
            <el-button
              size="small"
              type="success"
              :loading="creatingReport"
              @click="createReport('csv')"
            >
              导出 CSV
            </el-button>
          </div>
        </div>
      </template>
      <el-empty v-if="reports.length === 0" description="暂无报告" />
      <el-table v-else :data="reports" size="small">
        <el-table-column prop="id" label="#" width="50" />
        <el-table-column prop="format" label="格式" width="80">
          <template #default="{ row }">
            <el-tag size="small">{{ row.format.toUpperCase() }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="reportStatusTag(row.status)" size="small">
              {{ reportStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="140">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button
              v-if="row.download_url"
              link
              type="primary"
              size="small"
              @click="downloadReport(row)"
            >
              下载
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新建监测计划对话框 -->
    <el-dialog v-model="scheduleDialogVisible" title="新建监测计划" width="520px">
      <el-form :model="scheduleForm" label-width="100px">
        <el-form-item label="资产版本" required>
          <el-select v-model="scheduleForm.asset_version_id" class="w-full" placeholder="选择已发布资产版本">
            <el-option
              v-for="asset in store.assets.filter((a) => a.status === 'published' || a.status === 'monitoring')"
              :key="asset.id"
              :label="`资产 #${asset.id} ${asset.title}`"
              :value="asset.current_version_id ?? undefined"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="基线 Run" required>
          <el-select v-model="scheduleForm.baseline_run_id" class="w-full" placeholder="选择基线采样 Run">
            <el-option
              v-for="run in store.samplingRuns.filter((r) => r.purpose === 'baseline' && r.status === 'succeeded')"
              :key="run.id"
              :label="`Run #${run.id} · ${SOURCE_LABELS[run.source_type] ?? run.source_type}`"
              :value="run.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="来源集合" required>
          <el-select v-model="scheduleForm.source_types" multiple class="w-full">
            <el-option
              v-for="(label, value) in SOURCE_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="间隔规则" required>
          <el-input v-model="scheduleForm.interval_rule" placeholder="如 daily 08:00 / weekly mon 09:00" />
        </el-form-item>
        <el-form-item label="时区">
          <el-input v-model="scheduleForm.timezone" placeholder="Asia/Shanghai" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="scheduleDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveSchedule">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { useGeoTrustedStore } from "@/stores/geo_trusted";
import {
  geoTrustedApi,
  SOURCE_LABELS,
  type SourceType,
  type MonitoringSchedule,
  type GEOMetrics,
  type ReportDetail,
} from "@/api/modules/geo_trusted";

const METRIC_META: Record<string, { label: string }> = {
  mention_rate: { label: "提及率" },
  first_recommend_rate: { label: "首推率" },
  average_rank: { label: "平均排名" },
  citation_rate: { label: "引用率" },
  fact_accuracy: { label: "事实准确率" },
};

const store = useGeoTrustedStore();

const schedules = ref<MonitoringSchedule[]>([]);
const reports = ref<ReportDetail[]>([]);
const metrics = ref<GEOMetrics | null>(null);
const sourceFilter = ref<string | null>(null);
const loadingMetrics = ref(false);
const creatingReport = ref(false);
const triggering = ref<number | null>(null);
const scheduleDialogVisible = ref(false);

const scheduleForm = ref({
  asset_version_id: null as number | null,
  baseline_run_id: null as number | null,
  source_types: [] as SourceType[],
  interval_rule: "daily 08:00",
  timezone: "Asia/Shanghai",
});

const campaignId = computed(() => store.currentCampaignId);

const baselineRunId = computed(() =>
  store.samplingRuns.find((r) => r.purpose === "baseline" && r.status === "succeeded")?.id ?? null
);

function scheduleStatusLabel(s: string): string {
  return { active: "启用", paused: "暂停", completed: "完成" }[s] ?? s;
}
function scheduleStatusTag(s: string): "success" | "warning" | "info" {
  const map: Record<string, "success" | "warning" | "info"> = { active: "success", paused: "warning", completed: "info" };
  return map[s] ?? "info";
}

function reportStatusLabel(s: string): string {
  return { queued: "排队中", running: "生成中", succeeded: "完成", failed: "失败" }[s] ?? s;
}
function reportStatusTag(s: string): "info" | "warning" | "success" | "danger" {
  const map: Record<string, "info" | "warning" | "success" | "danger"> = { queued: "info", running: "warning", succeeded: "success", failed: "danger" };
  return map[s] ?? "info";
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString("zh-CN", { hour12: false });
}

function formatMetric(name: string, value: number | null | undefined): string {
  if (value === null || value === undefined) return "未测量";
  if (name === "average_rank") return value.toFixed(2);
  return `${(value * 100).toFixed(1)}%`;
}

function formatDelta(value: number): string {
  if (Math.abs(value) < 1) return `${(value * 100).toFixed(1)}%`;
  return `+${value.toFixed(2)}`.replace("+-", "-");
}

function deltaClass(value: number): string {
  if (value > 0) return "delta-value--up";
  if (value < 0) return "delta-value--down";
  return "";
}

function openScheduleDialog(): void {
  scheduleForm.value = {
    asset_version_id: store.assets.find((a) => a.status === "published" || a.status === "monitoring")
      ?.current_version_id ?? null,
    baseline_run_id: baselineRunId.value,
    source_types: ["model_api", "manual_import", "browser_automation"],
    interval_rule: "daily 08:00",
    timezone: "Asia/Shanghai",
  };
  scheduleDialogVisible.value = true;
}

async function saveSchedule(): Promise<void> {
  if (!scheduleForm.value.asset_version_id) {
    ElMessage.warning("请选择资产版本");
    return;
  }
  if (!scheduleForm.value.baseline_run_id) {
    ElMessage.warning("请选择基线 Run");
    return;
  }
  if (scheduleForm.value.source_types.length === 0) {
    ElMessage.warning("请至少选择一种来源");
    return;
  }
  try {
    const schedule = await geoTrustedApi.createMonitoringSchedule({
      asset_version_id: scheduleForm.value.asset_version_id,
      baseline_run_id: scheduleForm.value.baseline_run_id,
      source_types: scheduleForm.value.source_types,
      interval_rule: scheduleForm.value.interval_rule,
      timezone: scheduleForm.value.timezone,
    });
    ElMessage.success("监测计划已创建");
    scheduleDialogVisible.value = false;
    await loadSchedules();
  } catch (err) {
    ElMessage.error((err as Error).message || "创建计划失败");
  }
}

async function loadSchedules(): Promise<void> {
  if (campaignId.value === null) return;
  try {
    const res = await geoTrustedApi.listMonitoringSchedules(campaignId.value);
    schedules.value = res.items;
  } catch (err) {
    ElMessage.error((err as Error).message || "获取计划失败");
  }
}

async function triggerRetest(schedule: MonitoringSchedule): Promise<void> {
  triggering.value = schedule.id;
  try {
    const run = await geoTrustedApi.triggerRetest(schedule.id);
    ElMessage.success(`复测已触发（Run #${run.id}）`);
  } catch (err) {
    ElMessage.error((err as Error).message || "触发复测失败");
  } finally {
    triggering.value = null;
  }
}

async function loadMetrics(): Promise<void> {
  if (campaignId.value === null || baselineRunId.value === null) {
    ElMessage.warning("需要基线 Run 才能计算指标");
    return;
  }
  loadingMetrics.value = true;
  try {
    metrics.value = await geoTrustedApi.getMetrics(campaignId.value, {
      baseline_run_id: baselineRunId.value,
      source_type: (sourceFilter.value as SourceType) || undefined,
    });
    if (metrics.value && !Object.values(metrics.value.metrics).some((m) => m.measured)) {
      ElMessage.info("当前无有效采样结果，指标显示为未测量");
    }
  } catch (err) {
    ElMessage.error((err as Error).message || "加载指标失败");
  } finally {
    loadingMetrics.value = false;
  }
}

async function createReport(format: "csv" | "json"): Promise<void> {
  if (campaignId.value === null) {
    ElMessage.warning("请先选择 Campaign");
    return;
  }
  const validRuns = store.samplingRuns.filter(
    (r) => r.status === "succeeded" || r.status === "partial_failed"
  );
  if (validRuns.length === 0) {
    ElMessage.warning("没有可导出的已完成采样运行");
    return;
  }
  creatingReport.value = true;
  try {
    const report = await geoTrustedApi.createReport(campaignId.value, {
      run_ids: validRuns.map((r) => r.id),
      format,
    });
    ElMessage.success(`报告任务已创建（#${report.id}）`);
    await pollReport(report.id);
  } catch (err) {
    ElMessage.error((err as Error).message || "创建报告失败");
  } finally {
    creatingReport.value = false;
  }
}

async function pollReport(reportId: number): Promise<void> {
  let attempts = 0;
  const timer = setInterval(async () => {
    attempts += 1;
    try {
      const report = await geoTrustedApi.getReport(reportId);
      const idx = reports.value.findIndex((r) => r.id === reportId);
      if (idx >= 0) reports.value[idx] = report;
      else reports.value.unshift(report);
      if (report.status === "succeeded" || report.status === "failed") {
        clearInterval(timer);
        if (report.status === "succeeded") ElMessage.success("报告生成完成");
      }
    } catch {
      // 单次轮询失败不中断
    }
    if (attempts >= 30) clearInterval(timer);
  }, 2000);
}

function downloadReport(report: ReportDetail): void {
  if (!report.download_url) return;
  window.open(report.download_url, "_blank");
}

onMounted(async () => {
  await loadSchedules();
});
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.mb-16 {
  margin-bottom: 16px;
}
.text-muted {
  color: var(--el-text-color-secondary);
}
.metrics-row {
  margin: 0 -8px;
}
.metrics-col {
  padding: 8px;
}
.metric-card {
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--radius-sm, 8px);
  padding: 16px;
  text-align: center;
  height: 100%;
}
.metric-card--unmeasured {
  background: var(--el-fill-color-light);
}
.metric-card__label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.metric-card__value {
  font-size: 24px;
  font-weight: 700;
  margin: 8px 0;
}
.metric-card__unmeasured {
  font-size: 16px;
  color: var(--el-text-color-secondary);
}
.metric-card__meta {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.metrics-delta {
  margin-top: 16px;
}
.delta-title {
  font-weight: 600;
  margin-bottom: 12px;
}
.delta-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 12px;
}
.delta-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-xs, 6px);
  padding: 10px 12px;
}
.delta-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.delta-value {
  font-weight: 600;
}
.delta-value--up {
  color: var(--el-color-success);
}
.delta-value--down {
  color: var(--el-color-danger);
}
.delta-value--na {
  color: var(--el-text-color-secondary);
  font-weight: 400;
}
.w-full {
  width: 100%;
}
</style>