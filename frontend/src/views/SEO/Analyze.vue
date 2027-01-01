<template>
  <div class="seo-analyze page-background">
    <div class="page-track">
      <div class="seo-analyze-container">
        <div class="main-content-area">
          <PageHeader
            title="SEO 内容分析"
            subtitle="综合评估内容的 SEO、可读性、情感与敏感词，获取优化建议"
            :stats="headerStats"
            :compact="true"
          />
        </div>

        <!-- 输入表单 -->
        <el-card class="input-card" shadow="never">
          <el-form :model="form" label-position="top">
            <el-form-item label="标题（可选）">
              <el-input
                v-model="form.title"
                placeholder="输入内容标题，用于标题分析"
                clearable
              />
            </el-form-item>
            <el-form-item label="内容文本">
              <el-input
                v-model="form.content"
                type="textarea"
                :rows="8"
                placeholder="粘贴或输入要分析的内容文本"
                resize="vertical"
              />
            </el-form-item>
            <el-form-item label="关键词（可选，回车添加）">
              <el-input
                v-model="keywordInput"
                placeholder="输入关键词后回车"
                clearable
                @keyup.enter="addKeyword"
              />
              <div v-if="form.keywords.length" class="keyword-tags">
                <el-tag
                  v-for="(kw, idx) in form.keywords"
                  :key="idx"
                  closable
                  class="keyword-tag"
                  @close="removeKeyword(idx)"
                >
                  {{ kw }}
                </el-tag>
              </div>
            </el-form-item>
            <el-form-item>
              <el-button
                type="primary"
                :loading="seoStore.loadingAnalyze"
                :disabled="!form.content.trim()"
                @click="handleAnalyze"
              >
                <el-icon><Search /></el-icon>
                开始分析
              </el-button>
              <el-button @click="handleReset">重置</el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 结果区域 -->
        <div class="result-section">
          <!-- 骨架屏 -->
          <SkeletonGrid
            v-if="seoStore.loadingAnalyze && !seoStore.hasAnalyzeResult"
            :count="4"
            :columns="2"
            :lines="4"
            show-header
          />

          <!-- 空状态 -->
          <el-empty
            v-else-if="!seoStore.hasAnalyzeResult"
            description="输入内容后点击「开始分析」查看结果"
          />

          <!-- 分析结果 -->
          <div v-else class="result-grid">
            <!-- 总分卡片 -->
            <el-card
              class="overall-card"
              shadow="hover"
              :class="getStaggerClass(0)"
              :style="getStaggerStyle(0)"
            >
              <div class="overall-score-wrap">
                <div
                  class="score-ring"
                  :style="scoreRingStyle(seoStore.analyzeResult.overall_score)"
                >
                  <span class="score-value">{{
                    seoStore.analyzeResult.overall_score
                  }}</span>
                </div>
                <div class="overall-meta">
                  <div class="grade-label">
                    {{ seoStore.analyzeResult.overall_grade }}
                  </div>
                  <div class="overall-summary">
                    {{ seoStore.analyzeResult.summary }}
                  </div>
                </div>
              </div>
            </el-card>

            <!-- SEO 分项 -->
            <el-card
              class="sub-card"
              shadow="hover"
              :class="getStaggerClass(1)"
              :style="getStaggerStyle(1)"
            >
              <template #header>
                <div class="sub-header">
                  <span class="sub-title">SEO 评分</span>
                  <el-tag
                    :type="scoreTagType(seoStore.analyzeResult.seo.score)"
                    size="small"
                  >
                    {{ seoStore.analyzeResult.seo.score }} ·
                    {{ seoStore.analyzeResult.seo.grade }}
                  </el-tag>
                </div>
              </template>
              <el-progress
                :percentage="seoStore.analyzeResult.seo.score"
                :color="progressColor(seoStore.analyzeResult.seo.score)"
                :stroke-width="8"
              />
              <div class="sub-section">
                <div class="sub-label">标题分析</div>
                <div
                  v-if="seoStore.analyzeResult.seo.title.issues.length"
                  class="issue-list"
                >
                  <div
                    v-for="(issue, i) in seoStore.analyzeResult.seo.title
                      .issues"
                    :key="i"
                    class="issue-item"
                  >
                    <el-icon class="issue-icon"><WarningFilled /></el-icon>
                    {{ issue }}
                  </div>
                </div>
                <div v-else class="ok-item">
                  <el-icon class="ok-icon"><CircleCheckFilled /></el-icon>
                  标题长度合适
                </div>
              </div>
              <div class="sub-section">
                <div class="sub-label">关键词</div>
                <div
                  v-if="seoStore.analyzeResult.seo.keywords.issues.length"
                  class="issue-list"
                >
                  <div
                    v-for="(issue, i) in seoStore.analyzeResult.seo.keywords
                      .issues"
                    :key="i"
                    class="issue-item"
                  >
                    <el-icon class="issue-icon"><WarningFilled /></el-icon>
                    {{ issue }}
                  </div>
                </div>
                <div v-else class="ok-item">
                  <el-icon class="ok-icon"><CircleCheckFilled /></el-icon>
                  关键词密度合理
                </div>
              </div>
            </el-card>

            <!-- 可读性分项 -->
            <el-card
              class="sub-card"
              shadow="hover"
              :class="getStaggerClass(2)"
              :style="getStaggerStyle(2)"
            >
              <template #header>
                <div class="sub-header">
                  <span class="sub-title">可读性</span>
                  <el-tag
                    :type="
                      scoreTagType(seoStore.analyzeResult.readability.score)
                    "
                    size="small"
                  >
                    {{ seoStore.analyzeResult.readability.score }} ·
                    {{ readabilityLevel }}
                  </el-tag>
                </div>
              </template>
              <el-progress
                :percentage="seoStore.analyzeResult.readability.score"
                :color="progressColor(seoStore.analyzeResult.readability.score)"
                :stroke-width="8"
              />
              <div class="sub-stats">
                <div class="sub-stat">
                  <span class="stat-key">平均句长</span>
                  <span class="stat-val">{{
                    seoStore.analyzeResult.readability.avg_sentence_length
                  }}</span>
                </div>
                <div class="sub-stat">
                  <span class="stat-key">平均词长</span>
                  <span class="stat-val">{{
                    seoStore.analyzeResult.readability.avg_word_length
                  }}</span>
                </div>
                <div class="sub-stat">
                  <span class="stat-key">长句数</span>
                  <span class="stat-val">{{
                    seoStore.analyzeResult.readability.long_sentences_count
                  }}</span>
                </div>
              </div>
              <div
                v-if="seoStore.analyzeResult.readability.issues.length"
                class="issue-list"
              >
                <div
                  v-for="(issue, i) in seoStore.analyzeResult.readability
                    .issues"
                  :key="i"
                  class="issue-item"
                >
                  <el-icon class="issue-icon"><WarningFilled /></el-icon>
                  {{ issue }}
                </div>
              </div>
            </el-card>

            <!-- 情感 + 敏感词 -->
            <el-card
              class="sub-card"
              shadow="hover"
              :class="getStaggerClass(3)"
              :style="getStaggerStyle(3)"
            >
              <template #header>
                <div class="sub-header">
                  <span class="sub-title">情感与敏感词</span>
                </div>
              </template>
              <div class="sub-section">
                <div class="sub-label">情感倾向</div>
                <div class="sentiment-row">
                  <el-tag
                    :type="
                      sentimentTagType(
                        seoStore.analyzeResult.sentiment.sentiment,
                      )
                    "
                    size="small"
                  >
                    {{ sentimentLabel }}
                  </el-tag>
                  <span class="sentiment-score"
                    >置信度
                    {{ seoStore.analyzeResult.sentiment.confidence }}</span
                  >
                </div>
                <div class="sentiment-counts">
                  <span class="count-pos"
                    >正向词
                    {{ seoStore.analyzeResult.sentiment.positive_words }}</span
                  >
                  <span class="count-neg"
                    >负向词
                    {{ seoStore.analyzeResult.sentiment.negative_words }}</span
                  >
                </div>
              </div>
              <div class="sub-section">
                <div class="sub-label">敏感词检测</div>
                <div
                  v-if="seoStore.analyzeResult.sensitive.has_sensitive"
                  class="sensitive-row"
                >
                  <el-tag type="danger" size="small">风险</el-tag>
                  <span
                    >检测到
                    {{ seoStore.analyzeResult.sensitive.count }} 个敏感词</span
                  >
                  <div class="sensitive-words">
                    <el-tag
                      v-for="(w, i) in seoStore.analyzeResult.sensitive.words"
                      :key="i"
                      type="danger"
                      size="small"
                      class="sensitive-word"
                    >
                      {{ w }}
                    </el-tag>
                  </div>
                </div>
                <div v-else class="ok-item">
                  <el-icon class="ok-icon"><CircleCheckFilled /></el-icon>
                  未检测到敏感词
                </div>
              </div>
            </el-card>

            <!-- 优化建议 -->
            <el-card
              v-if="seoStore.analyzeResult.suggestions?.length"
              class="suggestions-card"
              shadow="hover"
              :class="getStaggerClass(4)"
              :style="getStaggerStyle(4)"
            >
              <template #header>
                <div class="sub-header">
                  <span class="sub-title">优化建议</span>
                </div>
              </template>
              <div class="suggestion-list">
                <div
                  v-for="(s, i) in suggestionItems"
                  :key="i"
                  class="suggestion-item"
                >
                  <el-icon class="suggestion-icon"><InfoFilled /></el-icon>
                  <div class="suggestion-body">
                    <div class="suggestion-text">{{ s.text }}</div>
                    <div v-if="s.action" class="suggestion-action">
                      建议动作：{{ s.action }}
                    </div>
                    <div class="suggestion-meta">
                      <el-tag v-if="s.type" size="small" effect="plain">{{
                        getSuggestionTypeLabel(s.type)
                      }}</el-tag>
                      <el-tag
                        v-if="s.priority"
                        size="small"
                        :type="priorityTagType(s.priority)"
                        effect="plain"
                      >
                        {{ getPriorityLabel(s.priority) }}
                      </el-tag>
                    </div>
                  </div>
                </div>
              </div>
            </el-card>

            <!-- B-S3 ④ 评分口径说明：让「综合 75 C / SEO 39 F」两处分数可解释 -->
            <el-card
              v-if="
                seoStore.analyzeResult.scoring ||
                seoStore.analyzeResult.score_note
              "
              class="scoring-card"
              shadow="hover"
              :class="getStaggerClass(5)"
              :style="getStaggerStyle(5)"
            >
              <template #header>
                <div class="sub-header">
                  <span class="sub-title">评分口径说明</span>
                  <span class="card-tip-inline"
                    >综合分与 SEO 分来自不同分析器，口径与权重不同</span
                  >
                </div>
              </template>

              <div
                v-if="seoStore.analyzeResult.score_note"
                class="score-note"
                data-testid="score-note"
              >
                {{ seoStore.analyzeResult.score_note }}
              </div>

              <div class="scoring-grid">
                <div
                  v-for="scope in scoreScopeList"
                  :key="scope.scope"
                  class="scoring-block"
                  :data-testid="`scoring-${scope.scope}`"
                >
                  <div class="scoring-head">
                    <el-tag size="small" effect="dark">{{
                      getScopeLabel(scope.scope)
                    }}</el-tag>
                    <span class="scoring-scope-code">{{ scope.scope }}</span>
                  </div>
                  <div class="scoring-hint">
                    {{ getScopeScoreHint(scope.scope) }}
                  </div>

                  <div v-if="scope.formula" class="scoring-formula">
                    <span class="formula-label">权重算式</span>
                    <code class="formula-text">{{ scope.formula }}</code>
                  </div>

                  <div v-if="scope.weights.length" class="scoring-weights">
                    <span class="weights-label">权重</span>
                    <span
                      v-for="w in scope.weights"
                      :key="w.key"
                      class="weight-item"
                    >
                      {{ w.label }} {{ w.value }}
                    </span>
                  </div>

                  <div
                    v-if="scope.components.length"
                    class="scoring-components"
                  >
                    <span class="weights-label">分项得分</span>
                    <span
                      v-for="c in scope.components"
                      :key="c.key"
                      class="component-item"
                    >
                      {{ c.label }} {{ c.value }}
                    </span>
                  </div>
                </div>
              </div>

              <div
                v-if="!scoreScopeList.length"
                class="scoring-missing"
                data-testid="scoring-missing"
              >
                后端未返回评分口径（scoring_scope /
                权重算式），当前无法解释两处分数的差异，已如实标注而不是合并为一个数。
              </div>
            </el-card>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, reactive, toRef } from "vue";
