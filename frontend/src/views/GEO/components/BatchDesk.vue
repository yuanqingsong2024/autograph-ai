<template>
  <section v-if="allowed" ref="desk" class="batch">
    <div class="toolbar">
      <strong>批量生成</strong>
      <el-button link type="primary" :disabled="busy" @click="refresh"
        >刷新批次</el-button
      >
    </div>
    <p>
      使用上方快照、题目及补充参数，每题按以下类型分别生成草稿。每项占用 1
      次组织生成额度，失败后手动重试另计，每项最多执行 3 次。
    </p>
    <fieldset
      v-if="publication?.offline && types.includes('article')"
      class="writing-level"
      :disabled="busy"
    >
      <legend>本机文章策略</legend>
      <button
        v-for="level in levels"
        :key="level.id"
        type="button"
        :aria-pressed="currentLevel === level.id"
        @click="chooseLevel(level.id)"
      >
        <strong>{{ level.title }}</strong>
        <span>{{ level.note }}</span>
      </button>
      <p role="status">
        当前：{{
          levelLabel
        }}。仅调整文章；保留模板与选题，不自动提交。双稿增加推理量，不保证两稿都合格。
      </p>
    </fieldset>
    <div class="toolbar">
      <label
        >文章模板
        <select
          v-model="industry"
          aria-label="文章模板"
          :disabled="busy || !types.includes('article')"
        >
          <option value="">默认写作模式</option>
          <option value="software">软件选型指南</option>
          <option value="manufacturing">设备选型指南</option>
          <option value="travel">场馆出行指南</option>
          <option value="education">课程规划指南</option>
          <option value="logistics">寄送安排指南</option>
          <option value="exhibition">展会筹备指南</option>
        </select>
      </label>
      <label v-if="publication?.offline && types.includes('article')"
        >文章篇幅
        <select v-model="depth" :disabled="busy" aria-label="文章篇幅">
          <option :value="0">常规</option>
          <option v-for="n in [2000, 3500, 5000]" :key="n" :value="n">
            自主大纲 · {{ n }} 字档
          </option>
        </select></label
      >
      <template
        v-if="publication?.offline && depth && types.includes('article')"
      >
        <label
          ><input v-model="strict" type="checkbox" :disabled="busy" />严格正文
          {{ depth }}–{{ Math.floor(depth * 1.12) }} 字</label
        >
        <label
          ><input
            v-model="autoRoute"
            type="checkbox"
            :disabled="busy"
          />智能选模与本机降级</label
        >
        <label v-if="autoRoute"
          ><input
            v-model="compareDrafts"
            type="checkbox"
            :disabled="busy"
          />双稿择优（增加本机耗时）</label
        >
      </template>
      <label v-if="!depth && industry && types.includes('article')"
        ><input
          v-model="longform"
          type="checkbox"
          :disabled="busy"
        />五章深度文章</label
      >
      <ProductionStudio
        :key="campaignId + ':studio:' + epoch"
        :campaign="campaignId"
        :recipe="recipe"
        @batch="show"
      />
      <KnowledgeCheck
        v-if="snapshot"
        :key="snapshot"
        :campaign="campaignId"
        :snapshot="snapshot"
      />
    </div>
    <TeamLibrary
      v-if="publication"
      :key="campaignId"
      :campaign="campaignId"
      @topic="emit('topic', $event)"
    />
    <BrandShelf
      v-if="publication"
      :key="'shelf' + campaignId"
      :layout-enabled="!!publication?.layout"
      :campaign="campaignId"
      :batch="batch"
      :busy="busy"
      @applied="reloadPreferences"
    />
    <PublicationPanel
      v-if="publication"
      :key="campaignId + ':pub:' + epoch"
      :campaign="campaignId"
      :initial="publication"
      :snapshot="snapshot"
      @saved="publication = $event"
    />
    <p v-if="depth && types.includes('article')">
      离线模型按问题拟纲后逐章写作，使用 2–12 条有来源事实（合计最多 1600
      字），耗时较长，请勿重复提交。<span v-if="strict"
        >严格模式仅计各章正文文字和数字，不计依据、标题、空白与标点。</span
      ><span v-if="autoRoute"
        >长篇、复杂资料或专家语气优先 14B，其余优先
        7B；失败只切换一次，不用云端。</span
      >
    </p>
    <p v-else-if="industry && types.includes('article')">
      模型选材后套用行业核对清单，至少需要两条不同的审核原文。其他类型沿用原模式。
    </p>
    <p v-if="rhythm.sentence_chars">
      已学习：{{ rhythm.compact ? "短段" : "长段" }} ·
      {{ rhythm.questions ? "提问式" : "陈述式" }} · 平均句长
      {{ rhythm.sentence_chars }} 字，仅用于新批次文章。
      <button :disabled="busy" @click="resetStyle">恢复默认句式</button>
    </p>
    <label
      >排队优先级
      <select v-model="priority" :disabled="busy">
        <option value="">常规</option>
        <option value="high">优先</option>
        <option value="low">低峰</option>
      </select></label
    >
    <label
      >入队后开始时间<select v-model="delay" :disabled="busy">
        <option :value="0">尽快</option>
        <option :value="15">15 分钟后</option>
        <option :value="60">1 小时后</option>
        <option :value="480">8 小时后</option>
      </select></label
    >
    <label
      ><input
        v-model="retryOnce"
        type="checkbox"
        :disabled="busy"
      />本机模型连接失败或超时，1
      分钟后自动重试一次（计入尝试次数，不重复扣额度）</label
    >
    <el-checkbox-group v-model="types" aria-label="批量生成类型">
      <el-checkbox
        v-for="(label, value) in GENERATION_TYPE_LABELS"
        :key="value"
        :value="value"
        >{{ label }}</el-checkbox
      >
    </el-checkbox-group>
    <div class="toolbar">
      <span
        >{{ questions.length }} 题 × {{ types.length }} 种 · {{ count }} / 20
        项</span
      >
      <el-button
        type="primary"
        :disabled="busy || !snapshot || !count || count > 20"
        @click="submit"
        >提交批次</el-button
      >
    </div>
    <p v-if="problem" role="alert">{{ problem }}</p>
    <p v-if="queueProblem">待办暂不可用，仍可处理批次。</p>
    <ReviewBoard
      v-if="sharing || queue.length"
      :key="'board' + campaignId"
      :campaign="campaignId"
      :queue="queue"
      :busy="busy"
      @batch="show"
    />
    <div v-if="rows.length || offset" class="toolbar history">
      <select
        aria-label="历史批次"
        :disabled="busy"
        :value="batch?.id"
        @change="change"
      >
        <option v-for="row in rows" :key="row.id" :value="row.id">
          批次 #{{ row.id }} · {{ row.count }} 项 ·
          {{ new Date(row.created * 1000).toLocaleString() }}
        </option>
      </select>
      <div>
        <el-button link :disabled="busy || !offset" @click="page(offset - 20)"
          >上一页</el-button
        >
        <el-button
          link
          :disabled="busy || rows.length < 20"
          @click="page(offset + 20)"
          >下一页</el-button
        >
      </div>
    </div>
    <template v-if="batch">
      <p>
        批次 #{{ batch.id }} · 成功
        {{ batch.items.filter((i) => i.status === "succeeded").length }} /
        {{ batch.items.length }} · 仅列出成功请求返回的模型费用，不含失败费用。
      </p>
      <div v-if="batch.progress" class="toolbar" role="status">
        <progress
          max="100"
          :value="batch.progress.percent"
          aria-label="批次处理进度"
        ></progress>
        处理进度 {{ batch.progress.percent }}% · 已结束
        {{ batch.progress.finished }} 项（含失败及取消）
        <span v-if="batch.progress.blocked"
          >等待处理 {{ batch.progress.blocked }} 项，暂不预计完成时间</span
        >
        <span v-else-if="batch.progress.expected_at"
          >预计完成
          {{
            new Date(batch.progress.expected_at * 1000).toLocaleString()
          }}</span
        >
      </div>
      <p v-if="batch.estimate" role="status">
        活动任务 {{ batch.estimate.pending }} 项，按
        {{ batch.estimate.slots || 1 }} 个资源槽预计约
        {{ Math.ceil(batch.estimate.seconds / 60) }} 分钟（不含排队，{{
          batch.estimate.fallback
        }}
        项按默认耗时估算）
        <span v-if="batch.estimate.slots">
          · 延时任务 {{ batch.estimate.delayed }} 项，含等待；串行约
          {{ Math.ceil((batch.estimate.serial_seconds || 0) / 60) }}
          分钟。假设有足够的工作进程，不含其他批次占用。</span
        >
      </p>
      <details v-if="failedItems.length" class="recovery">
        <summary>失败诊断与局部重生成 · {{ failedItems.length }} 项</summary>
        <p>
          仅重新排队勾选的失败任务，每项使用一次额度。保留起点之前的有效断点，后文将重写。其他成功稿不变。
        </p>
        <div v-for="item in failedItems" :key="item.id" class="toolbar">
          <label
            ><input
              v-model="chosenFailures"
              type="checkbox"
              :value="item.id"
              :disabled="busy || !item.retryable"
            />任务 #{{ item.id }} · {{ item.diagnosis?.kind || "失败" }} ·
            已尝试 {{ item.attempts }} / 3</label
          >
          <span>{{
            item.diagnosis?.action || errorLabels[item.error || ""]
          }}</span>
          <label v-if="item.retryable && item.completed_chapters"
            >重生成起点
            <select
              :value="keep[item.id] ?? item.completed_chapters"
              :disabled="busy"
              @change="
                keep[item.id] = Number(
                  ($event.target as HTMLSelectElement).value,
                )
              "
            >
              <option
                v-for="n in item.completed_chapters + 1"
                :key="n"
                :value="n - 1"
              >
                第 {{ n }} 章 · 保留 {{ n - 1 }} 章
              </option>
            </select>
          </label>
        </div>
        <el-button
          :disabled="busy || !pickedFailures.length"
          @click="repairFailed"
          >确认重生成 {{ pickedFailures.length }} 项</el-button
        >
      </details>
      <BulkReview
        v-if="batch.items.some((i) => i.status === 'succeeded')"
        :key="'bulk' + batch.id"
        :campaign="campaignId"
        :batch="batch"
        :busy="busy"
        @updated="updated"
      />
      <p v-if="targetIssue" role="status">{{ targetIssue }}</p>
      <div
        v-for="item in batch.items"
        :key="item.id"
        class="entry"
        :data-repair="targetChapter(item) ? 'selected' : undefined"
      >
        <div class="toolbar">
          <span
            >题 #{{ item.question_id }} ·
            {{ GENERATION_TYPE_LABELS[item.type] }} · 任务 #{{ item.id }}</span
          >
          <span
            >{{ labels[item.status] || item.status }} · 已执行
            {{ item.attempts }} 次</span
          >
          <span v-if="item.not_before"
            >{{ item.error === "AUTO_RETRY" ? "自动重试" : "计划启动" }} ·
            不早于 {{ new Date(item.not_before * 1000).toLocaleString() }}</span
          >
          <span v-if="item.priority">{{
            item.priority > 0 ? "优先" : "低峰"
          }}</span>
          <span v-if="item.completed_chapters"
            >已保存 {{ item.completed_chapters }} 章</span
          >
          <el-button
            v-if="['running', 'queued', 'paused'].includes(item.status)"
            link
            type="danger"
            :disabled="busy"
            @click="cancelOne(item)"
            >取消此项</el-button
          >
          <el-button
            v-if="item.retryable"
            link
            type="primary"
            :disabled="busy"
            @click="retry(item)"
            >{{
              item.completed_chapters ? "从断点续写" : "重试这一项"
            }}</el-button
          >
        </div>
        <small v-if="item.error">{{
          errorLabels[item.error] || item.error
        }}</small>
        <details
          v-if="item.draft"
          :open="!!targetChapter(item)"
          @toggle="remember(item.id, $event)"
        >
          <summary>
            查看草稿 · 版本 #{{ item.version_id }} · 质检{{
              item.quality_passed ? "通过" : "待复核"
            }}
            ·
            {{
              item.cost_usd == null ? "费用待核对" : "$" + Number(item.cost_usd)
            }}
          </summary>
          <template v-if="opened.has(item.id) || targetChapter(item)">
            <p v-if="targetChapter(item)" class="repair-target">
              已定位第
              {{ targetChapter(item) }} 章。请点「修改草稿」复核，不会自动保存。
            </p>
            <p v-if="item.route">
              初稿模型 {{ item.route.selected }} · {{ item.route.reason }}
              <span v-if="item.route.latency_ms">
                · {{ (item.route.latency_ms / 1000).toFixed(1) }} 秒</span
              >
              <span v-if="item.route.snapshot_count">
                · 候选原文 {{ item.route.evidence_count }} /
                {{ item.route.snapshot_count }}</span
              >
              <span v-for="r in item.route.prior" :key="r.model"
                >（{{ r.model }} 未通过：{{ r.reason }}，已切换）</span
              >
            </p>
            <p v-if="item.writing?.strict">
              有效正文 {{ item.writing.prose_units }} 字 · 目标
              {{ item.depth }} 字（不计标题、引文、空白及标点）
            </p>
            <p v-if="item.writing?.recoveries">
              连接中断后自动重试 {{ item.writing.recoveries }} 次
            </p>
            <section v-if="item.writing?.comparison" aria-label="双稿生成诊断">
              <strong
                >独立质检通过
                {{
                  item.writing.comparison.qualified ??
                  item.writing.comparison.scores.length
                }}
                / 2 稿</strong
              >
              <p v-if="item.writing.comparison.scores.length < 2">
                {{ item.writing.comparison.reason }}
              </p>
              <p v-if="item.writing.comparison.guarded?.length">
                合格稿生成时排除：
                {{
                  item.writing.comparison.guarded.reduce(
                    (n, c) => n + (c.time || 0),
                    0,
                  )
                }}
                处时间缺少依据，
                {{
                  item.writing.comparison.guarded.reduce(
                    (n, c) => n + (c.claim || 0),
                    0,
                  )
                }}
                处与资料冲突。仍需人工复核。
              </p>
            </section>
            <PairArchive
              v-if="item.writing?.comparison?.shared_plan && item.version_id"
              :key="item.version_id"
              :campaign="campaignId"
              :pin="{ batch: batch.id, job: item.id, version: item.version_id }"
              :selected="item.writing.comparison.selected"
              @saved="show(batch.id)"
            />
            <details v-if="item.writing?.coverage">
              <summary>
                正文关联依据 {{ item.writing.coverage.linked }}/{{
                  item.writing.coverage.available
                }}
                · 生成时提前去重 {{ item.writing.early_cuts ?? 0 }} 句
              </summary>
              <p>
                去除原文照抄后，{{ item.writing.coverage.sentences }}/{{
                  item.writing.coverage.total
                }}
                句含依据关键词，仅提示复核，不代表事实已证实。
              </p>
              <p v-for="(ids, n) in item.writing.coverage.chapters" :key="n">
                第 {{ n + 1 }} 章：{{
                  ids.length ? "依据 " + ids.join("、") : "未匹配，请检查"
                }}
              </p>
            </details>
            <details v-if="item.writing?.inspection">
              <summary>
                具体核验建议占比 {{ item.writing.inspection.density }}% ·
                历史稿重合 {{ item.writing.inspection.overlap }}%
              </summary>
              <p>
                按具体对象与核验动作估算，非事实准确率。展开章节编辑，选择对应段落局部修复。
              </p>
              <p v-for="c in item.writing.inspection.chapters" :key="c.chapter">
                第 {{ c.chapter }} 章：{{ c.specific }}/{{ c.total }} 句 ·
                {{ c.fixes.join("；") || "未发现明显问题" }}
              </p>
            </details>
            <details v-if="item.remedies?.length">
              <summary>问题与修复建议</summary>
              <p v-for="(r, i) in item.remedies" :key="i">
                {{ r.reason }}：{{ r.action }}
              </p>
            </details>
            <details v-if="item.writing?.copy_review">
              <summary>
                标题与章节复核 ·
                {{ item.writing.copy_review.alerts.length }} 条提示
              </summary>
              <p>
                标题命中
                {{ item.writing.copy_review.title_matches ?? "—" }} 组词 ·
                低增量重写 {{ item.writing.quality_rewrites || 0 }} 次
                <span v-if="item.writing.latency_ms">
                  · 本机生成
                  {{ (item.writing.latency_ms / 1000).toFixed(1) }} 秒</span
                >
              </p>
              <p>与前文相比的新五字片段比例（非事实评分）</p>
              <p>
                {{
                  item.writing.copy_review.sections
                    .map((s) => "第" + s.chapter + "章 " + s.novelty + "%")
                    .join(" · ")
                }}
              </p>
              <ol v-if="item.writing.roadmap?.length">
                <li v-for="(r, i) in item.writing.roadmap" :key="i">
                  {{ r.topic }} · {{ r.role }}
                  <span v-if="r.references.length"
                    >备查依据 {{ r.references.join("、") }}</span
                  >
                </li>
              </ol>
              <p v-if="item.writing.semantic_cuts">
                已去除 {{ item.writing.semantic_cuts }} 处疑似同义重复
              </p>
              <p
                v-for="r in item.writing.copy_review.semantic"
                :key="r.chapter"
              >
                第 {{ r.chapter }} 章与第 {{ r.earlier }} 章可能重复：「{{
                  r.quote
                }}」{{ r.fix }}
              </p>
              <p v-for="tip in item.writing.copy_review.alerts" :key="tip">
                {{ tip }}
              </p>
            </details>
            <p v-if="item.writing?.diagnostics">
              引用 {{ item.writing.diagnostics.quoted }} 条原文 · 非引文约
              {{ item.writing.diagnostics.prose_chars }} 字 · 段落最高相似
              {{
                item.writing.diagnostics.max_paragraph_overlap
              }}%（仅比较本文非引文，不是全网查重）
            </p>
            <p v-if="item.edits?.length">
              初稿修订：{{ item.edits.join(" · ") }}
            </p>
            <p v-if="item.question">
              <strong>问题：</strong>{{ item.question }}
            </p>
            <p>
              {{
                item.extractive && item.revision === 1
                  ? "本地模型 · 事实摘录，非完整长文 · "
                  : ""
              }}关联来源 {{ item.source_count ?? 0 }} 条
            </p>
            <p v-for="note in item.review_notes" :key="note" role="note">
              {{ note }}
            </p>
            <button
              v-if="item.type === 'article' && item.approval === 'approved'"
              :disabled="busy"
              @click="learn(item)"
            >
              学习此稿风格
            </button>
            <pre>{{ item.draft }}</pre>
            <DraftReview
              :key="item.id + ':' + item.version_id + ':' + item.approval"
              :campaign-id="campaignId"
              :batch-id="batch.id"
              :offline="!!publication?.offline"
              :item="item"
              :busy="busy"
              :problem="problem"
              :initial-chapter="targetChapter(item)"
              @review="review(item, $event)"
            />
          </template>
        </details>
      </div>
      <div v-if="batch.items.length" class="toolbar">
        <span
          >已批准
          {{ batch.items.filter((i) => i.approval === "approved").length }} /
          {{ batch.items.length }} · 全部批准后可导出</span
        >
        <el-button
          :disabled="
            busy || !batch.items.every((i) => i.approval === 'approved')
          "
          @click="download"
          >导出批准稿 JSON</el-button
        >
      </div>
      <ProjectDelivery
        :key="batch.id"
        :batch="batch"
        :campaign="campaignId"
        :sharing="sharing"
        @refresh="refresh"
      />
      <ProductFeedback
        v-if="batch.items.some((item) => item.status === 'succeeded')"
        source="generation"
      />
    </template>
  </section>
  <p v-else-if="problem" role="alert">
    {{ problem }} <el-button link @click="init">重试</el-button>
  </p>
  <p v-else role="status">
    {{
      busy ? "正在加载专业工具…" : "当前项目未开放批量生成，请使用单篇创作。"
    }}
  </p>
