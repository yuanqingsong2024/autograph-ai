<template>
  <div class="ai-result-card" :class="{ 'ai-result-card--failed': isFailed }">
    <!-- 第一行：prompt（两行截断，hover 全文） -->
    <el-tooltip
      :content="row.prompt"
      placement="top"
      :disabled="row.prompt.length <= 40"
    >
      <p class="ai-result-card__prompt">{{ row.prompt }}</p>
    </el-tooltip>

    <!-- 第二行：chips -->
    <div class="ai-result-card__chips">
      <span class="ai-chip ai-chip--topic">{{ row.topic || "General" }}</span>
      <el-tooltip
        v-if="row.branded"
        content="该问题包含品牌名，不计入趋势对比"
        placement="top"
      >
        <span class="ai-chip ai-chip--branded">品牌型</span>
      </el-tooltip>
      <span class="ai-chip ai-chip--engine">{{ engineLabel }}</span>
      <el-tag
        size="small"
        :type="statusType"
        effect="light"
        class="ai-result-card__status-tag"
        data-testid="row-status"
      >
        {{ statusLabel }}
      </el-tag>
      <el-tooltip
        v-if="row.answer_status === 'no_answer'"
        :content="NO_ANSWER_HINT"
        placement="top"
      >
        <span class="ai-chip ai-chip--answer" data-testid="answer-status"
          >无回答</span
        >
      </el-tooltip>
      <span
        v-else-if="row.answer_status === 'answered'"
        class="ai-chip ai-chip--answer"
        data-testid="answer-status"
        >有回答</span
      >
      <span v-if="collectedAtText" class="ai-result-card__time">{{
        collectedAtText
      }}</span>
    </div>

    <!-- 第三行：品牌提及状态 -->
    <div v-if="isFailed" class="ai-result-card__error" data-testid="row-error">
      <span class="ai-result-card__error-code">{{
        row.error || "采样失败"
      }}</span>
      <el-tooltip :content="row.error || '采样失败'" placement="top">
        <el-icon class="ai-result-card__error-icon"><WarningFilled /></el-icon>
      </el-tooltip>
    </div>
    <div v-else class="ai-result-card__brands">
      <template v-for="b in row.brands" :key="b.name">
        <button
          type="button"
          class="ai-result-card__brand"
          :class="`ai-result-card__brand--${brandView(b).tone}`"
          :data-testid="`brand-status-${b.name}`"
          :title="brandView(b).note"
          @click="emit('open-answer', b.first_mention_offset)"
        >
          {{ b.name }} · {{ brandView(b).text }}
        </button>
        <span
          v-if="
            b.cited &&
            row.citation_count > 0 &&
            brandView(b).tone === 'positive'
          "
          class="ai-result-card__cited"
          data-testid="brand-cited"
        >
          · 被引用({{ row.citation_count }})
        </span>
      </template>
      <span v-if="row.brands.length === 0" class="ai-result-card__no-brand"
        >—</span
      >
    </div>

    <!-- 行尾操作 -->
    <div class="ai-result-card__footer">
      <el-button size="small" type="primary" link @click="emit('open-answer')">
        {{ isFailed ? "查看失败原因" : "查看答案" }}
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { WarningFilled } from "@element-plus/icons-vue";
import type {
  BrandMentionRow,
  ObservationRow,
} from "@/api/modules/aiVisibility";
import {
  ENGINE_LABELS,
  NO_ANSWER_HINT,
  RUN_STATUS_LABELS,
  RUN_STATUS_TONES,
  formatShortTime,
} from "@/views/GEO/aiVisibilityConstants";

const props = defineProps<{
  row: ObservationRow;
}>();

const emit = defineEmits<{
  (e: "open-answer", firstMentionOffset?: number | null): void;
}>();

const isFailed = computed(() => props.row.status === "failed");
const engineLabel = computed(
  () => ENGINE_LABELS[props.row.engine] ?? props.row.engine,
);
const statusLabel = computed(
  () => RUN_STATUS_LABELS[props.row.status] ?? props.row.status,
);

const statusType = computed(() => {
  const tone = RUN_STATUS_TONES[props.row.status] ?? "info";
  const map: Record<string, "info" | "success" | "warning" | "danger"> = {
    info: "info",
    primary: "info",
    success: "success",
    warning: "warning",
    danger: "danger",
    grey: "info",
  };
  return map[tone] ?? "info";
});

const collectedAtText = computed(() => formatShortTime(props.row.collected_at));

/**
 * 行级品牌状态（V-07 无来源计数 ⇒ 用 citation_count>0 作为「存在来源」的充分条件：
 * 后端 citation_count = 该行 own 来源数，>0 即来源非空，满足呈现公式 B 条件）。
 * mentioned=true 且来源缺失 → 保守呈现「提及待核实」，不出现绝对化结论。
 */
function brandView(b: BrandMentionRow): {
  text: string;
  tone: "positive" | "pending" | "muted";
  note?: string;
} {
  if (!b.mentioned) {
    return { text: "本期未提及", tone: "muted" };
  }
  if (props.row.citation_count > 0) {
    return {
      text: "被提及",
      tone: "positive",
      note: "命中位置与来源可在答案回看中核对",
    };
  }
  return {
    text: "提及待核实",
    tone: "pending",
    note: "该行暂无从 AI 答案提取的来源，不呈现「已提及」结论；可在答案回看中人工核实",
  };
}
</script>

<style scoped lang="scss">
.ai-result-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  background: var(--surface-card, var(--el-bg-color));
  transition: box-shadow 0.2s ease;

  &:hover {
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
  }

  &--failed {
    border-left: 3px solid var(--el-color-danger);
  }
}

.ai-result-card__prompt {
  margin: 0;
  font-size: 14px;
  line-height: 1.6;
  color: var(--text-primary, var(--el-text-color-primary));
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  word-break: break-all;
}

.ai-result-card__chips {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.ai-chip {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.6;

  &--topic {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
  }

  &--branded {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
    border: 1px dashed var(--el-border-color);
  }

  &--engine {
    background: rgba(102, 126, 234, 0.12);
    color: #667eea;
  }

  &--answer {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-regular);
  }
}

.ai-result-card__status-tag {
  margin-left: 2px;
}

.ai-result-card__time {
  margin-left: auto;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-result-card__brands {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
}

.ai-result-card__brand {
  border: none;
  background: none;
  padding: 0;
  cursor: pointer;
  font-size: 13px;
  line-height: 1.6;

  &--positive {
    color: #667eea;
    font-weight: 500;

    &:hover {
      text-decoration: underline;
    }
  }

  &--pending {
    color: var(--el-text-color-secondary);
    cursor: default;
  }

  &--muted {
    color: var(--el-text-color-disabled);
    cursor: default;
  }
}

.ai-result-card__cited {
  font-size: 13px;
  color: #667eea;
  font-weight: 500;
}

.ai-result-card__no-brand {
  color: var(--el-text-color-disabled);
  font-size: 13px;
}

.ai-result-card__error {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--el-color-danger);
}

.ai-result-card__error-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

.ai-result-card__error-icon {
  cursor: help;
}

.ai-result-card__footer {
  display: flex;
  justify-content: flex-end;
}
</style>