import {
  WarningFilled,
  CircleCheckFilled,
  InfoFilled,
} from "@element-plus/icons-vue";
import SkeletonGrid from "@/components/SkeletonGrid.vue";
import PageHeader from "@/components/PageHeader.vue";
import { useStaggerAnimation } from "@/composables/useStaggerAnimation";
import { useSeoStore } from "@/stores/seo";
import {
  buildSuggestionItems,
  buildScoreScopes,
  getSuggestionTypeLabel,
  getPriorityLabel,
  getScopeLabel,
  getScopeScoreHint,
} from "./composables/analysisDisplay";

const seoStore = useSeoStore();

// B-S3 ①：建议结构化渲染（⛔ 不再 `{{ s }}` 直出，JSON 串会被拆成可读字段）
const suggestionItems = computed(() =>
  buildSuggestionItems(seoStore.analyzeResult),
);

// B-S3 ④：两套评分口径（后端回传 scoring，不在前端自造权重）
const scoreScopes = computed(() => buildScoreScopes(seoStore.analyzeResult));
const scoreScopeList = computed(() => {
  const list = [];
  if (scoreScopes.value.overall) list.push(scoreScopes.value.overall);
  if (scoreScopes.value.seo) list.push(scoreScopes.value.seo);
  return list;
});

