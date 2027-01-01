<template>
  <el-button :disabled="!ready" @click="open">品牌与项目总览</el-button>
  <el-drawer
    v-model="visible"
    append-to-body
    size="min(960px,100vw)"
    title="品牌与项目总览"
    :before-close="beforeClose"
  >
    <div v-loading="busy" class="portfolio">
      <div class="tools">
        <span>仅显示我负责的项目</span>
        <el-button :disabled="busy" @click="refresh()">刷新总览</el-button>
        <el-button type="primary" :disabled="busy" @click="create"
          >新建品牌</el-button
        >
      </div>
      <p v-if="problem" role="alert">{{ problem }}</p>
      <p v-if="notice" role="status">{{ notice }}</p>
      <template v-if="data">
        <div class="stats">
          <div v-for="metric in stats" :key="metric[0]">
            <b>{{ metric[1] }}</b
            >{{ metric[0] }}
          </div>
        </div>
        <details v-if="data.batch_generation">
          <summary>跨项目质量与资源 · {{ rows.length }} 个项目</summary>
          <p>
            按当前筛选，每个项目最近 100
            个成功或失败的批量任务。质检取当前稿，资源只计已记录值，缺失不代表零消耗。
          </p>
          <p v-if="!rows.some((row) => row.production)">
            所选项目暂无完成记录。
          </p>
          <div v-else class="resource-table">
            <table>
              <thead>
                <tr>
                  <th>品牌 / 项目</th>
                  <th>失败 / 任务</th>
                  <th>通过 / 质检</th>
                  <th>均分</th>
                  <th>调用</th>
                  <th>已知 Token</th>
                  <th>计量不全</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in rows" :key="r.id">
                  <th scope="row">{{ r.brand }} / {{ r.project }}</th>
                  <template v-if="r.production">
                    <td>{{ r.production.failed }} / {{ r.production.jobs }}</td>
                    <td>
                      {{ r.production.passed }} / {{ r.production.checked }}
                    </td>
                    <td>{{ r.production.score ?? "—" }}</td>
                    <td>{{ r.production.requests.toLocaleString() }}</td>
                    <td>{{ r.production.known_tokens.toLocaleString() }}</td>
                    <td>{{ r.production.incomplete }}</td>
                  </template>
                  <td v-else colspan="6">暂无记录</td>
                </tr>
              </tbody>
            </table>
          </div>
        </details>
        <p class="access">
          当前可用：基础项目管理{{ data.batch_generation ? " · 批量生产" : ""
          }}{{ data.white_label ? " · 客户白标" : ""
          }}{{ data.api_access ? " · 项目 API" : "" }}
        </p>
        <div v-if="!data.items.length" class="help">
          <h3>从首个品牌开始</h3>
          <p>
            创建档案后添加可复核的知识与来源，审核通过后生成快照。再到可见度诊断冻结问题集，即可回到这里继续。
          </p>
        </div>
        <template v-else>
          <div class="tools">
            <input
              v-model.trim="query"
              type="search"
              aria-label="搜索品牌和项目"
              placeholder="品牌、客户或项目名称"
            />
            <select v-model="group" aria-label="项目分组">
              <option value="">全部分组</option>
              <option v-for="value in groups" :key="value" :value="value">
                {{ value }}
              </option>
            </select>
            <select v-model="scope" aria-label="筛选项目进度">
              <option value="all">全部进度</option>
              <option value="setup">资料待准备</option>
              <option value="deadline">72 小时内交付到期</option>
              <option value="action">需跟进</option>
              <option value="active">生产中</option>
            </select>
          </div>
          <div class="tools">
            <label
              ><input
                type="checkbox"
                :checked="all"
                :disabled="busy || !rows.length || rows.length > 50"
                @change="toggle"
              />全选筛选结果</label
            >
            <span>已选 {{ selected.length }} / {{ rows.length }}</span>
            <el-button
              :disabled="busy || !selected.length"
              @click="editing = !editing"
              >批量分组</el-button
            >
            <el-button
              v-if="data.batch_generation"
              :disabled="
                busy || !dispatchPlans.length || dispatchPlans.length > 20
              "
              @click="dispatch"
              >预览并执行计划（{{ dispatchPlans.length }}/20）</el-button
            >
            <el-button
              v-if="data.batch_generation"
              :disabled="busy || !plans.length || plans.length > 100"
              @click="confirm = true"
            >
              暂停 {{ plans.length }} 个计划
            </el-button>
          </div>
          <div v-if="editing" class="tools help">
            <input
              v-model.trim="label"
              aria-label="新分组名"
              maxlength="40"
              placeholder="输入分组名，留空移出分组"
            />
            <el-button
              :disabled="busy || !selected.length"
              type="primary"
              @click="assign"
              >{{ label ? "保存分组" : "移出分组" }}</el-button
            >
          </div>
          <div v-if="confirm" class="help">
            <p>
              确认暂停选中项目的
              {{ plans.length }}
              个运行中计划？已入队批次不受影响，恢复需进入各项目单独操作。
            </p>
            <el-button :disabled="busy" @click="confirm = false"
              >取消</el-button
            >
            <el-button
              type="danger"
              :disabled="busy || !plans.length || plans.length > 100"
              @click="pause"
              >确认暂停计划</el-button
            >
          </div>
          <small
            >每次可选择 50 个项目、暂停 100 个计划。切换筛选将清空选择。</small
          >
          <details v-if="data.batch_generation" class="calendar">
            <summary>多品牌生产日历 · {{ events.length }} 项</summary>
            <p>
              按当前筛选汇总未来 30
              天和已逾期计划。重复日期为预计排期；暂停及受阻项不展开。
            </p>
            <p v-if="!events.length">近期没有待执行的计划。</p>
            <div v-for="e in events" :key="e.key" class="slot">
              <time>{{ new Date(e.due * 1000).toLocaleString() }}</time>
              <span
                >{{ e.brand }} · {{ e.project }} · #{{ e.plan }} ·
                {{ e.label }}</span
              >
              <el-button link :disabled="busy" @click="jump(e.id, 'generation')"
                >管理计划</el-button
              >
            </div>
          </details>
          <p v-if="!rows.length">没有符合条件的项目。</p>
          <article v-for="row in rows" :key="row.id">
            <div>
              <label class="name">
                <input
                  v-model="selected"
                  type="checkbox"
                  :value="row.id"
                  :aria-label="'选择项目 ' + row.project"
                  :disabled="
                    busy ||
                    (selected.length >= 50 && !selected.includes(row.id))
                  "
                />
                {{ row.brand }} <small v-if="row.group">{{ row.group }}</small>
              </label>
              <p>
                {{ row.client || "未标注客户" }} · {{ row.project }} ·
                {{ statuses[row.status] || row.status }}
              </p>
              <p v-if="row.expiring && row.deadline">
                <strong>72 小时内到期 {{ row.expiring }} 份</strong> · 最近
                {{ new Date(row.deadline * 1000).toLocaleString() }}
              </p>
              <div class="steps" :aria-label="row.project + '的进度'">
                <span
                  v-for="(step, index) in steps(row)"
                  :key="index"
                  :class="{ done: step[1] }"
                >
                  {{ step[1] ? "✓" : "○" }} {{ step[0] }} {{ step[1] }}
                </span>
              </div>
              <p v-if="data.batch_generation">
                运行中 {{ row.active.length }} · 受阻 {{ row.blocked }} · 待验收
                {{ row.pending }} · 待修改 {{ row.changes }} · 优化中
                {{ row.tasks }}
              </p>
            </div>
            <div class="actions">
              <el-button
                type="primary"
                plain
                :disabled="busy"
                @click="jump(row.id, row.tab)"
                >{{ row.next }}</el-button
              >
              <el-button
                link
                :disabled="busy"
                @click="jump(row.id, 'generation')"
                >进入内容生产</el-button
              >
            </div>
          </article>
          <small
            >快照数量表示已创建，不代表资料始终有效；提交时会重新核对。月报数只统计已交付期数。</small
          >
        </template>
      </template>
    </div>
  </el-drawer>
