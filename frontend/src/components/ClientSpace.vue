<template>
  <el-button @click="open">客户空间</el-button>
  <el-dialog
    v-model="visible"
    title="客户空间"
    fullscreen
    append-to-body
    destroy-on-close
    @closed="clear"
  >
    <main
      v-loading="busy"
      class="client-space"
      :style="{ '--brand': doc?.color || '#08665f' }"
    >
      <aside>
        <h2>交付历史</h2>
        <el-button :disabled="busy" @click="open">刷新交付</el-button>
        <p v-if="!rounds.length && !busy">
          暂无授权记录，请联系交付方核对登录名。
        </p>
        <template v-if="rounds.length">
          <p>可查看 {{ available }} 轮 · 待我验收 {{ waiting }}</p>
          <input
            v-model.trim="query"
            type="search"
            placeholder="交付名称"
            aria-label="搜索交付历史"
          />
          <select v-model="scope" aria-label="筛选交付历史">
            <option value="all">全部历史</option>
            <option value="action">待我验收</option>
            <option value="live">仍可查看</option>
          </select>
          <p v-if="!filtered.length">没有符合条件的交付。</p>
        </template>
        <button
          v-for="r in filtered"
          :key="r.id"
          class="round"
          :disabled="!r.available || busy"
          :aria-pressed="r.id === selected"
          @click="select(r.id)"
        >
          <b>{{ r.label }}</b
          ><br />{{ new Date(r.created * 1000).toLocaleDateString() }} ·
          {{
            r.state === "pending" && Date.now() >= r.expires * 1000
              ? "已过期"
              : names[r.state]
          }}
          ·
          {{
            r.available ? (r.role === "reader" ? "只读" : "验收人") : "仅历史"
          }}
        </button>
      </aside>
      <section>
        <p v-if="error" role="alert">{{ error }}</p>
        <p v-if="!doc && !error && rounds.length">
          选择有效交付查看内容，历史记录不再提供下载。
        </p>
        <template v-if="doc">
          <header>
            <img
              v-if="doc.logo"
              :src="'data:image/png;base64,' + doc.logo"
              alt="出品方标识"
            />
            <b>{{ doc.publisher }}</b>
            <h1>{{ doc.label }}</h1>
            <p>{{ names[doc.decision] }} · {{ doc.items.length }} 篇</p>
            <p v-if="doc.receipt" class="client-receipt">
              我的回执 ·
              {{
                doc.receipt.item === null
                  ? "整批验收"
                  : "要求修改第 " + (doc.receipt.item + 1) + " 篇"
              }}
              · {{ doc.receipt.rating }} 分 ·
              {{ new Date(doc.receipt.decided * 1000).toLocaleString() }}
              {{ doc.receipt.note }}
            </p>
          </header>
          <div v-if="doc.metrics.length" class="metrics">
            <article v-for="m in doc.metrics" :key="m.name">
              {{ m.period }} · {{ m.name }}
              <h2>{{ m.value }}%</h2>
              本期
              <progress :aria-label="m.name" max="100" :value="m.value" />
              基线约 {{ baseline(m.value, m.change) }}%
              <progress
                class="baseline"
                :aria-label="m.name + '基线'"
                max="100"
                :value="baseline(m.value, m.change)"
              />
              较基线 {{ m.change > 0 ? "+" : "" }}{{ m.change }} 个百分点 · 有效
              {{ m.count }}
            </article>
          </div>
          <p v-if="doc.metrics.length">
            指标为授权时的月报摘要，基线按差值推算，存在舍入误差。变化不代表因果关系。
          </p>
          <div class="files">
            <label
              >报告模板
              <select v-model="template" :disabled="busy">
                <option value="summary">管理简报</option>
                <option value="acceptance">验收核对单</option>
                <option value="manuscript">定稿合订本</option>
                <option value="revision">修订说明</option>
                <option value="delivery">交付核验报告</option>
                <option value="cover">品牌交付封面</option>
              </select></label
            >
            <el-button :disabled="busy" @click="showPreview"
              >预览报告</el-button
            >
            <el-button
              :disabled="busy"
              type="primary"
              @click="download('brief')"
              >{{ "下载" + templateLabels[template] }}</el-button
            >
            <el-button
              v-if="template === 'delivery'"
              :disabled="busy"
              @click="download('reportPdf')"
              >下载核验报告 PDF</el-button
            >
            <el-button
              v-for="fmt in formats"
              :key="fmt"
              :disabled="busy"
              @click="download(fmt)"
              >下载 {{ fmt.toUpperCase() }}</el-button
            >
          </div>
          <section v-if="preview" aria-label="报告分页预览">
            <div class="files">
              <button type="button" :disabled="page === 1" @click="page--">
                上一页
              </button>
              <span role="status"
                >{{ templateLabels[template] }} · 第 {{ page }} /
                {{ pageCount }} 页</span
              >
              <button
                type="button"
                :disabled="page === pageCount"
                @click="page++"
              >
                下一页
              </button>
              <button type="button" @click="preview = ''">关闭预览</button>
            </div>
            <small>按内容分组，长文打印时可能继续分页。</small>
            <iframe
              title="客户报告预览"
              sandbox=""
              referrerpolicy="no-referrer"
              :srcdoc="sheet"
              style="
                width: 100%;
                height: 55vh;
                border: 1px solid var(--el-border-color);
                background: white;
              "
            />
          </section>
          <small
            >简报含交付目录、当前状态和获授权指标。下载后请妥善保管，撤权不会删除本地副本。</small
          >
          <nav v-if="doc.items.length > 1" aria-label="交付目录">
            <button v-for="(item, i) in doc.items" :key="i" @click="scroll(i)">
              {{ i + 1 }}. {{ item.title }}
            </button>
          </nav>
          <article
            v-for="(item, i) in doc.items"
            :id="'client-item-' + i"
            :key="i"
            tabindex="-1"
          >
            <h2>{{ i + 1 }}. {{ item.title }}</h2>
            <EditionCard :value="item.edition" />
            <p class="copy">{{ item.content }}</p>
            <ClientNotes
              v-if="doc.role === 'approver'"
              :key="selected + ':' + i"
              :seat="selected"
              :index="i"
              :content="item.content"
              :pending="doc.decision === 'pending'"
              :busy="busy"
              :notes="(doc.annotations || []).filter((n) => n.item === i)"
              @saved="addNote"
            />
            <template v-for="(value, field) in item.structure" :key="field">
              <b>{{ names[field] || field }}</b>
              <p v-for="(row, n) in lines(value)" :key="n" class="copy">
                {{ row }}
              </p>
            </template>
          </article>
          <article v-if="doc.role === 'approver' && doc.decision === 'pending'">
            <h2>本轮验收</h2>
            <p>本轮只接受一次意见，提交后所有验收人共享结果。</p>
            <select v-model.number="rating" aria-label="客户评分">
              <option :value="0" disabled>选择评分</option>
              <option v-for="n in 5" :key="n" :value="n">{{ n }} 分</option>
            </select>
            <select
              v-model="itemIndex"
              aria-label="验收范围"
              @change="switchNote"
            >
              <option :value="null">整批验收</option>
              <option v-for="(_, n) in doc.items" :key="n" :value="n">
                要求修改第 {{ n + 1 }} 篇
              </option>
            </select>
            <div v-if="itemIndex !== null">
              <p>
                只修改《{{
                  doc.items[itemIndex]?.title
                }}》。请说明需要替换的内容及验收标准。
              </p>
              <button
                v-for="n in pendingNotes"
                :key="n.id"
                :disabled="
                  busy ||
                  note.includes(excerpt(n)) ||
                  (note + '\n' + excerpt(n)).trim().length > 1000
                "
                @click="note = (note + '\n' + excerpt(n)).trim()"
              >
                加入未回复批注 · 第 {{ n.line }} 行：{{ n.message }}
              </button>
            </div>
            <el-input
              v-model.trim="note"
              type="textarea"
              maxlength="1000"
              aria-label="客户意见"
              placeholder="修改时请填写具体意见"
            />
            <el-button
              type="primary"
              :disabled="busy || !rating || (itemIndex !== null && !note)"
              @click="submit"
            >
              {{ itemIndex === null ? "确认本轮验收" : "提交修改意见" }}
            </el-button>
          </article>
          <footer>{{ doc.footer }}</footer>
        </template>
      </section>
    </main>
  </el-dialog>