function priorityTagType(priority) {
  if (priority === "high") return "danger";
  if (priority === "medium") return "warning";
  return "info";
}

// 页面头部统计
const headerStats = computed(() => [
  {
    value: seoStore.analyzeResult?.seo?.score || "-",
    label: "SEO 得分",
    type: "info",
  },
  {
    value: seoStore.analyzeResult?.readability?.score || "-",
    label: "可读性",
    type: "primary",
  },
]);

const form = reactive({
  content: "",
  title: "",
  keywords: [],
});
const keywordInput = ref("");

const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(
  toRef(seoStore, "analyzeResult"),
  { type: "scale", delay: 0.05, maxItems: 8 },
);

const readabilityLevel = computed(() => {
  const level = seoStore.analyzeResult?.readability?.level;
  return level === "easy" ? "易读" : level === "moderate" ? "中等" : "偏难";
});

const sentimentLabel = computed(() => {
  const s = seoStore.analyzeResult?.sentiment?.sentiment;
  return s === "positive" ? "正向" : s === "negative" ? "负向" : "中性";
});

function scoreRingStyle(score) {
  const color = score >= 80 ? "#10b981" : score >= 60 ? "#f59e0b" : "#ef4444";
  return {
    background: `conic-gradient(${color} ${score * 3.6}deg, rgba(255,255,255,0.1) 0deg)`,
  };
}

