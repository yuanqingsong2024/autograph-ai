<template>
  <section class="notes">
    <h3>逐段批注 · {{ notes.length }}</h3>
    <p>仅你和交付方可查看，批注不代替正式验收。</p>
    <ol v-if="notes.length">
      <li v-for="n in notes" :key="n.id">
        <blockquote>第 {{ n.line }} 行 · {{ n.quote }}</blockquote>
        <p>{{ n.message }}</p>
        <p v-if="n.answer"><strong>交付方回复：</strong>{{ n.answer }}</p>
        <small v-else>{{ pending ? "待回复" : "本轮已结束" }}</small>
      </li>
    </ol>
    <fieldset v-if="pending" :disabled="busy || sending">
      <label
        >批注位置<select v-model.number="line" aria-label="批注位置">
          <option v-for="p in paragraphs" :key="p.line" :value="p.line">
            第 {{ p.line }} 行 · {{ p.text.slice(0, 36) }}
          </option>
        </select></label
      >
      <textarea
        v-model.trim="message"
        rows="2"
        maxlength="500"
        aria-label="段落批注"
        placeholder="指出需要核实的内容或建议改法"
      />
      <button type="button" :disabled="!message || !line" @click="send">
        提交批注
      </button>
      <p v-if="error" role="alert">{{ error }}</p>
    </fieldset>
  </section>
</template>
<script setup lang="ts">
import { computed, ref } from "vue";
import { delivery, type ReviewNote } from "@/api/modules/geo_delivery";
const props = defineProps<{
  seat: number;
  index: number;
  content: string;
  pending: boolean;
  busy: boolean;
  notes: ReviewNote[];
}>();
const emit = defineEmits<{ saved: [note: ReviewNote] }>();
const paragraphs = computed(() =>
  props.content
    .split("\n")
    .map((text, i) => ({ line: i + 1, text: text.trim() }))
    .filter((p) => p.text),
);
const line = ref(paragraphs.value[0]?.line || 0),
  message = ref(""),
  sending = ref(false),
  error = ref("");
async function send() {
  if (sending.value || !line.value || !message.value) return;
  sending.value = true;
  error.value = "";
  try {
    const row = await delivery.annotate(
      props.seat,
      props.index,
      line.value,
      message.value,
    );
    emit("saved", row);
    message.value = "";
  } catch (e) {
    error.value = (e as Error).message || "未能提交，请刷新交付";
  } finally {
    sending.value = false;
  }
}
</script>
<style scoped>
.notes {
  padding: 12px;
  margin: 16px 0;
  border-left: 3px solid var(--brand);
  background: var(--el-fill-color-light);
  overflow-wrap: anywhere;
}
h3,
p,
blockquote {
  margin: 6px 0;
}
fieldset {
  min-width: 0;
  margin: 12px 0 0;
  padding: 0;
  border: 0;
}
ol {
  padding-left: 20px;
}
blockquote,
small {
  color: var(--el-text-color-secondary);
}
select,
textarea,
button {
  box-sizing: border-box;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: var(--el-bg-color);
  color: inherit;
  padding: 7px;
  font: inherit;
}
select,
textarea {
  width: 100%;
  margin: 6px 0;
  display: block;
}
button:enabled {
  cursor: pointer;
  background: var(--brand);
  color: white;
}
[role="alert"] {
  color: var(--el-color-danger);
}
</style>