</template>
<script setup lang="ts">
import ClientNotes from "./ClientNotes.vue";
import EditionCard from "./EditionCard.vue";
import { computed, ref, watch } from "vue";
import {
  delivery,
  type BriefTemplate,
  type ClientRound,
  type ReviewNote,
  type ClientDoc,
  type FileFormat,
} from "@/api/modules/geo_delivery";
const templateLabels: Record<BriefTemplate, string> = {
  summary: "交付简报",
  acceptance: "验收核对单",
  manuscript: "定稿合订本",
  revision: "修订说明",
  delivery: "交付核验报告",
  cover: "品牌交付封面",
};
const template = ref<BriefTemplate>("summary");
const rounds = ref<ClientRound[]>([]),
  doc = ref<ClientDoc>(),
  selected = ref(0);
function addNote(row: ReviewNote) {
  if (!doc.value) return;
  const notes = (doc.value.annotations ??= []);
  if (!notes.some((n) => n.id === row.id)) notes.push(row);
}
const query = ref(""),
  scope = ref("all");
const pending = (r: ClientRound) =>
  r.available && r.role === "approver" && r.state === "pending";
const available = computed(
  () => rounds.value.filter((r) => r.available).length,
);
const waiting = computed(() => rounds.value.filter(pending).length);
const filtered = computed(() =>
  rounds.value.filter(
    (r) =>
      r.label.toLowerCase().includes(query.value.toLowerCase()) &&
      (scope.value === "all" ||
        (scope.value === "action" ? pending(r) : r.available)),
  ),
);
function baseline(value: number, change: number) {
  return Math.min(100, Math.max(0, Number((value - change).toFixed(2))));
}
function scroll(i: number) {
  document.getElementById("client-item-" + i)?.focus();
}
const visible = ref(false),
  busy = ref(false),
  error = ref("");
