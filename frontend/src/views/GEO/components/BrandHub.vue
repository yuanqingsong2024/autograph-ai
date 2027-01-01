<template>
  <el-button data-testid="brand-hub" @click="open"
    >品牌工作空间<span v-if="attention" class="badge"
      >知识待办 {{ attention }}</span
    ></el-button
  >
  <el-drawer
    v-model="visible"
    append-to-body
    destroy-on-close
    :title="brand + ' · 项目 #' + campaign"
    size="min(720px, 100vw)"
    :before-close="close"
  >
    <section class="brand-hub">
      <nav aria-label="项目中心">
        <button
          v-for="t in tabs"
          :key="t.key"
          type="button"
          :aria-pressed="tab === t.key"
          :disabled="saving"
          @click="switchTo(t.key)"
        >
          {{ t.label }}
        </button>
      </nav>
      <div class="controls">
        <label
          >筛选
          <select
            v-model="filter"
            :disabled="busy"
            aria-label="工作空间筛选"
            @change="first"
          >
            <option
              v-for="(label, key) in filters[tab]"
              :key="key"
              :value="key"
            >
              {{ label }} · {{ data.counts[key] ?? 0 }}
            </option>
          </select></label
        >
        <button :disabled="busy" @click="load(cursor)">刷新列表</button>
      </div>
      <p v-if="tab === 'knowledge'" class="tip">
        按类型归档最新修订。到期提醒按最近批准版计算，提前 14
        天提示。相同内容只标记，不自动合并。
      </p>
      <p v-else-if="tab === 'runs'" class="tip">
        仅显示本项目批次任务。处理中 {{ data.counts.active || 0 }} 项，待审核
        {{ data.counts.review || 0 }} 项。排队期间每 15 秒刷新。
      </p>
      <p v-else class="tip">
        待验收 {{ data.counts.pending || 0 }} 轮，其中
        {{ data.counts.due || 0 }} 轮将在 48 小时内到期。进入对应批次处理反馈。
      </p>
      <p v-if="problem" role="alert">{{ problem }}</p>
      <p v-if="notice" role="status">{{ notice }}</p>
      <p v-if="loading">正在获取项目数据…</p>
      <p v-else-if="!problem && !data.items.length">没有匹配的记录</p>
      <template v-if="tab === 'knowledge'">
        <KnowledgeCoverage
          :key="campaign"
          :campaign="campaign"
          :kinds="kinds"
          @filter="applyKnowledgeFilter"
        />
        <button :disabled="busy" @click="go()">维护品牌知识</button>
        <section v-for="[kind, items] in byKind" :key="kind">
          <h3>{{ kinds[kind] || kind }} · 本页 {{ items.length }}</h3>
          <article v-for="k in items" :key="k.id">
            <strong>{{ k.title }}</strong>
            <p>
              知识库 #{{ k.kb }} · 条目 #{{ k.id }} ·
              {{ k.newest ? "v" + k.newest : "未建修订" }} ·
              {{ states[k.review || ""] || "待整理" }}
            </p>
            <div class="tags">
              <span v-for="tag in issues(k)" :key="tag">{{ tag }}</span>
            </div>
            <small v-if="k.expires">批准版有效至 {{ date(k.expires) }}</small>
          </article>
        </section>
      </template>
      <template v-if="tab === 'runs'">
        <ProductionMetrics
          :key="'metrics-' + campaign"
          :campaign="campaign"
          @locate="locate"
          @open="go"
        />
        <AssetDesk
          :key="campaign"
          :campaign="campaign"
          :sharing="sharing"
          @open="go"
        />
        <div v-if="retryable.length" class="controls">
          <button :disabled="busy" @click="toggle">
            {{
              selected.length === retryable.length
                ? "清空选择"
                : "全选本页可重试项"
            }}
          </button>
          <button :disabled="busy || !selected.length" @click="retry">
            重新排队 {{ selected.length }} 项
          </button>
        </div>
        <article v-for="j in jobs" :key="j.id">
          <div class="row">
            <label
              ><input
                v-if="j.retryable"
                v-model="selected"
                type="checkbox"
                :value="j.id"
                :disabled="busy"
              />#{{ j.id }} · {{ kinds[j.kind] || j.kind }}
              {{ j.depth ? j.depth + " 字" : "" }}</label
            >
            <strong>{{ states[j.approval || j.status] || j.status }}</strong>
          </div>
          <p>
            {{ date(j.created) }} · 已尝试 {{ j.attempt }} 次 ·
            {{
              j.priority === 1
                ? "高优先级"
                : j.priority === -1
                  ? "低优先级"
                  : "普通优先级"
            }}
          </p>
          <p v-if="j.saved">已保留 {{ j.saved }} 章 · 继续时重新核对快照</p>
          <p v-if="j.model">
            {{ j.model }} · {{ j.requests ?? "—" }} 次请求 · {{ duration(j) }}
          </p>
          <div
            v-if="['queued', 'running', 'paused'].includes(j.status)"
            class="controls"
          >
            <button
              :disabled="busy"
              @click="control(j, j.status === 'paused' ? 'resume' : 'pause')"
            >
              {{ j.status === "paused" ? "继续" : "暂停" }}批次 #{{ j.batch }}
            </button>
            <button :disabled="busy" @click="control(j, 'cancel')">
              取消批次未完成项
            </button>
          </div>
          <button
            v-if="j.approval === 'approved' && j.version"
            :disabled="busy"
            @click="reuse(j)"
          >
            复用批准稿
          </button>
          <section
            v-if="outputs?.job === j.id && outputs.version === j.version"
            class="variants"
          >
            <label
              >转换为
              <select v-model="channel" aria-label="输出格式">
                <option value="article">长文 Markdown</option>
                <option value="social">社媒要点</option>
                <option value="script">短视频分镜</option>
              </select></label
            >
            <p>来自版本 #{{ j.version }}，转换稿需重新复核，不自动发布。</p>
            <textarea
              readonly
              rows="7"
              aria-label="转换稿"
              :value="outputs.data[channel]"
            ></textarea>
            <button @click="download">下载转换稿</button>
            <button @click="outputs = undefined">收起预览</button>
          </section>
          <p v-if="j.error">
            {{ j.error }} ·
            {{ j.retryable ? "可重新排队" : "请核对资料或任务次数" }}
          </p>
          <button :disabled="busy" @click="go(j.batch)">
            打开批次 #{{ j.batch }}
          </button>
        </article>
      </template>
      <template v-if="tab === 'deliveries'">
        <div class="controls">
          <button :disabled="busy || pins.length < 2" @click="compare">
            逐版比较（{{ pins.length }}/5）
          </button>
          <button v-if="pins.length" :disabled="busy" @click="unpin">
            清空轮次
          </button>
        </div>
        <section v-if="changes.length" class="tip">
          <p>
            同一任务按交付顺序比较。每篇展示前十处正文变更，每侧最多 300 字。
          </p>
          <div
            v-for="(change, i) in changes"
            :key="change.job + '-' + change.round"
          >
            <strong
              >任务 #{{ change.job }} · 交付 #{{ change.round }} · v{{
                change.version
              }}
              {{ change.title }}</strong
            >
            <p>
              {{
                changes[i - 1]?.job !== change.job
                  ? "比较基准"
                  : change.changes.map((k) => fields[k] || k).join("、") ||
                    "内容相同"
              }}
            </p>
            <template v-if="change.hunks?.length">
              <p>正文差异 {{ change.hunk_count }} 处</p>
              <div v-for="(h, n) in change.hunks" :key="n">
                <p v-if="h.removed">
                  原第 {{ h.start }} 行起 · 删除 {{ h.removed }} 行：<del>{{
                    h.before
                  }}</del>
                </p>
                <p v-if="h.added">
                  新第 {{ h.target }} 行起 · 新增 {{ h.added }} 行：<ins>{{
                    h.after
                  }}</ins>
                </p>
              </div>
            </template>
            <p v-else-if="change.difference">
              <del>{{ change.difference.before }}</del> →
              <ins>{{ change.difference.after }}</ins>
            </p>
          </div>
        </section>
        <article v-for="r in receipts" :key="r.id">
          <label
            ><input
              type="checkbox"
              :checked="pins.includes(r.id)"
              :disabled="
                busy ||
                (pins.length > 0 && r.batch !== pinnedBatch) ||
                (pins.length >= 5 && !pins.includes(r.id))
              "
              @change="pin(r)"
            />对比同批交付</label
          >
          <div class="row">
            <strong>{{ r.label }}</strong
            ><span>{{ states[r.state] || r.state }}</span>
          </div>
          <p>交付 #{{ r.id }} · {{ date(r.created) }} 发出</p>
          <p v-if="r.state === 'pending'">
            {{ date(r.expires) }} 截止 · {{ r.unanswered }} 条批注待回复
          </p>
          <p v-if="r.started">开始修订 {{ date(r.started) }}</p>
          <p v-if="r.closed">结束 {{ date(r.closed) }}</p>
          <button :disabled="busy" @click="go(r.batch)">
            处理交付 · 批次 #{{ r.batch }}
          </button>
        </article>
      </template>
      <footer v-if="previous.length || data.next">
        <button :disabled="busy || !previous.length" @click="back">
          上一页
        </button>
        第 {{ previous.length + 1 }} 页
        <button :disabled="busy || !data.next" @click="next">下一页</button>
      </footer>
    </section>
  </el-drawer>
