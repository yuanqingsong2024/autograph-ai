<template>
  <div class="audit-result-panel">
    <!-- 审核概览 -->
    <div class="audit-overview">
      <div class="score-section">
        <el-progress
          type="circle"
          :percentage="result.score"
          :color="getScoreColor(result.score)"
          :width="120"
          :stroke-width="10"
        >
          <template #default>
            <div class="score-content">
              <span class="score-value">{{ result.score }}</span>
              <span class="score-label">风险分</span>
            </div>
          </template>
        </el-progress>
      </div>

      <div class="stats-section">
        <div class="stat-item">
          <el-icon class="stat-icon"><Warning /></el-icon>
          <span class="stat-label">敏感词</span>
          <span class="stat-value">{{ result.statistics?.sensitive_word_count || 0 }}</span>
        </div>
        <div class="stat-item">
          <el-icon class="stat-icon"><Cpu /></el-icon>
          <span class="stat-label">AI风格</span>
          <span class="stat-value">{{ result.statistics?.ai_style_score || 0 }}%</span>
        </div>
        <div class="stat-item">
          <el-icon class="stat-icon"><Document /></el-icon>
          <span class="stat-label">字数</span>
          <span class="stat-value">{{ result.statistics?.readability?.char_count || 0 }}</span>
        </div>
      </div>
    </div>

    <!-- 问题列表 -->
    <div v-if="result.issues?.length" class="issues-section">
      <h4 class="section-title">
        <el-icon><Warning /></el-icon>
        发现 {{ result.issues.length }} 个问题
      </h4>

      <div class="issue-list">
        <div
          v-for="issue in result.issues"
          :key="issue.id"
          class="issue-item"
          :class="`priority-${issue.priority}`"
        >
          <div class="issue-header">
            <el-tag :type="getPriorityType(issue.priority)" size="small">
              {{ getPriorityLabel(issue.priority) }}
            </el-tag>
            <span class="issue-type">{{ getTypeLabel(issue.type) }}</span>
          </div>
          <p class="issue-message">{{ issue.message }}</p>
          <p v-if="issue.suggestion" class="issue-suggestion">
            <el-icon><InfoFilled /></el-icon>
            建议：{{ issue.suggestion }}
          </p>
        </div>
      </div>
    </div>

    <!-- 通过提示 -->
    <el-empty v-else description="审核通过，未发现问题" :image-size="60">
      <template #image>
        <el-icon class="success-icon"><CircleCheck /></el-icon>
      </template>
    </el-empty>

    <!-- 关键词 -->
    <div v-if="result.keywords?.length" class="keywords-section">
      <h4 class="section-title">
        <el-icon><Collection /></el-icon>
        关键词提取
      </h4>
      <div class="keyword-tags">
        <el-tag
          v-for="kw in result.keywords.slice(0, 10)"
          :key="kw"
          size="small"
          effect="plain"
        >
          {{ kw }}
        </el-tag>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  Warning,
  Cpu,
  Document,
  InfoFilled,
  CircleCheck,
  Collection
} from '@element-plus/icons-vue'

interface AuditIssue {
  id: number
  type: string
  priority: string
  message: string
  position?: number
  suggestion?: string
}

interface AuditResult {
  mode: string
  score: number
  issues: AuditIssue[]
  keywords: string[]
  statistics: {
    ai_style_score?: number
    sensitive_word_count?: number
    readability?: {
      char_count?: number
      word_count?: number
      sentence_count?: number
    }
  }
}

const props = defineProps<{
  result: AuditResult
}>()

function getScoreColor(score: number): string {
  if (score >= 80) return '#67c23a'
  if (score >= 60) return '#e6a23c'
  return '#f56c6c'
}

function getPriorityType(priority: string): string {
  const types: Record<string, string> = {
    high: 'danger',
    medium: 'warning',
    low: 'success'
  }
  return types[priority] || 'info'
}

function getPriorityLabel(priority: string): string {
  const labels: Record<string, string> = {
    high: '高',
    medium: '中',
    low: '低'
  }
  return labels[priority] || priority
}

function getTypeLabel(type: string): string {
  const labels: Record<string, string> = {
    sensitive_word: '敏感词',
    ai_style: 'AI风格',
    profanity: '低俗用语',
    quality: '内容质量'
  }
  return labels[type] || type
}
</script>

<style scoped>
.audit-result-panel {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 审核概览 */
.audit-overview {
  display: flex;
  gap: 24px;
  align-items: center;
  padding: 20px;
  background: var(--el-fill-color-light);
  border-radius: 12px;
}

.score-section {
  flex-shrink: 0;
}

.score-content {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.score-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.score-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.stats-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stat-icon {
  font-size: 18px;
  color: var(--el-color-primary);
}

.stat-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  min-width: 50px;
}

.stat-value {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

/* 问题列表 */
.issues-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.issue-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.issue-item {
  padding: 12px;
  border-radius: 8px;
  border-left: 3px solid;
}

.issue-item.priority-high {
  background: var(--el-color-danger-light-9);
  border-left-color: var(--el-color-danger);
}

.issue-item.priority-medium {
  background: var(--el-color-warning-light-9);
  border-left-color: var(--el-color-warning);
}

.issue-item.priority-low {
  background: var(--el-color-success-light-9);
  border-left-color: var(--el-color-success);
}

.issue-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.issue-type {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.issue-message {
  margin: 0;
  font-size: 13px;
  color: var(--el-text-color-primary);
}

.issue-suggestion {
  display: flex;
  align-items: center;
  gap: 4px;
  margin: 6px 0 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* 成功图标 */
.success-icon {
  font-size: 48px;
  color: var(--el-color-success);
}

/* 关键词 */
.keywords-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.keyword-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