</template>
<script setup lang="ts">
import PairArchive from "./PairArchive.vue";
import BulkReview from "./BulkReview.vue";
import ReviewBoard from "./ReviewBoard.vue";
import BrandShelf from "./BrandShelf.vue";
import ProductionStudio from "./ProductionStudio.vue";
import ProjectDelivery from "./ProjectDelivery.vue";
import KnowledgeCheck from "./KnowledgeCheck.vue";
import TeamLibrary from "./TeamLibrary.vue";
import DraftReview from "./DraftReview.vue";
import ProductFeedback from "@/components/ProductFeedback.vue";
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from "vue";
import { ElMessageBox } from "element-plus";
import {
  GENERATION_TYPE_LABELS,
  type GenerationType,
} from "@/api/modules/geo_trusted";
import { useRoute } from "vue-router";
import {
  delivery,
  type Rhythm,
  type QueueRow,
  type Industry,
  type Batch,
  type BatchRow,
  type BatchItem,
} from "@/api/modules/geo_delivery";

const props = defineProps<{
  campaignId: number;
  snapshot: number | null;
  questions: number[];
  styleText: string;
}>();
const emit = defineEmits<{ changed: []; topic: [body: string] }>();
import PublicationPanel from "./PublicationPanel.vue";
import type { Publication } from "@/api/modules/geo_delivery";
const publication = ref<Publication>();
const epoch = ref(0);
function reloadPreferences() {
  void run(async () => {
    publication.value = await delivery.publication(props.campaignId);
    rhythm.value = await delivery.rhythm(props.campaignId);
    industry.value = "";
    epoch.value++;
  });
}
function updated(next: Batch) {
  if (batch.value?.id !== next.id) return;
  batch.value = next;
  emit("changed");
  void loadQueue();
}
const strict = ref(true),
  autoRoute = ref(true),
  compareDrafts = ref(false);