</template>
<script setup lang="ts">
import KnowledgeCoverage from "./KnowledgeCoverage.vue";
import ProductionMetrics from "./ProductionMetrics.vue";
import AssetDesk from "./AssetDesk.vue";
import { computed, onMounted, onUnmounted, ref } from "vue";
import {
  delivery,
  type HubPage,
  type HubTab,
  type HubItem,
  type KnowledgeAlert,
  type ReviewTicket,
  type WorkJob,
  type Variants,
  type DeliveryChange,
  type BatchControl,
} from "@/api/modules/geo_delivery";
const props = defineProps<{ campaign: number; brand: string }>();
const emit = defineEmits<{ open: [batch?: number, repair?: string] }>();
const visible = ref(false),
  loading = ref(false),
  saving = ref(false);
const busy = computed(() => loading.value || saving.value);
const tab = ref<HubTab>("knowledge");
const production = ref(false),
  sharing = ref(false);
const attention = ref(0),
  problem = ref(""),
  notice = ref("");
const filter = ref("all"),
  cursor = ref(0),
  previous = ref<number[]>([]);
const selected = ref<number[]>([]);
const empty = (): HubPage<HubItem> => ({ items: [], next: null, counts: {} });
const data = ref(empty());
const tabs = computed(() => {
  const result: { key: HubTab; label: string }[] = [
    { key: "knowledge", label: "知识整理" },
  ];
  if (production.value) result.push({ key: "runs", label: "批量任务中心" });
  if (sharing.value) result.push({ key: "deliveries", label: "客户交付中心" });
  return result;
});
const filters: Record<HubTab, Record<string, string>> = {
  knowledge: {
    all: "全部知识",
    attention: "需要处理",
    expired: "已过期",
    soon: "即将到期",
    missing: "缺少来源",
    duplicate: "内容重复",
    pending: "待审核或修订",
    future: "尚未生效",
  },
  runs: {
    all: "全部任务",
    active: "排队或生成中",
    paused: "已暂停",
    failed: "失败",
    blocked: "需处理",
    review: "待审",
    approved: "已批准",
    cancelled: "已取消",
  },
  deliveries: {
    all: "全部交付",
    pending: "待验收",
    due: "即将到期",
    changes: "需要修改或修订中",
    unanswered: "有未回复批注",
    accepted: "已验收",
    closed: "已结束或撤回",
  },
};
const kinds: Record<string, string> = {
  brand_fact: "品牌事实",
  product: "产品",
  service: "服务",
  case: "案例",
  qualification: "资质",
  prohibited_claim: "禁用表述",
  competitor: "竞品",
  article: "文章",
  faq: "问答",
  video_script: "视频脚本",
  product_comparison: "产品对比",
};
const states: Record<string, string> = {
  queued: "排队中",
  paused: "已暂停",
  running: "生成中",
  failed: "失败",
  needs_user_action: "需处理",
  succeeded: "已完成",
  cancelled: "已取消",
  draft: "草稿",
  pending_review: "待审核",
  rejected: "已退回",
  approved: "已批准",
  expired: "已过期",
  pending: "待验收",
  changes: "客户要求修改",
  revising: "修订中",
  accepted: "已验收",
  withdrawn: "已撤回",
  resubmitted: "已重新交付",
};
const date = (value: number) => new Date(value * 1000).toLocaleString();
const issues = (k: KnowledgeAlert) =>
  (["expired", "soon", "duplicate", "future", "missing"] as const)
    .filter((key) => k[key])
    .map((key) =>
      key === "duplicate"
        ? "相同内容 " + k.copies + " 条"
        : filters.knowledge[key],
    );
