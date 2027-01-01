<template>
  <div class="diagnosis-workspace">
    <!-- 问题集管理 -->
    <el-card shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <span>问题集</span>
          <el-button type="primary" size="small" @click="openQuestionSetDialog">
            新建问题集
          </el-button>
        </div>
      </template>
      <el-table :data="store.questionSets" size="small" empty-text="暂无问题集">
        <el-table-column prop="name" label="名称" min-width="140" />
        <el-table-column prop="version" label="版本" width="70" />
        <el-table-column prop="locale" label="语言" width="80" />
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="questionSetStatusTag(row.status)" size="small">
              {{ questionSetStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="set_hash" label="集合哈希" min-width="160">
          <template #default="{ row }">
            <span v-if="row.set_hash" class="mono"
              >{{ row.set_hash.slice(0, 16) }}...</span
            >
            <span v-else class="text-muted">未冻结</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="300" fixed="right">
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="selectQuestionSet(row)"
            >
              查看问题
            </el-button>
            <!-- C-G1：冻结置灰必须给原因（冻结需≥1 题） -->
            <el-tooltip
              :disabled="row.status !== 'draft' || !!questionCount(row.id)"
              content="冻结需至少 1 道问题"
              placement="top"
            >
              <span>
                <el-button
                  v-if="row.status === 'draft'"
                  link
                  type="success"
                  size="small"
                  :disabled="!questionCount(row.id)"
                  @click="freezeQuestionSet(row)"
                >
                  冻结
                </el-button>
              </span>
            </el-tooltip>
            <!-- C-G1：已冻结禁止新增/编辑问题 -->
            <el-tooltip
              :disabled="row.status !== 'frozen'"
              content="已冻结的问题集不可新增或编辑问题"
              placement="top"
            >
              <span>
                <el-button
                  v-if="row.status === 'draft'"
                  link
                  type="primary"
                  size="small"
                  :disabled="row.status === 'frozen'"
                  @click="openQuestionDialog"
                >
                  新增问题
                </el-button>
              </span>
            </el-tooltip>
            <!-- C-G2：草稿可硬删；已冻结集只能归档（后端 DELETE 只允许 frozen→archived，
                 其余状态返回 409）—— 按钮与后端接口语义一一对应，⛔ 不会点了报 405 -->
            <el-button
              v-if="row.status === 'draft'"
              link
              type="danger"
              size="small"
              data-testid="delete-question-set"
              @click="deleteQuestionSet(row)"
            >
              删除
            </el-button>
            <el-button
              v-else-if="row.status === 'frozen'"
              link
              type="warning"
              size="small"
              data-testid="archive-question-set"
              @click="archiveQuestionSet(row)"
            >
              归档
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 当前问题集详情 -->
    <el-card v-if="currentSet" shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <span>问题列表：{{ currentSet.name }}</span>
          <!-- C-G1：仅草稿显示新增问题；已冻结的问题集禁止新增（前端拦截，后端校验由 BE-3 卡补） -->
          <el-button
            v-if="currentSet.status === 'draft'"
            type="primary"
            size="small"
            @click="openQuestionDialog"
          >
            新增问题
          </el-button>
          <span
            v-if="currentSet.status === 'frozen'"
            class="text-muted frozen-hint"
          >
            已冻结，不可新增或编辑问题
          </span>
        </div>
      </template>
      <el-empty v-if="currentQuestions.length === 0" description="暂无问题" />
      <el-table v-else :data="currentQuestions" size="small">
        <el-table-column prop="position" label="序号" width="60" />
        <el-table-column prop="question_text" label="问题" min-width="200" />
        <el-table-column prop="intent" label="意图" width="120">
          <template #default="{ row }">
            <!-- C-M2：意图是后端代码（brand_fact / comparison …），不得原样上屏 -->
            <span :title="row.intent">{{
              questionIntentLabel(row.intent)
            }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="target_entity" label="目标实体" width="120">
          <template #default="{ row }">
            <span v-if="row.target_entity">{{ row.target_entity }}</span>
            <span v-else class="text-muted">—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 采样运行 -->
    <el-card shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <span>采样运行</span>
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
            <el-button type="primary" size="small" @click="openSamplingDialog">
              发起采样
            </el-button>
          </div>
        </div>
      </template>
      <el-empty v-if="filteredRuns.length === 0" description="暂无采样运行" />
      <el-table v-else :data="filteredRuns" size="small" @row-click="selectRun">
        <el-table-column prop="id" label="#" width="50" />
        <el-table-column label="来源" width="140">
          <template #default="{ row }">
            <el-tag :type="sourceTypeTag(row.source_type)" size="small">
              {{
                SOURCE_LABELS[row.source_type as SourceType] ?? row.source_type
              }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="purpose" label="用途" width="90">
          <template #default="{ row }">
            {{ purposeLabel(row.purpose) }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="130">
          <template #default="{ row }">
            <el-tag :type="runStatusTag(row.status)" size="small">
              {{ runStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="error_summary"
          label="失败原因"
          min-width="180"
        />
        <el-table-column label="成功/总数" width="100">
          <template #default="{ row }">
            {{ row.succeeded_count }}/{{ row.total_count }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="120">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'queued' || row.status === 'running'"
              link
              type="danger"
              size="small"
              @click.stop="cancelRun(row)"
            >
              取消
            </el-button>
            <span
              v-if="deletableStatuses.includes(row.status)"
              class="run-delete-slot"
            >
              <el-button
                link
                type="danger"
                size="small"
                data-testid="delete-run"
                @click.stop="deleteRun(row)"
              >
                删除
              </el-button>
              <span class="run-delete-hint" data-testid="delete-run-hint"
                >被报告、监测或复测引用时不可删</span
              >
            </span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 采样结果 -->
    <el-card v-if="selectedRun" shadow="never">
      <template #header>
        <div class="card-header">
          <span>运行 #{{ selectedRun.id }} 结果</span>
          <el-button size="small" @click="refreshResults">刷新</el-button>
        </div>
      </template>
      <el-empty
        v-if="results.length === 0"
        description="暂无结果（worker 未消费或采样未完成）"
      />
      <el-table v-else :data="results" size="small">
        <el-table-column prop="id" label="#" width="50" />
        <el-table-column prop="question_id" label="问题 ID" width="90" />
        <el-table-column prop="status" label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="resultStatusTag(row.status)" size="small">
              {{ resultStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="answer_text"
          label="回答"
          min-width="200"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span v-if="row.answer_text">{{ row.answer_text }}</span>
            <span v-else class="text-muted">{{
              row.error_summary || "无回答"
            }}</span>
          </template>
        </el-table-column>
        <el-table-column label="品牌提及" width="90">
          <template #default="{ row }">
            <span v-if="row.brand_mentioned === true" class="text-success"
              >是</span
            >
            <span v-else-if="row.brand_mentioned === false" class="text-muted"
              >否</span
            >
            <span v-else class="text-muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="证据" width="80">
          <template #default="{ row }">
            <el-tag v-if="row.evidence?.length" size="small" type="success">
              {{ row.evidence.length }}
            </el-tag>
            <span v-else class="text-muted">无</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新建问题集对话框 -->
    <el-dialog
      v-model="questionSetDialogVisible"
      title="新建问题集"
      width="420px"
    >
      <el-form :model="questionSetForm" label-width="60px">
        <el-form-item label="名称" required>
          <el-input v-model="questionSetForm.name" placeholder="问题集名称" />
        </el-form-item>
        <el-form-item label="语言">
          <el-input v-model="questionSetForm.locale" placeholder="zh-CN" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="questionSetDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveQuestionSet">创建</el-button>
      </template>
    </el-dialog>

    <!-- 新增问题对话框 -->
    <el-dialog v-model="questionDialogVisible" title="新增问题" width="480px">
      <el-form :model="questionForm" label-width="70px">
        <el-form-item label="问题" required>
          <el-input v-model="questionForm.text" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="意图" required>
          <!-- C-M2：占位符里不得出现后端代码 brand_fact；改成中文候选的引导语 -->
          <el-select
            v-model="questionForm.intent"
            filterable
            allow-create
            default-first-option
            class="w-full"
            placeholder="选择或输入问题意图"
          >
            <el-option
              v-for="(label, value) in QUESTION_INTENT_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="目标实体">
          <el-input v-model="questionForm.target_entity" placeholder="可选" />
        </el-form-item>
        <el-form-item label="序号">
          <el-input-number v-model="questionForm.position" :min="1" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="questionDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveQuestion">保存</el-button>
      </template>
    </el-dialog>

    <!-- 发起采样对话框 -->
    <el-dialog
      v-model="samplingDialogVisible"
      title="发起采样运行"
      width="480px"
    >
      <el-form :model="samplingForm" label-width="90px">
        <el-form-item label="问题集" required>
          <el-select
            v-model="samplingForm.question_set_id"
            class="w-full"
            placeholder="选择冻结的问题集"
          >
            <el-option
              v-for="qs in store.questionSets.filter(
                (q) => q.status === 'frozen',
              )"
              :key="qs.id"
              :label="qs.name"
              :value="qs.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="来源" required>
          <el-select v-model="samplingForm.source_type" class="w-full">
            <el-option
              v-for="(label, value) in SOURCE_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="配置引用">
          <el-input
            v-model="samplingForm.adapter_config_ref"
            placeholder="可选"
          />
        </el-form-item>
        <el-form-item label="用途">
          <el-select v-model="samplingForm.purpose" class="w-full">
            <el-option label="基线采样" value="baseline" />
            <el-option label="临时采样" value="ad_hoc" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="samplingDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createSampling">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useGeoTrustedStore } from "@/stores/geo_trusted";
import {
  geoTrustedApi,
  SOURCE_LABELS,
  type SourceType,
  type QuestionSet,
  type GeoQuestion,
  type SamplingRun,
  type SamplingResult,
} from "@/api/modules/geo_trusted";
import { QUESTION_INTENT_LABELS, questionIntentLabel } from "../geoCopyLabels";

const store = useGeoTrustedStore();

const questionSetDialogVisible = ref(false);
const questionDialogVisible = ref(false);
const samplingDialogVisible = ref(false);
const currentSet = ref<QuestionSet | null>(null);
const currentQuestions = ref<GeoQuestion[]>([]);
const selectedRun = ref<SamplingRun | null>(null);
const results = ref<SamplingResult[]>([]);
const sourceFilter = ref<string | null>(null);

const questionSetForm = ref({ name: "", locale: "zh-CN" });
const questionForm = ref({
  text: "",
  intent: "brand_fact",
  target_entity: "",
  position: 1,
});
const samplingForm = ref({
  question_set_id: null as number | null,
  source_type: "model_api" as SourceType,
  adapter_config_ref: "",
  purpose: "baseline",
});

const campaignId = computed(() => store.currentCampaignId);
const brandId = computed(() => store.currentBrand?.brand.id ?? null);

const filteredRuns = computed(() => {
  if (!sourceFilter.value) return store.samplingRuns;
  return store.samplingRuns.filter((r) => r.source_type === sourceFilter.value);
});

function questionCount(setId: number): number {
  return store.questionSetQuestions[setId]?.length ?? 0;
}

function questionSetStatusLabel(s: string): string {
  return { draft: "草稿", frozen: "已冻结", archived: "已归档" }[s] ?? s;
}
function questionSetStatusTag(s: string): "info" | "success" | "warning" {
  const map: Record<string, "info" | "success" | "warning"> = {
    draft: "info",
    frozen: "success",
    archived: "warning",
  };
  return map[s] ?? "info";
}

function purposeLabel(p: string): string {
  return { baseline: "基线", retest: "复测", ad_hoc: "临时" }[p] ?? p;
}

function runStatusLabel(s: string): string {
  const map: Record<string, string> = {
    queued: "排队中",
    running: "运行中",
    succeeded: "成功",
    partial_failed: "部分失败",
    failed: "失败",
    cancelled: "已取消",
    needs_user_action: "需用户操作",
  };
  return map[s] ?? s;
}

function runStatusTag(
  s: string,
): "info" | "warning" | "success" | "danger" | "primary" {
  const map: Record<
    string,
    "info" | "warning" | "success" | "danger" | "primary"
  > = {
    queued: "info",
    running: "warning",
    succeeded: "success",
    partial_failed: "danger",
    failed: "danger",
    cancelled: "info",
    needs_user_action: "primary",
  };
  return map[s] ?? "info";
}

function resultStatusLabel(s: string): string {
  const map: Record<string, string> = {
    succeeded: "成功",
    failed: "失败",
    cancelled: "已取消",
    needs_user_action: "需用户操作",
    unparseable: "不可解析",
  };
  return map[s] ?? s;
}

function resultStatusTag(s: string): "success" | "danger" | "info" | "primary" {
  const map: Record<string, "success" | "danger" | "info" | "primary"> = {
    succeeded: "success",
    failed: "danger",
    cancelled: "info",
    needs_user_action: "primary",
    unparseable: "info",
  };
  return map[s] ?? "info";
}

function sourceTypeTag(
  s: SourceType,
): "primary" | "success" | "warning" | "info" {
  const map: Record<SourceType, "primary" | "success" | "warning" | "info"> = {
    model_api: "primary",
    manual_import: "success",
    browser_automation: "warning",
    generic_web_search: "info",
  };
  return map[s] ?? "info";
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString("zh-CN", { hour12: false });
}

function openQuestionSetDialog(): void {
  questionSetForm.value = { name: "", locale: "zh-CN" };
  questionSetDialogVisible.value = true;
}

async function saveQuestionSet(): Promise<void> {
  if (!brandId.value) {
    ElMessage.warning("请先在顶部选择 Campaign");
    return;
  }
  if (!questionSetForm.value.name.trim()) {
    ElMessage.warning("名称必填");
    return;
  }
  try {
    await geoTrustedApi.createQuestionSet(brandId.value, questionSetForm.value);
    ElMessage.success("问题集创建成功");
    questionSetDialogVisible.value = false;
    await store.fetchQuestionSets(campaignId.value as number);
  } catch (err) {
    ElMessage.error((err as Error).message || "创建问题集失败");
  }
}

async function selectQuestionSet(set: QuestionSet): Promise<void> {
  currentSet.value = set;
  currentQuestions.value = await store.fetchQuestionSetDetail(set.id);
}

/** C-G1：已冻结的问题集禁止新增/编辑问题（前端拦截；后端校验由 BE-3 卡补）。 */
function isSetFrozen(set: QuestionSet | null): boolean {
  return set?.status === "frozen";
}

function openQuestionDialog(): void {
  if (isSetFrozen(currentSet.value)) {
    ElMessage.warning("已冻结的问题集不可新增或编辑问题");
    return;
  }
  questionForm.value = {
    text: "",
    intent: "brand_fact",
    target_entity: "",
    position: currentQuestions.value.length + 1,
  };
  questionDialogVisible.value = true;
}

async function saveQuestion(): Promise<void> {
  if (!currentSet.value) return;
  // C-G1：冻结后前端拦截新增/编辑问题（后端校验由 BE-3 卡补）
  if (isSetFrozen(currentSet.value)) {
    ElMessage.warning("已冻结的问题集不可新增或编辑问题");
    return;
  }
  if (!questionForm.value.text.trim()) {
    ElMessage.warning("问题内容必填");
    return;
  }
  try {
    await geoTrustedApi.createQuestion(currentSet.value.id, {
      text: questionForm.value.text.trim(),
      intent: questionForm.value.intent,
      target_entity: questionForm.value.target_entity || undefined,
      position: questionForm.value.position,
    });
    ElMessage.success("问题创建成功");
    questionDialogVisible.value = false;
    currentQuestions.value = await store.fetchQuestionSetDetail(
      currentSet.value.id,
    );
  } catch (err) {
    ElMessage.error((err as Error).message || "创建问题失败");
  }
}

/** 从 axios 错误中提取后端返回的中文 message（N5-2：409 业务提示）。 */
function extractBackendMessage(err: unknown): string | null {
  const payload = (
    err as { response?: { data?: { message?: string; detail?: string } } }
  )?.response?.data;
  const msg = payload?.message || payload?.detail;
  return typeof msg === "string" && msg.trim() ? msg.trim() : null;
}

async function freezeQuestionSet(set: QuestionSet): Promise<void> {
  try {
    await geoTrustedApi.freezeQuestionSet(set.id);
    ElMessage.success("问题集已冻结");
    await store.fetchQuestionSets(campaignId.value as number);
    currentQuestions.value = await store.fetchQuestionSetDetail(set.id);
  } catch (err) {
    // N5-2：409（内容重复）等业务错误由拦截器 showFriendlyError 弹详细通知，
    // 此处 toast 优先取后端中文 message，避免只显示 axios 英文 "Request failed with status code 409"。
    const backendMessage = extractBackendMessage(err);
    if (!backendMessage) {
      ElMessage.error((err as Error).message || "冻结失败");
    }
  }
}

function openSamplingDialog(): void {
  samplingForm.value = {
    question_set_id:
      store.questionSets.find((q) => q.status === "frozen")?.id ?? null,
    source_type: "model_api",
    adapter_config_ref: "",
    purpose: "baseline",
  };
  samplingDialogVisible.value = true;
}

async function createSampling(): Promise<void> {
  if (!samplingForm.value.question_set_id) {
    ElMessage.warning("请选择已冻结的问题集");
    return;
  }
  try {
    const run = await geoTrustedApi.createSamplingRun({
      campaign_id: campaignId.value as number,
      question_set_id: samplingForm.value.question_set_id,
      source_type: samplingForm.value.source_type,
      adapter_config_ref: samplingForm.value.adapter_config_ref || "default",
      purpose: samplingForm.value.purpose,
    });
    ElMessage.success(`采样任务已创建（#${run.id}）`);
    samplingDialogVisible.value = false;
    await store.fetchSamplingRuns(campaignId.value as number);
  } catch (err) {
    ElMessage.error((err as Error).message || "创建采样失败");
  }
}

async function selectRun(run: SamplingRun): Promise<void> {
  selectedRun.value = run;
  results.value = await store.fetchSamplingRunResults(run.id);
}

async function refreshResults(): Promise<void> {
  if (selectedRun.value) {
    results.value = await store.fetchSamplingRunResults(selectedRun.value.id);
    await store.fetchSamplingRuns(campaignId.value as number);
  }
}

async function cancelRun(run: SamplingRun): Promise<void> {
  try {
    await geoTrustedApi.cancelSamplingRun(run.id);
    ElMessage.success("采样已取消");
    await store.fetchSamplingRuns(campaignId.value as number);
  } catch (err) {
    ElMessage.error((err as Error).message || "取消失败");
  }
}

/** C-G2：删除草稿问题集。
 *
 * 后端 `DELETE /geo-promotion/question-sets/{id}` 按状态分派：draft → 硬删（200，
 * status=deleted）；frozen → 归档（200，status=archived）；archived → 409。
 * 因此草稿走「删除」、已冻结走「归档」，两个按钮都能真的完成操作。
 * ⛔ 不得把后端拒绝包装成成功提示（那会让用户以为数据已处理）。
 */
async function deleteQuestionSet(set: QuestionSet): Promise<void> {
  if (set.status !== "draft") {
    ElMessage.warning("仅草稿状态的问题集可删除");
    return;
  }
  try {
    await ElMessageBox.confirm(
      `确定删除问题集「${set.name}」？该操作不可撤销。`,
      "删除问题集",
      { confirmButtonText: "删除", cancelButtonText: "取消", type: "warning" },
    );
  } catch {
    return; // 用户取消
  }
  try {
    await geoTrustedApi.deleteQuestionSet(set.id);
    ElMessage.success(`问题集「${set.name}」已删除`);
    if (currentSet.value?.id === set.id) currentSet.value = null;
    await store.fetchQuestionSets(campaignId.value as number);
  } catch (err) {
    const status = (err as { response?: { status?: number } })?.response
      ?.status;
    const backendMsg = extractBackendMessage(err);
    if (status === 404) {
      ElMessage.warning("后端尚未提供草稿问题集删除接口，请联系开发");
    } else if (status === 405) {
      // 405 = 路径存在但方法不允许：说明前后端接口不一致，不能装作成功
      ElMessage.error("删除接口与后端不一致（405），请联系开发对齐接口");
    } else {
      ElMessage.error(backendMsg || "删除问题集失败");
    }
  }
}

/** C-G2：归档已冻结问题集（后端 DELETE 的合法语义就是 frozen→archived）。 */
async function archiveQuestionSet(set: QuestionSet): Promise<void> {
  if (set.status !== "frozen") {
    ElMessage.warning("仅已冻结的问题集可归档");
    return;
  }
  try {
    await ElMessageBox.confirm(
      `确定归档问题集「${set.name}」？归档后它不再出现在新建追踪器/采样中，历史运行与结果保留。`,
      "归档问题集",
      { confirmButtonText: "归档", cancelButtonText: "取消", type: "warning" },
    );
  } catch {
    return;
  }
  try {
    await geoTrustedApi.archiveQuestionSet(set.id);
    ElMessage.success(`问题集「${set.name}」已归档`);
    if (currentSet.value?.id === set.id) currentSet.value = null;
    await store.fetchQuestionSets(campaignId.value as number);
  } catch (err) {
    const status = (err as { response?: { status?: number } })?.response
      ?.status;
    const backendMsg = extractBackendMessage(err);
    if (status === 404) {
      ElMessage.warning("后端尚未提供问题集归档接口，请联系开发");
    } else if (status === 405) {
      ElMessage.error("归档接口与后端不一致（405），请联系开发对齐接口");
    } else {
      ElMessage.error(backendMsg || "归档问题集失败");
    }
  }
}

const deletableStatuses = [
  "cancelled",
  "failed",
  "succeeded",
  "partial_failed",
  "needs_user_action",
];
async function deleteRun(run: SamplingRun): Promise<void> {
  if (!deletableStatuses.includes(run.status)) {
    ElMessage.warning("仅终态采样运行可删除");
    return;
  }
  try {
    await ElMessageBox.confirm(
      `确定删除采样运行 #${run.id}（${runStatusLabel(run.status)}）及其全部结果与证据？此操作不可撤销。`,
      "删除采样运行",
      { confirmButtonText: "删除", cancelButtonText: "取消", type: "warning" },
    );
  } catch {
    return;
  }
  try {
    await geoTrustedApi.deleteSamplingRun(run.id);
    ElMessage.success(`采样运行 #${run.id} 已删除`);
  } catch (err) {
    const status = (err as { response?: { status?: number } })?.response
      ?.status;
    if (status === 404) {
      ElMessage.warning("运行不存在或已被删除");
    } else if (status === 405) {
      // 405 = 路径存在但方法不允许：说明前后端接口不一致，不能装作成功
      ElMessage.error("删除接口与后端不一致（405），请联系开发对齐接口");
    } else {
      ElMessage.error(extractBackendMessage(err) || "删除采样运行失败");
    }
    if (status !== 404) return;
  }
  if (selectedRun.value?.id === run.id) {
    selectedRun.value = null;
    results.value = [];
  }
  if (campaignId.value !== null) {
    try {
      await store.fetchSamplingRuns(campaignId.value);
    } catch {
      ElMessage.warning("列表刷新失败，请手动刷新采样");
    }
  }
}

onMounted(async () => {
  if (campaignId.value !== null && store.samplingRuns.length === 0) {
    await store.fetchSamplingRuns(campaignId.value);
  }
});
</script>

<style scoped>
/* C-G2：采样运行删除 —— 禁用按钮旁必须给出可见原因（不能只靠 tooltip） */
.run-delete-slot {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-left: 8px;
}

.run-delete-hint {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
  white-space: nowrap;
}

.frozen-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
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
.text-success {
  color: var(--el-color-success);
}
.mono {
  font-family: monospace;
}
.w-full {
  width: 100%;
}
</style>
