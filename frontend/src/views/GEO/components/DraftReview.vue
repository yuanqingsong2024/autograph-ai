<template>
  <section v-if="item.approval" class="review">
    <div class="bar">
      <span>第 {{ item.revision }} 版 · {{ labels[item.approval] }}</span>
      <el-button
        v-if="editable"
        link
        type="primary"
        :disabled="busy"
        @click="open"
        >修改草稿</el-button
      >
      <el-button
        v-if="editable"
        size="small"
        :disabled="busy || !item.quality_passed"
        @click="act('submit')"
        >提交审核</el-button
      >
    </div>
    <p v-if="item.writing?.resumed">
      从检查点复用 {{ item.writing.resumed }} 章
    </p>
    <details
      v-if="(item.revision || 0) > 1 && campaignId && batchId"
      @toggle="compare"
    >
      <summary>与上一版对比</summary>
      <template v-if="prior">
        <p>
          第 {{ prior.revision }} 版 → 第 {{ item.revision }} 版 ·
          {{ prior.title }} → {{ item.title }}
        </p>
        <label
          ><input v-model="onlyChanges" type="checkbox" />只看变化段落</label
        >
        <div class="contrast">
          <section v-for="(rows, i) in differences" :key="i">
            <strong
              >{{ i ? "当前版" : "上一版" }} ·
              {{ diff[i].filter((r) => r.changed).length }} 段变化</strong
            >
            <p
              v-for="(row, k) in rows"
              :key="k"
              :class="{ highlight: row.changed }"
            >
              第 {{ row.number }} 段 · {{ row.text }}
            </p>
          </section>
        </div>
      </template>
      <p v-else>{{ compareError || "正在读取上一版…" }}</p>
    </details>
    <EditionCard :value="item.edition" />
    <p v-if="item.reason">审核意见：{{ item.reason }}</p>
    <p v-if="item.writing">
      初稿流程：{{ item.writing.steps.join(" → ") }} ·
      {{ item.writing.sections }} 节，建议内容仍需人工核实。
    </p>
    <details v-if="item.writing?.outline">
      <summary>
        自主大纲 · {{ item.draft?.length }} 字符 ·
        {{ item.writing.rewrites }} 次差异化改写
      </summary>
      <ol>
        <li v-for="part in item.writing.outline" :key="part">{{ part }}</li>
      </ol>
    </details>
    <p v-if="item.overlap != null">
      与近期已批准稿最高重合 {{ item.overlap }}%（不计引用）
    </p>
    <p v-if="item.scores">
      <span v-if="item.scores.overall != null"
        >综合 {{ item.scores.overall }} / 引用
        {{ item.scores.citation }} · </span
      >本地评分 · 原创性 {{ item.scores.originality }} / 一致性
      {{ item.scores.consistency }} / 可读性 {{ item.scores.readability }}
      <br /><small
        >仅衡量与快照的六字片段差异、规则与数字匹配、句长和重复。原文引用会降低原创分，不代表全网查重或事实认定。</small
      >
    </p>
    <h4>{{ item.title }}</h4>
    <ul v-if="item.sources?.length">
      <li v-for="(source, i) in item.sources" :key="i">
        <span v-if="source.paragraph">第 {{ source.paragraph }} 行 · </span>来源
        #{{ source.source_ids.join("、#") }} · {{ source.text }}
      </li>
    </ul>
    <details>
      <summary>查看结构字段</summary>
      <pre>{{ JSON.stringify(item.structure, null, 2) }}</pre>
    </details>
    <p v-if="item.approval === 'pending_review' && item.reviewer_id">
      已指派审核。可在「客户交付与审核分工」中查看评论或撤回指派。
    </p>
    <template v-else-if="item.approval === 'pending_review'">
      <p>请核对问题、每条引用和结构字段。批准后内容将锁定，不会自动发布。</p>
      <el-input
        v-model="reason"
        aria-label="批次审核意见"
        maxlength="500"
        placeholder="填写核对结果或退回原因"
      />
      <div class="bar">
        <el-button :disabled="busy || !reason.trim()" @click="act('reject')"
          >退回修改</el-button
        >
        <el-button
          type="primary"
          :disabled="busy || !reason.trim()"
          @click="act('approve')"
          >确认批准</el-button
        >
      </div>
    </template>
    <el-dialog
      v-model="editing"
      :before-close="closeEditor"
      title="修改草稿并重新质检"
      width="min(660px,94vw)"
      append-to-body
      :close-on-click-modal="false"
      :show-close="!busy && !toolsBusy && !pending"
      :close-on-press-escape="!busy && !pending && !toolsBusy"
    >
      <el-form label-position="top" @keydown="tools?.shortcut($event)">
        <el-form-item label="标题"
          ><el-input v-model="title" aria-label="修订标题" :maxlength="500"
        /></el-form-item>
        <ArticleTools
          v-if="
            editing &&
            item.type === 'article' &&
            item.version_id &&
            campaignId &&
            batchId
          "
          ref="tools"
          :campaign="campaignId"
          :batch="batchId"
          :job="item.id"
          :version="item.version_id"
          :article="article"
          :offline="!!offline"
          :busy="busy || pending"
          @pending="toolsBusy = $event"
          @replace="replace"
          @locate="locate"
        />
        <ChapterEditor
          v-if="
            editing && item.depth && item.version_id && campaignId && batchId
          "
          ref="chapterEditor"
          :key="epoch"
          v-model="content"
          :initial-chapter="initialChapter"
          :fixes="item.writing?.inspection?.chapters"
          :strict-target="
            item.writing?.strict ? item.depth || undefined : undefined
          "
          :quotes="item.sources?.map((s) => s.text)"
          :campaign-id="campaignId"
          :batch-id="batchId"
          :job-id="item.id"
          :version-id="item.version_id"
          :offline="!!offline"
          @pending="pending = $event"
        />
        <el-form-item v-else label="正文 · 保留已核实的原文以关联来源">
          <el-input
            ref="copyInput"
            v-model="content"
            aria-label="修订正文"
            type="textarea"
            :rows="7"
            :maxlength="30000"
          />
        </el-form-item>
        <el-form-item
          v-if="!item.depth"
          data-native-undo
          label="结构字段（JSON）"
        >
          <el-input
            v-model="structure"
            aria-label="修订结构"
            type="textarea"
            :rows="5"
            :maxlength="30000"
          />
        </el-form-item>
      </el-form>
      <p v-if="problem || issue" role="alert">{{ issue || problem }}</p>
      <template #footer>
        <el-button
          :disabled="busy || toolsBusy || pending"
          @click="closeEditor()"
          >关闭</el-button
        >
        <el-button
          type="primary"
          :disabled="
            busy || toolsBusy || pending || !content.trim() || !title.trim()
          "
          @click="save"
          >保存新版本</el-button
        >
      </template>
    </el-dialog>
  </section>
