<template>
  <el-card class="marketing-score-card" shadow="hover">
    <template #header>
      <div class="card-header">
        <span class="card-title">营销转化评分</span>
        <el-tag size="small" type="info">转化分 = 人读了会行动</el-tag>
      </div>
    </template>

    <div class="score-area">
      <div class="score-value" :style="{ color: gradeColor }">
        {{ result.score }}
      </div>
      <div class="score-grade" :class="gradeClass(result.score)">
        {{ gradeLabel(result.score) }}
      </div>
    </div>

    <el-progress
      :percentage="clampedScore"
      :color="gradeColor"
      :stroke-width="10"
      class="score-progress"
    />

    <!-- 建议列表 -->
    <div v-if="sortedSuggestions.length" class="suggestions">
      <div class="suggestions-title">
        优化建议（{{ sortedSuggestions.length }} 条）
      </div>
      <el-collapse v-model="expanded" accordion class="suggestions-collapse">
        <el-collapse-item
          v-for="(s, idx) in sortedSuggestions"
          :key="idx"
          :name="String(idx)"
        >
          <template #title>
            <div class="suggestion-title">
              <el-tag :type="priorityType(s.priority)" size="small">
                {{ priorityLabel(s.priority) }}
              </el-tag>
              <span class="suggestion-title-text">{{ s.title }}</span>
            </div>
          </template>
          <div class="suggestion-content">
            <p class="suggestion-desc">{{ s.description }}</p>
            <p v-if="s.impact" class="suggestion-impact">
              <el-icon><TrendCharts /></el-icon>
              影响：{{ s.impact }}
            </p>
            <p v-if="s.example" class="suggestion-example">
              <el-icon><Document /></el-icon>
              <strong>示例：</strong>
              <code>{{ s.example }}</code>
            </p>
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>
    <el-empty v-else description="暂无优化建议" :image-size="60" />
  </el-card>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { TrendCharts, Document } from "@element-plus/icons-vue";
import type {
  ConversionResult,
  ConversionSuggestion,
} from "@/api/modules/marketing";

const props = defineProps<{
  result: ConversionResult;
}>();

const expanded = ref<string[]>([]);

/** 分数按 100 上限裁剪，防止进度条溢出 */
const clampedScore = computed(() =>
  Math.max(0, Math.min(100, props.result.score)),
);

/** 建议按 priority high → low 排序（high/medium/low） */
const sortedSuggestions = computed<ConversionSuggestion[]>(() => {
  const order: Record<string, number> = { high: 0, medium: 1, low: 2 };
  return [...(props.result.suggestions || [])].sort(
    (a, b) => (order[a.priority] ?? 9) - (order[b.priority] ?? 9),
  );
});

/** 转化分等级标签（与 GEO 分段一致：<50 poor / <75 fair / <85 good / >=85 excellent） */
const gradeLabel = (score: number) => {
  if (score >= 85) return "优秀";
  if (score >= 75) return "良好";
  if (score >= 50) return "一般";
  return "较差";
};

/** 复用 GEOScoreComparisonCard 的 gradeClass 配色逻辑 */
const gradeClass = (score: number) => {
  if (score >= 85) return "grade-a";
  if (score >= 75) return "grade-b";
  if (score >= 50) return "grade-c";
  return "grade-f";
};

const gradeColor = computed(() => {
  if (props.result.score >= 85) return "#10b981";
  if (props.result.score >= 75) return "#85ce61";
  if (props.result.score >= 50) return "#f59e0b";
  return "#ef4444";
});

const priorityType = (p: string) => {
  switch (p) {
    case "high":
      return "danger";
    case "medium":
      return "warning";
    default:
      return "info";
  }
};

const priorityLabel = (p: string) => {
  switch (p) {
    case "high":
      return "高";
    case "medium":
      return "中";
    default:
      return "低";
  }
};
</script>

<style lang="scss" scoped>
.marketing-score-card :deep(.el-card__header) {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
  color: #333;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-weight: 600;
}

.score-area {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 12px;
}

.score-value {
  font-size: 48px;
  font-weight: 700;
  line-height: 1.2;
}

.score-grade {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 600;
}

.grade-a {
  background: #10b981;
  color: white;
}

.grade-b {
  background: #85ce61;
  color: white;
}

.grade-c {
  background: #f59e0b;
  color: white;
}

.grade-f {
  background: #ef4444;
  color: white;
}

.score-progress {
  margin-bottom: 16px;
}

.suggestions-title {
  font-weight: 600;
  margin-bottom: 8px;
}

.suggestions-collapse {
  :deep(.el-collapse-item__header) {
    height: auto;
    line-height: 1.5;
    padding: 8px 0;
  }
}

.suggestion-title {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.suggestion-title-text {
  font-weight: 500;
}

.suggestion-content {
  padding: 4px 0;
}

.suggestion-desc {
  margin: 0 0 8px;
  line-height: 1.6;
}

.suggestion-impact {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 4px 0;
  color: var(--el-color-warning);
  font-size: 13px;
}

.suggestion-example {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin: 8px 0 0;
  color: var(--el-text-color-secondary);

  code {
    background: var(--el-fill-color-lighter, #f5f7fa);
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 12px;
  }
}
</style>