const desk = ref<HTMLElement>();
const depth = ref<0 | 2000 | 3500 | 5000>(0);
const longform = ref(false);
const levels = [
  { id: "fast", title: "快速", note: "常规篇幅 · 优先出稿" },
  { id: "standard", title: "标准", note: "严格 2000 字档 · 单稿" },
  { id: "deep", title: "专业深度", note: "严格 2000 字档 · 双稿择优" },
] as const;
function chooseLevel(id: (typeof levels)[number]["id"]) {
  if (
    busy.value ||
    !publication.value?.offline ||
    !types.value.includes("article")
  )
    return;
  depth.value = id === "fast" ? 0 : 2000;
  longform.value = false;
  strict.value = true;
  autoRoute.value = true;
  compareDrafts.value = id === "deep";
}
const currentLevel = computed(() => {
  if (!depth.value) return industry.value && longform.value ? "custom" : "fast";
  if (depth.value !== 2000 || !strict.value || !autoRoute.value)
    return "custom";
  return compareDrafts.value ? "deep" : "standard";
});
const levelLabel = computed(
  () =>
    levels.find((level) => level.id === currentLevel.value)?.title ??
    "自定义（按下方设置）",
);

const rhythm = ref<Rhythm>({});
const route = useRoute();
const rows = ref<BatchRow[]>([]),
  batch = ref<Batch>();
