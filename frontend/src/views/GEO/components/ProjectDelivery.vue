<template>
  <el-button @click="open">客户交付与审核分工</el-button>
  <el-drawer
    v-model="visible"
    title="客户交付与审核分工"
    size="min(590px, 100vw)"
    append-to-body
    :before-close="close"
    class="project-delivery"
  >
    <div v-loading="busy" class="workspace">
      <p v-if="error" role="alert">{{ error }}</p>
      <el-button :disabled="busy" @click="open">刷新协作记录</el-button>
      <template v-if="state">
        <h3>批次 #{{ batch.id }} · 客户文件</h3>
        <p v-if="!ready">
          全部稿件批准后可导出。内部意见和来源编号不会交付给客户。
        </p>
        <template v-else>
          <el-input
            v-model="label"
            maxlength="100"
            aria-label="对外项目名称"
            placeholder="对外项目名称"
          />
          <div class="row">
            <el-button
              v-for="fmt in formats"
              :key="fmt"
              :disabled="busy || !label.trim()"
              @click="save(fmt)"
            >
              {{ names[fmt] }}
            </el-button>
          </div>
          <template v-if="sharing">
            <p>
              链接持有人可查看、下载并提交一次验收意见，请只发给指定验收人，7
              天后失效。重新生成会立即替换旧链接。
            </p>
            <el-button
              type="primary"
              :disabled="
                busy || !label.trim() || state.receipts[0]?.state === 'changes'
              "
              @click="share"
              >生成客户链接</el-button
            >
            <label v-if="link"
              >请立即复制，关闭后不再显示
              <input
                aria-label="客户交付链接"
                :value="link"
                readonly
                @focus="selectLink"
              />
            </label>
          </template>
        </template>
        <p v-if="state.release">
          {{ state.release.label }} · 到期时间
          {{ new Date(state.release.expires * 1000).toLocaleString() }}
          <el-button :disabled="busy" type="danger" link @click="withdraw"
            >撤回链接</el-button
          >
        </p>
        <h3>实名客户空间</h3>
        <template
          v-if="
            sharing && state.release && state.receipts[0]?.state === 'pending'
          "
        >
          <p>
            首次授权立即停用本轮匿名链接，撤销账号不会恢复链接。仅本轮有效；重新生成链接后请重新授权。多位验收人共享一次决定。
          </p>
          <div class="row">
            <el-input
              v-model="customer"
              maxlength="100"
              aria-label="客户登录名"
              placeholder="客户登录名（精确匹配）"
            />
            <select v-model="role" aria-label="客户权限">
              <option value="reader">查看和下载</option>
              <option value="approver">查看、下载和验收</option>
            </select>
            <label
              ><input
                v-model="metrics"
                type="checkbox"
              />附带最近可比月报的指标摘要</label
            >
            <el-button :disabled="busy || !customer.trim()" @click="grant"
              >授权此账号</el-button
            >
          </div>
        </template>
        <p v-else>生成新的待验收交付后，可指定客户登录账号。</p>
        <p v-for="seat in state.seats" :key="seat.id">
          轮次 #{{ seat.ticket_id }} · {{ seat.username }} ·
          {{ seat.role === "reader" ? "只读" : "验收人" }}
          {{ seat.metrics ? "含指标" : "" }}
          {{ seat.signed ? "已签收意见" : "" }}
          <span v-if="seat.revoked">已撤销</span>
          <el-button
            v-else
            link
            type="danger"
            :disabled="busy"
            @click="unseat(seat.id)"
            >撤销授权</el-button
          >
        </p>
        <section v-if="state.annotations?.length" class="client-annotations">
          <h3>客户批注 · 最近 {{ state.annotations.length }} 条</h3>
          <article v-for="n in state.annotations" :key="n.id">
            <strong
              >轮次 #{{ n.ticket }} ·
              {{ state.seats?.find((s) => s.id === n.seat)?.username }} · 第
              {{ n.item + 1 }} 篇第 {{ n.line }} 行</strong
            >
            <blockquote>{{ n.quote }}</blockquote>
            <p>{{ n.message }}</p>
            <p v-if="n.answer">已回复：{{ n.answer }}</p>
            <template v-else-if="n.open">
              <textarea
                v-model.trim="answers[n.id]"
                :disabled="busy"
                aria-label="回复客户批注"
                rows="2"
                maxlength="500"
                placeholder="回复后不可修改"
              />
              <el-button
                :disabled="busy || !answers[n.id]"
                @click="answer(n.id)"
                >发送回复</el-button
              >
            </template>
            <small v-else>此轮批注已关闭</small>
          </article>
        </section>
        <h3>验收与修改工单</h3>
        <p v-if="!state.receipts.length">尚未生成客户链接。</p>
        <article v-for="r in state.receipts" :key="r.id">
          <strong>{{ r.label }} · {{ status(r) }}</strong>
          <p>
            {{ new Date((r.decided || r.created) * 1000).toLocaleString() }} ·
            {{ r.rating ? r.rating + " 分" : "暂无评分" }}
          </p>
          <p v-if="r.item !== null">
            第 {{ r.item + 1 }} 篇 · {{ batch.items[r.item]?.title }}
          </p>
          <p v-if="r.note">{{ r.note }}</p>
          <div
            v-if="
              r.state === 'revising' && r.item !== null && batch.items[r.item]
            "
          >
            <p>
              修订进度 · 当前版本 #{{ batch.items[r.item].version_id }} ·
              {{ revisionStep(batch.items[r.item].approval) }}
            </p>
            <button :disabled="busy" @click="compare(batch.items[r.item].id)">
              检查本次修订差异
            </button>
          </div>
          <template v-if="r.state === 'changes'">
            <p>开始修订将撤回旧链接，保留原批准稿。修改后需重新送审。</p>
            <el-button type="primary" :disabled="busy" @click="start(r.id)"
              >撤回链接并开始修订</el-button
            >
          </template>
        </article>
        <h3>版本对照</h3>
        <div class="row">
          <el-button
            v-for="i in batch.items.filter((v) => v.version_id)"
            :key="i.id"
            :disabled="busy"
            @click="compare(i.id)"
          >
            对比任务 #{{ i.id }}
          </el-button>
        </div>
        <section v-if="diff">
          <div class="row">
            <select
              v-model.number="diff.before"
              aria-label="原版本"
              :disabled="busy"
              @change="compare(selected, true)"
            >
              <option v-for="v in diff.versions" :key="v.id" :value="v.id">
                原稿 · 第 {{ v.number }} 版
              </option>
            </select>
            <select
              v-model.number="diff.after"
              aria-label="目标版本"
              :disabled="busy"
              @change="compare(selected, true)"
            >
              <option v-for="v in diff.versions" :key="v.id" :value="v.id">
                新稿 · 第 {{ v.number }} 版
              </option>
            </select>
          </div>
          <p v-if="!diff.changes.length">两个版本的交付内容相同。</p>
          <div v-for="entry in diff.changes" :key="entry.field">
            <strong>{{ fields[entry.field] }}</strong>
            <template v-if="entry.field === 'edition'">
              <p>原稿：{{ entry.old ? "" : "无" }}</p>
              <EditionCard v-if="entry.old" :value="entry.old" />
              <p>新稿：{{ entry.new ? "" : "无" }}</p>
              <EditionCard v-if="entry.new" :value="entry.new" />
            </template>
            <template v-else>
              <pre>原稿：{{ entry.old }}</pre>
              <pre>新稿：{{ entry.new }}</pre>
            </template>
          </div>
        </section>
        <h3>相似稿件</h3>
        <p v-if="!state.insights.duplicates.length">
          未发现全文相似度达到 80% 或非引文相似度达到 70% 的稿件。
        </p>
        <p
          v-for="d in state.insights.duplicates"
          :key="d.job + ':' + d.similar"
        >
          任务 #{{ d.job }} 与 #{{ d.similar }} · 全文 {{ d.percent }}%
          <span v-if="d.prose != null"> · 非引文 {{ d.prose }}%</span>
          <span v-else> · 非引文不足 60 字，暂不比较</span>
        </p>
        <p v-if="state.insights.duplicates.length">
          请分别核对两稿的受众与问题，保留事实引文，改写重复的导语与建议后再送审。
        </p>
        <small
          >按五字符片段比较本批及同项目最近 50 篇其他稿件，最多展示 30
          组。共用模板也会提高相似度。</small
        >
        <h3>生成成本</h3>
        <article v-for="cost in state.insights.costs" :key="cost.model">
          <strong>{{ cost.model }} · {{ cost.jobs }} 项</strong>
          <p>
            已记录 {{ cost.requests }} 次请求、{{ cost.tokens }} tokens，{{
              cost.missing_tokens
            }}
            项缺用量。任务重试 {{ cost.retries }} 次。
          </p>
          <p>
            已知费用 USD {{ cost.known_usd }} ·
            {{ cost.unknown }} 项费用未知，另有估算 USD
            {{ cost.estimated_usd }}。
          </p>
        </article>
        <small
          >仅统计有回执的用量，未知费用不代表免费，不含硬件和未记录的失败消耗。</small
        >
        <h3>审核分工</h3>
        <p>提交审核后可指派同组织编辑。对方可从增长工作台进入「我的待审」。</p>
        <article v-for="item in pending" :key="item.id">
          <strong>{{ item.title }} · 第 {{ item.revision }} 版</strong>
          <div class="row">
            <select v-model="reviewers[item.id]" aria-label="审核人">
              <option :value="0">由我审核</option>
              <option v-for="m in state.members" :key="m.id" :value="m.id">
                {{ m.name }}
              </option>
            </select>
            <el-button :disabled="busy" @click="update(item, 'assign')"
              >保存指派</el-button
            >
          </div>
          <el-input
            v-model="notes[item.id]"
            aria-label="协作评论"
            placeholder="填写本版评论"
            maxlength="500"
          />
          <el-button
            :disabled="busy || !notes[item.id]?.trim()"
            @click="update(item, 'comment')"
            >添加评论</el-button
          >
        </article>
        <h3 v-if="Object.keys(state.threads).length">内部协作记录</h3>
        <section v-for="(t, version) in state.threads" :key="version">
          版本 #{{ version }} · {{ t.decided_by ? "已处理" : "待处理" }}
          <p v-for="(c, i) in t.comments" :key="i">
            {{ c.author }}：{{ c.message }}
          </p>
        </section>
      </template>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import EditionCard from "@/components/EditionCard.vue";
