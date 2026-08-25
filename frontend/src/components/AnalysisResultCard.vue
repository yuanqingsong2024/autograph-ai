<template>
  <div class="analysis-layout">
    <!-- 分析结果总览 -->
    <div v-if="result" class="result-overview">
      <!-- 总分卡片 -->
      <div class="score-card" :class="getScoreClass(result.overall_score)">
        <div class="score-visual">
          <el-progress
            type="circle"
            :percentage="result.overall_score"
            :color="getScoreColor(result.overall_score)"
            :width="140"
            :stroke-width="12"
          >
            <template #default>
              <div class="score-content">
                <span class="score-number">{{ result.overall_score }}</span>
                <span class="score-label">分</span>
              </div>
            </template>
          </el-progress>
        </div>
        <div class="score-info">
          <h3 class="grade">{{ result.overall_grade }}</h3>
          <p class="summary">{{ result.summary }}</p>
        </div>
      </div>

      <!-- 快速统计 -->
      <div class="quick-stats">
        <div class="stat-item">
          <span class="stat-value">{{ result.keyword_count || 0 }}</span>
          <span class="stat-label">关键词</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ result.readability_score || 0 }}</span>
          <span class="stat-label">可读性</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ result.sentiment_score || 0 }}</span>
          <span class="stat-label">情感倾向</span>
        </div>
      </div>
    </div>

    <!-- 结果网格 -->
    <div v-if="result" class="result-grid">
      <!-- 关键词分析 -->
      <el-card class="result-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon class="header-icon"><Key /></el-icon>
            <span>关键词分析</span>
          </div>
        </template>
        <div class="keyword-analysis">
          <div v-if="result.keywords?.length" class="keyword-cloud">
            <el-tag
              v-for="(kw, index) in result.keywords"
              :key="index"
              size="large"
              :type="getKeywordType(index)"
              class="keyword-tag"
            >
              {{ kw.word }} ({{ kw.count }})
            </el-tag>
          </div>
          <el-empty v-else description="暂无关键词数据" :image-size="60" />
        </div>
      </el-card>

      <!-- 可读性分析 -->
      <el-card class="result-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon class="header-icon"><Document /></el-icon>
            <span>可读性分析</span>
          </div>
        </template>
        <div class="readability-analysis">
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="句子数量">
              {{ result.readability?.sentence_count || 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="平均句长">
              {{ result.readability?.avg_sentence_length || 0 }} 字
            </el-descriptions-item>
            <el-descriptions-item label="段落数量">
              {{ result.readability?.paragraph_count || 0 }}
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-card>

      <!-- 情感分析 -->
      <el-card class="result-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon class="header-icon"><ChatDotRound /></el-icon>
            <span>情感分析</span>
          </div>
        </template>
        <div class="sentiment-analysis">
          <div class="sentiment-score">
            <el-progress
              :percentage="Math.abs(result.sentiment_score || 0)"
              :color="getSentimentColor(result.sentiment_score)"
              :show-text="false"
            />
            <span class="sentiment-label">
              {{ getSentimentLabel(result.sentiment_score) }}
            </span>
          </div>
        </div>
      </el-card>

      <!-- 优化建议 -->
      <el-card class="result-card suggestions-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon class="header-icon"><MagicStick /></el-icon>
            <span>优化建议</span>
            <el-tag size="small" type="info">{{ result.suggestions?.length || 0 }} 条</el-tag>
          </div>
        </template>
        <div class="suggestions-list">
          <div
            v-for="(suggestion, index) in result.suggestions"
            :key="index"
            class="suggestion-item"
          >
            <div class="suggestion-number">{{ index + 1 }}</div>
            <div class="suggestion-content">
              <span class="suggestion-text">{{ suggestion }}</span>
            </div>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Key, Document, ChatDotRound, MagicStick } from '@element-plus/icons-vue'

interface AnalysisResult {
  overall_score: number
  overall_grade: string
  summary: string
  keyword_count?: number
  readability_score?: number
  sentiment_score?: number
  keywords?: { word: string; count: number }[]
  readability?: {
    sentence_count: number
    avg_sentence_length: number
    paragraph_count: number
  }
  suggestions?: string[]
}

const props = defineProps<{
  result: AnalysisResult | null
}>()

function getScoreClass(score: number): string {
  if (score >= 80) return 'score-excellent'
  if (score >= 60) return 'score-good'
  if (score >= 40) return 'score-medium'
  return 'score-poor'
}

function getScoreColor(score: number): string {
  if (score >= 80) return '#67c23a'
  if (score >= 60) return '#e6a23c'
  if (score >= 40) return '#f56c6c'
  return '#909399'
}

function getKeywordType(index: number): string {
  const types = ['', 'primary', 'success', 'warning', 'danger', 'info']
  return types[index % types.length]
}

function getSentimentColor(score: number | undefined): string {
  if (!score) return '#909399'
  if (score > 0) return '#67c23a'
  if (score < 0) return '#f56c6c'
  return '#909399'
}

function getSentimentLabel(score: number | undefined): string {
  if (!score) return '中性'
  if (score > 60) return '非常正面'
  if (score > 20) return '正面'
  if (score > -20) return '中性'
  if (score > -60) return '负面'
  return '非常负面'
}
</script>

<style scoped lang="scss">
.analysis-layout {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 结果总览 */
.result-overview {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 20px;
  padding: 20px;
  background: var(--el-fill-color-light);
  border-radius: 12px;
}

.score-card {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 20px;
  background: var(--el-bg-color);
  border-radius: 12px;
  border-left: 4px solid;
  
  &.score-excellent {
    border-left-color: #67c23a;
    .score-number { color: #67c23a; }
  }
  &.score-good {
    border-left-color: #e6a23c;
    .score-number { color: #e6a23c; }
  }
  &.score-medium {
    border-left-color: #f56c6c;
    .score-number { color: #f56c6c; }
  }
  &.score-poor {
    border-left-color: #909399;
    .score-number { color: #909399; }
  }
}

.score-content {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.score-number {
  font-size: 36px;
  font-weight: 700;
  line-height: 1;
}

.score-label {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.score-info {
  .grade {
    margin: 0 0 8px;
    font-size: 24px;
    font-weight: 600;
  }
  .summary {
    margin: 0;
    font-size: 14px;
    color: var(--el-text-color-secondary);
    max-width: 300px;
  }
}

.quick-stats {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 12px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: var(--el-bg-color);
  border-radius: 8px;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.stat-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

/* 结果网格 */
.result-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.result-card {
  border-radius: 12px;
  
  :deep(.el-card__header) {
    padding: 14px 16px;
    border-bottom: 1px solid var(--el-border-color-lighter);
  }
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.header-icon {
  font-size: 18px;
  color: var(--el-color-primary);
}

/* 关键词分析 */
.keyword-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.keyword-tag {
  cursor: default;
}

/* 可读性分析 */
.readability-analysis {
  :deep(.el-descriptions) {
    .el-descriptions__label {
      width: 100px;
    }
  }
}

/* 情感分析 */
.sentiment-analysis {
  padding: 8px 0;
}

.sentiment-score {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.sentiment-label {
  text-align: center;
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

/* 优化建议 */
.suggestions-card {
  grid-column: span 2;
}

.suggestions-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.suggestion-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  transition: all 0.2s ease;
  
  &:hover {
    background: var(--el-fill-color);
    transform: translateX(4px);
  }
}

.suggestion-number {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-color-primary);
  color: #fff;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}

.suggestion-content {
  flex: 1;
}

.suggestion-text {
  font-size: 14px;
  color: var(--el-text-color-regular);
  line-height: 1.5;
}

/* 响应式 */
@media (max-width: 1200px) {
  .result-overview {
    grid-template-columns: 1fr;
  }
  
  .score-card {
    flex-direction: column;
    text-align: center;
  }
  
  .result-grid {
    grid-template-columns: 1fr;
  }
  
  .suggestions-card {
    grid-column: span 1;
  }
}
</style>
