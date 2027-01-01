<template>
  <details class="board" @toggle="open">
    <summary>
      交付待办 · {{ queue.length }} · 待跟进
      {{ queue.filter((i) => i.overdue).length }}
    </summary>
    <div v-for="task in queue" :key="task.batch">
      <button type="button" :disabled="busy" @click="emit('batch', task.batch)">
        #{{ task.batch }} {{ task.label }} ·
        {{ task.overdue ? "待跟进" : labels[task.state] }}
      </button>
    </div>
    <p>最近 50 轮客户审稿</p>
    <select v-model="filter" aria-label="审稿进度">
      <option value="">全部状态</option>
      <option value="unanswered">有待回复批注</option>
      <option v-for="(label, state) in labels" :key="state" :value="state">
        {{ label }}
      </option>
    </select>
    <button type="button" :disabled="loading" @click="load">刷新进度</button>
    <p v-if="problem" role="alert">{{ problem }}</p>
    <p v-else-if="!loading && !visible.length">暂无匹配记录</p>
    <article v-for="row in visible" :key="row.id">
      <button type="button" :disabled="busy" @click="emit('batch', row.batch)">
        #{{ row.batch }} {{ row.label }} · {{ labels[row.state] }}
      </button>
      第 {{ row.id }} 号 · {{ date(row.created) }} 发出
      <span v-if="row.state === 'pending'">
        · {{ date(row.expires) }} 截止 · 待回复 {{ row.unanswered }} 条</span
      >
      <span v-if="row.started"> · {{ date(row.started) }} 开始修改</span>
      <span v-if="row.closed"> · {{ date(row.closed) }} 结束</span>
    </article>
  </details>
</template>
<script setup lang="ts">
import { ref, computed, watch } from "vue";
import {
  delivery,
  type QueueRow,
  type ReviewTicket,
} from "@/api/modules/geo_delivery";
const props = defineProps<{
  campaign: number;
  queue: QueueRow[];
  busy: boolean;
}>();
const emit = defineEmits<{ batch: [id: number] }>();
const labels: Record<string, string> = {
  pending: "待验收",
  changes: "客户要求修改",
  revising: "修订中",
  accepted: "已验收",
  expired: "已过期",
  withdrawn: "已撤回",
  resubmitted: "已重新交付",
};
const problem = ref(""),
  filter = ref(""),
  loading = ref(false),
  expanded = ref(false);
const rows = ref<ReviewTicket[]>([]);
const visible = computed(() =>
  rows.value.filter((r) =>
    filter.value === "unanswered"
      ? r.unanswered > 0
      : !filter.value || r.state === filter.value,
  ),
);
const date = (seconds: number) => new Date(seconds * 1000).toLocaleDateString();
let serial = 0;
async function load() {
  const request = ++serial;
  loading.value = true;
  problem.value = "";
  try {
    const result = await delivery.board(props.campaign);
    if (request === serial) rows.value = result;
  } catch (e) {
    if (request === serial) {
      rows.value = [];
      problem.value = (e as Error).message || "无法加载进度";
    }
  } finally {
    if (request === serial) loading.value = false;
  }
}
function open(event: Event) {
  expanded.value = (event.target as HTMLDetailsElement).open;
  if (expanded.value) void load();
}
watch(
  () => props.queue,
  () => {
    if (expanded.value) void load();
  },
);
</script>
