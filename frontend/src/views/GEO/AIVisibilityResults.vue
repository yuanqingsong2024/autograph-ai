<template>
  <div class="ai-visibility-results page-background">
    <div class="page-track">
      <div class="ai-visibility-results__container">
        <!-- 顶栏 -->
        <div class="ai-visibility-results__header">
          <PageHeader
            :title="`AI 可见度追踪 · ${tracker?.tracker.name ?? '…'}`"
            subtitle=""
            :icon="DataAnalysis"
            :compact="true"
          >
            <template #extra>
              <el-button size="small" @click="goBack" data-testid="back-config"
                >配置页</el-button
              >
              <el-button
                size="small"
                @click="openEdit"
                data-testid="edit-tracker"
                >编辑</el-button
              >
              <el-button
                size="small"
                data-testid="run-once"
                @click="confirmRunOnce"
                >运行一次</el-button
              >
              <el-tooltip content="导出将在后续版本提供" placement="top">
                <span
                  ><el-button size="small" disabled data-testid="export"
                    >导出</el-button
                  ></span
                >
              </el-tooltip>
            </template>
          </PageHeader>
          <div
            v-if="tracker"
            class="ai-visibility-results__meta"
            data-testid="tracker-meta"
          >
            <span>Campaign: {{ campaignName }}</span>
            <span>引擎: {{ enginesText }}</span>
            <span
              >周期:
              {{
                SCHEDULE_LABELS[
                  tracker.tracker.schedule_interval as ScheduleInterval
                ] ?? tracker.tracker.schedule_interval
              }}</span
            >
            <span
              :class="
                tracker.tracker.enabled
                  ? 'ai-visibility-results__meta-enabled'
                  : 'ai-visibility-results__meta-paused'
              "
            >
              {{ tracker.tracker.enabled ? "启用中" : "已暂停" }}
            </span>
          </div>
        </div>

        <!-- 数据口径说明卡（固定呈现；文案全部来自 aiVisibilityConstants） -->
        <el-card
          shadow="never"
          class="ai-visibility-results__caliber-card"
          data-testid="caliber-card"
        >
          <div class="ai-visibility-results__caliber-title">
            {{ CALIBER_CARD_TITLE }}
          </div>
          <ul class="ai-visibility-results__caliber-list">
            <li
              v-for="(point, idx) in CALIBER_CARD_POINTS"
              :key="idx"
              class="ai-visibility-results__caliber-item"
            >
              {{ point }}
            </li>
          </ul>
          <div class="ai-visibility-results__caliber-sample">
            <span class="ai-visibility-results__caliber-sample-label">{{
              CALIBER_SAMPLE_SIZE_LABEL
            }}</span>
            <span
              class="ai-visibility-results__caliber-sample-value"
              data-testid="caliber-sample-size"
              >{{
                coverage && coverage.expected > 0
                  ? coverage.expected
                  : CALIBER_SAMPLE_SIZE_EMPTY
              }}</span
            >
          </div>
        </el-card>

        <!-- 详情加载失败 -->
        <el-alert
          v-if="detailError"
          :title="detailError"
          type="error"
          show-icon
          class="ai-visibility-results__error"
        >
          <template #default>
            <el-button size="small" @click="retryDetail">重试</el-button>
          </template>
        </el-alert>

        <!-- 无 run 空态 -->
        <div
          v-else-if="!loadingDetail && tracker && runs.length === 0"
          class="ai-visibility-results__no-run"
          data-testid="no-run"
        >
          <p class="ai-visibility-results__no-run-title">还没有运行记录</p>
          <p class="ai-visibility-results__no-run-desc">
            创建追踪器后手动运行一次，或等待首次自动调度。
          </p>
          <el-button
            type="primary"
            data-testid="run-once-empty"
            @click="confirmRunOnce"
            >立即运行</el-button
          >
        </div>

        <template v-else>
          <!-- Run 选择器 + 覆盖率 -->
          <el-card shadow="never" class="ai-visibility-results__run-card">
            <div class="ai-visibility-results__run-row">
              <el-select
                :model-value="selectedRunId ?? ''"
                style="width: 360px"
                filterable
                data-testid="run-select"
                @update:model-value="onSelectRun"
              >
                <el-option
                  v-for="r in runs"
                  :key="r.id"
                  :label="runOptionLabel(r)"
                  :value="r.id"
                />
              </el-select>
              <span
                v-if="selectedRun"
                class="ai-visibility-results__run-detail"
                data-testid="run-detail"
              >
                {{ runDetailText }}
              </span>
            </div>

            <!-- 覆盖率 -->
            <div
              v-if="coverage"
              class="ai-visibility-results__coverage"
              data-testid="coverage"
            >
              <div class="ai-visibility-results__coverage-label">覆盖进度</div>
              <el-progress
                v-if="coverage.expected > 0"
                :percentage="coveragePercent"
                :color="coveragePercent >= 90 ? COVERAGE_GRADIENT : '#f59e0b'"
                :stroke-width="10"
                class="ai-visibility-results__coverage-bar"
                data-testid="coverage-bar"
              />
              <span v-else class="ai-visibility-results__coverage-empty"
                >无期望样本</span
              >
              <span class="ai-visibility-results__coverage-text">
                已答 {{ answeredCount }} / 期望 {{ coverage.expected }} · 无答案
                {{ coverage.no_answer }} · 失败 {{ coverage.failed }}
              </span>
            </div>

            <!-- 完成率 < 90% 警示 -->
            <div
              v-if="coverage && coverage.expected > 0 && coveragePercent < 90"
              class="ai-visibility-results__coverage-warn"
              data-testid="coverage-warn"
            >
              <span
                class="ai-visibility-results__coverage-warn-icon"
                aria-hidden="true"
                >⚠</span
              >
              <span
                >本次运行完成率低于 90%（已答 {{ answeredCount }} / 期望
                {{
                  coverage.expected
                }}）。完成率不足时无法与上一期对比，趋势页将不显示变化数字。</span
              >
            </div>
          </el-card>

          <!-- 品牌概要 + 行级结果 -->
          <div class="ai-visibility-results__main">
            <div class="ai-visibility-results__summary-area">
              <el-card
                shadow="never"
                class="ai-visibility-results__summary-card"
              >
                <template #header><span>品牌概要</span></template>
                <el-skeleton v-if="resultsLoading" :rows="3" animated />
                <div
                  v-else-if="summaries.length === 0"
                  class="ai-visibility-results__summary-empty"
                >
                  暂无品牌概要
                </div>
                <div v-else class="ai-visibility-results__summary-grid">
                  <button
                    v-for="s in summaries"
                    :key="s.name"
                    type="button"
                    class="ai-visibility-results__summary-item"
                    :class="{ 'is-filtered': selectedBrand === s.name }"
                    :data-testid="`summary-${s.name}`"
                    @click="toggleBrandFilter(s.name)"
                  >
                    <span class="ai-visibility-results__summary-name">{{
                      s.name
                    }}</span>
                    <span
                      class="ai-ownership-badge"
                      :class="ownershipClass(s.own)"
                      >{{ s.own ? "自有" : "其他" }}</span
                    >
                    <span class="ai-visibility-results__summary-stats">
                      答案 {{ s.answers }} · 被提及 {{ s.mentions }} · 被引用
                      {{ s.citations }} · 均位 {{ averagePosition(s) }}
                    </span>
                  </button>
                </div>
              </el-card>

              <div class="ai-visibility-results__results-header">
                <span class="ai-visibility-results__results-title"
                  >行级结果</span
                >
                <div class="ai-visibility-results__results-filters">
                  <el-select
                    :model-value="brandScope"
                    style="width: 128px"
                    size="small"
                    data-testid="brand-scope-filter"
                    @update:model-value="onBrandScopeChange"
                  >
                    <el-option label="全部" value="all" />
                    <el-option label="中性问题" value="neutral" />
                    <el-option label="品牌型问题" value="branded" />
                  </el-select>
                  <el-select
                    v-if="topics.length > 1"
                    :model-value="topicFilter"
                    style="width: 140px"
                    size="small"
                    data-testid="topic-filter"
                    @update:model-value="onTopicChange"
                  >
                    <el-option label="全部主题" value="" />
                    <el-option
                      v-for="t in topics"
                      :key="t"
                      :label="t"
                      :value="t"
                    />
                  </el-select>
                </div>
              </div>
            </div>

            <div class="ai-visibility-results__results-area">
              <el-skeleton
                v-if="resultsLoading"
                :rows="10"
                animated
                data-testid="results-loading"
              />
              <el-alert
                v-else-if="resultsError"
                :title="resultsError"
                type="error"
                class="ai-visibility-results__results-error"
              >
                <template #default>
                  <el-button size="small" @click="retryResults">重试</el-button>
                </template>
              </el-alert>
              <div
                v-else-if="filteredRows.length === 0 && rows.length > 0"
                class="ai-visibility-results__results-empty"
                data-testid="results-empty-filtered"
              >
                没有符合筛选条件的结果
              </div>
              <div
                v-else-if="rows.length === 0"
                class="ai-visibility-results__results-empty"
                data-testid="results-empty"
              >
                本次运行没有结果行
              </div>
              <div v-else class="ai-visibility-results__results-list">
                <AIResultsCard
                  v-for="row in displayRows"
                  :key="row.id"
                  :row="row"
                  @open-answer="(offset) => openAnswer(row, offset)"
                />
                <el-pagination
                  v-if="totalRows > PAGE_SIZE"
                  layout="prev, pager, next"
                  :page-size="PAGE_SIZE"
                  :total="totalRows"
                  :current-page="resultPage"
                  class="ai-visibility-results__results-pagination"
                  data-testid="results-pagination"
                  @current-change="onResultPageChange"
                />
              </div>
            </div>
          </div>

          <!-- 来源列表 -->
          <el-card shadow="never" class="ai-visibility-results__sources-card">
            <AISourcesPanel
              :rows="sources"
              :loading="sourcesLoading"
              :error="sourcesError"
              :group-by="sourcesGroupBy"
              :ownership="sourcesOwnership"
              @update:group-by="onSourcesGroupByChange"
              @update:ownership="onSourcesOwnershipChange"
              @retry="retrySources"
            />
          </el-card>

          <!-- 趋势 -->
          <el-card shadow="never" class="ai-visibility-results__trend-card">
            <AITrendChart
              :trend="trend"
              :loading="trendLoading"
              :error="trendError"
              :days="trendDays"
              @update:days="onTrendDaysChange"
              @retry="retryTrend"
            />
          </el-card>
        </template>
      </div>
    </div>

    <!-- 答案回看 -->
    <AIAnswerDrawer
      :open="answerOpen"
      :tracker-id="trackerId"
      :run-id="selectedRunId ?? 0"
      :observation="currentObservation"
      @update:open="answerOpen = $event"
    />

    <!-- 编辑：跳配置页（编辑入口由配置页承载） -->
    <AITrackerDrawer
      :open="editOpen"
      :detail="editingDetail"
      :campaigns="campaigns"
      :brands="brands"
      :question-sets="questionSets"
      @update:open="editOpen = $event"
      @saved="onSaved"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { DataAnalysis } from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import AIResultsCard from "./components/AIResultsCard.vue";
