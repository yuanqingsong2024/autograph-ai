<template>
  <details class="knowledge-coverage" @toggle="toggle">
    <summary>知识质量与来源覆盖</summary>
    <button :disabled="loading" @click="load">刷新覆盖统计</button>
    <span role="status">{{ message }}</span>
    <div>
      <button :disabled="checking || saving" @click="check">
        核对知识冲突
      </button>
      <span role="status">{{ checkStatus }}</span>
      <template v-if="results">
        <p>
          已查
          {{ results.scanned }}
          条最近批准且在有效期内的知识，未审草稿不消除冲突。仅比较同主体、同属性与单位的单一数值或相反功能表述，不替代人工核验。{{
            results.truncated
              ? "已截断：最多检查最近 1000 条，展示 50 组。"
              : ""
          }}
        </p>
        <p v-if="!results.items.length">本次未发现可匹配的冲突线索。</p>
        <ul v-else>
          <li v-for="(issue, i) in results.items" :key="i">
            <b>{{ issue.subject }} · {{ issue.attribute }}</b>
            <div v-for="r in [issue.left, issue.right]" :key="r.entry">
              #{{ r.entry }} {{ r.title }} · 修订 #{{ r.revision }}：{{
                r.value
              }}
              <button
                :disabled="saving"
                @click="
                  inspect(i, r, r === issue.left ? issue.right : issue.left)
                "
              >
                {{
                  r.review === "draft"
                    ? "查看草稿"
                    : r.review === "pending_review"
                      ? "复核修订"
                      : "核实并修正"
                }}
              </button>
              <div
                v-if="
                  editing &&
                  editing.index === i &&
                  editing.pin.revision === r.revision
                "
                class="correction"
              >
                <p>现行原文：{{ editing.original }}</p>
                <p>
                  原文来源编号：{{
                    editing.sources.join("、") || "缺少来源"
                  }}。请先核对来源，需更换依据时请到品牌知识新建修订。
                </p>
                <template
                  v-if="r.review === 'draft' || r.review === 'pending_review'"
                >
                  <p>新修订 #{{ r.latest }}：{{ editing.proposed }}</p>
                  <p>
                    新修订来源编号：{{
                      editing.revision_sources.join("、") ||
                      "缺少来源，请退回补充"
                    }}
                  </p>
                  <button
                    v-if="r.review === 'draft'"
                    :disabled="saving"
                    @click="save('submit')"
                  >
                    提交复核
                  </button>
                  <template v-else>
                    <label
                      >复核依据<input v-model.trim="reason" maxlength="500"
                    /></label>
                    <button
                      :disabled="
                        saving || !reason || !editing.revision_sources.length
                      "
                      @click="save('approve')"
                    >
                      确认依据并批准
                    </button>
                    <button
                      :disabled="saving || !reason"
                      @click="save('reject')"
                    >
                      退回
                    </button>
                  </template>
                </template>
                <template v-else>
                  <label
                    >修正全文<textarea
                      v-model.trim="draft"
                      rows="4"
                      maxlength="10000"
                    />
                  </label>
                  <button
                    :disabled="
                      saving ||
                      !editing.sources.length ||
                      !draft ||
                      draft === editing.original
                    "
                    @click="save('draft')"
                  >
                    沿用来源与有效期，存为草稿
                  </button>
                </template>
                <button :disabled="saving" @click="editing = undefined">
                  关闭
                </button>
              </div>
            </div>
          </li>
        </ul>
      </template>
    </div>
    <template v-if="report">
      <p>
        本项目最新修订 · 就绪 {{ report.totals.ready }}/{{
          report.totals.total
        }}
        条 · 来源覆盖
        {{
          report.source_percent === null
            ? "暂无适用条目"
            : report.source_percent + "%"
        }}
      </p>
      <p>
        就绪指最新修订已批准、在有效期内且有来源。禁用表述不要求来源，不计入覆盖率。重复按内容相同的条目数计；到期按最近批准版计。
      </p>
      <div class="counts" role="group" aria-label="知识待办">
        <button
          v-for="flag in flags"
          :key="flag.key"
          :disabled="!report.totals[flag.key]"
          @click="$emit('filter', flag.key)"
        >
          {{ flag.label }} {{ report.totals[flag.key] }}
        </button>
      </div>
      <ul>
        <li v-for="r in report.items" :key="r.kind">
          {{ kinds[r.kind] || r.kind }} · 就绪 {{ r.ready }}/{{ r.total }} ·
          缺来源 {{ r.missing }} · 重复 {{ r.duplicate }} · 已过期
          {{ r.expired }}
        </li>
      </ul>
    </template>
  </details>
