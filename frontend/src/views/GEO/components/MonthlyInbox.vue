<template>
  <el-card shadow="never" class="inbox">
    <template #header>
      <div class="heading">
        <span>交付与复购 · 项目 #{{ campaignId }}</span>
        <el-button link type="primary" :loading="busy" @click="refresh"
          >刷新</el-button
        >
      </div>
    </template>
    <el-alert
      v-if="failed"
      type="warning"
      title="未能加载项目交付数据，请刷新重试"
      :closable="false"
    />
    <template v-if="stats">
      <div class="stats">
        <div>
          首次交付<strong>{{
            stats.first_delivery_seconds == null
              ? "未交付"
              : stats.first_delivery_seconds + " 秒"
          }}</strong>
        </div>
        <div>
          有效覆盖<strong
            >{{
              stats.coverage == null
                ? "未测量"
                : (stats.coverage * 100).toFixed(1) + "%"
            }}
            <small v-if="stats.expected"
              >{{ stats.valid }}/{{ stats.expected }}</small
            ></strong
          >
        </div>
        <div>
          交付 / 下载 / 采纳<strong
            >{{ stats.reports }} / {{ stats.downloads }} /
            {{ stats.adoptions }}</strong
          >
        </div>
        <div>
          次月净回款<strong>{{
            stats.next_month_cny_minor == null
              ? "待核对"
              : "¥" + (stats.next_month_cny_minor / 100).toFixed(2)
          }}</strong>
        </div>
        <div>
          品牌模型费用<strong>{{
            stats.cost_usd == null ? "待核算" : "$" + stats.cost_usd
          }}</strong>
          <small v-if="stats.unpriced_results"
            >{{ stats.unpriced_results }} 条缺价，已知
            {{ stats.known_cost_usd ? "$" + stats.known_cost_usd : "—" }}</small
          >
        </div>
      </div>
      <p>
        近 28
        天的已结束采样及客户报告事件，按报告去重。首次交付从建项起算；次月按首笔已关联正式回款的下个自然月（UTC）统计，扣除已匹配的累计退款。
      </p>
    </template>
    <div class="heading">站内月报</div>
    <p v-if="!busy && !failed && !issues.length">
      暂无月报。在下方新建按月监测计划，复测成功后自动投递到这里。
    </p>
    <div v-for="row in issues" :key="row.id" class="issue">
      <strong>{{ row.period }}</strong>
      <span
        >计划 #{{ row.schedule_id }} · 采样 #{{ row.run_id }} · 第
        {{ row.attempts }} 次</span
      >
      <span>{{
        row.reason || labels[row.report_status || row.status] || row.status
      }}</span>
      <el-button
        v-if="['sample_failed', 'report_failed'].includes(row.status)"
        :disabled="busy"
        link
        type="primary"
        @click="update(row.id, 'retry')"
        >重试本期</el-button
      >
      <el-button
        v-else-if="
          row.status === 'delivered' &&
          ['expired', 'failed'].includes(row.report_status || '')
        "
        link
        type="primary"
        :disabled="busy"
        @click="update(row.id, 'renew')"
        >重建下载</el-button
      >
      <el-button
        v-else-if="row.report_status === 'succeeded' && row.report_id"
        link
        type="primary"
        @click="
          emit('download', {
            id: row.report_id,
            format: 'html',
            status: 'succeeded',
            created_at: '',
          })
        "
        >下载月报</el-button
      >
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import {
  geoTrustedApi,
  type MonthlyIssue,
  type Outcomes,
  type ReportDetail,
} from "@/api/modules/geo_trusted";

const props = defineProps<{ campaignId: number }>();
const emit = defineEmits<{ download: [report: ReportDetail] }>();
const issues = ref<MonthlyIssue[]>([]);
const stats = ref<Outcomes | null>();
const busy = ref(false);
const failed = ref(false);
const labels: Record<string, string> = {
  sampling: "复测中",
  rendering: "生成中",
  queued: "排队中",
  running: "生成中",
  expired: "下载已过期",
  revoked: "已撤销",
  succeeded: "已投递",
  failed: "生成失败",
};

let revision = 0;
async function refresh() {
  const current = ++revision;
  busy.value = true;
  try {
    const [rows, data] = await Promise.all([
      geoTrustedApi.listMonthly(props.campaignId),
      geoTrustedApi.outcomes(props.campaignId),
    ]);
    if (current !== revision) return;
    issues.value = rows;
    stats.value = data;
    failed.value = false;
  } catch {
    if (current === revision) failed.value = true;
  } finally {
    if (current === revision) busy.value = false;
  }
}

async function update(id: number, action: "renew" | "retry") {
  if (busy.value) return;
  busy.value = true;
  try {
    await geoTrustedApi.updateMonthly(props.campaignId, id, action);
    ElMessage.success("任务已提交，稍后刷新查看结果");
  } catch {
    ElMessage.warning("未能提交，请核对最新状态");
  } finally {
    await refresh();
  }
}
onMounted(refresh);
defineExpose({ refresh });
</script>

<style scoped>
.inbox {
  margin-bottom: 16px;
}
.heading,
.issue {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}
.heading {
  justify-content: space-between;
  font-weight: 600;
}
.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
  gap: 16px;
}
.stats strong {
  display: block;
  font-size: 18px;
  margin: 6px 0;
}
p,
small,
.issue {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.issue {
  border-top: 1px solid var(--el-border-color-light);
  padding-top: 10px;
  margin-top: 10px;
}
</style>