import AISourcesPanel from "./components/AISourcesPanel.vue";
import AITrendChart from "./components/AITrendChart.vue";
import AIAnswerDrawer from "./components/AIAnswerDrawer.vue";
import AITrackerDrawer from "./components/AITrackerDrawer.vue";
import {
  createRun,
  getResults,
  getSources,
  getTrackerDetail,
  getTrend,
  listRuns,
  parseApiError,
  type BrandSummary,
  type Coverage,
  type ObservationRow,
  type SourceRow,
  type TrackerDetail,
  type TrackerRow,
  type TrendData,
} from "@/api/modules/aiVisibility";
import { listBrands, listQuestionSets } from "@/api/modules/geo_trusted";
import {
  SCHEDULE_LABELS,
  ENGINE_LABELS,
  RUN_STATUS_LABELS,
  CALIBER_CARD_TITLE,
  CALIBER_CARD_POINTS,
  CALIBER_SAMPLE_SIZE_LABEL,
  CALIBER_SAMPLE_SIZE_EMPTY,
  formatShortTime,
  type ScheduleInterval,
} from "@/views/GEO/aiVisibilityConstants";

const PAGE_SIZE = 10;

const route = useRoute();
const router = useRouter();

const trackerId = computed(() => Number(route.params.trackerId));

