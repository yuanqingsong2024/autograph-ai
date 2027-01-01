<template>
  <div class="monitoring-workspace">
    <MonthlyInbox
      v-if="campaignId"
      ref="inbox"
      :key="campaignId"
      :campaign-id="campaignId"
      @download="downloadReport"
    />
    <DeliverySettings
      v-if="campaignId"
      :key="'delivery-' + campaignId"
      :campaign-id="campaignId"
    />
    <SamplingBudget
      v-if="campaignId"
      :key="'budget-' + campaignId"
      :campaign-id="campaignId"
    />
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
      <el-empty
        v-if="schedules.length === 0"
        description="暂无监测计划（先发布资产）"
      />
      <el-table v-else :data="schedules" size="small">
        <el-table-column prop="id" label="#" width="50" />
        <el-table-column prop="asset_version_id" label="资产版本" width="100" />
        <el-table-column prop="baseline_run_id" label="基线 Run" width="100" />
        <el-table-column label="周期 / 锁定范围" min-width="200">
          <template #default="{ row }">
            <template v-if="row.monthly_scope">
              每月 · 题集 v{{ row.monthly_scope.set_version }} ·
              {{ row.monthly_scope.model }} / {{ row.monthly_scope.parser }}
              <br />{{ row.monthly_scope.modified_on }} ·
              {{ row.monthly_scope.url }}
            </template>
            <span v-else>{{ row.interval_rule }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="scheduleStatusTag(row.status)" size="small">
              {{ scheduleStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="next_run_at" label="下次执行" width="160">
          <template #default="{ row }">
            <span v-if="row.next_run_at">{{
              formatDateTime(row.next_run_at)
            }}</span>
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
            <el-button
              size="small"
              :loading="loadingRuns"
              @click="refreshRuns()"
              >刷新采样</el-button
            >
            <el-button
              data-testid="load-metrics"
              size="small"
              type="primary"
              :disabled="!baseline || loadingRuns"
              :loading="loadingMetrics"
              @click="loadMetrics"
            >
              {{ retestRunId ? "对比结果" : "加载基线" }}
            </el-button>
          </div>
        </div>
      </template>
      <div class="comparison-controls">
        <el-select
          v-model="baselineRunId"
          data-testid="baseline"
          placeholder="选择基线"
          aria-label="基线采样"
        >
          <el-option
            v-for="run in baselines"
            :key="run.id"
            :value="run.id"
            :label="`基线 #${run.id} · ${SOURCE_LABELS[run.source_type]}`"
          />
        </el-select>
        <el-select
          v-model="retestRunId"
          data-testid="retest"
          clearable
          :disabled="!baseline"
          placeholder="仅查看基线"
          aria-label="复测采样"
        >
          <el-option
            v-for="run in retests"
            :key="run.id"
            :value="run.id"
            :label="`复测 #${run.id} · ${formatDateTime(run.created_at)}`"
          />
        </el-select>
      </div>
      <p v-if="pendingId" role="status">
        复测 #{{ pendingId }} 尚未完成，请稍后刷新采样。
      </p>
      <p v-if="metrics" class="text-muted">
        基线 #{{ metrics.baseline_run_id }}
        <span v-if="metrics.retest_run_id">
          → 复测 #{{ metrics.retest_run_id }}</span
        >
        ·
        带来源回答不等于引用品牌自有域名。模型接口不代表消费端收录；网页搜索仅提供线索。导出仅包含本次加载的采样。
      </p>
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
          <div
            class="metric-card"
            :class="{
              'metric-card--unmeasured': !metrics.metrics[name]?.measured,
            }"
          >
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
              分子 {{ metrics.metrics[name]?.numerator ?? 0 }} / 分母
              {{ metrics.metrics[name]?.denominator ?? 0 }}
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
              v-if="
                metrics.delta[name] !== null &&
                metrics.delta[name] !== undefined
              "
              class="delta-value"
              :class="deltaClass(name, metrics.delta[name])"
            >
              {{ formatDelta(name, metrics.delta[name]) }}
            </span>
            <span v-else class="delta-value delta-value--na">未测量</span>
          </div>
        </div>
        <div v-else class="text-muted">
          需要同时提供基线与复测 Run 才能计算变化量
        </div>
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
              data-testid="export-json"
              :disabled="!metrics || loadingMetrics"
              :loading="creatingReport"
              @click="createReport('json')"
            >
              导出 JSON
            </el-button>
            <el-button
              size="small"
              type="success"
              data-testid="export-csv"
              :disabled="!metrics || loadingMetrics"
              :loading="creatingReport"
              @click="createReport('csv')"
            >
              导出 CSV
            </el-button>
          </div>
        </div>
      </template>
      <div class="comparison-controls">
        <el-input
          v-model="competitors"
          aria-label="对照品牌"
          placeholder="对照品牌（选填，最多 5 个，逗号分隔）"
        />
        <el-button
          type="primary"
          :loading="creatingReport"
          :disabled="!metrics?.retest_run_id || loadingMetrics"
          title="请先对比基线与复测"
          @click="createReport('html')"
          >导出客户报告 HTML</el-button
        >
      </div>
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
        <el-table-column label="操作" min-width="240">
          <template #default="{ row }">
            <template v-if="row.format === 'html'">
              <span v-if="row.adopted">已采纳</span>
              <el-button
                v-else-if="row.downloaded"
                link
                @click="confirmOutcome(row, 'adopt')"
                >确认采纳</el-button
              >
              <el-button
                v-if="['succeeded', 'expired'].includes(row.status)"
                link
                @click="confirmOutcome(row, 'payment')"
                >关联回款</el-button
              >
            </template>
            <el-button
              v-if="row.status === 'succeeded'"
              link
              type="primary"
              size="small"
              @click="downloadReport(row)"
            >
              下载
            </el-button>
            <el-button
              v-if="row.status === 'succeeded'"
              link
              type="danger"
              size="small"
              @click="revokeReport(row)"
              >撤销</el-button
            >
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新建监测计划对话框 -->
    <el-dialog
      v-model="scheduleDialogVisible"
      title="新建监测计划"
      width="520px"
    >
      <el-form :model="scheduleForm" label-width="100px">
        <el-form-item label="资产版本" required>
          <el-select
            v-model="scheduleForm.asset_version_id"
            class="w-full"
            placeholder="选择已发布资产版本"
          >
            <el-option
              v-for="asset in publishedAssets"
              :key="asset.id"
              :label="`资产 #${asset.id} ${asset.title}`"
              :value="asset.current_version_id ?? undefined"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="基线 Run" required>
          <el-select
            v-model="scheduleForm.baseline_run_id"
            class="w-full"
            placeholder="选择基线采样 Run"
          >
            <el-option
              v-for="run in baselines"
              :key="run.id"
              :label="`Run #${run.id} · ${SOURCE_LABELS[run.source_type] ?? run.source_type}`"
              :value="run.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="来源集合" required>
          <el-select
            v-model="scheduleForm.source_types"
            multiple
            class="w-full"
          >
            <el-option
              v-for="(label, value) in SOURCE_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="间隔规则" required>
          <el-select
            v-model="scheduleForm.interval_rule"
            filterable
            allow-create
          >
            <el-option label="每小时" value="hourly" />
            <el-option label="每天" value="daily" />
            <el-option label="每周" value="weekly" />
            <el-option label="每月 · 同题月报" value="monthly" />
          </el-select>
        </el-form-item>
        <el-form-item
          v-if="scheduleForm.interval_rule === 'monthly'"
          label="修改日期"
        >
          <input v-model="modifiedOn" type="date" aria-label="修改日期" />
          <small
            >使用已发布网址及完整模型基线。日期留空时采用发布记录或资产版本日期。</small
          >
        </el-form-item>
        <el-form-item label="时区">
          <el-input
            v-model="scheduleForm.timezone"
            placeholder="Asia/Shanghai"
          />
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
import { computed, onUnmounted, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useGeoTrustedStore } from "@/stores/geo_trusted";
import {
  geoTrustedApi,
  SOURCE_LABELS,
  type SourceType,
  type MonitoringSchedule,
  type SamplingRun,
  type GEOMetrics,
  type ReportDetail,
} from "@/api/modules/geo_trusted";

const METRIC_META: Record<string, { label: string }> = {
  mention_rate: { label: "提及率" },
  first_recommend_rate: { label: "首推率" },
  average_rank: { label: "平均排名" },
  citation_rate: { label: "带来源回答占比" },
  fact_accuracy: { label: "事实准确率" },
};

import MonthlyInbox from "./MonthlyInbox.vue";
import DeliverySettings from "./DeliverySettings.vue";
import SamplingBudget from "./SamplingBudget.vue";
const store = useGeoTrustedStore();
const inbox = ref<InstanceType<typeof MonthlyInbox>>();
const modifiedOn = ref("");

const schedules = ref<MonitoringSchedule[]>([]);
const competitors = ref("");
const reports = ref<ReportDetail[]>([]);
const metrics = ref<GEOMetrics | null>(null);
const runs = ref<SamplingRun[]>([]);
const loadingRuns = ref(false);
const baselineRunId = ref<number | null>(null);
const retestRunId = ref<number | null>(null);
const pendingId = ref<number | null>(null);
let runRequest = 0;
let metricRequest = 0;
const timers = new Set<ReturnType<typeof setInterval>>();
const loadingMetrics = ref(false);
const creatingReport = ref(false);
const triggering = ref<number | null>(null);
const scheduleDialogVisible = ref(false);

const scheduleForm = ref({
  asset_version_id: null as number | null,
  baseline_run_id: null as number | null,
  source_types: [] as SourceType[],
  interval_rule: "daily",
  timezone: "Asia/Shanghai",
});

const campaignId = computed(() => store.currentCampaignId);

const publishedAssets = computed(() =>
  store.assets.filter(
    (a) =>
      a.campaign_id === campaignId.value &&
      (a.status === "published" || a.status === "monitoring"),
  ),
);
const baselines = computed(() =>
  runs.value.filter(
    (r) => r.purpose === "baseline" && r.status === "succeeded",
  ),
);
const baseline = computed(() =>
  baselines.value.find((r) => r.id === baselineRunId.value),
);
const retests = computed(() => {
  const base = baseline.value;
  if (!base) return [];
  return runs.value.filter(
    (r) =>
      r.purpose === "retest" &&
      r.status === "succeeded" &&
      (r.baseline_run_id == null || r.baseline_run_id === base.id) &&
      r.question_set_id === base.question_set_id &&
      r.set_hash === base.set_hash &&
      r.question_set_version === base.question_set_version &&
      r.source_type === base.source_type &&
      (!r.window_start ||
        !base.window_end ||
        Date.parse(r.window_start) >= Date.parse(base.window_end)) &&
      r.provider === base.provider &&
      r.platform === base.platform &&
      r.model === base.model,
  );
});

function invalidateMetrics() {
  metricRequest++;
  metrics.value = null;
  loadingMetrics.value = false;
}
watch(
  baselineRunId,
  () => {
    retestRunId.value = null;
    pendingId.value = null;
    invalidateMetrics();
  },
  { flush: "sync" },
);
watch(retestRunId, invalidateMetrics, { flush: "sync" });

async function refreshRuns(restore = false) {
  const id = campaignId.value;
  if (id === null) return;
  const request = ++runRequest;
  loadingRuns.value = true;
  invalidateMetrics();
  try {
    const items: SamplingRun[] = [];
    do {
      const page = await geoTrustedApi.listSamplingRuns({
        campaign_id: id,
        limit: 100,
        offset: items.length,
      });
      if (request !== runRequest) return;
      items.push(...page.items);
      if (!page.items.length || items.length >= page.total) break;
    } while (request === runRequest);
    runs.value = items.filter((r) => r.campaign_id === id);
    const saved = restore
      ? sessionStorage.getItem(`geo:comparison:${id}`)?.split(":").map(Number)
      : null;
    const chosen = saved?.[0] || baselineRunId.value;
    baselineRunId.value =
      baselines.value.find((r) => r.id === chosen)?.id ??
      baselines.value[0]?.id ??
      null;
    const target = pendingId.value || saved?.[1] || retestRunId.value;
    retestRunId.value = retests.value.find((r) => r.id === target)?.id ?? null;
    if (pendingId.value) {
      const run = items.find((r) => r.id === pendingId.value);
      if (run && !["queued", "running"].includes(run.status)) {
        pendingId.value = null;
        if (!retestRunId.value)
          ElMessage.warning(
            run.error_summary || "这次复测未成功或不可与基线比较",
          );
      }
    }
  } catch (err) {
    if (request === runRequest)
      ElMessage.error((err as Error).message || "刷新采样失败");
  } finally {
    if (request === runRequest) loadingRuns.value = false;
  }
}

function scheduleStatusLabel(s: string): string {
  return { active: "启用", paused: "暂停", completed: "完成" }[s] ?? s;
}
function scheduleStatusTag(s: string): "success" | "warning" | "info" {
  const map: Record<string, "success" | "warning" | "info"> = {
    active: "success",
    paused: "warning",
    completed: "info",
  };
  return map[s] ?? "info";
}

function reportStatusLabel(s: string): string {
  return (
    {
      queued: "排队中",
      running: "生成中",
      succeeded: "完成",
      failed: "失败",
      revoked: "已撤销",
      expired: "已过期",
    }[s] ?? s
  );
}
function reportStatusTag(s: string): "info" | "warning" | "success" | "danger" {
  const map: Record<string, "info" | "warning" | "success" | "danger"> = {
    queued: "info",
    running: "warning",
    succeeded: "success",
    failed: "danger",
  };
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

function formatDelta(name: string, value: number): string {
  const sign = value > 0 ? "+" : "";
  return name === "average_rank"
    ? `${sign}${value.toFixed(2)} 位`
    : `${sign}${(value * 100).toFixed(1)} 个百分点`;
}

function deltaClass(name: string, value: number): string {
  const improvement = name === "average_rank" ? -value : value;
  return improvement > 0
    ? "delta-value--up"
    : improvement < 0
      ? "delta-value--down"
      : "";
}

function openScheduleDialog(): void {
  modifiedOn.value = "";
  scheduleForm.value = {
    asset_version_id: publishedAssets.value[0]?.current_version_id ?? null,
    baseline_run_id: baselineRunId.value,
    source_types: [baseline.value?.source_type ?? "model_api"],
    interval_rule: "daily",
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
    await geoTrustedApi.createMonitoringSchedule({
      asset_version_id: scheduleForm.value.asset_version_id,
      baseline_run_id: scheduleForm.value.baseline_run_id,
      source_types: scheduleForm.value.source_types,
      interval_rule: scheduleForm.value.interval_rule,
      modified_on:
        scheduleForm.value.interval_rule === "monthly"
          ? modifiedOn.value || undefined
          : undefined,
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
    const id = campaignId.value;
    const res = await geoTrustedApi.listMonitoringSchedules(id);
    if (id !== campaignId.value) return;
    schedules.value = res.items;
  } catch (err) {
    ElMessage.error((err as Error).message || "获取计划失败");
  }
}

async function triggerRetest(schedule: MonitoringSchedule): Promise<void> {
  triggering.value = schedule.id;
  try {
    const id = campaignId.value;
    const run = await geoTrustedApi.triggerRetest(schedule.id);
    if (id !== campaignId.value) return;
    baselineRunId.value = schedule.baseline_run_id;
    retestRunId.value = null;
    pendingId.value = run.id;
    await refreshRuns();
    ElMessage.success(`复测已触发（Run #${run.id}）`);
  } catch (err) {
    ElMessage.error((err as Error).message || "触发复测失败");
  } finally {
    triggering.value = null;
  }
}

async function loadMetrics(): Promise<void> {
  const id = campaignId.value;
  const base = baseline.value;
  if (id === null || !base || loadingRuns.value) return;
  const retest = retestRunId.value || undefined;
  const request = ++metricRequest;
  loadingMetrics.value = true;
  metrics.value = null;
  try {
    const result = await geoTrustedApi.getMetrics(id, {
      baseline_run_id: base.id,
      retest_run_id: retest,
      source_type: base.source_type,
    });
    if (request !== metricRequest) return;
    if (
      result.campaign_id !== id ||
      result.baseline_run_id !== base.id ||
      (result.retest_run_id ?? undefined) !== retest
    ) {
      throw new Error("返回的采样范围不一致，请刷新采样后重试");
    }
    metrics.value = result;
    sessionStorage.setItem(
      `geo:comparison:${id}`,
      `${base.id}:${retest ?? ""}`,
    );
    if (
      metrics.value &&
      !Object.values(metrics.value.metrics).some((m) => m.measured)
    ) {
      ElMessage.info("当前无有效采样结果，指标显示为未测量");
    }
  } catch (err) {
    if (request === metricRequest)
      ElMessage.error((err as Error).message || "加载指标失败");
  } finally {
    if (request === metricRequest) loadingMetrics.value = false;
  }
}

async function createReport(format: "csv" | "json" | "html"): Promise<void> {
  if (campaignId.value === null) {
    ElMessage.warning("请先选择 Campaign");
    return;
  }
  const scope = metrics.value;
  if (!scope || scope.campaign_id !== campaignId.value) return;
  const runIds = [scope.baseline_run_id];
  if (scope.retest_run_id) runIds.push(scope.retest_run_id);
  const names = competitors.value
    .split(/[,，]/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (format === "html" && names.length > 5) {
    ElMessage.warning("最多填写 5 个对照品牌");
    return;
  }
  creatingReport.value = true;
  try {
    const report = await geoTrustedApi.createReport(scope.campaign_id, {
      run_ids: runIds,
      filters: { source_type: scope.source_type },
      format,
      ...(format === "html" ? { competitors: names } : {}),
    });
    if (scope.campaign_id !== campaignId.value || !active) return;
    reports.value = [
      report,
      ...reports.value.filter((r) => r.id !== report.id),
    ];
    ElMessage.success(`报告任务已创建（#${report.id}）`);
    await pollReport(report.id);
  } catch (err) {
    ElMessage.error((err as Error).message || "创建报告失败");
  } finally {
    creatingReport.value = false;
  }
}

async function pollReport(reportId: number): Promise<void> {
  const id = campaignId.value;
  let attempts = 0;
  const timer = setInterval(async () => {
    attempts += 1;
    try {
      const report = await geoTrustedApi.getReport(reportId);
      if (id !== campaignId.value || !timers.has(timer)) return;
      const idx = reports.value.findIndex((r) => r.id === reportId);
      if (idx >= 0) reports.value[idx] = report;
      else reports.value.unshift(report);
      if (
        ["succeeded", "failed", "expired", "revoked"].includes(report.status)
      ) {
        clearInterval(timer);
        timers.delete(timer);
        if (report.status === "succeeded") ElMessage.success("报告生成完成");
        else
          ElMessage.error(
            report.error_summary || "报告生成失败或已过期，请重新导出",
          );
        return;
      }
    } catch {
      // 单次轮询失败不中断
    }
    if (attempts >= 30 && timers.has(timer)) {
      ElMessage.warning("报告仍未就绪，请稍后重新导出以查看进度");
      clearInterval(timer);
      timers.delete(timer);
    }
  }, 2000);
  timers.add(timer);
}

async function loadReports(id: number) {
  try {
    const history = await geoTrustedApi.listReports(id);
    if (!active || campaignId.value !== id) return;
    for (const row of history) {
      if (reports.value.some((item) => item.id === row.id)) continue;
      reports.value.push(row);
      if (["queued", "running"].includes(row.status)) void pollReport(row.id);
    }
  } catch {
    if (active && campaignId.value === id)
      ElMessage.warning("报告记录加载失败");
  }
}

async function revokeReport(report: ReportDetail) {
  const id = campaignId.value;
  try {
    await ElMessageBox.confirm(
      "撤销后原链接立即失效，不影响已经保存的副本。",
      "撤销报告",
    );
    if (active && id === campaignId.value) {
      await geoTrustedApi.revokeReport(report.id);
      report.status = "revoked";
      report.download_url = null;
    }
  } catch (error) {
    if (error !== "cancel" && error !== "close")
      ElMessage.error("撤销失败，请刷新重试");
  }
}

async function downloadReport(report: ReportDetail): Promise<void> {
  const id = campaignId.value;
  try {
    const detail = report.download_url
      ? report
      : await geoTrustedApi.getReport(report.id);
    if (!active || id !== campaignId.value) return;
    const blob = await geoTrustedApi.downloadReport(detail);
    if (!active || id !== campaignId.value) return;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `geo-report-${report.id}.${report.format}`;
    link.click();
    const row = reports.value.find((item) => item.id === report.id);
    if (row && row.format === "html") row.downloaded = true;
    void inbox.value?.refresh?.();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch {
    ElMessage.error("下载失败或授权已过期，请重新导出报告");
  }
}

async function confirmOutcome(row: ReportDetail, action: "adopt" | "payment") {
  const id = campaignId.value;
  if (!id) return;
  try {
    let receipt: string | undefined;
    if (action === "adopt") {
      await ElMessageBox.confirm(
        "客户已实际执行本报告中的至少一条建议？此记录不可重复计数。",
        "确认采纳",
      );
    } else {
      const result = await ElMessageBox.prompt(
        "仅组织账单管理员可关联本项目正式到账的人民币发票。请核对后输入发票 ID，一张发票只关联一份报告。",
        "关联回款",
      );
      receipt = result.value?.trim();
      if (!receipt) return;
    }
    if (!active || id !== campaignId.value) return;
    await geoTrustedApi.confirmOutcome(id, row.id, action, receipt);
    if (!active || id !== campaignId.value) return;
    if (action === "adopt") row.adopted = true;
    ElMessage.success("已记录");
    void inbox.value?.refresh?.();
  } catch (error) {
    if (error !== "cancel" && error !== "close")
      ElMessage.error("未能记录，请核对项目、权限与报告状态");
  }
}

function resetProject() {
  for (const timer of timers) clearInterval(timer);
  timers.clear();
  runRequest++;
  invalidateMetrics();
  pendingId.value = baselineRunId.value = retestRunId.value = null;
  runs.value = [];
  schedules.value = [];
  reports.value = [];
  competitors.value = "";
  scheduleDialogVisible.value = false;
}

let active = true;
onUnmounted(() => {
  active = false;
  resetProject();
});
watch(
  campaignId,
  (id) => {
    resetProject();
    if (id === null) return;
    void refreshRuns(true);
    void loadSchedules();
    void loadReports(id);
    void store.fetchAssets?.(id);
  },
  { immediate: true },
);
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.comparison-controls {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 245px), 1fr));
  gap: 12px;
  margin-bottom: 16px;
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