function progressColor(score) {
  if (score >= 80) return "#10b981";
  if (score >= 60) return "#f59e0b";
  return "#ef4444";
}

function scoreTagType(score) {
  if (score >= 80) return "success";
  if (score >= 60) return "warning";
  return "danger";
}

function sentimentTagType(sentiment) {
  return sentiment === "positive"
    ? "success"
    : sentiment === "negative"
      ? "danger"
      : "info";
}

function addKeyword() {
  const kw = keywordInput.value.trim();
  if (kw && !form.keywords.includes(kw)) {
    form.keywords.push(kw);
  }
  keywordInput.value = "";
}

function removeKeyword(idx) {
  form.keywords.splice(idx, 1);
}

async function handleAnalyze() {
  await seoStore.runAnalyze({
    content: form.content,
    title: form.title,
    keywords: form.keywords,
  });
}

function handleReset() {
  form.content = "";
  form.title = "";
  form.keywords = [];
  keywordInput.value = "";
  seoStore.clearResults();
}
</script>

<style scoped lang="scss">
.seo-analyze {
  min-height: 100vh;
}

.seo-analyze-container {
  /* width/padding owned by .page-track */
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
}

.input-card {
  margin-bottom: 24px;
}

.keyword-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.keyword-tag {
  margin: 0;
}

