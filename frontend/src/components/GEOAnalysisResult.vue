<template>
  <div class="geo-analysis-result">
    <!-- 总览卡片 -->
    <div v-if="result" class="geo-overview">
      <!-- 评分卡片 -->
      <div class="geo-score-card" :class="getScoreClass(result.score)">
        <div class="score-header">
          <h3 class="score-title">GEO 评分</h3>
          <el-tag :type="getGradeType(result.grade)" size="large">
            {{ result.grade }}
          </el-tag>
        </div>
        <div class="score-visual">
          <el-progress
            type="dashboard"
            :percentage="result.score"
            :color="getScoreColor(result.score)"
            :width="160"
            :stroke-width="10"
          >
            <template #default>
              <div class="score-value">
                <span class="number">{{ result.score }}</span>
                <span class="label">分</span>
              </div>
            </template>
          </el-progress>
        </div>
      </div>

      <!-- 分项评分 -->
      <div class="geo-scores">
        <!-- 实体识别 -->
        <el-card class="score-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Connection /></el-icon>
              <span>实体识别</span>
            </div>
          </template>
          <div class="score-content">
            <el-progress
              :percentage="result.entity_score?.score || 0"
              :color="getScoreColor(result.entity_score?.score)"
            />
            <div class="score-detail">
              <span
                >识别实体: {{ result.entity_score?.entity_count || 0 }} 个</span
              >
            </div>
            <div
              v-if="result.entity_score?.entities?.length"
              class="entity-list"
            >
              <el-tag
                v-for="(entity, i) in result.entity_score.entities.slice(0, 5)"
                :key="i"
                size="small"
                effect="plain"
              >
                {{ entity.name }} ({{ entity.type }})
              </el-tag>
            </div>
          </div>
        </el-card>

        <!-- 引用友好度 -->
        <el-card class="score-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Link /></el-icon>
              <span>引用友好度</span>
            </div>
          </template>
          <div class="score-content">
            <el-progress
              :percentage="result.citation_score?.score || 0"
              :color="getScoreColor(result.citation_score?.score)"
            />
            <div class="citation-tips">
              <div
                v-for="(tip, i) in result.citation_score?.suggestions?.slice(
                  0,
                  3,
                )"
                :key="i"
                class="tip-item"
              >
                <el-icon><InfoFilled /></el-icon>
                {{ tip }}
              </div>
            </div>
          </div>
        </el-card>

        <!-- 结构评分 -->
        <el-card class="score-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><Document /></el-icon>
              <span>内容结构</span>
            </div>
          </template>
          <div class="score-content">
            <el-progress
              :percentage="result.structure_score?.score || 0"
              :color="getScoreColor(result.structure_score?.score)"
            />
            <div class="structure-items">
              <div class="structure-item">
                <span>标题结构</span>
                <span>{{ result.structure_score?.heading_score || 0 }}%</span>
              </div>
              <div class="structure-item">
                <span>列表使用</span>
                <span>{{ result.structure_score?.list_score || 0 }}%</span>
              </div>
              <div class="structure-item">
                <span>段落组织</span>
                <span>{{ result.structure_score?.paragraph_score || 0 }}%</span>
              </div>
            </div>
          </div>
        </el-card>

        <!-- E-E-A-T 评分 -->
        <el-card class="score-card eeat-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><User /></el-icon>
              <span>E-E-A-T 评分</span>
            </div>
          </template>
          <div class="eeat-content">
            <div class="eeat-item">
              <span class="eeat-label">Experience 经验</span>
              <el-progress
                :percentage="result.eeat_score?.experience || 0"
                :show-text="false"
              />
              <span class="eeat-value"
                >{{ result.eeat_score?.experience || 0 }}%</span
              >
            </div>
            <div class="eeat-item">
              <span class="eeat-label">Expertise 专业</span>
              <el-progress
                :percentage="result.eeat_score?.expertise || 0"
                :show-text="false"
              />
              <span class="eeat-value"
                >{{ result.eeat_score?.expertise || 0 }}%</span
              >
            </div>
            <div class="eeat-item">
              <span class="eeat-label">Authoritativeness 权威</span>
              <el-progress
                :percentage="result.eeat_score?.authoritativeness || 0"
                :show-text="false"
              />
              <span class="eeat-value"
                >{{ result.eeat_score?.authoritativeness || 0 }}%</span
              >
            </div>
            <div class="eeat-item">
              <span class="eeat-label">Trustworthiness 可信</span>
              <el-progress
                :percentage="result.eeat_score?.trustworthiness || 0"
                :show-text="false"
              />
              <span class="eeat-value"
                >{{ result.eeat_score?.trustworthiness || 0 }}%</span
              >
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  Connection,
  Link,
  Document,
  User,
  InfoFilled,
} from "@element-plus/icons-vue";

interface GEOEntity {
  name: string;
  type: string;
  mentions: number;
}

interface GEOResult {
  score: number;
  grade: string;
  entity_score?: {
    score: number;
    entity_count: number;
    entities: GEOEntity[];
  };
  citation_score?: {
    score: number;
    suggestions: string[];
  };
  structure_score?: {
    score: number;
    heading_score: number;
    list_score: number;
    paragraph_score: number;
  };
  eeat_score?: {
    experience: number;
    expertise: number;
    authoritativeness: number;
    trustworthiness: number;
  };
}

defineProps<{
  result: GEOResult | null;
}>();

function getScoreClass(score: number): string {
  if (score >= 80) return "score-excellent";
  if (score >= 60) return "score-good";
  if (score >= 40) return "score-medium";
  return "score-poor";
}

function getScoreColor(score: number | undefined): string {
  if (!score) return "#909399";
  if (score >= 80) return "#10b981";
  if (score >= 60) return "#f59e0b";
  if (score >= 40) return "#ef4444";
  return "#909399";
}

function getGradeType(grade: string): string {
  const types: Record<string, string> = {
    "A+": "success",
    A: "success",
    B: "primary",
    C: "warning",
    D: "danger",
    F: "danger",
  };
  return types[grade] || "info";
}
</script>

<style scoped lang="scss">
.geo-analysis-result {
  width: 100%;
}

.geo-overview {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 评分卡片 */
.geo-score-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px;
  background: var(--el-fill-color-light);
  border-radius: 16px;
  border: 2px solid;

  &.score-excellent {
    border-color: #10b981;
  }
  &.score-good {
    border-color: #f59e0b;
  }
  &.score-medium {
    border-color: #ef4444;
  }
  &.score-poor {
    border-color: #909399;
  }
}

.score-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.score-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.score-value {
  display: flex;
  flex-direction: column;
  align-items: center;

  .number {
    font-size: 48px;
    font-weight: 700;
    line-height: 1;
  }

  .label {
    font-size: 14px;
    color: var(--el-text-color-secondary);
  }
}

/* 分项评分 */
.geo-scores {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.score-card {
  border-radius: 12px;

  :deep(.el-card__header) {
    padding: 12px 16px;
  }
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;

  .el-icon {
    font-size: 18px;
    color: var(--el-color-primary);
  }
}

.score-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.score-detail {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.entity-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.citation-tips {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.tip-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--el-text-color-regular);

  .el-icon {
    color: var(--el-color-primary);
  }
}

.structure-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.structure-item {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

/* E-E-A-T 评分 */
.eeat-card {
  grid-column: span 2;
}

.eeat-content {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.eeat-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  text-align: center;
}

.eeat-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.eeat-value {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

/* 响应式 */
@media (max-width: 1200px) {
  .geo-scores {
    grid-template-columns: 1fr;
  }

  .eeat-card {
    grid-column: span 1;
  }

  .eeat-content {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
