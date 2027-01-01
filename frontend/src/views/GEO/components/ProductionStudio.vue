<template>
  <el-button @click="open">生产计划与复盘</el-button>
  <el-drawer
    v-model="visible"
    title="生产计划与复盘"
    append-to-body
    size="min(630px,100vw)"
  >
    <div v-loading="busy" class="studio">
      <p v-if="error" role="alert">{{ error }}</p>
      <el-button :disabled="busy" @click="open">刷新设置和指标</el-button>
      <template v-if="state">
        <h3>项目写作偏好</h3>
        <p>
          新批次入队时生效，不改历史稿。关键词只调整审核原文顺序，文章模板优先采用本批选择。
        </p>
        <label
          >读者
          <input
            v-model.trim="state.voice.audience"
            maxlength="50"
            placeholder="如：采购负责人"
        /></label>
        <label
          >语气
          <select v-model="state.voice.tone">
            <option value="neutral">中性</option>
            <option value="practical">操作指南</option>
            <option value="expert">专业评估</option>
          </select></label
        >
        <label
          >文章默认模板
          <select v-model="state.voice.industry">
            <option :value="null">通用</option>
            <option value="software">软件</option>
            <option value="manufacturing">制造</option>
            <option value="travel">文旅</option>
            <option value="education">教育</option>
            <option value="logistics">物流</option>
            <option value="exhibition">展览</option>
          </select></label
        >
        <label
          >关键词 <input v-model="terms" placeholder="逗号分隔，最多 8 个"
        /></label>
        <el-button :disabled="busy" @click="save">保存写作偏好</el-button>
        <h3>自动生产</h3>
        <p>
          使用当前选中的快照、题目与类型，只生成待审核草稿。错过多轮只补一次。恢复已到期的计划会在下次扫描执行。
        </p>
        <label
          >首次执行（本地）<input v-model="when" type="datetime-local"
        /></label>
        <label
          >频率
          <select v-model.number="days">
            <option :value="1">每天</option>
            <option :value="7">每周</option>
          </select></label
        >
        <label
          >轮数 <input v-model.number="runs" type="number" min="1" max="30"
        /></label>
        <p v-if="!valid">
          请先选择快照及每轮 1–20 项内容，设定未来时间和 1–30 轮。
        </p>
        <label v-else
          ><input v-model="confirmed" type="checkbox" />同意每轮使用
          {{ count }} 次生成额度，共 {{ count * runs }} 次</label
        >
        <el-button
          type="primary"
          :disabled="busy || !valid || !confirmed"
          @click="schedule"
          >创建生产计划</el-button
        >
        <ProductionCalendar
          :plans="state.plans"
          :busy="busy"
          @move="reschedule"
        />
        <article v-for="plan in state.plans" :key="plan.id">
          <b
            >#{{ plan.id }} · {{ labels[plan.state] }} · 每
            {{ plan.days }} 天</b
          >
          <p>
            {{ plan.recipe.longform ? "五章深度文章 · " : "" }}快照 #{{
              plan.recipe.knowledge_snapshot_id
            }}
            · {{ plan.recipe.question_ids.length }} 题 ×
            {{ plan.recipe.types.length }} 类 · 已尝试 {{ plan.attempts }} 轮
          </p>
          <p v-if="plan.state !== 'finished'">
            剩余 {{ plan.remaining }} 轮 · 到期
            {{ new Date(plan.due * 1000).toLocaleString() }}
          </p>
          <p v-if="plan.error">{{ plan.error }}</p>
          <el-button
            v-if="plan.batch"
            :disabled="busy"
            @click="
              visible = false;
              emit('batch', plan.batch);
            "
            >打开批次 #{{ plan.batch }}</el-button
          >
          <template v-if="plan.state !== 'finished'">
            <el-button
              :disabled="busy"
              @click="
                control(plan.id, plan.state === 'active' ? 'pause' : 'resume')
              "
              >{{ plan.state === "active" ? "暂停" : "恢复" }}</el-button
            >
            <el-button
              :disabled="busy"
              link
              type="danger"
              @click="control(plan.id, 'cancel')"
              >终止后续轮次</el-button
            >
          </template>
        </article>
        <h3>月报建议</h3>
        <p>
          最近 12 期已交付月报，仅展示可比指标。差值相对原基线，以百分点计。
        </p>
        <p v-if="!state.observations.length">暂无可比复测，未测量不计为零。</p>
        <article v-for="m in state.observations" :key="m.issue + m.metric">
          <b>{{ m.period }} · {{ m.name }} {{ m.value }}%</b> ·
          {{ m.change > 0 ? "+" : "" }}{{ m.change }} 个百分点 · 有效
          {{ m.count }}
          <progress :aria-label="m.name" :value="m.value" max="100" />
          <p>{{ m.suggestion }}</p>
          <el-button
            :disabled="
              busy ||
              state.tasks.some(
                (t) =>
                  t.context.issue === m.issue && t.context.metric === m.metric,
              )
            "
            @click="addTask(m)"
            >加入优化任务</el-button
          >
        </article>
        <h3>执行与复盘</h3>
        <article v-for="t in state.tasks" :key="t.id">
          <b
            >{{ t.context.period }} · {{ t.context.name }} ·
            {{ labels[t.state] }}</b
          >
          <p>{{ t.context.suggestion }}</p>
          <p v-if="t.note">执行记录：{{ t.note }}</p>
          <template v-if="t.state === 'open'">
            <el-input
              v-model="notes[t.id]"
              maxlength="500"
              aria-label="实际执行记录"
              placeholder="记录实际做了什么"
            />
            <el-button
              :disabled="busy || !notes[t.id]?.trim()"
              @click="transition(t.id, 'execute')"
              >标记已执行</el-button
            >
          </template>
          <el-button
            v-else-if="t.state === 'executed'"
            :disabled="busy"
            @click="transition(t.id, 'review')"
            >使用执行后同基线复测复盘</el-button
          >
          <p v-if="t.review">
            {{ t.context.value }}% → {{ t.review.period }}
            {{ t.review.value }}%，相差 {{ t.review.improvement }} 个百分点。{{
              t.review.next_step
            }}（不代表因果）
          </p>
        </article>
      </template>
    </div>
  </el-drawer>