const byKind = computed(() => {
  const groups = new Map<string, KnowledgeAlert[]>();
  for (const row of data.value.items as KnowledgeAlert[]) {
    if (!groups.has(row.kind)) groups.set(row.kind, []);
    groups.get(row.kind)!.push(row);
  }
  return Array.from(groups.entries());
});
const jobs = computed(() => data.value.items as WorkJob[]);
const receipts = computed(() => data.value.items as ReviewTicket[]);
const retryable = computed(() => jobs.value.filter((j) => j.retryable));
let serial = 0,
  stopped = false,
  timer: ReturnType<typeof setTimeout> | undefined;
function stop() {
  ++serial;
  clearTimeout(timer);
  loading.value = false;
}
async function load(before: number, quiet = false) {
  stop();
  const request = serial;
  loading.value = true;
  problem.value = "";
  if (!quiet) {
    selected.value = [];
    outputs.value = undefined;
  }
  try {
    const result = await delivery.hub(
      props.campaign,
      tab.value,
      filter.value,
      before || undefined,
    );
    if (stopped || serial !== request) return;
    data.value = result;
    cursor.value = before;
    if (tab.value === "knowledge") {
      attention.value = result.counts.attention || 0;
      production.value = !!result.production;
      sharing.value = !!result.delivery;
    }
    if (visible.value && tab.value === "runs" && result.counts.active) {
      const check = () => {
        if (stopped || serial !== request || !visible.value) return;
        if (
          selected.value.length ||
          outputs.value ||
          saving.value ||
          document.hidden
        ) {
          timer = setTimeout(check, 15000);
        } else void load(before, true);
      };
      timer = setTimeout(check, 15000);
    }
  } catch (e) {
    if (request !== serial) return;
    data.value = empty();
    problem.value = (e as Error).message || "暂时无法获取项目数据";
  } finally {
    if (serial === request) loading.value = false;
  }
}
const pins = ref<number[]>([]),
  pinnedBatch = ref(0),
  changes = ref<DeliveryChange[]>([]);
