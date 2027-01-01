<template>
  <details class="production-metrics" @toggle="toggle">
    <summary>批量质量与生产成本</summary>
    <p>
      本项目最近 100
      个任务（不随下方筛选变化）。质量取当前版本，消耗只统计成功任务的原始生成记录，按最终模型归组，含该次回退。缺失费用不按零计，非账单。
    </p>
    <button :disabled="loading" @click="load">刷新统计</button>
    <span role="status">{{ message }}</span>
    <template v-if="report">
      <p>
        共 {{ report.summary.total }} 项 · 成功 {{ report.summary.success }} ·
        失败 {{ report.summary.failed }} · 正文关键词关联
        {{ report.summary.linked }}/{{ report.summary.available }} 条依据 ·
        核验建议平均占比 {{ report.summary.density ?? "—" }}%
      </p>
      <details v-if="report.calibration">
        <summary>
          盲评校准 · {{ report.calibration.jobs }} 组原稿 /
          {{ report.calibration.count }} 票
        </summary>
        <template v-if="report.calibration.jobs">
          <p>
            忠实度 {{ report.calibration.dimensions.fidelity }} · 清晰度
            {{ report.calibration.dimensions.clarity }} · 信息量
            {{ report.calibration.dimensions.substance }}（5 分制）
          </p>
          <p>
            机器均分 {{ report.calibration.machine }} · 机评减人评
            {{ report.calibration.delta }} · 平均绝对误差
            {{ report.calibration.mae }} · 同向偏好
            {{ report.calibration.agree }}/{{
              report.calibration.comparable
            }}（排除平票）
          </p>
          <p v-if="report.calibration.preview !== null">
            扣除偏差后参考均分
            {{ report.calibration.preview }}。逐组留出验证的平均绝对误差
            {{ report.calibration.held_out_mae }}。
            <strong
              v-if="
                report.calibration.held_out_mae !== null &&
                report.calibration.mae !== null &&
                report.calibration.held_out_mae >= report.calibration.mae
              "
              >误差未下降，请复核评分口径。</strong
            >
            仅供参考，不改变原始排序和发布门槛。
          </p>
        </template>
        <p v-if="report.calibration.preview === null">
          至少 5 组已评分原稿才显示校准预览。
        </p>
        <small>各任务等权，三维均分乘 20 折算为百分制，跳过票不计。</small>
      </details>
      <label
        >分组
        <select v-model="group">
          <option value="batches">按批次</option>
          <option value="models">按最终模型</option>
        </select></label
      >
      <div class="scroll" tabindex="0" role="region" aria-label="按组生产统计">
        <table>
          <thead>
            <tr>
              <th>范围</th>
              <th>成功/总数</th>
              <th>质检通过/已检</th>
              <th>均分</th>
              <th>双合格/成功双稿任务</th>
              <th>请求数</th>
              <th>已知 Token</th>
              <th>已知费用（美元）</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in rows" :key="r.label">
              <th>
                <button v-if="r.batch" @click="$emit('open', r.batch)">
                  {{ r.label }}</button
                ><template v-else>{{ r.label }}</template>
              </th>
              <td>{{ r.success }}/{{ r.total }}</td>
              <td>{{ r.passed }}/{{ r.checked }}</td>
              <td>{{ r.score ?? "—" }}</td>
              <td>{{ r.paired }}/{{ r.requested }}</td>
              <td>{{ r.requests ?? "—" }}</td>
              <td>
                {{ r.tokens ?? "—"
                }}<small v-if="r.unknown_tokens"
                  >缺 {{ r.unknown_tokens }} 项</small
                >
              </td>
              <td>
                {{ r.usd ?? "—"
                }}<small v-if="r.unknown_cost"
                  >缺 {{ r.unknown_cost }} 项</small
                >
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="report.items?.length" class="job-metrics">
        <h4>单篇耗时与质量定位</h4>
        <p>
          耗时来自该次任务记录，路由用时包含模型排队。重试任务不反推首次排队时间。异常提示是复核建议，不会自动改稿。
        </p>
        <label
          ><input
            v-model="attention"
            type="checkbox"
            @change="limit = 10"
          />只看待处理（{{ flagged.length }}）</label
        >
        <p v-if="!visible.length">没有待处理项。</p>
        <div v-for="j in visible.slice(0, limit)" :key="j.job" class="job">
          <b
            >任务 #{{ j.job }} · 批次 #{{ j.batch }} ·
            {{ j.model || "模型待记录" }} · {{ j.score ?? "—" }} 分</b
          >
          <p>
            任务排队 {{ time(j.queue_ms) }} · 执行 {{ time(j.elapsed_ms) }} ·
            路由 {{ time(j.inference_ms) }}（模型等待
            {{ time(j.model_wait_ms) }}）
          </p>
          <p>
            第 {{ j.attempt }} 次尝试 · 请求 {{ j.requests ?? "—" }} · Token
            {{ j.tokens ?? "—" }} ·
            {{ j.usd === null ? "费用未知" : "$" + j.usd }}
          </p>
          <p v-if="j.alerts.length">{{ j.alerts.join(" · ") }}</p>
          <button
            v-if="!j.chapters.length || j.approval !== 'draft' || !j.version"
            @click="$emit('open', j.batch)"
          >
            查看批次 #{{ j.batch }}
          </button>
          <template v-else>
            <button
              v-for="n in j.chapters"
              :key="n"
              @click="$emit('locate', j.batch, j.job, j.version, n)"
            >
              定位第 {{ n }} 章
            </button>
          </template>
        </div>
        <button v-if="visible.length > limit" @click="limit += 10">
          再显示 10 项
        </button>
      </div>
    </template>
  </details>
