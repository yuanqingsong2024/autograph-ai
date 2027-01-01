<template>
  <section v-if="events.length" aria-label="生产日历">
    <header>
      <button aria-label="上个月" @click="shift(-1)">‹</button
      ><b>{{ month.getFullYear() }} 年 {{ month.getMonth() + 1 }} 月</b
      ><button aria-label="下个月" @click="shift(1)">›</button>
    </header>
    <div class="days">
      <span v-for="day in '一二三四五六日'" :key="day">{{ day }}</span>
      <i v-for="d in (month.getDay() + 6) % 7" :key="'pad' + d" />
      <button
        v-for="d in days"
        :key="d"
        :class="{ planned: byDay[d]?.length }"
        :aria-pressed="selected === d"
        @click="selected = d"
      >
        {{ d }}<small v-if="byDay[d]">×{{ byDay[d].length }}</small>
      </button>
    </div>
    <p>本地时间 · 含暂停与受阻计划的预计轮次，改期将移动下一轮及其后续轮次。</p>
    <div v-for="event in byDay[selected]" :key="event.id">
      计划 #{{ event.id }} · {{ event.date.toLocaleTimeString() }} · 第
      {{ event.round }} 个剩余轮次
      <button
        v-if="event.movable"
        :disabled="busy"
        @click="start(event.id, event.due)"
      >
        改期
      </button>
    </div>
    <div v-if="editing">
      <label
        >新的下次执行时间 <input v-model="when" type="datetime-local"
      /></label>
      <button :disabled="busy || !valid" @click="confirmMove">确认改期</button>
      <button :disabled="busy" @click="editing = null">取消</button>
    </div>
  </section>
</template>
<script setup lang="ts">
import { ref, computed } from "vue";
import type { Studio } from "@/api/modules/geo_delivery";
const props = defineProps<{ plans: Studio["plans"]; busy: boolean }>();
const emit = defineEmits<{
  move: [id: number, previous: number, due: number];
}>();
const month = ref(new Date()),
  selected = ref(month.value.getDate()),
  when = ref(""),
  editing = ref<{ id: number; due: number } | null>(null);
const days = computed(() =>
  new Date(month.value.getFullYear(), month.value.getMonth() + 1, 0).getDate(),
);
const events = computed(() =>
  props.plans
    .filter((p) => p.state !== "finished")
    .flatMap((p) =>
      Array.from({ length: p.remaining }, (_, index) => ({
        id: p.id,
        round: index + 1,
        due: p.due,
        movable: ["active", "paused"].includes(p.state),
        date: new Date((p.due + index * p.days * 86400) * 1000),
      })),
    ),
);
const byDay = computed(() => {
  const map: Record<number, typeof events.value> = {};
  for (const e of events.value) {
    if (
      e.date.getFullYear() === month.value.getFullYear() &&
      e.date.getMonth() === month.value.getMonth()
    )
      (map[e.date.getDate()] ??= []).push(e);
  }
  return map;
});
function shift(delta: number) {
  month.value = new Date(
    month.value.getFullYear(),
    month.value.getMonth() + delta,
    1,
  );
  selected.value = 1;
  editing.value = null;
}
function start(id: number, due: number) {
  editing.value = { id, due };
  when.value = "";
}
const valid = computed(() => new Date(when.value).getTime() > Date.now());
function confirmMove() {
  if (editing.value && valid.value) {
    emit(
      "move",
      editing.value.id,
      editing.value.due,
      Math.floor(new Date(when.value).getTime() / 1000),
    );
    editing.value = null;
  }
}
</script>
<style scoped>
section {
  padding: 12px 0;
}
header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.days {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 3px;
  text-align: center;
}
button {
  min-height: 36px;
  border: 1px solid var(--el-border-color);
  background: var(--el-bg-color);
  border-radius: 5px;
  cursor: pointer;
  color: inherit;
}
.planned {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}
small {
  display: block;
}
[aria-pressed="true"] {
  outline: 2px solid var(--el-color-primary);
}
input {
  max-width: 100%;
}
</style>
