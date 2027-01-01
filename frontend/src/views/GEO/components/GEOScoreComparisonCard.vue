<script setup lang="ts">
import type { GEOOptimizationResult } from "@/api/modules/geo";

defineProps<{
  result: GEOOptimizationResult;
}>();

/**
 * C-G5：`optimized_score` / `improvement` 是后端本地估算的**预测值**，
 * 并非把建议真正应用到内容后重算的结果（后端 `/geo/optimize` 只返回估算，
 * 不写回内容，也没有「应用并重新评分」端点）。
 *
 * 因此本卡**不设 applied 开关**：卡片永远按「预测、未应用」呈现。
 * 曾经有一个 `applied?: boolean` prop，但唯一调用方 `GEOOptimize.vue` 从不传它
 * （只传 `:result`），它是一条不可达的死分支；留着会让「是否标注预测」
 * 无法被用例证伪（布尔 prop 缺省强转 false，断言恒真），反而掩盖缺陷。
 * 若将来后端真支持「应用建议并重新评分」，再引入显式状态并由调用方传入。
 */

const gradeLabel = (score: number) => {
  if (score >= 90) return "A";
  if (score >= 80) return "B";
  if (score >= 70) return "C";
  if (score >= 60) return "D";
  return "F";
};

const gradeClass = (score: number) => {
  if (score >= 90) return "grade-a";
  if (score >= 80) return "grade-b";
  if (score >= 70) return "grade-c";
  if (score >= 60) return "grade-d";
  return "grade-f";
};
</script>

<template>
  <el-card class="score-card" shadow="hover">
    <template #header>
      <div class="card-header">
        <span class="card-title">得分提升</span>
        <!-- C-G5：预测分必须显式标注，不能按已达呈现 -->
        <el-tag
          type="warning"
          size="small"
          effect="plain"
          data-testid="predicted-tag"
        >
          预测、未应用
        </el-tag>
      </div>
    </template>
    <div class="score-comparison">
      <div class="score-before">
        <div class="score-label">当前（实测）</div>
        <div class="score-value">{{ result.original_score }}</div>
        <div class="score-grade" :class="gradeClass(result.original_score)">
          {{ gradeLabel(result.original_score) }}
        </div>
      </div>
      <div class="score-arrow">
        <el-icon><Right /></el-icon>
      </div>
      <div class="score-after">
        <div class="score-label">预测优化后</div>
        <div class="score-value predicted">
          {{ result.optimized_score }}
          <span class="improvement-badge is-predicted">
            预计 +{{ result.improvement }}
          </span>
        </div>
        <div class="score-grade" :class="gradeClass(result.optimized_score)">
          {{ gradeLabel(result.optimized_score) }}
        </div>
      </div>
    </div>
    <!-- C-G5：把「预测」的含义说清楚，避免用户误以为分数已经涨了 -->
    <div class="predicted-note" data-testid="predicted-note">
      右侧分数为按当前建议<strong>估算</strong>的预测值，尚未应用到正文。应用建议并重新评分后才会更新。
    </div>
  </el-card>
</template>

<style scoped>
.score-card .card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.predicted-note {
  margin-top: 12px;
  padding: 8px 12px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-light);
  border-left: 3px solid var(--el-color-warning);
  border-radius: 4px;
}

/* 预测值用虚线/低饱和表达「未达成」，与已应用值区分 */
.score-value.predicted {
  color: var(--el-text-color-secondary);
}

.improvement-badge.is-predicted {
  color: var(--el-color-warning);
  background: var(--el-color-warning-light-9, rgba(230, 162, 60, 0.12));
}
</style>
