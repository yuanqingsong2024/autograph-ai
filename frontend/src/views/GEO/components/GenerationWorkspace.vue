<template>
  <div class="generation-workspace">
    <el-card shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <span>创建生成任务</span>
        </div>
      </template>
      <el-form :model="form" label-width="110px" class="generation-form">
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
            multiple
            class="w-full"
            placeholder="选择问题（至少一个）"
          >
            <el-option
              v-for="q in setQuestions"
              :key="q.id"
              :label="`${q.position}. ${q.question_text}`"
              :value="q.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="生成类型" required>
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
        <el-form-item label="补充参数">
          <el-input
            v-model="form.extraParams"
            type="textarea"
            :rows="2"
            placeholder="可选，如语气/长度要求"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="creating" @click="createJob">
            创建生成任务
          </el-button>
        </el-form-item>
      </el-form>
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
            {{ GENERATION_TYPE_LABELS[row.generation_type as GenerationType] ?? row.generation_type }}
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
import { computed, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { useGeoTrustedStore } from "@/stores/geo_trusted";
import {
  geoTrustedApi,
  GENERATION_TYPE_LABELS,
  type GenerationType,
  type GenerationJob,
  type GeoQuestion,
  type KnowledgeSnapshot,
} from "@/api/modules/geo_trusted";

const store = useGeoTrustedStore();

const creating = ref(false);
const qualityDrawer = ref(false);
const selectedJob = ref<GenerationJob | null>(null);
const jobs = ref<GenerationJob[]>([]);
const snapshots = ref<KnowledgeSnapshot[]>([]);
const setQuestions = ref<GeoQuestion[]>([]);

const form = ref({
  knowledge_snapshot_id: null as number | null,
  question_set_id: null as number | null,
  question_ids: [] as number[],
  generation_type: "article" as GenerationType,
  extraParams: "",
});

const campaignId = computed(() => store.currentCampaignId);
const brandId = computed(() => store.currentBrand?.campaign.id ?? null);

const frozenSets = computed(() =>
  store.questionSets.filter((q) => q.status === "frozen")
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

function jobStatusTag(s: string): "info" | "warning" | "success" | "danger" | "primary" {
  const map: Record<string, "info" | "warning" | "success" | "danger" | "primary"> = {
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

async function loadSnapshots(): Promise<void> {
  const baseId = store.knowledgeBases[0]?.id;
  if (!baseId) return;
  // 快照列表通过知识库查询（此处使用 store 中的快照或调用列表）
  snapshots.value = store.snapshots;
}

async function loadSetQuestions(setId: number): Promise<void> {
  setQuestions.value = await store.fetchQuestionSetDetail(setId);
  form.value.question_ids = [];
}

async function createJob(): Promise<void> {
  if (!form.value.knowledge_snapshot_id) {
    ElMessage.warning("请选择知识快照");
    return;
  }
  if (!form.value.question_set_id) {
    ElMessage.warning("请选择问题集");
    return;
  }
  if (form.value.question_ids.length === 0) {
    ElMessage.warning("请至少选择一个问题");
    return;
  }
  creating.value = true;
  try {
    const params: Record<string, unknown> = {};
    if (form.value.extraParams.trim()) params.style = form.value.extraParams.trim();
    const job = await geoTrustedApi.createGenerationJob({
      campaign_id: campaignId.value as number,
      knowledge_snapshot_id: form.value.knowledge_snapshot_id,
      question_ids: form.value.question_ids,
      generation_type: form.value.generation_type,
      input_params: params,
    });
    ElMessage.success(`生成任务已创建（#${job.id}）`);
    await refreshJobs();
    // 简单轮询任务状态
    pollJob(job.id);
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
      const idx = jobs.value.findIndex((j) => j.id === jobId);
      if (idx >= 0) jobs.value[idx] = job;
      if (job.status === "succeeded" || job.status === "failed" || job.status === "cancelled") {
        clearInterval(timer);
      }
    } catch {
      // 单次轮询失败不中断
    }
    if (attempts >= 30) clearInterval(timer);
  }, 2000);
}

async function refreshJobs(): Promise<void> {
  // 生成任务列表：查询采样运行中关联的 Job，或直接轮询已知任务
  // 这里通过创建时记录 + 重新查询确认
  try {
    // 后端未提供 generation jobs 列表端点，仅能按 id 查询；此处保留已加载任务
  } catch (err) {
    ElMessage.error((err as Error).message || "刷新失败");
  }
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
  await loadSnapshots();
});
</script>

<style scoped>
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