</template>
<script setup lang="ts">
import { ref, watch } from "vue";
import {
  delivery,
  type CoverageReport,
  type Conflicts,
  type ClaimRef,
  type Correction,
} from "@/api/modules/geo_delivery";
import { geoTrustedApi } from "@/api/modules/geo_trusted";
const props = defineProps<{
  campaign: number;
  kinds: Record<string, string>;
}>();
defineEmits<{ filter: [key: string] }>();
const flags = [
  { key: "missing", label: "缺来源" },
  { key: "duplicate", label: "重复" },
  { key: "expired", label: "过期" },
  { key: "soon", label: "将到期" },
] as const;
const loading = ref(false),
  message = ref(""),
  report = ref<CoverageReport>();
const results = ref<Conflicts>(),
  checking = ref(false),
  checkStatus = ref("");
let generation = 0;
const editing = ref<{
  index: number;
  pin: Correction;
  original: string;
  proposed: string | null;
  revision_sources: number[];
  sources: number[];
}>();
const draft = ref(""),
  reason = ref(""),
  saving = ref(false);
async function inspect(index: number, r: ClaimRef, other: ClaimRef) {
  if (saving.value) return;
  const key = generation;
  const pin = { revision: r.revision, other: other.revision, latest: r.latest };
  saving.value = true;
  editing.value = undefined;
  try {
    const detail = await delivery.inspectConflict(props.campaign, pin);
    if (key !== generation) return;
    editing.value = { ...detail, index, pin };
    draft.value = detail.original;
    reason.value = "";
    checkStatus.value = "";
  } catch {
    if (key === generation)
      checkStatus.value = "读取失败，知识可能已变化，请重新核对";
  } finally {
    if (key === generation) saving.value = false;
  }
}
async function save(action: "draft" | "submit" | "approve" | "reject") {
  if (saving.value || !editing.value) return;
  const key = generation;
  const { pin } = editing.value;
  saving.value = true;
  try {
    if (action === "draft")
      await delivery.correctConflict(props.campaign, pin, draft.value);
    else if (action === "submit")
      await geoTrustedApi.submitRevision(pin.latest);
    else await geoTrustedApi.reviewRevision(pin.latest, action, reason.value);
    if (key !== generation) return;
    await Promise.all([check(), load()]);
    if (key === generation && results.value)
      checkStatus.value =
        {
          draft: "已存草稿，请查看并提交复核",
          submit: "已提交，请复核修订",
          approve: "已批准，请重新创建知识快照",
          reject: "已退回，可重新修正",
        }[action] +
        "。复查仍有 " +
        results.value.items.length +
        " 组线索";
  } catch {
    if (key === generation)
      checkStatus.value = "操作失败，请核对版本、来源或审核权限后重试";
  } finally {
    if (key === generation) saving.value = false;
  }
}
watch(
  () => props.campaign,
  () => {
    generation++;
    editing.value = undefined;
    draft.value = reason.value = "";
    saving.value = false;
    results.value = undefined;
    report.value = undefined;
    loading.value = checking.value = false;
    checkStatus.value = message.value = "";
  },
);
async function check() {
  if (checking.value) return;
  const key = generation;
  editing.value = undefined;
  checking.value = true;
  results.value = undefined;
  checkStatus.value = "核对中…";
  try {
    const data = await delivery.conflicts(props.campaign);
    if (key !== generation) return;
    results.value = data;
    checkStatus.value = "发现 " + data.items.length + " 组线索";
  } catch {
    if (key === generation) checkStatus.value = "核对失败，请重试";
  } finally {
    if (key === generation) checking.value = false;
  }
}
function toggle(event: Event) {
  if ((event.target as HTMLDetailsElement).open && !report.value) void load();
}
async function load() {
  if (loading.value) return;
  const key = generation;
  loading.value = true;
  message.value = "汇总中…";
  try {
    const data = await delivery.coverage(props.campaign);
    if (key !== generation) return;
    report.value = data;
    message.value = "";
  } catch (e) {
    if (key !== generation) return;
    report.value = undefined;
    message.value = (e as Error).message || "读取失败，请重试";
  } finally {
    if (key === generation) loading.value = false;
  }
}
</script>
<style scoped>
.correction {
  border-left: 3px solid var(--el-color-primary);
  padding: 8px 12px;
  overflow-wrap: anywhere;
}
textarea {
  display: block;
  width: 100%;
  box-sizing: border-box;
  font: inherit;
}
button {
  margin: 4px;
}
summary {
  font-weight: 600;
  cursor: pointer;
  margin-block: 8px;
}
.counts {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
li {
  line-height: 1.8;
}
</style>
