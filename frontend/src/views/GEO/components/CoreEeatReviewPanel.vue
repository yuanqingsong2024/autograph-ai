/** * CORE-EEAT 审核结论面板（审核对话框内嵌） * *
展示门禁结论、修复项清单（FIX）、证据缺口（UNDECIDED）、未评分提示（NOT_SCORED），
* 以及「不保证排名或 AI
引用」的诚实文案。仅供人审参考，不执行任何自动批准/发布。 */
<template>
  <div v-if="coreEeat" class="core-eeat-panel" data-testid="core-eeat-panel">
    <div class="panel-header">
      <span class="panel-title">CORE-EEAT 审计结论</span>
      <el-tag :type="verdictTag" size="small" effect="light">
        {{ verdictText }}
      </el-tag>
    </div>

    <!-- 审计暂不可用（#3） -->
    <el-alert
      v-if="coreEeat.status === 'BLOCKED' && coreEeat.runtime_error"
      class="panel-alert"
      type="info"
      :closable="false"
      :title="`CORE-EEAT 审计暂不可用：${coreEeat.runtime_error}`"
    />

    <!-- 未评分/无门禁结论 -->
    <el-alert
      v-else-if="coreEeat.score_state === 'NOT_SCORED'"
      class="panel-alert"
      type="warning"
      :closable="false"
      title="未评分 / 无门禁结论"
      :description="notScoredHint"
    />

    <!-- 否决项（BLOCK） -->
    <div v-if="coreEeat.veto_items_failed.length > 0" class="panel-section">
      <div class="section-label">否决项（禁止送审）</div>
      <ul class="item-list">
        <li
          v-for="veto in coreEeat.veto_items_failed"
          :key="veto"
          class="item-row danger"
        >
          {{ veto }}
        </li>
      </ul>
    </div>

    <!-- 修复项清单（FIX，含一票否决封顶提示） -->
    <div v-if="coreEeat.fix_items.length > 0" class="panel-section">
      <div class="section-label">
        修复项（{{ coreEeat.fix_items.length }}）
        <span v-if="coreEeat.cap_applied" class="cap-hint"
          >一票否决已封顶 final ≤ 59</span
        >
      </div>
      <ul class="item-list">
        <li v-for="fix in coreEeat.fix_items" :key="fix.id" class="item-row">
          <span :class="fix.state === 'fail' ? 'state-fail' : 'state-partial'">
            {{ fix.state === "fail" ? "未通过" : "部分通过" }}
          </span>
          <span class="item-id mono">{{ fix.id }}</span>
          <span class="item-reason">{{ fix.reason || "—" }}</span>
          <span v-if="fix.source" class="item-source mono">{{
            fix.source
          }}</span>
        </li>
      </ul>
    </div>

    <!-- 证据缺口（UNDECIDED） -->
    <div v-if="(coreEeat.gaps ?? []).length > 0" class="panel-section">
      <div class="section-label">证据缺口（需补齐证据或人工检视）</div>
      <ul class="item-list">
        <li v-for="gap in coreEeat.gaps" :key="gap.id" class="item-row">
          <span class="item-id mono">{{ gap.id }}</span>
          <span class="item-reason">{{ gap.reason || "—" }}</span>
        </li>
      </ul>
    </div>

    <!-- UNDECIDED 非 gaps 时的兜底提示 -->
    <div
      v-if="coreEeat.verdict === 'UNDECIDED' && !coreEeat.runtime_error"
      class="panel-section"
    >
      <el-alert
        class="panel-alert"
        type="warning"
        :closable="false"
        title="证据不充分，无法出分"
        description="请补齐可核验证据后重新执行 CORE-EEAT 审计；本结论不视为 SHIP，也不能作为放行依据。"
      />
    </div>

    <!-- SHIP 人工审核提示 -->
    <div v-if="coreEeat.verdict === 'SHIP'" class="panel-section">
      <el-alert
        class="panel-alert"
        type="success"
        :closable="false"
        title="SHIP · 可送审"
        description="仍须人工审核确认后方可批准发布；本审计结论不会自动批准或自动发布。"
      />
    </div>

    <!-- 高风险领域：仅审证据与表述 -->
    <div v-if="isHighRisk" class="panel-section">
      <el-alert
        class="panel-alert"
        type="warning"
        :closable="false"
        title="高风险领域内容"
        description="本审计仅核对证据与表述，不构成医学/法律/财务等专业意见；本结论不代表任何专业审阅背书。"
      />
    </div>

    <!-- 诚实口径 -->
    <div class="panel-footer">
      分数仅为质检摘要，不保证排名或 AI
      引用；本审计不构成对搜索结果、引用或流量的任何承诺。
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { CoreEeatReport } from "@/api/modules/geo_trusted";

