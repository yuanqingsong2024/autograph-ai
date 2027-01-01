<template>
  <el-button
    v-if="account.isAdmin"
    size="small"
    type="primary"
    plain
    @click="open"
    >交付运营</el-button
  >
  <el-drawer
    v-if="account.isAdmin"
    v-model="visible"
    title="交付运营"
    size="min(880px,100vw)"
    append-to-body
    destroy-on-close
    :close-on-click-modal="false"
    @closed="reset"
  >
    <DiagnosisInbox v-if="visible && account.isAdmin && account.isLoggedIn" />
    <p class="muted">
      仅记录人工跟进，不改变任务状态、不重试模型、不发送客户通知。
    </p>
    <el-alert v-if="problem" :title="problem" type="error" :closable="false" />
    <el-alert
      v-if="summary && !problem"
      :title="summary"
      :type="alarm ? 'warning' : 'success'"
      :closable="false"
    />
    <div class="toolbar">
      <el-select
        v-model="kind"
        aria-label="运营分类"
        :disabled="busy"
        @change="load()"
      >
        <el-option
          v-for="(label, key) in kinds"
          :key="key"
          :label="label"
          :value="key"
        />
      </el-select>
      <el-select
        v-model="state"
        aria-label="跟进筛选"
        :disabled="busy"
        @change="load()"
      >
        <el-option value="" label="全部跟进状态" />
        <el-option
          v-for="(label, key) in states"
          :key="key"
          :label="label"
          :value="key"
        />
      </el-select>
      <el-button :disabled="busy" @click="load()">刷新</el-button>
      <el-button
        v-if="pages.length"
        :disabled="busy"
        @click="load(pages.slice(0, -1))"
        >上一页</el-button
      >
      <el-button v-if="next" :disabled="busy" @click="load([...pages, next])"
        >下一页</el-button
      >
    </div>
    <div v-loading="busy" class="records">
      <el-empty
        v-if="!rows.length && !busy && !problem"
        description="暂无记录"
      />
      <article v-for="row in rows" :key="kind + row.id">
        <div class="line">
          <strong>{{ kinds[kind] }} #{{ row.id }}</strong>
          <el-tag size="small">{{ states[row.state] }}</el-tag>
          <time>{{ stamp(row.created_at) }}</time>
          <el-button link type="primary" :disabled="busy" @click="inspect(row)"
            >跟进</el-button
          >
        </div>
        <p v-if="kind === 'feedback'">
          {{ row.source }} · {{ row.rating ? row.rating + " 星" : "未评分" }} ·
          {{ row.message }}
        </p>
        <p v-else>
          项目 #{{ row.campaign_id }} · {{ row.period }} {{ row.status }}
          <span v-if="row.report_id"> · 报告 #{{ row.report_id }}</span>
          <span v-if="row.delivered_at">
            · 交付于 {{ stamp(row.delivered_at) }}</span
          >
        </p>
        <p v-if="row.note" class="muted">
          最近跟进 · 管理员 #{{ row.operator }}：{{ row.note }}
        </p>
      </article>
    </div>
    <el-dialog
      v-model="editing"
      title="跟进记录"
      width="min(470px,94vw)"
      append-to-body
      :close-on-click-modal="false"
    >
      <template v-if="selected">
        <p>{{ kinds[kind] }} #{{ selected.id }}</p>
        <el-radio-group v-model="choice" aria-label="跟进状态">
          <el-radio-button
            v-for="(label, key) in states"
            :key="key"
            :value="key"
            >{{ label }}</el-radio-button
          >
        </el-radio-group>
        <el-input
          v-model="note"
          type="textarea"
          :rows="3"
          aria-label="处理备注"
          :maxlength="500"
          placeholder="记录处理结果或下一步，不填写密钥或个人信息"
        />
        <el-alert
          v-if="problem"
          :title="problem"
          type="error"
          :closable="false"
        />
        <div class="history">
          <p v-for="event in events" :key="event.revision">
            {{ stamp(event.created_at) }} · #{{ event.operator }} ·
            {{ states[event.state] }}：{{ event.note }}
          </p>
        </div>
      </template>
      <template #footer
        ><el-button
          type="primary"
          :loading="busy"
          :disabled="!note.trim()"
          @click="save"
          >记录跟进</el-button
        ></template
      >
    </el-dialog>
  </el-drawer>