</template>
<script setup lang="ts">
import ProductionCalendar from "./ProductionCalendar.vue";
function reschedule(id: number, previous: number, due: number) {
  void run(() => delivery.move(props.campaign, id, previous, due));
}
import { computed, ref, watch } from "vue";
import {
  delivery,
  type BatchRequest,
  type Studio,
} from "@/api/modules/geo_delivery";
const props = defineProps<{ campaign: number; recipe: BatchRequest | null }>();
const emit = defineEmits<{ batch: [number] }>();
const state = ref<Studio>(),
  visible = ref(false),
  busy = ref(false),
  error = ref("");
const terms = ref(""),
  days = ref(7),
  runs = ref(1),
  when = ref(""),
  confirmed = ref(false);
const notes = ref<Record<number, string>>({});
const labels: Record<string, string> = {
  active: "运行中",
  paused: "暂停",
  blocked: "受阻",
  finished: "结束",
  open: "待执行",
  executed: "待复盘",
  reviewed: "已复盘",
};
const count = computed(() =>
  props.recipe
    ? props.recipe.types.length * props.recipe.question_ids.length
    : 0,
);
const due = computed(() => Math.floor(new Date(when.value).getTime() / 1000));
const valid = computed(
  () =>
    count.value > 0 &&
    count.value <= 20 &&
    Number.isInteger(runs.value) &&
    runs.value > 0 &&
    runs.value <= 30 &&
    due.value * 1000 > Date.now(),
);
watch([when, days, runs, () => props.recipe], () => {
  confirmed.value = false;
});
async function run(action?: () => Promise<unknown>) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    await action?.();
    state.value = await delivery.studio(props.campaign);
    terms.value = state.value.voice.terms.join("，");
  } catch (e) {
    error.value = (e as Error).message || "操作失败，请刷新";
  } finally {
    busy.value = false;
  }
}
function open() {
  visible.value = true;
  confirmed.value = false;
  void run();
}
function save() {
  if (state.value) {
    const voice = {
      ...state.value.voice,
      terms: terms.value
        .split(/[,，]/)
        .map((v) => v.trim())
        .filter(Boolean),
    };
    void run(() => delivery.voice(props.campaign, voice));
  }
}
function schedule() {
  const recipe = props.recipe;
  if (!recipe || !valid.value || !confirmed.value) return;
  confirmed.value = false;
  void run(() =>
    delivery.schedule(
      props.campaign,
      recipe,
      days.value,
      runs.value,
      due.value,
    ),
  );
}
const addTask = (m: Studio["observations"][number]) =>
  run(() => delivery.task(props.campaign, m));
const transition = (id: number, action: string) =>
  run(() =>
    delivery.transition(
      props.campaign,
      id,
      action,
      action === "execute" ? notes.value[id] : "",
    ),
  );
function control(id: number, action: string) {
  if (
    action !== "cancel" ||
    window.confirm("终止后不可恢复，已生成的批次不受影响。")
  )
    void run(() => delivery.control(props.campaign, id, action));
}
</script>
<style scoped>
.studio {
  line-height: 1.6;
  overflow-wrap: anywhere;
}
h3 {
  margin: 24px 0 8px;
}
label {
  display: inline-block;
  margin: 5px 10px 8px 0;
}
input,
select {
  padding: 6px;
  max-width: 100%;
  border: 1px solid var(--el-border-color);
  border-radius: 5px;
  color: inherit;
  background: var(--el-bg-color);
}
article {
  margin-top: 12px;
  padding: 14px;
  border: 1px solid var(--el-border-color);
  border-radius: 10px;
}
progress {
  display: block;
  width: 100%;
  accent-color: #087e74;
}
[role="alert"] {
  color: var(--el-color-danger);
}
</style>
