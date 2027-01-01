<template>
  <section class="chapters" aria-label="章节编辑">
    <p>
      原文依据已锁定 · {{ modelValue.length }} 字符 · {{ chapters.length }} 章
    </p>
    <p v-if="strictTarget" class="prose-meter" role="status">
      有效正文 {{ units }} 字 ·
      {{ gap }}（仅计正文文字和数字，排除已绑定引文；以保存质检为准）
    </p>
    <details>
      <summary>查看原文依据与阅读说明</summary>
      <pre>{{ prefix }}</pre>
    </details>
    <nav aria-label="文章大纲">
      <button
        v-for="(c, i) in chapters"
        :key="i"
        type="button"
        :disabled="pending"
        :aria-pressed="i === active"
        @click="select(i)"
      >
        {{ i + 1 }}. {{ c.heading }}
      </button>
    </nav>
    <template v-if="current">
      <div v-if="current.original.fixes.length">
        <p>原稿复核提示：{{ current.original.fixes.join("；") }}</p>
        <button
          v-if="offline"
          type="button"
          :disabled="pending || current.text.length > 1200"
          @click="propose('repair', true)"
        >
          预览本章修复（占 1 次额度）
        </button>
      </div>
      <label
        >章节标题<input
          v-model="current.heading"
          :disabled="pending"
          maxlength="60"
          @input="changed"
      /></label>
      <div class="actions">
        <button
          type="button"
          :disabled="pending || active === 0"
          @click="move(-1)"
        >
          上移本章
        </button>
        <button
          type="button"
          :disabled="pending || active === chapters.length - 1"
          @click="move(1)"
        >
          下移本章
        </button>
        <button type="button" :disabled="pending" @click="restore">
          还原本章
        </button>
      </div>
      <label
        >本章正文<textarea
          ref="area"
          v-model="current.text"
          :disabled="pending"
          rows="9"
          @input="changed"
        />
      </label>
      <template v-if="offline">
        <small
          >选中片段可润色或修复逻辑与重复，光标可定位已保存段落。每次成功预览占用
          1 次生成额度，采纳后仍需保存。</small
        >
        <div class="actions">
          <button type="button" :disabled="pending" @click="propose('polish')">
            润色选区
          </button>
          <button type="button" :disabled="pending" @click="propose('repair')">
            修复选区
          </button>
          <button
            type="button"
            :disabled="pending"
            @click="propose('paragraph')"
          >
            重写光标所在段
          </button>
          <button type="button" :disabled="pending" @click="propose('rewrite')">
            重写本章
          </button>
        </div>
      </template>
      <p role="status">{{ pending ? "本机模型正在改写…" : issue }}</p>
      <aside v-if="suggestion">
        <strong>改写预览 · 尚未采纳</strong>
        <p>原文 · {{ suggestion.before.length }} 字符</p>
        <pre>{{ suggestion.before }}</pre>
        <p>建议 · {{ suggestion.text.length }} 字符</p>
        <pre>{{ suggestion.text }}</pre>
        <button type="button" @click="accept">采纳改写</button>
        <button type="button" @click="suggestion = null">放弃</button>
      </aside>
    </template>
    <p v-else role="alert">章节格式异常，无法安全拆分。</p>
  </section>
</template>
<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import { delivery } from "@/api/modules/geo_delivery";
const props = defineProps<{
  modelValue: string;
  campaignId: number;
  batchId: number;
  jobId: number;
  versionId: number;
  offline: boolean;
  strictTarget?: number;
  initialChapter?: number;
  fixes?: { chapter: number; fixes: string[] }[];
  quotes?: string[];
}>();
const emit = defineEmits<{
  "update:modelValue": [text: string];
  pending: [busy: boolean];
}>();
const numerals = "一二三四五六七八九十";
const parts = props.modelValue.split(/^第[一二三四五六七八九十]章：/m);
const prefix = parts.shift() || "";
const chapters = ref(
  parts.map((raw, i) => {
    const [heading, ...lines] = raw.trim().split("\n\n");
    const text = lines.join("\n\n");
    return {
      heading,
      text,
      original: {
        heading,
        text,
        fixes: props.fixes?.find((c) => c.chapter === i + 1)?.fixes ?? [],
      },
    };
  }),
);
const active = ref(
    props.initialChapter &&
      props.initialChapter > 0 &&
      props.initialChapter <= chapters.value.length
      ? props.initialChapter - 1
      : 0,
  ),
  pending = ref(false),
  issue = ref(""),
  area = ref<HTMLTextAreaElement>();