.result-section {
  min-height: 300px;
}

.result-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}

.overall-card {
  grid-column: 1 / -1;
}

.overall-score-wrap {
  display: flex;
  align-items: center;
  gap: 24px;
}

.score-ring {
  width: 96px;
  height: 96px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  position: relative;
}

.score-ring::after {
  content: "";
  position: absolute;
  inset: 8px;
  border-radius: 50%;
  background: var(--el-card-bg-color, var(--el-bg-color-page));
}

.score-value {
  position: relative;
  z-index: 1;
  font-size: 28px;
  font-weight: 700;
}

.overall-meta {
  flex: 1;
}

.grade-label {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 8px;
}

.overall-summary {
  color: var(--el-text-color-secondary);
  line-height: 1.6;
}

.sub-card {
  display: flex;
  flex-direction: column;
}

.sub-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.sub-title {
  font-weight: 600;
}

.sub-section {
  margin-top: 16px;
}

.sub-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}

.sub-stats {
  display: flex;
  gap: 24px;
  margin-top: 12px;
}

.sub-stat {
  display: flex;
  flex-direction: column;
}

.stat-key {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.stat-val {
  font-size: 18px;
  font-weight: 600;
  margin-top: 4px;
}

.issue-list {
  margin-top: 8px;
}

.issue-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  margin-bottom: 6px;
}

.issue-icon {
  color: var(--el-color-warning);
  flex-shrink: 0;
  margin-top: 2px;
}

.ok-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--el-color-success);
}

.ok-icon {
  color: var(--el-color-success);
}

.sentiment-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.sentiment-score {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.sentiment-counts {
  display: flex;
  gap: 16px;
  margin-top: 8px;
  font-size: 13px;
}

.count-pos {
  color: var(--el-color-success);
}

.count-neg {
  color: var(--el-color-danger);
}

.sensitive-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.sensitive-words {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  width: 100%;
  margin-top: 4px;
}

.suggestions-card {
  grid-column: 1 / -1;
}

.suggestion-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.suggestion-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 14px;
}

.suggestion-icon {
  color: var(--el-color-primary);
  flex-shrink: 0;
  margin-top: 2px;
}

.suggestion-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.suggestion-text {
  line-height: 1.6;
}

.suggestion-action {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.suggestion-meta {
  display: flex;
  gap: 6px;
  margin-top: 2px;
}

/* B-S3 ④ 评分口径说明 */
.scoring-card {
  grid-column: 1 / -1;
}

.card-tip-inline {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.score-note {
  padding: 10px 12px;
  margin-bottom: 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
}

.scoring-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
}

.scoring-block {
  padding: 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-sm, 8px);
}

.scoring-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.scoring-scope-code {
  font-family: var(--el-font-family-mono, monospace);
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.scoring-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.6;
  margin-bottom: 8px;
}

.scoring-formula {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 8px;
}

.formula-label,
.weights-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.formula-text {
  display: block;
  padding: 6px 8px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 6px);
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.scoring-weights,
.scoring-components {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
  font-size: 12px;
}

.weight-item,
.component-item {
  padding: 2px 8px;
  background: var(--el-fill-color-light);
  border-radius: 999px;
  color: var(--el-text-color-regular);
}

.scoring-missing {
  padding: 12px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-color-warning);
  background: var(--el-color-warning-light-9);
  border-radius: var(--radius-sm, 8px);
}

@media (max-width: 768px) {
  .result-grid {
    grid-template-columns: 1fr;
  }
}
</style>
