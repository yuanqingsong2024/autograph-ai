<template>
  <section
    v-if="page.items.length || error || cursor"
    class="production"
    aria-label="批量生产待办"
  >
    <header>
      <h2>生产待办</h2>
      <button :disabled="busy" @click="load(cursor, true)">刷新进度</button>
    </header>
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-if="page.items.length">
      <p aria-live="polite">
        本页 {{ page.items.length }} 批 · {{ summary.review }} 篇待审 ·
        {{ summary.failed }} 项失败 · {{ summary.pending }} 项处理中
      </p>
      <label
        >显示
        <select v-model="filter">
          <option value="all">本页全部</option>
          <option value="failed">失败优先处理</option>
          <option value="review">需要审核</option>
          <option value="pending">处理中</option>
        </select></label
      >
      <ul>
        <li v-for="row in rows" :key="row.id">
          <router-link
            :to="{
              path: '/geo/promotion',
              query: {
                tab: 'generation',
                campaign: String(row.campaign),
                batch: String(row.id),
              },
            }"
            >{{ row.project }} · 批次 #{{ row.id }}</router-link
          >
          <div>
            <progress :value="row.done" :max="row.total" aria-label="已生成" />
            {{ row.done }} / {{ row.total }} 已生成
            <span v-if="row.review"> · {{ row.review }} 待审</span>
            <strong v-if="row.failed"> · {{ row.failed }} 失败</strong>
            <span v-if="row.blocked"> · {{ row.blocked }} 需处理</span>
            <span v-if="row.cancelled"> · {{ row.cancelled }} 已取消</span>
            <span v-if="row.missing"> · {{ row.missing }} 不可用</span>
          </div>
          <button v-if="retryCount(row)" :disabled="busy" @click="retry(row)">
            重试 {{ retryCount(row) }} 项
          </button>
          <span v-else-if="row.failed">请进入批次核对输入或次数</span>
        </li>
      </ul>
      <p v-if="!rows.length">本页没有匹配项</p>
    </template>
    <footer v-if="page.next || history.length">
      <button :disabled="busy || !history.length" @click="previous">
        上一页
      </button>
      <button :disabled="busy || !page.next" @click="next">下一页</button>
    </footer>
  </section>
</template>
<script setup lang="ts">
import {
  computed,
  ref,
  onMounted,
  onUnmounted,
  onDeactivated,
  onActivated,
} from "vue";
import { ElMessageBox } from "element-plus";
import {
  delivery,
  type ProductionPage,
  type ProductionRow,
} from "@/api/modules/geo_delivery";

const page = ref<ProductionPage>({ items: [], next: null });
const cursor = ref(0),
  history = ref<number[]>([]),
  busy = ref(false),
  error = ref("");
const filter = ref<"all" | "failed" | "review" | "pending">("all");
const pending = (r: ProductionRow) =>
  Math.max(
    0,
    r.total - r.done - r.failed - r.missing - r.blocked - r.cancelled,
  );
const retryCount = (r: ProductionRow) => Object.keys(r.attempts).length;
const summary = computed(() =>
  page.value.items.reduce(
    (s, r) => ({
      failed: s.failed + r.failed,
      review: s.review + r.review,
      pending: s.pending + pending(r),
    }),
    { review: 0, failed: 0, pending: 0 },
  ),
);
const rows = computed(() =>
  page.value.items
    .filter(
      (r) =>
        filter.value === "all" ||
        (filter.value === "pending" ? pending(r) : r[filter.value]),
    )
    .sort((a, b) => b.failed - a.failed || b.review - a.review || b.id - a.id),
);
// Component-local only. Never persist customer names or share across sessions.
const cache = new Map<number, { at: number; page: ProductionPage }>();
let timer: ReturnType<typeof setTimeout> | undefined;
let active = true;
async function load(id: number, force = false) {
  if (busy.value || !active) return false;
  clearTimeout(timer);
  busy.value = true;
  error.value = "";
  try {
    const hit = cache.get(id);
    const fresh = !force && hit && Date.now() - hit.at < 10000;
    const data = fresh ? hit.page : await delivery.production(id || undefined);
    if (!active) return false;
    if (!fresh) {
      cache.delete(id);
      if (cache.size >= 4) cache.delete(cache.keys().next().value!);
      cache.set(id, { at: Date.now(), page: data });
    }
    page.value = data;
    cursor.value = id;
    if (summary.value.pending) timer = setTimeout(() => load(id, true), 10000);
    return true;
  } catch {
    error.value = "生产进度暂不可用，请刷新。";
    cache.clear();
    page.value = { items: [], next: null };
    return false;
  } finally {
    busy.value = false;
  }
}
async function next() {
  const last = cursor.value;
  if (page.value.next && (await load(page.value.next)))
    history.value.push(last);
}
async function previous() {
  if (
    history.value.length &&
    (await load(history.value[history.value.length - 1]))
  )
    history.value.pop();
}
async function retry(row: ProductionRow) {
  if (busy.value) return;
  busy.value = true;
  clearTimeout(timer);
  try {
    await ElMessageBox.confirm(
      "重试本批可恢复的 " +
        retryCount(row) +
        " 项，将消耗等量生成额度。已完成项不受影响。",
      "确认恢复",
    );
  } catch {
    busy.value = false;
    await load(cursor.value, true);
    return;
  }
  let failed = false;
  try {
    if (active) await delivery.recover(row);
  } catch {
    failed = true;
  }
  cache.clear();
  busy.value = false;
  await load(cursor.value, true);
  if (failed) error.value = "重试未确认，请核对最新状态、资料有效期和额度。";
}
onMounted(() => load(0));
onActivated(() => {
  if (!active) {
    active = true;
    void load(0, true);
  }
});
function stop() {
  active = false;
  clearTimeout(timer);
  cache.clear();
  page.value = { items: [], next: null };
  history.value = [];
  cursor.value = 0;
}
onDeactivated(stop);
onUnmounted(stop);
</script>
<style scoped>
.production {
  background: var(--el-bg-color);
  padding: clamp(12px, 2vw, 24px);
  border: 1px solid var(--el-border-color);
  border-radius: 14px;
  min-width: 0;
  overflow-wrap: anywhere;
}
header,
footer {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: space-between;
}
h2,
p {
  margin: 0 0 10px;
}
ul {
  padding: 0;
  max-height: 360px;
  overflow: auto;
}
li {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr) minmax(100px, 1fr);
  align-items: center;
  gap: 10px;
  padding: 12px 0;
  border-bottom: 1px solid var(--el-border-color);
}
a {
  color: var(--el-color-primary);
}
progress {
  width: min(25%, 140px);
  accent-color: var(--el-color-success);
}
button,
select {
  border-radius: 6px;
  padding: 6px 12px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color);
  color: inherit;
  cursor: pointer;
}
button:disabled {
  opacity: 0.6;
}
@media (max-width: 760px) {
  li {
    grid-template-columns: minmax(0, 1fr);
  }
  button,
  select {
    min-height: 44px;
  }
  ul {
    max-height: 45vh;
  }
}
</style>