const loadingDetail = ref(true);
const detailError = ref<string | null>(null);
const tracker = ref<TrackerDetail | null>(null);
const campaigns = ref<Array<{ id: number; name: string }>>([]);
const brands = ref<Array<{ id: number; label: string; campaignId: number }>>(
  [],
);
const questionSets = ref<Array<{ id: number; label: string; frozen: boolean }>>(
  [],
);
const editingDetail = ref<TrackerDetail | null>(null);
const editOpen = ref(false);

const runs = ref<TrackerRow[]>([]);
const selectedRunId = ref<number | null>(null);

const resultsLoading = ref(false);
const resultsError = ref<string | null>(null);
const rows = ref<ObservationRow[]>([]);
const coverage = ref<Coverage | null>(null);
const summaries = ref<BrandSummary[]>([]);
const resultPage = ref(1);
const totalRows = ref(0);

const brandScope = ref<"all" | "neutral" | "branded">("all");
const topicFilter = ref("");
const selectedBrand = ref<string | null>(null);

const sourcesLoading = ref(false);
const sourcesError = ref<string | null>(null);
const sources = ref<SourceRow[]>([]);
const sourcesGroupBy = ref<"url" | "domain">("url");
const sourcesOwnership = ref<"all" | "own" | "competitor" | "other">("all");