const units = computed(() => {
  let prose = chapters.value.map((c) => c.text).join("\n");
  for (const quote of props.quotes || [])
    if (quote) prose = prose.split(quote).join("");
  return prose.normalize("NFKC").match(/[\p{L}\p{N}]/gu)?.length || 0;
});
const gap = computed(() => {
  const n = props.strictTarget || 0,
    limit = Math.floor((n * 112) / 100);
  return units.value < n
    ? "还差 " + (n - units.value) + " 字"
    : units.value > limit
      ? "超出 " + (units.value - limit) + " 字"
      : "篇幅达标";
});
const current = computed(() => chapters.value[active.value]);
const suggestion = ref<{
  text: string;
  start: number;
  end: number;
  before: string;
  version: number;
  source: string;
} | null>(null);
function select(i: number) {
  active.value = i;
  issue.value = "";
  suggestion.value = null;
}
async function locate(start: number, before: string) {
  if (pending.value || !before.trim() || start < prefix.length) return false;
  const body = props.modelValue;
  const headings = Array.from(
    body.matchAll(/^第[一二三四五六七八九十]章：[^\n]*\n\n/gm),
  );
  for (const [index, match] of headings.entries()) {
    const offset = (match.index ?? 0) + match[0].length;
    const relative = start - offset;
    if (relative < 0 || start >= (headings[index + 1]?.index ?? body.length))
      continue;
    const chapter = chapters.value[index];
    if (
      !chapter ||
      chapter.text.trim() !==
        body.slice(offset, headings[index + 1]?.index).trim()
    )
      return false;
    const position =
      relative + chapter.text.length - chapter.text.trimStart().length;
    if (chapter.text.slice(position, position + before.length) !== before)
      return false;
    select(index);
    await nextTick();
    if (
      !area.value ||
      props.modelValue !== body ||
      area.value.value !== chapter.text
    )
      return false;
    area.value.focus();
    area.value.setSelectionRange(position, position + before.length);
    return true;
  }
  return false;
}
defineExpose({ locate });
function changed() {
  select(active.value);
  emit(
    "update:modelValue",
    prefix +
      chapters.value
        .map(
          (c, i) =>
            "第" +
            numerals[i] +
            "章：" +
            c.heading.trim() +
            "\n\n" +
            c.text.trim(),
        )
        .join("\n\n"),
  );
}
function restore() {
  Object.assign(current.value, current.value.original);
  changed();
}
function move(step: number) {
  const i = active.value;
  const row = chapters.value.splice(i, 1)[0];
  chapters.value.splice(i + step, 0, row);
  active.value += step;
  changed();
}
async function propose(
  mode: "rewrite" | "polish" | "repair" | "paragraph",
  whole = false,
) {
  if (!area.value || pending.value) return;
  const { heading, text } = current.value;
  select(active.value);
  const version = props.versionId,
    source = props.modelValue;
  let start = !whole && mode !== "rewrite" ? area.value.selectionStart : 0;
  let end =
    !whole && mode !== "rewrite" ? area.value.selectionEnd : text.length;
  let paragraph: number | undefined;
  if (mode === "paragraph") {
    const parts = text.split("\n\n");
    let offset = 0;
    paragraph = parts.findIndex((part) => {
      if (start <= offset + part.length) return true;
      offset += part.length + 2;
      return false;
    });
    if (
      paragraph < 0 ||
      start < offset ||
      end > offset + parts[paragraph].length
    ) {
      issue.value = "请把光标放在一个段落内。";
      return;
    }
    start = offset;
    end = start + parts[paragraph].length;
  }
  const raw = text.slice(start, end),
    fragment = raw.trim();
  start += raw.length - raw.trimStart().length;
  end = start + fragment.length;
  if (fragment.length < 8 || fragment.length > 1200 || !heading.trim()) {
    issue.value = "请填写标题，并选取 8–1200 字的正文。";
    return;
  }
  pending.value = true;
  emit("pending", true);
  try {
    const result = await delivery.rewrite(
      props.campaignId,
      props.batchId,
      props.jobId,
      {
        version_id: props.versionId,
        chapter: active.value,
        heading,
        mode,
        ...(paragraph === undefined ? {} : { paragraph }),
        text: fragment,
      },
    );
    if (version !== props.versionId || source !== props.modelValue) {
      issue.value = "版本已变化，请刷新。";
      return;
    }
    suggestion.value = {
      text: result.text,
      start,
      end,
      before: fragment,
      version,
      source,
    };
  } catch (e) {
    issue.value = (e as Error).message || "无法生成改写建议";
  } finally {
    pending.value = false;
    emit("pending", false);
  }
}
function accept() {
  const v = suggestion.value;
  if (!v) return;
  const text = current.value.text;
  if (
    v.version !== props.versionId ||
    v.source !== props.modelValue ||
    text.slice(v.start, v.end) !== v.before
  ) {
    suggestion.value = null;
    issue.value = "版本已变化，请刷新。";
    return;
  }
  current.value.text = text.slice(0, v.start) + v.text + text.slice(v.end);
  changed();
}
</script>
<style scoped>
.chapters {
  width: 100%;
  line-height: 1.6;
}
nav,
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 10px 0;
}
button,
input,
textarea {
  font: inherit;
  color: inherit;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  padding: 6px 10px;
}
button {
  cursor: pointer;
  overflow-wrap: anywhere;
}
button:disabled {
  opacity: 0.55;
  cursor: default;
}
button[aria-pressed="true"] {
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}
textarea,
input {
  display: block;
  box-sizing: border-box;
  width: 100%;
}
aside {
  background: var(--el-fill-color-light);
  padding: 12px;
}
pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font: inherit;
}
</style>