const fields: Record<string, string> = {
  title: "标题",
  content: "正文",
  edition: "版式",
  structure: "结构",
};
const outputs = ref<{ job: number; version: number; data: Variants }>();
const channel = ref<keyof Variants>("article");
function duration(j: WorkJob) {
  if (!j.started || !j.finished) return "耗时未知";
  const ms = Date.parse(j.finished) - Date.parse(j.started);
  return ms >= 0 ? "耗时 " + (ms / 1000).toFixed(1) + " 秒" : "耗时未知";
}
async function perform(action: () => Promise<void>) {
  if (busy.value) return;
  saving.value = true;
  notice.value = problem.value = "";
  try {
    await action();
  } catch (e) {
    problem.value = (e as Error).message || "操作未完成，请刷新";
  } finally {
    saving.value = false;
  }
}
function control(j: WorkJob, action: BatchControl) {
  const msg = {
    pause:
      "暂停本批全部在途任务，保留已保存章节。当前模型请求可能仍会执行，但结果不会写入。",
    resume: "继续本批已暂停任务，不重复扣减生成额度。",
    cancel:
      "不可撤销。取消本批所有排队、生成中及暂停的任务，清除断点，不退额度。",
  };
  if (!window.confirm("批次 #" + j.batch + "：" + msg[action])) return;
  void perform(async () => {
    const count = await delivery.controlBatch(props.campaign, j.batch, action);
    if (stopped) return;
    first();
    notice.value = "已更新 " + count + " 项";
  });
}
function reuse(j: WorkJob) {
  if (!j.version) return;
  const version = j.version;
  void perform(async () => {
    outputs.value = undefined;
    const data = await delivery.reuse(props.campaign, j);
    outputs.value = { job: j.id, version, data };
  });
}
function download() {
  const row = outputs.value;
  if (!row) return;
  const url = URL.createObjectURL(
    new Blob([row.data[channel.value]], { type: "text/plain;charset=utf-8" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download =
    "review-" +
    row.version +
    "-" +
    channel.value +
    (channel.value === "article" ? ".md" : ".txt");
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function unpin() {
  pins.value = [];
  changes.value = [];
  pinnedBatch.value = 0;
}
function pin(r: ReviewTicket) {
  changes.value = [];
  pinnedBatch.value = r.batch;
  pins.value = pins.value.includes(r.id)
    ? pins.value.filter((id) => id !== r.id)
    : [...pins.value, r.id];
}
function compare() {
  void perform(async () => {
    changes.value = await delivery.compareRounds(
      props.campaign,
      pinnedBatch.value,
      pins.value,
    );
  });
}
function first() {
  unpin();
  outputs.value = undefined;
  previous.value = [];
  notice.value = "";
  data.value = empty();
  cursor.value = 0;
  void load(0);
}
function switchTo(t: HubTab) {
  tab.value = t;
  filter.value = "all";
  first();
}
function open() {
  visible.value = true;
  switchTo("knowledge");
}
function close(done: () => void) {
  if (!saving.value) {
    stop();
    done();
  }
}
function next() {
  if (data.value.next) {
    previous.value.push(cursor.value);
    void load(data.value.next);
  }
}
function back() {
  const n = previous.value.pop();
  if (n !== undefined) void load(n);
}
function toggle() {
  selected.value =
    selected.value.length === retryable.value.length
      ? []
      : retryable.value.map((j) => j.id);
}
function locate(batch: number, job: number, version: number, chapter: number) {
  stop();
  visible.value = false;
  emit("open", batch, [job, version, chapter].join("."));
}
function applyKnowledgeFilter(key: string) {
  filter.value = key;
  first();
}
function go(batch?: number) {
  stop();
  visible.value = false;
  emit("open", batch);
}
async function retry() {
  const pins = retryable.value
    .filter((j) => selected.value.includes(j.id))
    .map(({ id, batch, attempt }) => ({ id, batch, attempt }));
  if (
    !pins.length ||
    !window.confirm(
      "重新排队将占用 " +
        pins.length +
        " 次生成额度。任一状态变化则整组取消，确认继续？",
    )
  )
    return;
  stop();
  saving.value = true;
  notice.value = "";
  problem.value = "";
  try {
    const count = await delivery.retryGroup(props.campaign, pins);
    if (stopped) return;
    previous.value = [];
    notice.value = "已重新排队 " + count + " 项";
    await load(0);
  } catch (e) {
    problem.value = (e as Error).message || "请刷新状态后重试";
  } finally {
    saving.value = false;
  }
}
onMounted(() => {
  void load(0);
});
onUnmounted(() => {
  stopped = true;
  stop();
});
</script>
<style scoped>
.brand-hub {
  display: grid;
  gap: 14px;
  color: var(--el-text-color-primary);
  overflow-wrap: anywhere;
}
.brand-hub nav,
.controls,
footer,
.row,
.tags {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.row,
footer,
.controls {
  justify-content: space-between;
}
button,
select {
  box-sizing: border-box;
  max-width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--el-border-color);
  color: inherit;
  border-radius: 7px;
  background: var(--el-bg-color);
}
button:enabled {
  cursor: pointer;
}
button:disabled {
  opacity: 0.55;
}
button[aria-pressed="true"],
button:enabled:hover {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}
h3 {
  font-size: 15px;
  margin: 12px 0;
}
article {
  padding: 14px 0;
  border-top: 1px solid var(--el-border-color-lighter);
}
p,
small {
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-text-color-secondary);
  margin: 5px 0 9px;
}
[role="alert"] {
  color: var(--el-color-danger);
}
.tip {
  background: var(--el-fill-color-light);
  padding: 10px;
  border-radius: 8px;
}
.badge,
.tags span {
  display: inline-block;
  font-size: 12px;
  padding: 3px 7px;
  border-radius: 5px;
  background: var(--el-color-warning-light-9);
  color: var(--el-color-warning-dark-2);
}
.badge {
  margin-left: 5px;
}
.brand-hub > * {
  min-width: 0;
}
.variants {
  background: var(--el-fill-color-light);
  padding: 10px;
  border-radius: 8px;
}
.variants textarea {
  box-sizing: border-box;
  width: 100%;
  margin: 10px 0;
  resize: vertical;
  background: var(--el-bg-color);
  color: inherit;
}
@media (max-width: 560px) {
  .brand-hub nav {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(86px, 1fr));
    gap: 5px;
  }
  .brand-hub button,
  .brand-hub select {
    min-height: 44px;
    padding: 8px;
  }
  .controls > button {
    flex: 1 1 auto;
  }
  .brand-hub {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