const opened = ref(new Set<number>());
watch(
  () => batch.value?.id,
  () => opened.value.clear(),
);
function remember(id: number, event: Event) {
  if ((event.currentTarget as HTMLDetailsElement).open) opened.value.add(id);
}
const targetRepair = computed(() => {
  if (
    !batch.value ||
    Number(route?.query?.campaign) !== props.campaignId ||
    Number(route?.query?.batch) !== batch.value.id
  )
    return;
  const input = route?.query?.repair;
  if (typeof input !== "string" || !/^\d+\.\d+\.\d+$/.test(input)) return;
  const [job, version, chapter] = input.split(".").map(Number);
  return { job, version, chapter };
});
function targetChapter(item: BatchItem) {
  const t = targetRepair.value;
  return t &&
    item.id === t.job &&
    item.version_id === t.version &&
    item.approval === "draft" &&
    item.writing?.inspection?.chapters.some(
      (c) => c.chapter === t.chapter && c.fixes.length,
    )
    ? t.chapter
    : undefined;
}
const targetIssue = computed(() =>
  targetRepair.value && !batch.value?.items.some(targetChapter)
    ? "原稿版本或复核项已变化，请从看板重新定位。"
    : "",
);
const learn = (item: BatchItem) =>
  run(async () => {
    if (!batch.value) return;
    await ElMessageBox.confirm(
      "仅学习段落长度与句式，不保存样稿原文。将替换本项目已有样式，影响后续批次文章。",
      "学习此稿风格",
    );
    rhythm.value = await delivery.learn(props.campaignId, batch.value.id, item);
  });