</template>
<script setup lang="ts">
import { useUserStore } from "@/stores/user";
import DiagnosisInbox from "@/components/DiagnosisInbox.vue";
import { ref, computed, watch } from "vue";
import { request } from "@/api/client";
import type { BaseResponse } from "@/api/modules/geo_trusted";
type Entry = {
  id: number;
  state: string;
  note: string;
  revision: number;
  operator?: number;
  created_at: string;
  campaign_id?: number;
  period?: string;
  report_id?: number;
  delivered_at?: string;
  status?: string;
  source?: string;
  rating?: number;
  message?: string;
};
type Page = {
  items: Entry[];
  next: number | null;
  alerts: Record<string, number>;
};
const kinds: Record<string, string> = {
  feedback: "用户反馈",
  generation: "生成任务",
  sampling: "采样任务",
  report: "报告任务",
  monthly: "客户月报",
};
const states: Record<string, string> = {
  open: "待处理",
  working: "处理中",
  closed: "已办结",
};
const risks: Record<string, string> = {
  schedule_late: "排程超时",
  sampling_late: "采样超时",
  report_late: "报告超时",
  generation_late: "生成超时",
  sampling_failed: "采样失败",
  report_failed: "报告失败",
  generation_failed: "生成失败",
  monthly_failed: "月报异常",
};
const visible = ref(false),
  editing = ref(false),
  busy = ref(false);
const kind = ref("feedback"),
  state = ref(""),
  choice = ref("working"),
  note = ref(""),
  problem = ref("");
const rows = ref<Entry[]>([]),
  events = ref<Entry[]>([]),
  selected = ref<Entry>();
const next = ref<number | null>(null),
  pages = ref<number[]>([]),
  alerts = ref<Record<string, number>>();
const alarm = computed(() =>
  Object.entries(alerts.value || {})
    .filter(([, n]) => n)
    .map(([k, n]) => (risks[k] || k) + " " + n)
    .join(" · "),
);
const summary = computed(() =>
  alerts.value ? alarm.value || "未发现交付告警" : "",
);
const stamp = (value: string) => new Date(value).toLocaleString();
let sequence = 0;
const account = useUserStore();
watch(
  () => account.userInfo.id,
  () => {
    visible.value = false;
    reset();
  },
);
function reset() {
  sequence++;
  busy.value = false;
  rows.value = [];
  events.value = [];
  selected.value = undefined;
  alerts.value = undefined;
  editing.value = false;
  note.value = "";
  problem.value = "";
}
function open() {
  visible.value = true;
  void load();
}
async function load(stack: number[] = []) {
  const token = ++sequence;
  busy.value = true;
  problem.value = "";
  rows.value = [];
  next.value = null;
  alerts.value = undefined;
  try {
    const res = await request.get<BaseResponse<Page>>("/operations", {
      params: {
        kind: kind.value,
        state: state.value || undefined,
        before: stack[stack.length - 1],
      },
    });
    if (token !== sequence) return;
    if (!res?.data?.items) throw new Error();
    rows.value = res.data.items;
    next.value = res.data.next;
    pages.value = stack;
    alerts.value = res.data.alerts;
  } catch {
    if (token === sequence) problem.value = "未能获取运营记录，请刷新";
  } finally {
    if (token === sequence) busy.value = false;
  }
}
const path = (row: Entry) => "/operations/" + kind.value + "/" + row.id;
async function inspect(row: Entry) {
  const token = ++sequence;
  busy.value = true;
  problem.value = "";
  try {
    const res = await request.get<BaseResponse<Entry[]>>(path(row));
    if (token !== sequence) return;
    if (!res.data || (res.data[0]?.revision || 0) !== row.revision)
      throw new Error();
    selected.value = row;
    events.value = res.data;
    note.value = "";
    choice.value = "working";
    editing.value = true;
  } catch {
    if (token === sequence) problem.value = "记录变更或无法读取，请刷新";
  } finally {
    if (token === sequence) busy.value = false;
  }
}
async function save() {
  if (!selected.value || busy.value || !note.value.trim()) return;
  const token = ++sequence;
  busy.value = true;
  try {
    const res = await request.post<BaseResponse<{ revision: number }>>(
      path(selected.value),
      {
        state: choice.value,
        revision: selected.value.revision,
        note: note.value.trim(),
      },
    );
    if (token !== sequence) return;
    if (!res.data?.revision) throw new Error();
    editing.value = false;
    await load(pages.value);
  } catch {
    if (token === sequence) problem.value = "未确认写入，请保留备注并刷新核对";
  } finally {
    if (token === sequence) busy.value = false;
  }
}
</script>
<style scoped>
.toolbar,
.line {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.toolbar {
  margin: 18px 0;
}
.toolbar .el-select {
  width: 155px;
}
.records {
  min-height: 120px;
}
article {
  padding: 14px 0;
  border-top: 1px solid var(--el-border-color-light);
}
time,
.muted,
.history {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
time {
  margin-left: auto;
}
p {
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.history {
  max-height: 200px;
  overflow: auto;
}
.el-radio-group {
  margin: 10px 0;
}
</style>