</template>

<script setup lang="ts">
import { paragraphDiff } from "./paragraphDiff";
import { computed, ref } from "vue";
import ArticleTools from "./ArticleTools.vue";
import EditionCard from "@/components/EditionCard.vue";
import type { Article, Edition } from "@/api/modules/geo_delivery";
import ChapterEditor from "./ChapterEditor.vue";
import { delivery, type BatchItem } from "@/api/modules/geo_delivery";
const props = defineProps<{
  item: BatchItem;
  initialChapter?: number;
  campaignId?: number;
  batchId?: number;
  offline?: boolean;
  busy: boolean;
  problem: string;
}>();
const emit = defineEmits<{ review: [payload: Record<string, unknown>] }>();
const pending = ref(false),
  compareError = ref("");
const prior = ref<{ revision: number; title: string; content: string }>();
async function compare(event: Event) {
  if (
    !(event.target as HTMLDetailsElement).open ||
    prior.value ||
    !props.campaignId ||
    !props.batchId ||
    !props.item.version_id
  )
    return;
  try {
    prior.value = await delivery.previous(
      props.campaignId,
      props.batchId,
      props.item.id,
      props.item.version_id,
    );
  } catch (e) {
    compareError.value = (e as Error).message || "读取失败";
  }
}
const onlyChanges = ref(false);
const diff = computed(() =>
  paragraphDiff(prior.value?.content || "", props.item.draft || ""),
);
const differences = computed(() =>
  diff.value.map((rows) => rows.filter((r) => !onlyChanges.value || r.changed)),
);
const labels: Record<string, string> = {
  draft: "草稿",
  pending_review: "待审核",
  approved: "已批准",
};
const editable = computed(() => props.item.approval === "draft");
const reason = ref(""),
  editing = ref(false),
  issue = ref("");
