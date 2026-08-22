<script setup lang="ts">
import type { GEOOptimizationResult } from "@/api/modules/geo";

defineProps<{
  result: GEOOptimizationResult;
}>();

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
      </div>
    </template>
    <div class="score-comparison">
      <div class="score-before">
        <div class="score-label">优化前</div>
        <div class="score-value">{{ result.original_score }}</div>
        <div class="score-grade" :class="gradeClass(result.original_score)">
          {{ gradeLabel(result.original_score) }}
        </div>
      </div>
      <div class="score-arrow">
        <el-icon><Right /></el-icon>
      </div>
      <div class="score-after">
        <div class="score-label">优化后</div>
        <div class="score-value improvement">
          {{ result.optimized_score }}
          <span class="improvement-badge">+{{ result.improvement }}</span>
        </div>
        <div class="score-grade" :class="gradeClass(result.optimized_score)">
          {{ gradeLabel(result.optimized_score) }}
        </div>
      </div>
    </div>
  </el-card>
</template>