const props = defineProps<{
  coreEeat: CoreEeatReport | null | undefined;
}>();

/** 高风险（YMYL）内容类型关键词：医疗/法律/金融等，命中时仅审证据与表述 */
const HIGH_RISK_PATTERNS = [
  "medical",
  "health",
  "legal",
  "law",
  "finance",
  "financial",
  "insurance",
  "investment",
  "medical_advice",
  "healthcare",
];

const VERDICT_TEXTS: Record<string, string> = {
  SHIP: "SHIP",
  FIX: "FIX",
  BLOCK: "BLOCK",
  UNDECIDED: "UNDECIDED",
};

const verdictText = computed<string>(() => {
  const core = props.coreEeat;
  if (!core) return "—";
  if (core.status === "BLOCKED" && core.runtime_error) return "不可用";
  if (core.score_state === "NOT_SCORED") return "未出分";
  return VERDICT_TEXTS[core.verdict] ?? "未知";
});

const verdictTag = computed<"success" | "warning" | "danger" | "info">(() => {
  const core = props.coreEeat;
  if (!core) return "info";
  if (core.status === "BLOCKED" && core.runtime_error) return "info";
  if (core.score_state === "NOT_SCORED") return "info";
  switch (core.verdict) {
    case "BLOCK":
      return "danger";
    case "FIX":
      return "warning";
    case "SHIP":
      return "success";
    default:
      return "info";
  }
});

const notScoredHint = computed<string>(() => {
  const core = props.coreEeat;
  if (!core) return "未产生任何评分结论";
  if ((core.gaps ?? []).length > 0) {
    return "存在证据缺口（见下），未产生任何评分结论";
  }
  return "适用项证据覆盖不完整，未产生任何评分结论";
});

const isHighRisk = computed<boolean>(() => {
  const ct = props.coreEeat?.content_type ?? "";
  const lower = ct.toLowerCase();
  return HIGH_RISK_PATTERNS.some((p) => lower.includes(p));
});
</script>

<style scoped>
.core-eeat-panel {
  border: 1px solid var(--el-border-color-light);
  border-radius: 6px;
  padding: 10px 12px;
  margin-top: 12px;
  background: var(--el-bg-color-page, #fafafa);
}
.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.panel-title {
  font-weight: 600;
  font-size: 13px;
}
.panel-section {
  margin-top: 10px;
}
.section-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-bottom: 4px;
}
.cap-hint {
  font-weight: 400;
  color: var(--el-color-warning);
  margin-left: 6px;
}
.item-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.item-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 12px;
  line-height: 1.7;
  padding: 2px 0;
}
.item-row .state-fail {
  color: var(--el-color-danger);
  flex-shrink: 0;
}
.item-row .state-partial {
  color: var(--el-color-warning);
  flex-shrink: 0;
}
.item-row.danger {
  color: var(--el-color-danger);
  font-weight: 600;
}
.item-id {
  flex-shrink: 0;
  font-weight: 600;
}
.item-reason {
  color: var(--el-text-color-regular);
  flex: 1;
}
.item-source {
  color: var(--el-text-color-secondary);
  font-size: 11px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 140px;
}
.panel-alert {
  margin-top: 6px;
}
.panel-footer {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px dashed var(--el-border-color-light);
  font-size: 11px;
  color: var(--el-text-color-secondary);
}
.mono {
  font-family: monospace;
}
</style>