const trendLoading = ref(false);
const trendError = ref<string | null>(null);
const trend = ref<TrendData | null>(null);
const trendDays = ref<7 | 28 | 90>(7);

const answerOpen = ref(false);
const currentObservation = ref<ObservationRow | null>(null);

const COVERAGE_GRADIENT = [
  { color: "#667eea", percentage: 70 },
  { color: "#764ba2", percentage: 100 },
];

const selectedRun = computed(
  () => runs.value.find((r) => r.id === selectedRunId.value) ?? null,
);
const campaignName = computed(() => {
  const campaign = campaigns.value.find(
    (c) => c.id === tracker.value?.tracker.campaign_id,
  );
  return campaign?.name ?? "—";
});
const enginesText = computed(() =>
  (tracker.value?.engines ?? []).map((e) => ENGINE_LABELS[e] ?? e).join(", "),
);
const topics = computed(() => tracker.value?.topics ?? []);
const coveragePercent = computed(() => {
  if (!coverage.value || coverage.value.expected <= 0) return 0;
  const answered = coverage.value.completed - coverage.value.no_answer;
  return Math.round((Math.max(answered, 0) / coverage.value.expected) * 100);
});

/** 已答 = 完成且产出回答（completed 中非 no_answer 的行） */
const answeredCount = computed(() => {
  if (!coverage.value) return 0;
  return Math.max(coverage.value.completed - coverage.value.no_answer, 0);
});

const filteredRows = computed(() => {
  if (!selectedBrand.value) return rows.value;
  return rows.value.filter((r) =>
    r.brands.some((b) => b.name === selectedBrand.value && b.mentioned),
  );
});

async function loadDetail(trackerIdValue: number): Promise<void> {
  loadingDetail.value = true;
  detailError.value = null;
  try {
    // FIX-R3：入参类型防御 —— 若模板再写成无括号绑定（`@click="loadDetail"`），
    // Vue 会把 MouseEvent 当作 trackerIdValue 传进来 ⇒ 请求 ID 非法 ⇒ 重试必失败。
    // 这里显式校验：非有限数字一律视为无效，直接走错误分支，绝不拿事件对象发请求。
    if (!Number.isFinite(trackerIdValue)) {
      detailError.value = "追踪器加载失败：追踪器 ID 非法";
      return;
    }
    const detail = await getTrackerDetail(trackerIdValue);
    tracker.value = detail;
    await loadBrandsForMeta(detail.tracker.campaign_id);
  } catch (err) {
    detailError.value = parseApiError(err).message || "追踪器加载失败";
  } finally {
    loadingDetail.value = false;
  }
}

async function loadBrandsForMeta(campaignId: number): Promise<void> {
  try {
    const paginated = await listBrands({ limit: 100, offset: 0 });
    const items = Array.isArray(paginated)
      ? paginated
      : (paginated?.items ?? []);
    campaigns.value = [];
    brands.value = [];
    const seen = new Set<number>();
    for (const item of items) {
      const id = item.campaign.id;
      if (!seen.has(id)) {
        seen.add(id);
        campaigns.value.push({ id, name: item.campaign.name });
      }
      brands.value.push({
        id: item.brand.id,
        label: item.brand.canonical_name,
        campaignId: id,
      });
    }
  } catch {
    // 元信息加载失败不阻塞
  }
}

