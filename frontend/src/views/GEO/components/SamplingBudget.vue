<template>
  <section class="costs" aria-label="品牌采样预算">
    <header>
      <strong
        >采样预算 <small v-if="data">{{ data.period }} · UTC</small></strong
      >
      <span v-if="data" class="amount">
        {{ money(data.budget.committed_usd) }} 已占用 /
        {{
          data.budget.month_usd == null
            ? "未设上限"
            : money(data.budget.month_usd)
        }}
      </span>
      <button :disabled="busy" @click="load()">刷新</button>
      <button
        v-if="data"
        :disabled="busy"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      >
        {{ expanded ? "收起" : "成本与设置" }}
      </button>
    </header>
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-if="data">
      <p v-if="data.budget.warning" class="warning" role="status">
        {{
          data.budget.overrun
            ? "单次实际费用超过预留，本月已停止新采样，请核对供应商账单。"
            : data.budget.blocked
              ? "剩余预算不足，已停止新采样。调整预算后请重试失败任务。"
              : "月度预算已使用至少 80%，请留意复测频次。"
        }}
      </p>
      <div v-if="expanded">
        <p>
          本月 {{ data.total.runs }} 轮（复测 {{ data.total.retests }}），
          {{ data.total.requests }} 次请求，供应商重试
          {{ data.total.retries }} 次， 任务重试
          {{ data.total.worker_retries }} 次，失败 {{ data.total.failed }} 次，
          已拦截 {{ data.total.blocked_calls }} 次。
        </p>
        <div v-if="data.engines.length" class="table">
          <table>
            <thead>
              <tr>
                <th>实际引擎</th>
                <th>请求</th>
                <th>有效题次</th>
                <th>失败</th>
                <th>已知成本</th>
                <th>每有效题次</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in data.engines" :key="row.name">
                <th>{{ row.name }}</th>
                <td>{{ row.requests }}</td>
                <td>{{ row.valid }}</td>
                <td>{{ row.failed }}</td>
                <td>{{ money(row.known_usd) }}</td>
                <td>{{ money(row.per_valid_usd) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-if="data.total.unpriced">
          {{ data.total.unpriced }} 次费用未确认，不估算总价。
        </p>
        <form @submit.prevent="save">
          <label
            >月上限（美元）<input
              v-model="cap"
              type="number"
              min="0"
              max="1000000"
              step="0.000000001"
              required
          /></label>
          <label
            >单题预留（美元）<input
              v-model="unit"
              type="number"
              min="0.000000001"
              max="1000000"
              step="0.000000001"
              required
          /></label>
          <button class="save" type="submit" :disabled="busy">保存预算</button>
        </form>
        <p>
          按品牌每月自动重置，填 0
          暂停。单题预留应覆盖一次调用及内部重试的最高费用。
          每次调用前检查，缺价保留占用。无法限制供应商已经受理的费用。
        </p>
      </div>
    </template>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { geoTrustedApi, type SamplingCosts } from "@/api/modules/geo_trusted";

const props = defineProps<{ campaignId: number }>();
const data = ref<SamplingCosts>();
const expanded = ref(false);
const busy = ref(false);
const error = ref("");
const cap = ref("");
const unit = ref("");
const money = (v: string | null) => (v == null ? "—" : "$" + v);

async function load(saveChanges = false) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  try {
    const id = props.campaignId;
    const result = saveChanges
      ? await geoTrustedApi.setBudget(id, String(cap.value), String(unit.value))
      : await geoTrustedApi.samplingCosts(id);
    if (!result || result.campaign_id !== props.campaignId) throw new Error();
    data.value = result;
    cap.value = result.budget.month_usd ?? "";
    unit.value = result.budget.unit_usd ?? "";
    if (saveChanges) expanded.value = false;
  } catch {
    error.value = saveChanges
      ? "未能保存预算，请检查金额或刷新重试。"
      : "预算加载失败，请刷新重试。";
  } finally {
    busy.value = false;
  }
}

function save() {
  return load(true);
}
onMounted(() => load());
</script>

<style scoped>
.costs {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: 12px;
  padding: 16px 20px;
  margin-bottom: 16px;
}
header,
form {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
header strong {
  margin-right: auto;
}
small,
p,
.amount {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  font-weight: 400;
  line-height: 1.6;
}
button {
  cursor: pointer;
  color: var(--el-color-primary);
  background: transparent;
  border: none;
  padding: 4px;
}
button:disabled {
  opacity: 0.5;
  cursor: default;
}
.warning,
[role="alert"] {
  color: var(--el-color-warning-dark-2);
  background: var(--el-color-warning-light-9);
  padding: 8px 12px;
}
.table {
  overflow-x: auto;
}
table {
  font-size: 13px;
  border-collapse: collapse;
  width: 100%;
  white-space: nowrap;
}
th,
td {
  text-align: left;
  padding: 9px;
  border-bottom: 1px solid var(--el-border-color-light);
}
form {
  margin-top: 16px;
  align-items: end;
}
label {
  font-size: 13px;
}
input {
  display: block;
  margin-top: 6px;
  color: inherit;
  background: inherit;
  border: 1px solid var(--el-border-color);
  padding: 8px;
  border-radius: 6px;
}
.save {
  background: var(--el-color-primary);
  color: white;
  padding: 8px 14px;
  border-radius: 6px;
}
</style>
