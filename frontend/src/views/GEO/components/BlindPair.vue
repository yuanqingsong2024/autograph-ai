<template>
  <div class="blind">
    <p>
      先独立评价两篇原稿，再查看系统选稿并正式审稿。评分不会批准或替换稿件。
    </p>
    <button v-if="!pair.length" :disabled="busy" @click="load">
      查看匿名双稿
    </button>
    <form v-else @submit.prevent="save(false)">
      <fieldset v-for="(row, i) in pair" :key="i" :disabled="busy">
        <legend>{{ i === 0 ? "A" : "B" }} · {{ row.title }}</legend>
        <pre tabindex="0">{{ row.content }}</pre>
        <label v-for="axis in axes" :key="axis.key"
          >{{ axis.name }}
          <select v-model.number="grades[i][axis.key]" required>
            <option disabled :value="0">未评</option>
            <option v-for="n in 5" :key="n" :value="n">{{ n }} 分</option>
          </select></label
        >
      </fieldset>
      <p>1 分最低，5 分最高</p>
      <label
        >偏好<select v-model="choice" required>
          <option value="" disabled>请选择</option>
          <option>A</option>
          <option>B</option>
          <option value="tie">相当</option>
        </select></label
      >
      <textarea
        v-model.trim="note"
        aria-label="盲评理由"
        maxlength="500"
        required
        placeholder="引用、逻辑或信息增量方面的具体理由"
      />
      <button :disabled="busy || !valid">提交盲评</button>
    </form>
    <button :disabled="busy" @click="save(true)">跳过盲评，直接审稿</button>
    <p role="alert">{{ error }}</p>
  </div>
</template>
<script setup lang="ts">
import { ref, computed } from "vue";
import { delivery, type PairText } from "@/api/modules/geo_delivery";
const props = defineProps<{ version: number }>();
const emit = defineEmits<{ done: [] }>();
const pair = ref<PairText[]>([]),
  busy = ref(false),
  error = ref(""),
  choice = ref<"" | "A" | "B" | "tie">(""),
  note = ref("");
const axes = [
  { key: "fidelity", name: "来源忠实" },
  { key: "clarity", name: "清晰度" },
  { key: "substance", name: "信息增量" },
] as const;
const grades = ref(
  [0, 1].map(() => ({ fidelity: 0, clarity: 0, substance: 0 })),
);
const valid = computed(
  () =>
    !!choice.value &&
    !!note.value &&
    grades.value.every((r) => Object.values(r).every((n) => n >= 1 && n <= 5)),
);
async function run(f: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    await f();
  } catch (e) {
    error.value = (e as Error).message || "盲评失败，请刷新";
  } finally {
    busy.value = false;
  }
}
function load() {
  return run(async () => {
    pair.value = await delivery.blind(props.version);
  });
}
function save(skip: boolean) {
  if (skip && !window.confirm("跳过后本次不再盲评，继续正式审稿？")) return;
  return run(async () => {
    if (skip) await delivery.vote(props.version, { choice: "skip" });
    else if (valid.value && choice.value)
      await delivery.vote(props.version, {
        choice: choice.value,
        note: note.value,
        a: grades.value[0],
        b: grades.value[1],
      });
    else return;
    emit("done");
  });
}
</script>
<style scoped>
fieldset {
  min-width: 0;
  margin: 10px 0;
}
pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font: inherit;
  max-height: 42vh;
  overflow: auto;
}
label {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  margin: 4px 10px 4px 0;
}
textarea {
  display: block;
  box-sizing: border-box;
  width: 100%;
  margin: 8px 0;
}
button,
select {
  min-height: 40px;
  margin: 4px 0;
}
</style>
