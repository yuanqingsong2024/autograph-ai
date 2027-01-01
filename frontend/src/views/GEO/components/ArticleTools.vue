<template>
  <section class="tools" aria-label="文章编辑工具">
    <div class="actions">
      <button
        type="button"
        :disabled="locked || !past.length"
        @click="jump(past, future)"
      >
        撤销
      </button>
      <button
        type="button"
        :disabled="locked || !future.length"
        @click="jump(future, past)"
      >
        重做
      </button>
      <select
        v-if="history.length"
        aria-label="历史版本"
        :disabled="locked"
        @change="restore"
      >
        <option value="">从历史版本恢复…</option>
        <option v-for="v in history" :key="v.id" :value="v.id">
          第 {{ v.revision }} 版 · {{ v.title }}
        </option>
      </select>
      <small role="status">{{ status }}</small>
      <button
        v-if="serial"
        type="button"
        :disabled="loading || saving"
        @click="discard"
      >
        清除暂存
      </button>
    </div>
    <aside v-if="recovery">
      本版本有未提交的私有暂存：{{ recovery.title }}。
      <button type="button" :disabled="loading" @click="recover">
        恢复暂存
      </button>
    </aside>
    <details class="evaluation" @toggle="openMarks">
      <summary>编辑质量评价与复评</summary>
      <small
        >评价当前已保存版本，不含暂存或未保存改动。每版一次，不替代正式审批。</small
      >
      <button type="button" :disabled="locked" @click="loadMarks">
        刷新评价
      </button>
      <template v-if="marks">
        <template v-if="latestMark">
          <p>
            上次评分 · 第 {{ latestMark.revision }} 版 ·
            {{ totalMark(latestMark) }} / 15
            <span v-if="marks.history.length > 1"
              >（较前次
              {{ totalMark(latestMark) - totalMark(marks.history[1]) }}
              分）</span
            >
          </p>
          <p v-if="marks.ready">三项均达到 4 分，可进入人工审核。</p>
          <p v-for="tip in marks.actions" :key="tip">改进建议：{{ tip }}</p>
          <details>
            <summary>最近 {{ marks.history.length }} 次记录</summary>
            <p v-for="record in marks.history" :key="record.serial">
              第 {{ record.revision }} 版 · 忠实 {{ record.fidelity }} / 清晰
              {{ record.clarity }} / 增量 {{ record.substance }} ·
              {{ record.note }}
            </p>
          </details>
        </template>
        <p v-if="latestMark?.version_id === version">
          本版已记录，保存新版本后可复评。
        </p>
        <fieldset v-else :disabled="locked">
          <legend>1 分需重写，5 分可交付</legend>
          <label v-for="(label, key) in markLabels" :key="key"
            >{{ label }}
            <select v-model="mark[key]" :aria-label="label">
              <option :value="0">未评分</option>
              <option v-for="n in 5" :key="n" :value="n">{{ n }}</option>
            </select>
          </label>
          <label
            >复核意见<textarea
              v-model.trim="mark.note"
              maxlength="240"
              placeholder="说明依据和下一步修改，不填敏感资料"
            />
          </label>
          <button
            type="button"
            :disabled="
              !mark.fidelity || !mark.clarity || !mark.substance || !mark.note
            "
            @click="submitMark"
          >
            记录评价
          </button>
        </fieldset>
      </template>
    </details>
    <details class="review-lines">
      <summary>
        全文修改建议{{ reviews ? " · 剩余 " + reviews.length : "" }}
      </summary>
      <p>
        同时检查连续提问、时间依据、品牌术语与重复句。只修改当前编辑区，不改引文，不自动发布。
      </p>
      <button type="button" :disabled="locked" @click="scan">检查全文</button>
      <button type="button" :disabled="locked" @click="checkStyle">
        检查品牌风格
      </button>
      <section v-if="style" aria-label="品牌风格结果">
        <strong
          >品牌风格一致性 ·
          {{
            style.score === null ? "暂无可评规则" : style.score + " 分"
          }}</strong
        >
        <p>
          按本稿创建时适用的偏好逐条等权核对，排除来源引文。仅反映用词、句式等线索。
        </p>
        <p v-for="(criterion, i) in style.checks" :key="i">
          {{ criterion.passed ? "通过" : "待核对" }} · {{ criterion.name }}
          {{ criterion.hint }}
        </p>
      </section>
      <div v-if="editable.length" class="actions review-controls">
        <button type="button" :disabled="locked" @click="toggleAll">
          {{ picked.length === editable.length ? "清空选择" : "全选可采纳项" }}
        </button>
        <button
          type="button"
          :disabled="locked || !picked.length"
          @click="previewing = !previewing"
        >
          {{ previewing ? "收起预览" : "预览所选" }}（{{ picked.length }}）
        </button>
      </div>
      <section
        v-if="previewing && picked.length"
        class="selection-preview"
        aria-label="批量修改预览"
      >
        <p v-for="r in picked" :key="r.line">
          第 {{ r.line }} 行：<del>{{ r.before }}</del> →
          <ins>{{ r.after }}</ins>
        </p>
        <button type="button" :disabled="locked" @click="applySelected(picked)">
          确认采纳所选
        </button>
        <button type="button" @click="previewing = false">返回选择</button>
      </section>
      <ol v-if="reviews?.length">
        <li v-for="r in reviews" :key="r.line">
          <label v-if="r.after"
            ><input
              v-model="chosen"
              type="checkbox"
              :value="r.line"
              :disabled="locked"
              @change="previewing = false"
            />选择第 {{ r.line }} 行</label
          >
          <strong>第 {{ r.line }} 行 · {{ r.reasons.join("；") }}</strong>
          <p>原文：{{ r.before }}</p>
          <section
            v-if="r.missing_times?.length"
            class="time-check"
            aria-label="核对时间依据"
          >
            <b>待核时间：{{ r.missing_times.join("、") }}</b>
            <p>仅供对照，不能把相近时间当成已证实的事实。</p>
            <ul v-if="r.references?.length">
              <li v-for="(source, index) in r.references" :key="index">
                来源版本 {{ source.revision ?? "—" }} · {{ source.text }}
              </li>
            </ul>
            <p v-else>未找到可对照的已绑定资料。</p>
          </section>
          <p v-if="r.after">建议：{{ r.after }}</p>
          <p v-else class="check">请人工核实，不自动改写。</p>
          <button
            v-if="r.after"
            type="button"
            :disabled="locked"
            @click="applySelected([r])"
          >
            采纳本条
          </button>
          <button type="button" :disabled="locked" @click="skip(r)">
            忽略
          </button>
          <button type="button" :disabled="locked" @click="locate(r)">
            定位第 {{ r.line }} 行
          </button>
        </li>
      </ol>
      <p v-else-if="reviews" role="status">无待处理建议，仍需人工审阅。</p>
    </details>
    <p v-if="issue" role="alert">{{ issue }}</p>
    <details>
      <summary>段落依据核查 · {{ article.content.length }} 字符</summary>
      <p>只标记快照中的逐字引文。未关联的建议不是已核实事实。</p>
      <button type="button" :disabled="loading" @click="check">
        核对当前正文
      </button>
      <template v-if="proof.length">
        <label
          ><input v-model="riskOnly" type="checkbox" />只看疑点或冲突</label
        >
        <ol>
          <li v-for="p in displayed" :key="p.line" :class="p.status">
            <strong>第 {{ p.line }} 行 · {{ statuses[p.status] }}</strong>
            <span v-for="r in p.refs" :key="r.revision">
              版本 #{{ r.revision }} · 来源 #{{ r.sources.join("、#") }}</span
            >
            <span v-for="r in p.related" :key="'hint' + r.revision"
              >仅线索，非引用：版本 #{{ r.revision }} · 来源 #{{
                r.sources.join("、#")
              }}</span
            >
            <p>{{ article.content.split("\n")[p.line - 1] }}</p>
            <b v-for="flag in p.flags" :key="flag">{{ flag }}</b>
          </li>
        </ol>
        <p v-if="!displayed.length">规则未标出疑点，仍需人工审阅。</p>
      </template>
    </details>
    <details>
      <summary>
        标题、摘要与平台稿 ·
        {{ Object.keys(edition.channels || {}).length }} 个配套版本
      </summary>
      <p v-if="offline">每次成功生成预览占 1 次生成额度，不自动保存或发布。</p>
      <button
        v-if="offline"
        type="button"
        :disabled="locked"
        @click="suggest('seo')"
      >
        AI 优化标题与摘要
      </button>
      <label
        >摘要<textarea
          rows="2"
          :value="edition.summary"
          maxlength="240"
          @input="patch({ summary: value($event) })"
        />
      </label>
      <label
        >关键词（逗号分隔，最多 8 个）<input
          type="text"
          :value="edition.keywords?.join('，')"
          @change="keywords"
      /></label>
      <label
        >平台<select
          v-model="platform"
          :disabled="loading"
          @change="proposal = null"
        >
          <option v-for="(label, id) in platforms" :key="id" :value="id">
            {{ label }}
          </option>
        </select></label
      >
      <button
        v-if="offline"
        type="button"
        :disabled="locked"
        @click="suggest(platform)"
      >
        生成{{ platforms[platform] }}稿
      </button>
      <label
        >平台正文（保留至少一条原文引文，清空移除）
        <textarea
          :value="edition.channels?.[platform]"
          rows="5"
          maxlength="1200"
          @input="channel(value($event))"
        />
      </label>
      <aside v-if="proposal">
        <b
          >待采纳 ·
          {{ proposal.text ? platforms[platform] : "标题、摘要、关键词" }}</b
        >
        <p>{{ proposal.text || proposal.title }}</p>
        <p>{{ proposal.summary }}</p>
        <p>{{ proposal.keywords?.join(" · ") }}</p>
        <small v-if="proposal.extractive">摘要已回退为原文摘录。</small>
        <button type="button" @click="accept">采纳建议</button>
        <button type="button" @click="proposal = null">放弃</button>
      </aside>
    </details>
    <details @toggle="loadAssets">
      <summary>文章封面与素材</summary>
      <p>显示项目专用与组织共享素材。封面将随批准稿交付。</p>
      <button
        type="button"
        @click="patch({ cover_id: null, cover: undefined })"
      >
        移除封面
      </button>
      <div class="assets">
        <button
          v-for="asset in assets"
          :key="asset.id"
          type="button"
          :aria-pressed="asset.id === edition.cover_id"
          @click="choose(asset)"
        >
          <img
            v-if="asset.kind === 'image'"
            :alt="asset.label"
            :src="'data:image/png;base64,' + asset.body"
          />
          {{ asset.kind === "image" ? "设为封面" : "追加摘录" }} ·
          {{ asset.label }} ·
          {{ asset.scope === "project" ? "项目专用" : "组织共享" }}
        </button>
      </div>
      <p v-if="!assets.length">请先在团队资料库添加图片或文字摘录。</p>
    </details>
  </section>