const rating = ref(0),
  note = ref(""),
  itemIndex = ref<number | null>(null);
const pendingNotes = computed(
  () =>
    doc.value?.annotations?.filter(
      (n) => n.item === itemIndex.value && !n.answer,
    ) ?? [],
);
const excerpt = (n: ReviewNote) => "第 " + n.line + " 行：" + n.message;
const drafts = new Map<number | null, string>();
let previous: number | null = null;
function switchNote() {
  drafts.set(previous, note.value);
  previous = itemIndex.value;
  note.value = drafts.get(previous) ?? "";
}
const formats: FileFormat[] = ["pdf", "docx", "md"];
const names: Record<string, string> = {
  pending: "待验收",
  accepted: "已验收",
  changes: "已提修改",
  revising: "修订中",
  resubmitted: "重新交付",
  withdrawn: "已撤回",
  expired: "已过期",
  entities: "实体",
  faq: "问答",
  comparison_dimensions: "对比维度",
  script: "脚本",
  storyboard: "分镜",
  material_suggestions: "素材建议",
};
const lines = (value: unknown) =>
  (Array.isArray(value) ? value : [value]).map((v) =>
    v && typeof v === "object" ? Object.values(v).join(" · ") : String(v),
  );
const preview = ref(""),
  page = ref(1);