import {
  delivery,
  type Batch,
  type BatchItem,
  type Workspace,
  type FileFormat,
  type Comparison,
  type Decision,
} from "@/api/modules/geo_delivery";
function revisionStep(state?: string) {
  if (state === "approved") return "已批准，核对差异后重新生成交付链接";
  if (state === "pending_review") return "已送审，等待审核结论";
  return "按意见修改后保存，再次送审";
}
const props = defineProps<{
  campaign: number;
  batch: Batch;
  sharing: boolean;
}>();
const emit = defineEmits<{ refresh: [] }>();
const visible = ref(false),
  busy = ref(false),
  error = ref(""),
  link = ref(""),
  label = ref("项目交付稿");
const state = ref<Workspace>();
const answers = ref<Record<number, string>>({});
const answer = (id: number) =>
  run(async () => {
    await delivery.answer(
      props.campaign,
      props.batch.id,
      id,
      answers.value[id],
    );
    delete answers.value[id];
    await load();
  });
const role = ref("reader"),
  customer = ref(""),
  metrics = ref(false);
const grant = () =>
  run(async () => {
    const ticket = state.value?.receipts[0];
    if (!ticket) return;
    await delivery.grant(
      props.campaign,
      props.batch.id,
      ticket.id,
      customer.value.trim(),
      role.value,
      metrics.value,
    );
    link.value = "";
    customer.value = "";
    role.value = "reader";
    metrics.value = false;
    await load();
  });