</template>
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
  delivery,
  type Portfolio,
  type ProjectRow,
} from "@/api/modules/geo_delivery";

defineProps<{ ready: boolean }>();
const emit = defineEmits<{ jump: [number, string]; create: [] }>();
const visible = ref(false),
  busy = ref(false),
  editing = ref(false),
  confirm = ref(false);
const data = ref<Portfolio>(),
  problem = ref(""),
  notice = ref("");
const query = ref(""),
  group = ref(""),
  label = ref(""),
  scope = ref("all");
const selected = ref<number[]>([]);
const statuses: Record<string, string> = {
  draft: "草稿",
  active: "活跃",
  paused: "暂停",
  completed: "已结束",
};
const allRows = computed(() => data.value?.items ?? []);
const groups = computed(() =>
  [...new Set(allRows.value.map((r) => r.group).filter(Boolean))].sort(),
);
const action = (r: ProjectRow) => r.pending + r.blocked + r.changes + r.tasks;
const rows = computed(() =>
  allRows.value
    .filter((r) => {
      if (group.value && r.group !== group.value) return false;
      if (
        ![r.project, r.brand, r.client].some((v) =>
          v.toLowerCase().includes(query.value.toLowerCase()),
        )
      )
        return false;
      if (scope.value === "setup") return !r.snapshots || !r.frozen;
      if (scope.value === "deadline") return !!r.expiring;
      if (scope.value === "action") return action(r) > 0;
      return scope.value !== "active" || !!r.active.length;
    })
    .sort((a, b) =>
      scope.value === "deadline"
        ? (a.deadline ?? Infinity) - (b.deadline ?? Infinity)
        : 0,
    ),
);
const stats = computed(() => [
  ["所选范围内项目", rows.value.length],
  ["需跟进项目", rows.value.filter((r) => action(r)).length],
  ["运行中计划", rows.value.reduce((sum, r) => sum + r.active.length, 0)],
  ["已交付月报", rows.value.reduce((sum, r) => sum + r.reports, 0)],
]);
const steps = (r: ProjectRow): [string, number][] => [
  ["快照", r.snapshots],
  ["冻结题集", r.frozen],
  ["资产", r.assets],
  ["已批准及后续", r.approved],
];
const all = computed(
  () => !!rows.value.length && selected.value.length === rows.value.length,
);
const dispatchPlans = computed(() =>
  rows.value
    .filter((r) => selected.value.includes(r.id))
    .flatMap((r) =>
      (r.calendar || [])
        .filter((p) => p.state === "active")
        .map(({ id, due }) => ({ id, due })),
    ),
);
async function dispatch() {
  if (
    busy.value ||
    !dispatchPlans.value.length ||
    dispatchPlans.value.length > 20
  )
    return;
  const items = dispatchPlans.value;
  busy.value = true;
  problem.value = notice.value = "";
  try {
    const preview = await delivery.dispatch(items, false);
    if (
      !window.confirm(
        "将立即执行 " +
          preview.projects +
          " 个项目的 " +
          items.length +
          " 个计划，共 " +
          preview.jobs +
          " 个任务。每个计划消耗下一次排期和对应额度。确认执行？",
      )
    )
      return;
    const result = await delivery.dispatch(items, true);
    busy.value = false;
    await refresh(
      async () => result.batches.length,
      "已创建 " + result.batches.length + " 个批次",
    );
  } catch (e) {
    problem.value = (e as Error).message || "执行失败，请刷新后重试";
  } finally {
    busy.value = false;
  }
}
const events = computed(() => {
  const now = Math.floor(Date.now() / 1000),
    horizon = now + 30 * 86400;
  return rows.value
    .flatMap((r) =>
      (r.calendar || []).flatMap((plan) => {
        const length = plan.state === "active" ? plan.remaining : 1;
        return Array.from({ length }, (_, index) => {
          const due = plan.due + index * plan.days * 86400;
          const label =
            plan.state === "paused"
              ? "已暂停"
              : plan.state === "blocked"
                ? "受阻"
                : index
                  ? "预计"
                  : due < now
                    ? "逾期"
                    : "下一次";
          return {
            key: r.id + "-" + plan.id + "-" + index,
            brand: r.brand,
            project: r.project,
            id: r.id,
            plan: plan.id,
            due,
            label,
            index,
          };
        }).filter((e) => e.due <= horizon && (!e.index || e.due >= now));
      }),
    )
    .sort((a, b) => a.due - b.due);
});
const plans = computed(() =>
  rows.value
    .filter((r) => selected.value.includes(r.id))
    .flatMap((r) => r.active),
);
function clear() {
  selected.value = [];
  label.value = "";
  editing.value = confirm.value = false;
}
watch([scope, group, query], clear);
watch(selected, () => {
  confirm.value = false;
});
function toggle() {
  selected.value = all.value ? [] : rows.value.map((r) => r.id);
}
function jump(id: number, tab: string) {
  visible.value = false;
  emit("jump", id, tab);
}
function create() {
  visible.value = false;
  emit("create");
}
function beforeClose(done: () => void) {
  if (!busy.value) done();
}
async function refresh(action?: () => Promise<number>, success = "") {
  if (busy.value) return;
  notice.value = problem.value = "";
  busy.value = true;
  try {
    if (action) {
      await action();
      notice.value = success;
    }
    clear();
    data.value = await delivery.portfolio();
    if (!groups.value.includes(group.value)) group.value = "";
  } catch (e) {
    data.value = undefined;
    problem.value = (e as Error).message || "请刷新项目列表";
  } finally {
    busy.value = false;
  }
}
function open() {
  visible.value = true;
  query.value = group.value = "";
  scope.value = "all";
  data.value = undefined;
  void refresh();
}
function assign() {
  const ids = [...selected.value],
    name = label.value;
  void refresh(
    () => delivery.group(ids, name),
    "已更新 " + ids.length + " 个项目的分组",
  );
}
function pause() {
  const ids = [...plans.value];
  void refresh(() => delivery.pause(ids), "已暂停 " + ids.length + " 个计划");
}
</script>
<style scoped>
.resource-table {
  overflow: auto;
}
.resource-table table {
  width: 100%;
  text-align: left;
}
.resource-table th,
.resource-table td {
  padding: 8px;
  border-bottom: 1px solid var(--el-border-color);
  white-space: nowrap;
}
.portfolio {
  line-height: 1.55;
  overflow-wrap: anywhere;
}
.tools,
.steps,
.actions {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
  margin: 12px 0;
}
.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
  gap: 10px;
}
.stats div,
.help {
  padding: 14px;
  border-radius: 10px;
  background: var(--el-fill-color-light);
}
.stats b {
  display: block;
  font-size: 24px;
  font-variant-numeric: tabular-nums;
}
small,
.access {
  color: var(--el-text-color-secondary);
}
.name {
  font-weight: 650;
  font-size: 16px;
}
.name small {
  font-weight: 400;
  margin-left: 10px;
}
article {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  padding: 14px 0;
  border-top: 1px solid var(--el-border-color);
}
.actions {
  flex-direction: column;
  align-items: flex-start;
}
input[type="search"],
input[type="text"],
input:not([type]),
select {
  max-width: 100%;
  padding: 8px;
  border-radius: 6px;
  border: 1px solid var(--el-border-color);
  background: var(--el-bg-color);
  color: inherit;
}
.tools :deep(.el-button),
.actions :deep(.el-button) {
  margin: 0;
}
.done,
[role="status"] {
  color: var(--el-color-success);
}
[role="alert"] {
  color: var(--el-color-danger);
}
.calendar {
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}
.calendar summary {
  cursor: pointer;
}
.slot {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: space-between;
  padding: 10px 0;
  border-top: 1px solid var(--el-border-color);
  overflow-wrap: anywhere;
}
</style>