const title = ref(""),
  content = ref(""),
  structure = ref("");
const epoch = ref(0),
  toolsBusy = ref(false),
  edition = ref<Edition>({});
const article = computed<Article>(() => ({
  title: title.value,
  content: content.value,
  edition: edition.value,
}));
const tools = ref<InstanceType<typeof ArticleTools>>();
const chapterEditor = ref<InstanceType<typeof ChapterEditor>>();
const copyInput = ref<{ textarea?: HTMLTextAreaElement }>();
async function locate(line: number, before: string) {
  const lines = content.value.split("\n");
  if (lines[line - 1] !== before) return;
  const start = lines.slice(0, line - 1).join("\n").length + (line > 1 ? 1 : 0);
  if (props.item.depth) {
    if (!(await chapterEditor.value?.locate(start, before)))
      issue.value = "此行属于锁定的来源或标题，请查看章节大纲与原文依据。";
    return;
  }
  const area = copyInput.value?.textarea;
  if (!area || area.value !== content.value) return;
  area.focus();
  area.setSelectionRange(start, start + before.length);
}
async function closeEditor(done?: () => void) {
  if (props.busy || toolsBusy.value || pending.value) return;
  if (
    !props.item.depth &&
    structure.value !== JSON.stringify(props.item.structure || {}, null, 2) &&
    !window.confirm("结构字段不会暂存，仍要关闭并放弃结构修改？")
  )
    return;
  if (tools.value && !(await tools.value.flush())) {
    if (!window.confirm("未成功暂存。仍要放弃未保存的修改并关闭？")) return;
  }
  if (props.busy || toolsBusy.value || pending.value) return;
  if (done) done();
  else editing.value = false;
}
function replace(copy: Article) {
  if (content.value !== copy.content) epoch.value++;
  title.value = copy.title;
  content.value = copy.content;
  edition.value = copy.edition;
}
function open() {
  edition.value = props.item.edition || {};
  toolsBusy.value = false;
  title.value = props.item.title || "";
  content.value = props.item.draft || "";
  structure.value = JSON.stringify(props.item.structure || {}, null, 2);
  issue.value = "";
  editing.value = true;
}
function save() {
  issue.value = "";
  try {
    const fields = JSON.parse(structure.value);
    if (!fields || typeof fields !== "object" || Array.isArray(fields))
      throw new Error();
    emit("review", {
      action: "save",
      title: title.value,
      content: content.value,
      ...(props.item.type === "article"
        ? {
            edition: {
              summary: edition.value.summary,
              keywords: edition.value.keywords,
              channels: edition.value.channels,
              cover_id: edition.value.cover_id,
            },
          }
        : {}),
      structure: fields,
    });
  } catch {
    issue.value = "结构字段需要有效的 JSON 对象";
  }
}
function act(action: string) {
  emit("review", { action, reason: reason.value.trim() });
}
</script>

<style scoped>
.contrast {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
  gap: 12px;
  max-height: 400px;
  overflow: auto;
}
.highlight {
  border-left: 3px solid var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  padding: 4px 8px;
}
.review {
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  overflow-wrap: anywhere;
}
.bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin: 8px 0;
}
.bar span {
  margin-right: auto;
  font-weight: 600;
}
pre {
  white-space: pre-wrap;
  max-height: 180px;
  overflow: auto;
  font-size: 13px;
}
[role="alert"] {
  color: var(--el-color-danger);
}
</style>