async function loadRuns(trackerIdValue: number): Promise<void> {
  try {
    const data = await listRuns(trackerIdValue, { limit: 20, offset: 0 });
    runs.value = data.runs;
    if (runs.value.length > 0) {
      // 保持当前选择；无选择时默认最近一次
      if (!runs.value.some((r) => r.id === selectedRunId.value)) {
        selectedRunId.value = runs.value[0].id;
      }
    } else {
      selectedRunId.value = null;
    }
  } catch (err) {
    ElMessage.error(parseApiError(err).message || "运行列表加载失败");
  }
}

async function loadAllRunData(
  trackerIdValue: number,
  runId: number,
): Promise<void> {
  await Promise.all([
    loadResults(trackerIdValue, runId),
    loadSources(trackerIdValue, runId),
    loadTrend(trackerIdValue),
  ]);
}

async function loadResults(
  trackerIdValue: number,
  runId: number,
): Promise<void> {
  resultsLoading.value = true;
  resultsError.value = null;
  try {
    // FIX-R3：入参类型防御 —— 模板若写成无括号绑定（`@click="loadResults"`），
    // Vue 会把 MouseEvent 当作第一个实参传入 ⇒ 请求 ID 非法 ⇒ 重试必失败。
    if (!Number.isFinite(trackerIdValue) || !Number.isFinite(runId)) {
      resultsError.value = "结果加载失败：追踪器 ID 或运行 ID 非法";
      return;
    }
    const data = await getResults(trackerIdValue, runId, {
      brand_scope: brandScope.value,
      topic: topicFilter.value || undefined,
    });
    rows.value = data.rows;
    coverage.value = data.coverage;
    summaries.value = data.summaries;
    totalRows.value = data.rows.length;
    resultPage.value = 1;
  } catch (err) {
    resultsError.value = parseApiError(err).message || "结果加载失败";
  } finally {
    resultsLoading.value = false;
  }
}

async function loadSources(
  trackerIdValue: number,
  runId: number,
): Promise<void> {
  sourcesLoading.value = true;
  sourcesError.value = null;
  try {
    const data = await getSources(trackerIdValue, runId, {
      group_by: sourcesGroupBy.value,
      ownership: sourcesOwnership.value,
    });
    sources.value = data.rows;
  } catch (err) {
    sourcesError.value = parseApiError(err).message || "来源加载失败";
  } finally {
    sourcesLoading.value = false;
  }
}

async function loadTrend(trackerIdValue: number): Promise<void> {
  trendLoading.value = true;
  trendError.value = null;
  try {
    trend.value = await getTrend(trackerIdValue, { days: trendDays.value });
  } catch (err) {
    trendError.value = parseApiError(err).message || "趋势加载失败";
  } finally {
    trendLoading.value = false;
  }
}

// ============================================================================
// 交互
// ============================================================================

function onSelectRun(runId: number): void {
  selectedRunId.value = runId;
  if (trackerId.value && runId) void loadAllRunData(trackerId.value, runId);
}

function onBrandScopeChange(value: string): void {
  brandScope.value = value as "all" | "neutral" | "branded";
  if (trackerId.value && selectedRunId.value)
    void loadResults(trackerId.value, selectedRunId.value);
}

function onTopicChange(value: string): void {
  topicFilter.value = value;
  if (trackerId.value && selectedRunId.value)
    void loadResults(trackerId.value, selectedRunId.value);
}

function toggleBrandFilter(brandName: string): void {
  selectedBrand.value = selectedBrand.value === brandName ? null : brandName;
}

function onSourcesGroupByChange(value: "url" | "domain"): void {
  sourcesGroupBy.value = value;
  if (trackerId.value && selectedRunId.value)
    void loadSources(trackerId.value, selectedRunId.value);
}

function onSourcesOwnershipChange(
  value: "all" | "own" | "competitor" | "other",
): void {
  sourcesOwnership.value = value;
  if (trackerId.value && selectedRunId.value)
    void loadSources(trackerId.value, selectedRunId.value);
}