</template>
<script setup lang="ts">
import { ref, computed } from "vue";
import {
  delivery,
  type ProductionReport,
  type PerformanceRow,
} from "@/api/modules/geo_delivery";
defineEmits<{
  open: [batch: number];
  locate: [batch: number, job: number, version: number, chapter: number];
}>();
const props = defineProps<{ campaign: number }>();
const group = ref<"batches" | "models">("batches"),
  report = ref<ProductionReport>(),
  loading = ref(false),
  message = ref("");
const attention = ref(false),
  limit = ref(10);
const flagged = computed(
  () => report.value?.items?.filter((r) => r.alerts.length) ?? [],
);
const visible = computed(() =>
  attention.value ? flagged.value : (report.value?.items ?? []),
);
function time(ms: number | null) {
  return ms === null ? "—" : (ms / 1000).toFixed(2) + " 秒";
}
const rows = computed<(PerformanceRow & { label: string; batch?: number })[]>(
  () => {
    const v = report.value;
    if (!v) return [];
    return [
      { ...v.summary, label: "合计" },
      ...(group.value === "batches"
        ? v.batches.map((r) => ({ ...r, label: "批次 #" + r.batch }))
        : v.models.map((r) => ({ ...r, label: r.model }))),
    ];
  },
);
function toggle(e: Event) {
  if ((e.target as HTMLDetailsElement).open && !report.value) void load();
}
async function load() {
  if (loading.value) return;
  loading.value = true;
  message.value = "载入中…";
  try {
    report.value = await delivery.performance(props.campaign);
    limit.value = 10;
    message.value = "";
  } catch (e) {
    report.value = undefined;
    message.value = (e as Error).message || "读取失败";
  } finally {
    loading.value = false;
  }
}
</script>
<style scoped>
.job {
  padding: 10px 0;
  border-block-start: 1px solid var(--el-border-color);
}
.job p {
  margin: 4px 0;
}
.job button {
  margin: 4px;
}
.job-metrics {
  max-height: 50vh;
  overflow: auto;
}
.production-metrics {
  min-width: 0;
  max-width: 100%;
  margin: 12px 0;
  overflow-wrap: anywhere;
}
summary {
  cursor: pointer;
  font-weight: 600;
}
.scroll {
  overflow: auto;
  max-height: 22rem;
}
table {
  white-space: nowrap;
  width: 100%;
  text-align: left;
  border-collapse: collapse;
}
th,
td {
  padding: 8px;
  border-bottom: 1px solid var(--el-border-color);
}
small {
  display: block;
  color: var(--el-text-color-secondary);
}
</style>