const pageCount = computed(
  () => preview.value.match(/<div data-report-sheet="\d+">/g)?.length || 1,
);
const sheet = computed(() =>
  preview.value.replace(
    "</style>",
    '[data-report-sheet]:not([data-report-sheet="' +
      page.value +
      '"]){display:none} </style>',
  ),
);
watch([template, selected, visible, doc], () => {
  preview.value = "";
  page.value = 1;
});
function showPreview() {
  const id = selected.value,
    kind = template.value;
  preview.value = "";
  page.value = 1;
  return run(async () => {
    const file = await delivery.brief(id, kind);
    const markup = await file.text();
    if (
      !markup.startsWith("<!doctype html>") ||
      !markup.includes('data-report-sheet="1"')
    )
      throw new Error("报告格式不支持预览，请刷新");
    if (visible.value && id === selected.value && kind === template.value)
      preview.value = markup;
  });
}
function clear() {
  doc.value = undefined;
  selected.value = rating.value = 0;
  note.value = "";
  itemIndex.value = null;
  previous = null;
  drafts.clear();
  query.value = "";
  scope.value = "all";
  rounds.value = [];
}
async function run(fn: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    await fn();
  } catch (e) {
    doc.value = undefined;
    error.value = (e as Error).message || "交付不可用，请刷新";
  } finally {
    busy.value = false;
    if (!visible.value) clear();
  }
}
function open() {
  visible.value = true;
  clear();
  void run(async () => {
    rounds.value = await delivery.rounds();
  });
}
async function load(id: number) {
  doc.value = undefined;
  selected.value = id;
  note.value = "";
  itemIndex.value = null;
  previous = null;
  drafts.clear();
  rating.value = 0;
  doc.value = await delivery.clientDoc(id);
}
const select = (id: number) => run(() => load(id));
const submit = () =>
  run(async () => {
    const id = selected.value;
    await delivery.decide(
      id,
      itemIndex.value === null ? "accepted" : "changes",
      rating.value,
      note.value,
      itemIndex.value,
    );
    rounds.value = await delivery.rounds();
    await load(id);
  });
const download = (fmt: FileFormat | "brief" | "reportPdf") =>
  run(async () => {
    const file =
      fmt === "reportPdf"
        ? await delivery.brief(selected.value, "delivery", "pdf")
        : fmt === "brief"
          ? await delivery.brief(selected.value, template.value)
          : await delivery.clientFile(selected.value, fmt);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(file);
    a.download =
      fmt === "reportPdf"
        ? "delivery-report.pdf"
        : fmt === "brief"
          ? template.value === "summary"
            ? "client-brief.html"
            : template.value + ".html"
          : "delivery." + fmt;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  });
</script>
<style scoped>
.client-space {
  max-width: 1100px;
  margin: auto;
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  gap: 28px;
  line-height: 1.7;
  overflow-wrap: anywhere;
}
header {
  color: var(--brand);
  border-bottom: 3px solid;
  margin-bottom: 16px;
}
img {
  max-height: 60px;
  max-width: 120px;
  vertical-align: middle;
  margin-right: 14px;
}
article,
.round {
  border: 1px solid var(--el-border-color);
  padding: 16px;
  margin: 12px 0;
  border-radius: 12px;
}
.round {
  width: 100%;
  text-align: left;
  line-height: 1.8;
  background: transparent;
  color: inherit;
  cursor: pointer;
}
.round:disabled {
  opacity: 0.65;
  cursor: default;
}
.round[aria-pressed="true"] {
  border-color: var(--brand);
  color: var(--brand);
}
.metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 8px;
}
progress {
  display: block;
  width: 100%;
  accent-color: var(--brand);
}
.copy {
  white-space: pre-wrap;
}
select {
  padding: 8px;
  margin: 0 10px 10px 0;
}
.el-textarea {
  margin-bottom: 12px;
}
[role="alert"] {
  color: var(--el-color-danger);
}
.baseline {
  accent-color: #8594a3;
}
.files,
nav {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 14px 0;
}
.files :deep(.el-button) {
  margin: 0;
}
nav button {
  color: var(--brand);
  cursor: pointer;
  overflow-wrap: anywhere;
  border: 0;
  background: transparent;
  text-align: left;
  padding: 6px;
}
input[type="search"] {
  padding: 8px;
  width: 100%;
  box-sizing: border-box;
  margin-bottom: 8px;
}
@media (max-width: 720px) {
  .client-space {
    grid-template-columns: 100%;
    gap: 10px;
  }
  aside {
    max-height: 28vh;
    overflow: auto;
  }
}
</style>