const resetStyle = () =>
  run(async () => {
    rhythm.value = await delivery.resetRhythm(props.campaignId);
  });
const industry = ref<Industry | "">("");
const queue = ref<QueueRow[]>([]);
const delay = ref(0),
  retryOnce = ref(false);
const priority = ref<"" | "high" | "low">("");
const types = ref<GenerationType[]>(["article"]);
const recipe = computed(() =>
  props.snapshot
    ? {
        request_id: "studio-recipe",
        ...(delay.value ? { delay_minutes: delay.value } : {}),
        ...(retryOnce.value ? { auto_retry: true } : {}),
        ...(priority.value ? { priority: priority.value } : {}),
        knowledge_snapshot_id: props.snapshot,
        question_ids: [...props.questions],
        types: [...types.value],
        style: props.styleText.trim(),
        ...(depth.value && types.value.includes("article")
          ? {
              depth: depth.value,
              strict: strict.value,
              ...(autoRoute.value && compareDrafts.value
                ? { compare: true }
                : {}),
              routing: autoRoute.value ? ("auto" as const) : ("fixed" as const),
            }
          : {}),
        ...(industry.value && types.value.includes("article")
          ? {
              industry: industry.value,
              ...(!depth.value && longform.value ? { longform: true } : {}),
            }
          : {}),
      }
    : null,
);
const count = computed(() => props.questions.length * types.value.length);
const offset = ref(0),
  busy = ref(false),
  allowed = ref(false),
  problem = ref("");