const unseat = (id: number) =>
  run(async () => {
    await delivery.unseat(props.campaign, props.batch.id, id);
    await load();
  });
const notes = ref<Record<number, string>>({}),
  reviewers = ref<Record<number, number>>({});
const diff = ref<Comparison>();
const selected = ref(0);
const fields: Record<string, string> = {
  title: "标题",
  content: "正文",
  structure: "结构字段",
  edition: "配套文案与封面",
};
const states: Record<string, string> = {
  pending: "待验收",
  accepted: "已验收",
  changes: "客户要求修改",
  revising: "修订中",
  resubmitted: "已重新交付",
  withdrawn: "已撤回",
  expired: "已过期",
};
function status(r: Decision) {
  if (r.state === "pending" && r.expires * 1000 <= Date.now()) return "已过期";
  return r.state === "pending" && r.reminder ? "等待跟进" : states[r.state];
}
const formats: FileFormat[] = ["docx", "pdf", "md"];
const names = { docx: "Word", pdf: "PDF", md: "Markdown" };
const pending = computed(() =>
  props.batch.items.filter((i) => i.approval === "pending_review"),
);
const ready = computed(
  () =>
    props.batch.items.length &&
    props.batch.items.every((i) => i.approval === "approved"),
);
const versions = () => props.batch.items.map((i) => i.version_id!);
async function run(fn: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    await fn();
  } catch (e) {
    error.value = (e as Error).message || "操作失败，请刷新批次";
  } finally {
    busy.value = false;
  }
}
async function load() {
  const ws = await delivery.workspace(props.campaign, props.batch.id);
  state.value = ws;
  if (ws.release) label.value = ws.release.label;
  for (const i of pending.value)
    reviewers.value[i.id] = ws.threads[i.version_id!]?.reviewer_id || 0;
}
function close(done: () => void) {
  if (!busy.value) {
    link.value = "";
    done();
  }
}
function open() {
  visible.value = true;
  state.value = undefined;
  diff.value = undefined;
  link.value = "";
  emit("refresh");
  void run(load);
}
function selectLink(e: FocusEvent) {
  (e.target as HTMLInputElement).select();
}
const update = (item: BatchItem, action: string) =>
  run(async () => {
    await delivery.collaborate(props.campaign, props.batch.id, item.id, {
      action,
      version_id: item.version_id,
      ...(action === "assign"
        ? { reviewer_id: reviewers.value[item.id] || null }
        : { message: notes.value[item.id] }),
    });
    if (action === "comment") notes.value[item.id] = "";
    else emit("refresh");
    await load();
  });