function onTrendDaysChange(value: number): void {
  trendDays.value = value as 7 | 28 | 90;
  if (trackerId.value) void loadTrend(trackerId.value);
}

function runOptionLabel(r: TrackerRow): string {
  //运行状态走文案映射，不硬编码「已完成」：失败/进行中的运行不得谎报已完成（C-S9）
  const statusText = RUN_STATUS_LABELS[r.status] ?? r.status;
  const triggerText =
    r.trigger === "scheduled"
      ? "定时"
      : r.trigger === "baseline"
        ? "基线"
        : "手动";
  return `运行 #${r.id} │ ${statusText}(${triggerText}) │ ${formatShortTime(r.created_at)} │ 完成 ${r.completed}/${r.expected}`;
}

// C-S9：正文口径与头部下拉同源（同一 RUN_STATUS_LABELS 映射），
// 失败/进行中的运行不得谎报「完成」，避免头部与正文互相矛盾。
const runDetailText = computed(() => {
  const r = selectedRun.value;
  if (!r) return "";
  const statusText = RUN_STATUS_LABELS[r.status] ?? r.status;
  const triggerText =
    r.trigger === "scheduled"
      ? "定时"
      : r.trigger === "baseline"
        ? "基线"
        : "手动";
  return `运行 #${r.id} ${statusText}(${triggerText}) ${formatShortTime(r.created_at)} 完成 ${r.completed}/${r.expected}`;
});

function averagePosition(s: BrandSummary): string {
  if (s.position_count <= 0) return "暂无";
  return (s.position_total / s.position_count).toFixed(1);
}

function ownershipClass(own: boolean): string {
  return own ? "ai-ownership-badge--own" : "ai-ownership-badge--other";
}

function goBack(): void {
  router.push("/geo/ai-visibility");
}

function openEdit(): void {
  editingDetail.value = tracker.value;
  editOpen.value = true;
}

async function onSaved(): Promise<void> {
  if (trackerId.value) await loadDetail(trackerId.value);
}

/** 来源重试（事件 handler 无参，包一层取当前 run） */
function retrySources(): void {
  if (trackerId.value && selectedRunId.value)
    void loadSources(trackerId.value, selectedRunId.value);
}

/**
 * FIX-R3：详情「重试」按钮。
 *
 * 根因：模板此前写 `@click="loadDetail"`（无括号）⇒ Vue 把 MouseEvent 当作
 * `trackerIdValue` 传给 loadDetail ⇒ getTrackerDetail(MouseEvent) ⇒ 请求 ID 非法
 * ⇒ 重试必失败。
 *
 * 修法：模板改调无参的 retryDetail，由它从**当前上下文**取 trackerId
 * （⛔ 不用 $event 凑 —— $event 是 MouseEvent，不是 ID）。
 */
function retryDetail(): void {
  if (trackerId.value) void loadDetail(trackerId.value);
}

/**
 * FIX-R3：结果「重试」按钮。同 retryDetail：
 * 必须传当前上下文的 trackerId + selectedRunId，⛔ 不能传 $event。
 */
function retryResults(): void {
  if (trackerId.value && selectedRunId.value)
    void loadResults(trackerId.value, selectedRunId.value);
}

/** 趋势重试（事件 handler 无参） */
function retryTrend(): void {
  if (trackerId.value) void loadTrend(trackerId.value);
}

function openAnswer(
  row: ObservationRow,
  offset: number | null | undefined,
): void {
  currentObservation.value = row;
  answerOpen.value = true;
  // first_mention_offset 滚动定位由 AIAnswerDrawer 在打开渲染后内部处理
  void offset;
}

async function confirmRunOnce(): Promise<void> {
  try {
    await ElMessageBox.confirm(
      "将按当前已启用问题发起一次采样，并消耗模型配额。运行完成后可在结果页查看。",
      "立即运行追踪器？",
      {
        confirmButtonText: "确认运行",
        cancelButtonText: "取消",
        type: "warning",
      },
    );
  } catch {
    return;
  }
  try {
    await createRun(trackerId.value);
    ElMessage.success("已创建运行任务");
    setTimeout(() => void loadRuns(trackerId.value), 3000);
  } catch (err) {
    const parsed = parseApiError(err);
    if (parsed.errorCode === "GEO_AI_TRACKER_RUN_IN_PROGRESS") {
      ElMessage.warning("已有进行中的运行，请等待完成");
      return;
    }
    if (
      parsed.errorCode === "INSUFFICIENT_CREDITS" ||
      parsed.errorCode === "QUOTA_EXCEEDED"
    ) {
      ElMessage.warning("配额不足，无法启动运行");
      return;
    }
    ElMessage.error(parsed.message || "操作失败，请重试");
  }
}