const labels: Record<string, string> = {
  queued: "等待中",
  running: "生成中",
  succeeded: "已完成",
  failed: "失败",
  cancelled: "已取消",
  needs_user_action: "需要人工处理",
  paused: "已暂停",
};
const errorLabels: Record<string, string> = {
  USER_PAUSED: "已保留进度，在品牌工作空间的批量任务中心继续。",
  LOCAL_INPUT_TOO_LARGE: "本地模型仅支持短资料，请精简快照或要求后新建批次。",
  SNAPSHOT_NOT_FOUND: "快照缺失或已失效，请重新审核并创建快照。",
  QUESTION_NOT_FOUND: "问题不在当前题集内，请重新选择。",
  GENERATION_FAILED: "未获得有效草稿，请检查模型配置和输入。",
  LEASE_EXPIRED: "执行超时，请先核对是否已产生费用。",
  ASSET_CREATION_FAILED: "保存失败，请核对任务状态。",
};
let stopped = false;
let timer: ReturnType<typeof setTimeout> | undefined;
let pending: { signature: string; id: string } | undefined;

async function run(action: () => Promise<void>) {
  if (busy.value || stopped) return;
  clearTimeout(timer);
  busy.value = true;
  problem.value = "";
  try {
    await action();
  } catch (e) {
    problem.value = (e as Error).message || "批次操作失败，请刷新";
  } finally {
    busy.value = false;
    if (
      !stopped &&
      batch.value?.items.some((i) => ["running", "queued"].includes(i.status))
    ) {
      timer = setTimeout(() => show(batch.value!.id), 4000);
    }
  }
}
const queueProblem = ref(false);
async function loadQueue() {
  queueProblem.value = false;
  try {
    queue.value = await delivery.queue(props.campaignId);
  } catch {
    queue.value = [];
    queueProblem.value = true;
  }
}
async function list(start: number, id?: number) {
  const [records, , direct] = await Promise.all([
    delivery.history(props.campaignId, start),
    loadQueue(),
    id ? delivery.detail(props.campaignId, id) : undefined,
  ]);
  if (!records.length && start) {
    problem.value = "已到最后一页";
    return;
  }
  const selected = id ? { id } : records[0];
  const result =
    direct ??
    (selected
      ? await delivery.detail(props.campaignId, selected.id)
      : undefined);
  offset.value = start;
  rows.value = records;
  batch.value = result;
}
const sharing = ref(false);
const init = () =>
  run(async () => {
    const settings = await delivery.settings(props.campaignId);
    allowed.value = settings.batch_generation;
    sharing.value = settings.white_label;
    if (allowed.value) {
      const target =
        Number(route?.query?.campaign) === props.campaignId
          ? Number(route?.query?.batch)
          : 0;
      await list(
        0,
        Number.isSafeInteger(target) && target > 0 ? target : undefined,
      );
      if (target && batch.value?.id === target) {
        await nextTick();
        (
          desk.value?.querySelector('[data-repair="selected"]') ?? desk.value
        )?.scrollIntoView?.({ block: "start" });
      }
      if ("publication" in delivery)
        publication.value = await delivery.publication(props.campaignId);
      if (delivery.rhythm)
        rhythm.value = await delivery.rhythm(props.campaignId);
    }
  });