const compare = (job: number, keep = false) =>
  run(async () => {
    const previous = keep ? diff.value : undefined;
    selected.value = job;
    diff.value = undefined;
    diff.value = await delivery.compare(
      props.campaign,
      props.batch.id,
      job,
      previous?.before,
      previous?.after,
    );
  });
const start = (id: number) =>
  run(async () => {
    await delivery.startRevision(props.campaign, props.batch.id, id);
    link.value = "";
    visible.value = false;
    emit("refresh");
  });
const share = () =>
  run(async () => {
    link.value = "";
    const result = await delivery.release(
      props.campaign,
      props.batch.id,
      versions(),
      label.value,
    );
    emit("refresh");
    link.value =
      new URL(
        import.meta.env.BASE_URL + "client-delivery.html",
        location.origin,
      ).href +
      "#" +
      result.token;
    await load();
  });
const withdraw = () =>
  run(async () => {
    await delivery.withdraw(props.campaign, props.batch.id);
    emit("refresh");
    link.value = "";
    await load();
  });
const save = (fmt: FileFormat) =>
  run(async () => {
    const blob = await delivery.document(
      props.campaign,
      props.batch.id,
      versions(),
      label.value,
      fmt,
    );
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "delivery." + fmt;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
</script>

<style scoped>
.client-annotations {
  max-height: 460px;
  overflow: auto;
  overflow-wrap: anywhere;
}
.client-annotations blockquote {
  margin: 8px 0;
  padding-left: 10px;
  border-left: 3px solid var(--el-color-primary);
}
.client-annotations textarea {
  box-sizing: border-box;
  display: block;
  width: 100%;
  padding: 8px;
  margin-bottom: 6px;
  font: inherit;
  color: inherit;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
}
pre {
  white-space: pre-wrap;
  max-height: 230px;
  overflow: auto;
  padding: 8px;
  background: var(--el-fill-color-light);
}
.workspace {
  overflow-wrap: anywhere;
  line-height: 1.6;
}
.row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 12px 0;
}
article,
section {
  border-top: 1px solid var(--el-border-color);
  padding: 14px 0;
}
select,
input {
  font: inherit;
  padding: 6px;
  border: 1px solid var(--el-border-color);
  border-radius: 5px;
  max-width: 100%;
}
input {
  width: 95%;
}
label {
  display: block;
  margin: 12px 0;
}
[role="alert"] {
  color: var(--el-color-danger);
}
</style>
