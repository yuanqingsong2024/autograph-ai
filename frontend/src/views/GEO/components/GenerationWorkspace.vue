<template>
  <div class="generation-workspace">
    <el-card shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <strong>创作方式</strong>
          <GlossaryTooltip
            title="GEO"
            description="生成式引擎优化：观察品牌在模型回答中的提及和引用。样本不代表全部用户。"
          />
          <GlossaryTooltip
            title="SEO"
            description="搜索引擎优化：改善网页的可发现性和内容质量。"
            link="/seo/website-audit"
          />
        </div>
      </template>
      <div role="group" class="creation-mode" aria-label="创作方式">
        <button
          type="button"
          :aria-pressed="!pro"
          :disabled="creating"
          @click="setMode(false)"
        >
          单篇创作
        </button>
        <button
          type="button"
          :aria-pressed="pro"
          :disabled="creating"
          @click="setMode(true)"
        >
          专业批量
        </button>
      </div>
      <div class="creation-status" role="status">
        {{ hint }}
        <el-button v-if="problem" link type="primary" @click="retry"
          >重新加载</el-button
        >
        <el-button
          v-else-if="!loading && !snapshots.length"
          link
          type="primary"
          @click="emit('prepare', 'knowledge')"
          >去准备资料</el-button
        >
        <el-button
          v-else-if="
            !loading &&
            (!frozenSets.length || (form.question_set_id && !available.length))
          "
          link
          type="primary"
          @click="emit('prepare', 'diagnosis')"
          >去整理题集</el-button
        >
      </div>
      <el-alert
        v-if="!tipSeen"
        title="首次生成：先审核有来源的事实，再创建知识快照并冻结题集。草稿需要人工审核，不会自动发布。"
        type="info"
        show-icon
        close-text="知道了"
        @close="dismissTip"
      />
      <el-form
        :model="form"
        label-width="90px"
        :disabled="creating"
        class="generation-form"
      >
        <el-form-item label="知识快照" required>
          <el-select
            v-model="form.knowledge_snapshot_id"
            class="w-full"
            placeholder="选择快照（先创建品牌与快照）"
            :disabled="snapshots.length === 0"
          >
            <el-option
              v-for="s in snapshots"
              :key="s.id"
              :label="`快照 #${s.id} · ${s.snapshot_hash.slice(0, 10)}… (${s.member_count} 条)`"
              :value="s.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="问题集" required>
          <el-select
            v-model="form.question_set_id"
            class="w-full"
            :disabled="loading || !snapshots.length"
            placeholder="选择已冻结的问题集"
            @change="loadSetQuestions"
          >
            <el-option
              v-for="qs in frozenSets"
              :key="qs.id"
              :label="qs.name"
              :value="qs.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="问题" required>
          <el-select
            v-model="form.question_ids"
            filterable
            multiple
            class="w-full"
            placeholder="选择问题（至少一个）"
          >
            <el-option
              v-for="q in setQuestions"
              :key="q.id"
              :disabled="q.is_active === false"
              :label="`${q.position}. ${q.question_text}`"
              :value="q.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item v-if="pro && setQuestions.length" label="批量选题">
          <el-input v-model="topic" placeholder="按关键词匹配题目" clearable />
          <el-button
            link
            type="primary"
            :disabled="!matches.length"
            @click="form.question_ids = matches"
            >选用匹配题（{{ matches.length }}，最多 20 题）</el-button
          >
          <el-button link @click="form.question_ids = []">清空选择</el-button>
        </el-form-item>
        <el-form-item v-if="!pro" label="生成类型" required>
          <el-radio-group v-model="form.generation_type">
            <el-radio-button
              v-for="(label, value) in GENERATION_TYPE_LABELS"
              :key="value"
              :value="value"
            >
              {{ label }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <details class="style-options" :open="!!form.extraParams">
          <summary>
            写作偏好（可选）{{ form.extraParams.trim() ? " · 已设置" : "" }}
          </summary>
          <el-form-item label="补充参数">
            <el-input
              v-model="form.extraParams"
              type="textarea"
              :rows="2"
              placeholder="可选，如语气/长度要求"
            />
          </el-form-item>
        </details>
        <el-form-item v-if="!pro">
          <el-button
            type="primary"
            :disabled="!canCreate"
            :loading="creating"
            @click="createJob"
          >
            创建生成任务
          </el-button>
        </el-form-item>
      </el-form>
      <div v-show="pro">
        <BatchDesk
          v-if="opened && campaignId"
          :key="campaignId"
          :campaign-id="campaignId"
          :snapshot="form.knowledge_snapshot_id"
          :questions="form.question_ids"
          :style-text="form.extraParams"
          @changed="refreshJobs"
          @topic="form.extraParams = $event"
        />
      </div>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>生成任务</span>
          <el-button size="small" @click="refreshJobs">刷新</el-button>
        </div>
      </template>
      <el-empty v-if="jobs.length === 0" description="暂无生成任务" />
      <el-table v-else :data="jobs" size="small" @row-click="selectJob">
        <el-table-column prop="id" label="#" width="50" />
        <el-table-column label="类型" width="110">
          <template #default="{ row }">
            {{
              GENERATION_TYPE_LABELS[row.generation_type as GenerationType] ??
              row.generation_type
            }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="jobStatusTag(row.status)" size="small">
              {{ jobStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="130">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="asset_version_id" label="资产版本" width="90">
          <template #default="{ row }">
            <span v-if="row.asset_version_id">{{ row.asset_version_id }}</span>
            <span v-else class="text-muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="质量门" width="100">
          <template #default="{ row }">
            <el-tag
              v-if="row.quality_report"
              :type="row.quality_report.overall_passed ? 'success' : 'danger'"
              size="small"
            >
              {{ row.quality_report.overall_passed ? "通过" : "失败" }}
            </el-tag>
            <span v-else class="text-muted">—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 质量门详情抽屉 -->
    <el-drawer v-model="qualityDrawer" title="质量门报告" size="480px">
      <template v-if="selectedJob?.quality_report">
        <div
          v-for="(gate, name) in selectedJob.quality_report.gates"
          :key="name"
          class="gate-block"
        >
          <div class="gate-header">
            <span class="gate-name">{{ gateName(name) }}</span>
            <el-tag :type="gate.passed ? 'success' : 'danger'" size="small">
              {{ gate.passed ? "通过" : "失败" }}
            </el-tag>
          </div>
          <div v-if="gate.hits?.length" class="gate-hits">
            <div v-for="(hit, i) in gate.hits" :key="i" class="gate-hit">
              <div class="gate-hit__reason">{{ hit.reason }}</div>
              <div v-if="hit.revision_id" class="gate-hit__meta">
                revision #{{ hit.revision_id }}
              </div>
              <div v-if="hit.source_id" class="gate-hit__meta">
                source #{{ hit.source_id }}
              </div>
            </div>
          </div>
          <div v-else-if="gate.passed" class="gate-ok">无命中</div>
        </div>
      </template>
      <el-empty v-else description="该任务尚未生成质量报告" />
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { useDismissal } from "@/composables/useExperience";
import GlossaryTooltip from "@/components/GlossaryTooltip.vue";
import { defineAsyncComponent } from "vue";
import { useRoute } from "vue-router";
const BatchDesk = defineAsyncComponent(() => import("./BatchDesk.vue"));
import { useGeoTrustedStore } from "@/stores/geo_trusted";
import {
  geoTrustedApi,
  GENERATION_TYPE_LABELS,
  type GenerationType,
  type GenerationJob,
  type GeoQuestion,
  type KnowledgeSnapshot,
} from "@/api/modules/geo_trusted";

const emit = defineEmits<{ prepare: [tab: "knowledge" | "diagnosis"] }>();
const store = useGeoTrustedStore();
const route = useRoute();
const modeKey = "geo.creation.professional";
function initialMode() {
  if (
    route?.query?.batch &&
    Number(route.query.campaign) === store.currentCampaignId
  )
    return true;
  try {
    return localStorage.getItem(modeKey) === "1";
  } catch {
    return false;
  }
}
const pro = ref(initialMode());
const opened = ref(pro.value);
function setMode(value: boolean) {
  pro.value = value;
  if (value) opened.value = true;
  try {
    localStorage.setItem(modeKey, value ? "1" : "0");
  } catch {
    /* session only */
  }
}
const loading = ref(true);
const problem = ref("");
let requestId = 0;
const { seen: tipSeen, dismiss: dismissTip } =
  useDismissal("generation-tip-v1");

const creating = ref(false);
const qualityDrawer = ref(false);
const selectedJob = ref<GenerationJob | null>(null);
const jobs = computed(() => store.generationJobs);
let active = true;
const timers = new Set<ReturnType<typeof setInterval>>();
onUnmounted(() => {
  active = false;
  for (const timer of timers) clearInterval(timer);
  timers.clear();
});
const snapshots = ref<KnowledgeSnapshot[]>([]);
const setQuestions = ref<GeoQuestion[]>([]);
const topic = ref("");
const matches = computed(() =>
  setQuestions.value
    .filter(
      (q) =>
        q.is_active !== false &&
        q.question_text
          .toLowerCase()
          .includes(topic.value.trim().toLowerCase()),
    )
    .slice(0, 20)
    .map((q) => q.id),
);

const form = ref({
  knowledge_snapshot_id: null as number | null,
  question_set_id: null as number | null,
  question_ids: [] as number[],
  generation_type: "article" as GenerationType,
  extraParams: "",
});

const campaignId = computed(() => store.currentCampaignId);

const frozenSets = computed(() =>
  store.questionSets.filter((q) => q.status === "frozen"),
);

function gateName(name: string): string {
  const map: Record<string, string> = {
    fact_consistency: "事实一致性",
    source_coverage: "来源覆盖",
    prohibited_claim: "品牌禁用表述",
    geo_structure: "GEO 结构",
  };
  return map[name] ?? name;
}

function jobStatusLabel(s: string): string {
  const map: Record<string, string> = {
    queued: "排队中",
    running: "生成中",
    succeeded: "成功",
    failed: "失败",
    cancelled: "已取消",
    needs_user_action: "需用户操作",
  };
  return map[s] ?? s;
}

function jobStatusTag(
  s: string,
): "info" | "warning" | "success" | "danger" | "primary" {
  const map: Record<
    string,
    "info" | "warning" | "success" | "danger" | "primary"
  > = {
    queued: "info",
    running: "warning",
    succeeded: "success",
    failed: "danger",
    cancelled: "info",
    needs_user_action: "primary",
  };
  return map[s] ?? "info";
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString("zh-CN", { hour12: false });
}

const available = computed(() =>
  setQuestions.value.filter((q) => q.is_active !== false),
);
const canCreate = computed(
  () =>
    !loading.value &&
    !problem.value &&
    !creating.value &&
    !!campaignId.value &&
    snapshots.value.some((s) => s.id === form.value.knowledge_snapshot_id) &&
    frozenSets.value.some((q) => q.id === form.value.question_set_id) &&
    form.value.question_ids.length > 0 &&
    form.value.question_ids.every((id) =>
      available.value.some((q) => q.id === id),
    ),
);
const hint = computed(() => {
  if (creating.value) return "正在创建草稿任务，请勿重复提交…";
  if (loading.value) return "正在核对可用资料…";
  if (problem.value) return problem.value;
  if (!snapshots.value.length) return "先审核资料并创建知识快照。";
  if (!form.value.knowledge_snapshot_id) return "请选择本次使用的知识快照。";
  if (!frozenSets.value.length) return "还没有冻结的问题集。";
  if (!form.value.question_set_id) return "请选择已冻结的问题集。";
  if (!available.value.length) return "该问题集没有可用问题。";
  if (!form.value.question_ids.length) return "请选择至少一个问题。";
  return (
    "已选快照 #" +
    form.value.knowledge_snapshot_id +
    " · " +
    form.value.question_ids.length +
    " 题" +
    (pro.value ? " · 在下方确认类型和额度。" : " · 生成一份草稿，不自动发布。")
  );
});
async function loadSnapshots() {
  const id = campaignId.value;
  if (id === null) return;
  const seq = ++requestId;
  loading.value = true;
  problem.value = "";
  try {
    const list = await geoTrustedApi.listSnapshots(id);
    if (!active || requestId !== seq || id !== campaignId.value) return;
    snapshots.value = list;
    if (list.length === 1) form.value.knowledge_snapshot_id = list[0].id;
    if (frozenSets.value.length === 1 && !form.value.question_set_id) {
      form.value.question_set_id = frozenSets.value[0].id;
      await loadSetQuestions(frozenSets.value[0].id);
    }
  } catch {
    if (active && seq === requestId) problem.value = "知识快照加载失败。";
  } finally {
    if (seq === requestId) loading.value = false;
  }
}
async function loadSetQuestions(setId: number) {
  const seq = ++requestId;
  const id = campaignId.value;
  topic.value = "";
  form.value.question_ids = [];
  setQuestions.value = [];
  loading.value = true;
  problem.value = "";
  try {
    const detail = await geoTrustedApi.getQuestionSet(setId);
    if (
      !active ||
      seq !== requestId ||
      id !== campaignId.value ||
      form.value.question_set_id !== setId
    )
      return;
    setQuestions.value = detail.questions.filter(
      (q) => q.question_set_id === setId,
    );
    if (available.value.length === 1)
      form.value.question_ids = [available.value[0].id];
  } catch {
    if (active && seq === requestId) problem.value = "题目加载失败。";
  } finally {
    if (seq === requestId) loading.value = false;
  }
}
function retry() {
  if (form.value.question_set_id)
    void loadSetQuestions(form.value.question_set_id);
  else void loadSnapshots();
}
async function createJob(): Promise<void> {
  if (!canCreate.value || pro.value) return;
  creating.value = true;
  try {
    const params: Record<string, unknown> = {};
    if (form.value.extraParams.trim())
      params.style = form.value.extraParams.trim();
    const job = await geoTrustedApi.createGenerationJob({
      campaign_id: campaignId.value as number,
      knowledge_snapshot_id: form.value.knowledge_snapshot_id!,
      question_ids: form.value.question_ids,
      generation_type: form.value.generation_type,
      input_params: params,
    });
    if (!active || job.campaign_id !== campaignId.value) return;
    ElMessage.success(`生成任务已创建（#${job.id}）`);
    await refreshJobs();
    if (active) void pollJob(job.id);
  } catch (err) {
    ElMessage.error((err as Error).message || "创建生成任务失败");
  } finally {
    creating.value = false;
  }
}

async function pollJob(jobId: number): Promise<void> {
  let attempts = 0;
  const timer = setInterval(async () => {
    attempts += 1;
    try {
      const job = await geoTrustedApi.getGenerationJob(jobId);
      if (!active || job.campaign_id !== campaignId.value) return;
      const idx = jobs.value.findIndex((j) => j.id === jobId);
      if (idx >= 0) jobs.value[idx] = job;
      if (
        job.status === "succeeded" ||
        job.status === "failed" ||
        job.status === "cancelled"
      ) {
        clearInterval(timer);
        timers.delete(timer);
      }
    } catch {
      // 单次轮询失败不中断
    }
    if (attempts >= 30) {
      clearInterval(timer);
      timers.delete(timer);
    }
  }, 2000);
  timers.add(timer);
}

async function refreshJobs(): Promise<void> {
  if (active && campaignId.value !== null)
    await store.fetchGenerationJobs(campaignId.value);
}

function selectJob(job: GenerationJob): void {
  selectedJob.value = job;
  if (job.quality_report) {
    qualityDrawer.value = true;
  } else {
    ElMessage.info("该任务尚无质量报告");
  }
}

onMounted(async () => {
  await Promise.all([loadSnapshots(), refreshJobs()]);
});
</script>

<style scoped>
.creation-mode {
  display: flex;
  gap: 4px;
  padding: 4px;
  background: var(--el-fill-color-light);
  border-radius: 10px;
  width: fit-content;
  max-width: 100%;
}
.creation-mode button {
  padding: 8px 16px;
  min-height: 40px;
  border: 1px solid transparent;
  border-radius: 7px;
  background: transparent;
  color: var(--el-text-color-regular);
  cursor: pointer;
  font: inherit;
}
.creation-mode button[aria-pressed="true"] {
  background: var(--el-bg-color);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
  font-weight: 600;
}
.creation-mode button:focus-visible,
.style-options summary:focus-visible {
  outline: 2px solid var(--el-color-primary);
}
.creation-status,
.style-options {
  margin: 12px 0;
  color: var(--el-text-color-regular);
  font-size: 14px;
  line-height: 1.7;
}
.style-options summary {
  cursor: pointer;
  padding: 8px 0;
}
.generation-form {
  margin-top: 16px;
}
@media (max-width: 600px) {
  .creation-mode {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    width: 100%;
    box-sizing: border-box;
  }
  .creation-mode button {
    min-width: 0;
    padding: 8px 3px;
    white-space: normal;
    overflow-wrap: anywhere;
  }
  .generation-workspace :deep(.el-card__body) {
    padding: 12px;
  }
  .generation-form :deep(.el-form-item) {
    display: block;
  }
  .generation-form :deep(.el-form-item__label) {
    justify-content: flex-start;
    width: auto !important;
  }
  .generation-form :deep(.el-form-item__content) {
    margin-left: 0 !important;
    min-width: 0;
  }
  .generation-form :deep(.el-radio-group) {
    gap: 4px;
    flex-wrap: wrap;
  }
  .generation-form :deep(.el-radio-button__inner) {
    border: 1px solid var(--el-border-color);
    border-radius: 6px;
    min-height: 40px;
  }
  .card-header {
    flex-wrap: wrap;
  }
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.mb-16 {
  margin-bottom: 16px;
}
.w-full {
  width: 100%;
}
.text-muted {
  color: var(--el-text-color-secondary);
}
.gate-block {
  margin-bottom: 16px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-xs, 6px);
  padding: 12px;
}
.gate-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.gate-name {
  font-weight: 600;
}
.gate-hits {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.gate-hit {
  background: var(--el-color-danger-light-9);
  border-radius: var(--radius-xs, 4px);
  padding: 8px;
  font-size: 13px;
}
.gate-hit__reason {
  color: var(--el-color-danger);
}
.gate-hit__meta {
  color: var(--el-text-color-secondary);
  margin-top: 4px;
  font-family: monospace;
}
.gate-ok {
  color: var(--el-color-success);
  font-size: 13px;
}
</style>