const refresh = () =>
  run(async () => {
    const id = batch.value?.id;
    if (!id || rows.value.some((r) => r.id === id))
      return list(offset.value, id);
    batch.value = await delivery.detail(props.campaignId, id);
    await loadQueue();
  });
const page = (start: number) => run(() => list(start));
const show = (id: number) =>
  run(async () => {
    batch.value = await delivery.detail(props.campaignId, id);
    if (
      !stopped &&
      !batch.value.items.some((i) => ["running", "queued"].includes(i.status))
    )
      emit("changed");
  });
function change(event: Event) {
  void show(Number((event.target as HTMLSelectElement).value));
}
const submit = () =>
  run(async () => {
    const payload = recipe.value;
    if (!payload) return;
    const signature = JSON.stringify(payload);
    if (
      !(await ElMessageBox.confirm(
        (publication.value?.offline && types.value.includes("article")
          ? "文章策略：" + levelLabel.value + "。"
          : "") +
          "确认提交 " +
          count.value +
          " 项草稿并使用相同次数的生成额度？",
      ).catch(() => false)) ||
      stopped
    )
      return;
    if (pending?.signature !== signature)
      pending = { signature, id: crypto.randomUUID() };
    const result = await delivery.submit(props.campaignId, {
      ...payload,
      request_id: pending.id,
    });
    batch.value = result;
    pending = undefined;
    emit("changed");
    await list(0, result.id);
  });
const review = (item: BatchItem, input: Record<string, unknown>) =>
  run(async () => {
    if (!batch.value) return;
    batch.value = await delivery.review(
      props.campaignId,
      batch.value.id,
      item.id,
      { ...input, version_id: item.version_id },
    );
    emit("changed");
  });
