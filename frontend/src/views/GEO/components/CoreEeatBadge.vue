/** * CORE-EEAT 审计结论展示组件 * * 对应后端
quality_report.core_eeat（契约：architecture-core-eeat-接入方案.md §6.1 / *
backend-core-eeat-实现报告.md §B）。展示门禁 verdict 徽标，不替代原四门 *
overall_passed 徽标；NOT_SCORED 一律不渲染任何数字分数。 */
<template>
  <span class="core-eeat-badge">
    <el-tooltip
      v-if="display"
      :content="tooltip"
      placement="top"
      :show-after="300"
    >
      <el-tag :type="tagType" :effect="effect" size="small" class="badge-tag">
        {{ display }}
      </el-tag>
    </el-tooltip>
    <span v-else class="text-muted">未审计</span>
  </span>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { CoreEeatReport } from "@/api/modules/geo_trusted";

const props = defineProps<{
  coreEeat: CoreEeatReport | null | undefined;
}>();

type TagType = "success" | "warning" | "danger" | "info" | "primary";

/** verdict 徽标文案（方案 §12.3 映射 + 诚实口径） */
const VERDICT_LABELS: Record<string, string> = {
  SHIP: "SHIP · 可送审（仍需人审）",
  FIX: "FIX · 有修复项",
  BLOCK: "BLOCK · 禁止送审",
  UNDECIDED: "未出分 · 需补齐证据或人工检视",
};

/**
 * 展示文本优先级（方案 §12.3）：
 * 1. runtime_error（#3：审计根本没执行）→ 「审计暂不可用」
 * 2. NOT_SCORED（覆盖不全/缺证据）→ 「未评分 / 无门禁结论」
 * 3. 否则按 verdict
 */
const display = computed<string | null>(() => {
  const core = props.coreEeat;
  if (!core) return null;
  if (core.status === "BLOCKED" && core.runtime_error) {
    return "审计暂不可用";
  }
  if (core.score_state === "NOT_SCORED") {
    return "未评分 / 无门禁结论";
  }
  return VERDICT_LABELS[core.verdict] ?? "审计异常";
});

const tagType = computed<TagType>(() => {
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

const effect = computed<"dark" | "light" | "plain">(() => {
  const core = props.coreEeat;
  if (!core) return "plain";
  if (core.verdict === "BLOCK") return "dark";
  return "light";
});

const tooltip = computed<string>(() => {
  const core = props.coreEeat;
  if (!core) return "尚未执行 CORE-EEAT 审计";
  const parts: string[] = [];
  if (core.runtime_error) parts.push(`审计暂不可用：${core.runtime_error}`);
  if (core.verdict === "BLOCK" && core.veto_items_failed.length > 0) {
    parts.push(`否决项：${core.veto_items_failed.join("、")}`);
  }
  if (core.verdict === "FIX" && core.fix_items.length > 0) {
    parts.push(`待修项：${core.fix_items.length} 项（可在审核页查看明细）`);
  }
  if (core.score_state === "NOT_SCORED") {
    parts.push("score_state=NOT_SCORED，无门禁分数结论");
  }
  if (core.verdict === "SHIP") {
    parts.push("SHIP 仅表示可送审，仍需人工审核");
  }
  // 诚实口径：分数仅为质检摘要（验收 B）
  parts.push("分数仅为质检摘要，不保证排名或 AI 引用");
  return parts.join("；");
});
</script>

<style scoped>
.badge-tag {
  cursor: default;
}
.text-muted {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
</style>