function onResultPageChange(page: number): void {
  resultPage.value = page;
}

/** 分页后的展示行 */
const displayRows = computed(() => {
  const start = (resultPage.value - 1) * PAGE_SIZE;
  return filteredRows.value.slice(start, start + PAGE_SIZE);
});

// 初始化
onMounted(() => {
  const id = trackerId.value;
  if (id) {
    void loadDetail(id).then(() => loadRuns(id));
  }
});

// 切换 run 时加载数据
watch(
  [selectedRunId, trackerId],
  ([runId, tid]) => {
    if (runId && tid) void loadAllRunData(tid, runId);
  },
  { immediate: true },
);
</script>

<style scoped lang="scss">
.ai-visibility-results {
  width: 100%;
  max-width: none;
  padding: 0;
}

.ai-visibility-results__container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ai-visibility-results__header {
  display: flex;
  flex-direction: column;
}

.ai-visibility-results__meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-visibility-results__meta-enabled {
  color: #667eea;
}

.ai-visibility-results__meta-paused {
  color: var(--el-text-color-secondary);
}

.ai-visibility-results__error {
  margin: 0;
}

.ai-visibility-results__no-run {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 64px 16px;
}

.ai-visibility-results__no-run-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}

.ai-visibility-results__no-run-desc {
  margin: 0 0 8px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-visibility-results__run-card {
  border-radius: 12px;
}

.ai-visibility-results__run-row {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.ai-visibility-results__run-detail {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-visibility-results__coverage {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 14px;
  flex-wrap: wrap;
}

.ai-visibility-results__coverage-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}

.ai-visibility-results__coverage-bar {
  flex: 1;
  min-width: 240px;
  max-width: 480px;
}

.ai-visibility-results__coverage-empty {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-visibility-results__coverage-text {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-visibility-results__coverage-warn {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  margin-top: 10px;
  padding: 8px 12px;
  background: rgba(245, 158, 11, 0.1);
  border: 1px solid rgba(245, 158, 11, 0.35);
  border-radius: 8px;
  font-size: 13px;
  color: #b45309;
}

.ai-visibility-results__coverage-warn-icon {
  flex-shrink: 0;
}

.ai-visibility-results__main {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ai-visibility-results__summary-card {
  border-radius: 12px;
}

.ai-visibility-results__summary-empty {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-visibility-results__summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
}

.ai-visibility-results__summary-item {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  padding: 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: none;
  cursor: pointer;
  text-align: left;
  transition: border-color 0.2s ease;

  &:hover {
    border-color: rgba(102, 126, 234, 0.6);
  }

  &.is-filtered {
    border-color: #667eea;
    background: rgba(102, 126, 234, 0.06);
  }
}

.ai-visibility-results__summary-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary, var(--el-text-color-primary));
}

.ai-visibility-results__summary-stats {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-ownership-badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 4px;
  font-size: 12px;

  &--own {
    background: rgba(102, 126, 234, 0.14);
    color: #667eea;
  }

  &--other {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
  }
}

.ai-visibility-results__results-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.ai-visibility-results__results-title {
  font-size: 16px;
  font-weight: 600;
}

.ai-visibility-results__results-filters {
  display: flex;
  gap: 8px;
}

.ai-visibility-results__results-area {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ai-visibility-results__results-error {
  margin: 0;
}

.ai-visibility-results__results-empty {
  padding: 32px 16px;
  text-align: center;
  font-size: 14px;
  color: var(--el-text-color-secondary);
  border: 1px dashed var(--el-border-color-lighter);
  border-radius: 12px;
}

.ai-visibility-results__results-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ai-visibility-results__results-pagination {
  justify-content: center;
  padding-top: 8px;
}

.ai-visibility-results__sources-card,
.ai-visibility-results__trend-card {
  border-radius: 12px;
}
</style>