</template>

<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount, watch } from "vue";
import {
  delivery,
  editorApi,
  type Article,
  type BufferData,
  type EditorMark,
  type EditorReview,
  type Edition,
  type LineReview,
  type LibraryItem,
  type Platform,
  type Proof,
} from "@/api/modules/geo_delivery";
const props = defineProps<{
  campaign: number;
  batch: number;
  job: number;
  version: number;
  article: Article;
  offline: boolean;
  busy: boolean;
}>();
const emit = defineEmits<{
  replace: [article: Article];
  locate: [line: number, before: string];
  pending: [busy: boolean];
}>();
const api = editorApi(props.campaign, props.batch, props.job, props.version);
const marks = ref<EditorReview>();
const markLabels = {
  fidelity: "来源忠实度",
  clarity: "表达清晰度",
  substance: "信息增量",
};
const mark = ref<EditorMark>({
  fidelity: 0,
  clarity: 0,
  substance: 0,
  note: "",
});
const latestMark = computed(() => marks.value?.history[0]);
const totalMark = (m: EditorMark) => m.fidelity + m.clarity + m.substance;
function loadMarks() {
  return run(async () => {
    marks.value = await api.evaluations();
  });
}
function openMarks(e: Event) {
  if ((e.target as HTMLDetailsElement).open && !marks.value) void loadMarks();
}
function submitMark() {
  return run(async () => {
    marks.value = await api.evaluate(mark.value, latestMark.value?.serial || 0);
  });
}
const edition = computed(() => props.article.edition);
const platforms = { wechat: "公众号", social: "社交短帖", qa: "问答" };
const statuses = {
  unbound: "未关联",
  check: "请核对",
  conflict: "冲突",
  quoted: "逐字引用",
  mixed: "部分引用",
};
const platform = ref<Platform>("wechat"),
  loading = ref(false),
  saving = ref(false),
  status = ref("读取暂存…"),
  issue = ref("");