const download = () =>
  run(async () => {
    const current = batch.value;
    if (
      !current ||
      !current.items.every((i) => i.version_id && i.approval === "approved")
    )
      return;
    const payload = await delivery.approved(
      props.campaignId,
      current.id,
      current.items.map((i) => i.version_id!),
    );
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(payload, null, 2)], {
        type: "application/json",
      }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "approved-" + current.id + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
const cancelOne = (item: BatchItem) =>
  run(async () => {
    const id = batch.value?.id;
    if (
      !id ||
      !(await ElMessageBox.confirm(
        "仅取消任务 #" +
          item.id +
          "，清除断点且不退回额度。已开始的推理可能继续，但结果不会保存。",
      ).catch(() => false)) ||
      stopped
    )
      return;
    await delivery.controlBatch(props.campaignId, id, "cancel", {
      job: item.id,
      attempt: item.attempts,
    });
    batch.value = await delivery.detail(props.campaignId, id);
    emit("changed");
  });
const failedItems = computed(
  () => batch.value?.items.filter((i) => i.status === "failed") ?? [],
);
const chosenFailures = ref<number[]>([]);
const keep = ref<Record<number, number>>({});
const pickedFailures = computed(() =>
  failedItems.value.filter(
    (i) => i.retryable && chosenFailures.value.includes(i.id),
  ),
);
watch(
  () =>
    [
      batch.value?.id,
      ...failedItems.value.map((i) =>
        [i.id, i.attempts, i.completed_chapters].join(":"),
      ),
    ].join("|"),
  () => {
    chosenFailures.value = [];
    keep.value = {};
  },
);
function repairFailed() {
  return run(async () => {
    const id = batch.value?.id;
    const jobs = pickedFailures.value.map((i) => ({
      job: i.id,
      attempt: i.attempts,
      keep: keep.value[i.id] ?? i.completed_chapters ?? 0,
    }));
    if (
      !id ||
      !jobs.length ||
      !(await ElMessageBox.confirm(
        "将使用 " + jobs.length + " 次额度并替换所选起点之后的断点，是否继续？",
      ).catch(() => false)) ||
      stopped ||
      batch.value?.id !== id
    )
      return;
    await delivery.repairFailed(props.campaignId, id, jobs);
    chosenFailures.value = [];
    keep.value = {};
    emit("changed");
    await list(offset.value, id);
  });
}
const retry = (item: BatchItem) =>
  run(async () => {
    if (
      !batch.value ||
      !(await ElMessageBox.confirm(
        "重试该项将使用 1 次生成额度，是否继续？",
      ).catch(() => false)) ||
      stopped
    )
      return;
    batch.value = await delivery.retry(props.campaignId, batch.value.id, item);
    emit("changed");
    await list(offset.value, batch.value.id);
  });
onMounted(init);
onUnmounted(() => {
  stopped = true;
  clearTimeout(timer);
});
</script>
<style scoped>
.writing-level {
  min-width: 0;
  margin: 12px 0;
  padding: 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 10px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.writing-level button {
  display: grid;
  gap: 4px;
  flex: 1 1 145px;
  padding: 12px;
  text-align: left;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: var(--el-bg-color);
  color: var(--el-text-color-primary);
  cursor: pointer;
}
.writing-level button[aria-pressed="true"] {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}
.writing-level button:focus-visible {
  outline: 2px solid var(--el-color-primary);
}
.writing-level button:disabled {
  opacity: 0.65;
  cursor: wait;
}
.writing-level p,
.writing-level span {
  color: var(--el-text-color-regular);
  font-size: 13px;
  line-height: 1.6;
}
.writing-level p {
  width: 100%;
  margin: 0;
}

.batch {
  border-top: 1px solid var(--el-border-color);
  padding: 18px 4px 0;
}
p,
small {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.6;
}
[role="alert"] {
  color: var(--el-color-danger);
}
.toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: space-between;
}
:is(.bulk, .shelf, .board) {
  background: var(--el-fill-color-light);
  padding: 12px;
  border-radius: 8px;
  margin: 10px 0;
  overflow-wrap: anywhere;
}
:is(.bulk, .shelf, .board) :deep(summary) {
  cursor: pointer;
  font-weight: 600;
}
:is(.bulk, .shelf, .board) :deep(article) {
  border-top: 1px solid var(--el-border-color);
  padding: 10px 0;
}
:is(.bulk, .shelf, .board)
  :deep(:is(input:not([type="checkbox"]), textarea, select, button)) {
  box-sizing: border-box;
  max-width: 100%;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  color: inherit;
  background: var(--el-bg-color);
  padding: 8px;
  margin: 4px 5px 4px 0;
  overflow-wrap: anywhere;
}
:is(.bulk, .shelf, .board) :deep(button:enabled) {
  cursor: pointer;
  color: var(--el-color-primary);
}
:is(.bulk, .shelf, .board) :deep(button:disabled) {
  opacity: 0.6;
}
.history {
  margin-top: 18px;
}
select {
  color: inherit;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  padding: 8px;
  border-radius: 6px;
  max-width: 100%;
}
.entry {
  padding: 12px 0;
  border-top: 1px solid var(--el-border-color-light);
  font-size: 14px;
}
summary {
  cursor: pointer;
  margin-top: 8px;
  color: var(--el-color-primary);
}
pre {
  font: inherit;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  max-height: 360px;
  overflow: auto;
}
@media (max-width: 760px) {
  .batch,
  .batch details,
  .batch pre {
    min-width: 0;
    max-width: 100%;
    overflow-wrap: anywhere;
    white-space: pre-wrap;
  }
  .batch select,
  .batch button {
    max-width: 100%;
    min-height: 40px;
    white-space: normal;
  }
  .batch :deep(.el-checkbox-group) {
    display: flex;
    flex-wrap: wrap;
  }
}
</style>