const locked = computed(() => props.busy || loading.value);
const history = ref<Awaited<ReturnType<typeof api.open>>["history"]>([]);
const proposal = ref<Awaited<ReturnType<typeof api.suggest>> | null>(null);
const assets = ref<LibraryItem[]>([]),
  proof = ref<Proof[]>([]),
  riskOnly = ref(false);
const displayed = computed(() =>
  proof.value.filter((p) => !riskOnly.value || p.flags.length > 0),
);
const recovery = ref<BufferData | null>(null),
  serial = ref(0),
  past = ref<Article[]>([]),
  future = ref<Article[]>([]);
let current = props.article,
  fromHistory = false,
  ready = false,
  live = true;
let timer: ReturnType<typeof setTimeout> | undefined;
const reviews = ref<LineReview[] | null>(null);
let checked = "";
const style = ref<Awaited<ReturnType<typeof api.style>>>();
const chosen = ref<number[]>([]),
  previewing = ref(false);
const editable = computed(() => reviews.value?.filter((r) => r.after) ?? []);
const picked = computed(() =>
  editable.value.filter((r) => chosen.value.includes(r.line)),
);
function toggleAll() {
  previewing.value = false;
  chosen.value =
    picked.value.length === editable.value.length
      ? []
      : editable.value.map((r) => r.line);
}
function checkStyle() {
  return run(async () => {
    const { title, content } = current;
    const result = await api.style(title, content);
    if (current.content !== content) throw new Error("正文已变更，请重新检查");
    style.value = result;
  });
}
function scan() {
  return run(async () => {
    const { title, content } = current;
    const result = await api.suggestions(title, content);
    if (current.content !== content) throw new Error("正文已变更，请重新检查");
    chosen.value = [];
    previewing.value = false;
    checked = content;
    reviews.value = result;
  });
}
function locate(row: LineReview) {
  if (
    current.content !== checked ||
    current.content.split("\n")[row.line - 1] !== row.before
  ) {
    issue.value = "原文已变化，请重新检查";
    return;
  }
  emit("locate", row.line, row.before);
}
function skip(row: LineReview) {
  chosen.value = chosen.value.filter((n) => n !== row.line);
  previewing.value = false;
  reviews.value = reviews.value?.filter((r) => r.line !== row.line) ?? null;
}
function applySelected(rows: LineReview[]) {
  if (locked.value || !rows.length) return;
  const lines = current.content.split("\n");
  for (const row of rows) {
    if (
      !row.after ||
      row.after.includes("\n") ||
      current.content !== checked ||
      lines[row.line - 1] !== row.before
    ) {
      issue.value = "原文已变化，未应用任何修改，请重新检查";
      return;
    }
    lines[row.line - 1] = row.after;
  }
  const next = lines.join("\n");
  if (next.length > 30000) {
    issue.value = "正文超过三万字符，请先精简";
    return;
  }
  checked = next;
  const applied = new Set(rows.map((r) => r.line));
  reviews.value = reviews.value?.filter((r) => !applied.has(r.line)) ?? null;
  chosen.value = chosen.value.filter((n) => !applied.has(n));
  previewing.value = false;
  emit("replace", { ...current, content: next });
}

let dirty = false;
let inFlight: Promise<void> | undefined;
let opening: Promise<void> | undefined;
function schedule() {
  clearTimeout(timer);
  if (!ready || recovery.value || !live) return;
  status.value = "待暂存";
  timer = setTimeout(persist, 900);
}
function persist() {
  if (!inFlight)
    inFlight = saveBuffer().finally(() => {
      inFlight = undefined;
    });
  return inFlight;
}
async function flush() {
  if (opening) await opening;
  clearTimeout(timer);
  if (inFlight) await inFlight;
  clearTimeout(timer);
  if (!dirty) return true;
  if (!ready || recovery.value || loading.value) {
    issue.value = recovery.value
      ? "请先恢复或清除旧暂存，再关闭。"
      : "暂存不可用，请稍后再试或保存新版本。";
    return false;
  }
  await persist();
  return !dirty;
}
function shortcut(e: KeyboardEvent) {
  if (locked.value || e.isComposing || !(e.ctrlKey || e.metaKey) || e.altKey)
    return;
  const key = e.key.toLowerCase();
  if (
    e.target instanceof HTMLElement &&
    e.target.closest("[data-native-undo]")
  ) {
    if (key === "s") {
      e.preventDefault();
      issue.value = "结构字段不在暂存范围内，请使用保存新版本。";
    }
    return;
  }
  if (key === "s") {
    e.preventDefault();
    void flush();
  }
  if (key === "z" || key === "y") {
    e.preventDefault();
    if (e.shiftKey || key === "y") jump(future.value, past.value);
    else jump(past.value, future.value);
  }
}
defineExpose({ flush, shortcut });
async function saveBuffer() {
  const start = current;
  issue.value = "";
  saving.value = true;
  try {
    const { cover: _cover, ...payload } = start.edition;
    serial.value = await api.save({
      title: start.title,
      content: start.content,
      edition: payload,
      serial: serial.value,
    });
    status.value = "已暂存 · 非正式版本";
    dirty = current !== start;
    if (dirty) schedule();
  } catch (e) {
    issue.value = (e as Error).message || "自动暂存失败";
    status.value = "未暂存";
  } finally {
    saving.value = false;
  }
}
onMounted(() => {
  opening = openBuffer().finally(() => {
    opening = undefined;
  });
});
async function openBuffer() {
  try {
    const state = await api.open();
    history.value = state.history;
    recovery.value = state.recovery;
    serial.value = state.recovery?.serial || 0;
    ready = true;
    status.value = "更改后自动暂存";
    if (dirty) schedule();
  } catch {
    status.value = "暂存不可用，请手动保存";
  }
}
onBeforeUnmount(() => {
  live = false;
  clearTimeout(timer);
});
watch(
  () => JSON.stringify(props.article),
  () => {
    const next = props.article;
    if (!fromHistory) {
      past.value = [...past.value.slice(-29), current];
      future.value = [];
    }
    dirty = true;
    if (next.content !== checked) {
      reviews.value = null;
      chosen.value = [];
      previewing.value = false;
    }
    if (next.content !== current.content) {
      proof.value = [];
      style.value = undefined;
    }
    proposal.value = null;
    current = next;
    fromHistory = false;
    schedule();
  },
);
function jump(stack: Article[], other: Article[]) {
  const previous = stack.pop();
  if (!previous) return;
  other.push(current);
  fromHistory = true;
  emit("replace", previous);
}
function recover() {
  const r = recovery.value;
  if (!r) return;
  recovery.value = null;
  emit("replace", { title: r.title, content: r.content, edition: r.edition });
  status.value = "已载入暂存";
}
async function run(fn: () => Promise<void>) {
  if (loading.value) return;
  loading.value = true;
  issue.value = "";
  emit("pending", true);
  try {
    await fn();
  } catch (e) {
    issue.value = (e as Error).message || "未完成，请重试";
  } finally {
    loading.value = false;
    emit("pending", false);
  }
}
function discard() {
  clearTimeout(timer);
  return run(async () => {
    const before = current;
    await api.discard(serial.value);
    if (before === current) dirty = false;
    serial.value = 0;
    recovery.value = null;
    status.value = "暂存已清除";
    if (dirty) schedule();
  });
}
function restore(event: Event) {
  const el = event.target as HTMLSelectElement;
  const id = Number(el.value);
  el.value = "";
  if (id)
    return run(async () => {
      const start = current;
      const a = await api.restore(id);
      if (start !== current) throw new Error("正文已变更，未覆盖编辑内容");
      emit("replace", a);
      status.value = "已载入旧稿，保存后生成新版本";
    });
}
function value(e: Event) {
  return (e.target as HTMLInputElement).value;
}
function patch(update: Partial<Edition>) {
  emit("replace", {
    ...props.article,
    edition: { ...edition.value, ...update },
  });
}
function keywords(e: Event) {
  patch({
    keywords: [
      ...new Set(
        value(e)
          .split(/[,，]/)
          .map((s) => s.trim())
          .filter(Boolean),
      ),
    ],
  });
}
function channel(text: string) {
  const map = { ...edition.value.channels };
  if (text.trim()) map[platform.value] = text;
  else delete map[platform.value];
  patch({ channels: map });
}
function check() {
  const a = current;
  return run(async () => {
    const rows = await api.proof(a.title, a.content);
    if (a === current) proof.value = rows;
  });
}
function suggest(mode: Platform | "seo") {
  const a = current;
  return run(async () => {
    proposal.value = null;
    const result = await api.suggest(mode, a.title, a.content);
    if (a === current) proposal.value = result;
    else issue.value = "正文已改动，请重新生成";
  });
}
function accept() {
  const p = proposal.value;
  if (!p) return;
  if (p.text) channel(p.text);
  else
    emit("replace", {
      ...props.article,
      title: p.title || current.title,
      edition: { ...edition.value, summary: p.summary, keywords: p.keywords },
    });
  proposal.value = null;
}
function loadAssets(event: Event) {
  if ((event.target as HTMLDetailsElement).open)
    return run(async () => {
      assets.value = (await delivery.library(props.campaign)).filter(
        (r) => r.kind !== "topic",
      );
    });
}
function choose(row: LibraryItem) {
  if (row.kind === "image")
    patch({ cover_id: row.id, cover: { alt: row.label, png: row.body } });
  else
    emit("replace", {
      ...props.article,
      content: props.article.content + "\n\n" + row.body,
    });
}
</script>
<style scoped>
.time-check {
  padding: 10px 12px;
  background: var(--el-color-warning-light-9);
  border-left: 3px solid var(--el-color-warning);
  overflow-wrap: anywhere;
}
.time-check p,
.time-check ul {
  margin: 6px 0;
}
.selection-preview {
  border-left: 3px solid var(--el-color-primary);
  padding: 8px 12px;
  max-height: 300px;
  overflow: auto;
}
.selection-preview ins {
  color: var(--el-color-primary);
}
.review-controls {
  margin: 10px 0;
}
.tools {
  margin-bottom: 14px;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
details,
aside {
  margin-top: 8px;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--el-fill-color-light);
}
summary {
  cursor: pointer;
  font-weight: 600;
}
button,
select,
input[type="text"],
textarea {
  font: inherit;
  color: inherit;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  padding: 6px;
  max-width: 100%;
}
button {
  cursor: pointer;
}
button:disabled {
  opacity: 0.55;
  cursor: default;
}
textarea,
input[type="text"] {
  display: block;
  box-sizing: border-box;
  width: 100%;
}
label {
  display: block;
  margin: 6px 0;
}
.actions,
.assets {
  display: flex;
  gap: 6px;
  align-items: center;
  flex-wrap: wrap;
}
.assets img {
  display: block;
  width: 100px;
  height: 60px;
  object-fit: contain;
}
button[aria-pressed="true"] {
  color: var(--el-color-primary);
}
ol {
  max-height: 280px;
  overflow: auto;
  padding-left: 24px;
}
.check,
.conflict,
[role="alert"] {
  color: var(--el-color-danger);
}
p {
  white-space: pre-wrap;
  margin: 4px 0;
}
</style>
