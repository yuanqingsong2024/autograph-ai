<template>
  <div class="seo-analyze page-background">
    <div class="seo-analyze-container">
      <!-- 页面标题 -->
      <div class="page-header page-header-compact">
        <div class="header-background">
          <div class="header-gradient"></div>
          <div class="header-pattern"></div>
        </div>
        <div class="header-content header-content-compact">
          <div class="header-text header-text-compact">
            <h1 class="header-title header-title-compact">
              <el-icon class="title-icon title-icon-compact"><Search /></el-icon>
              SEO 内容分析
            </h1>
            <p class="header-subtitle header-subtitle-compact">
              综合评估内容的 SEO、可读性、情感与敏感词，获取优化建议
            </p>
          </div>
        </div>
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
              @keyup.enter="addKeyword"
              clearable
            />
            <div v-if="form.keywords.length" class="keyword-tags">
              <el-tag
                v-for="(kw, idx) in form.keywords"
                :key="idx"
                closable
                @close="removeKeyword(idx)"
                class="keyword-tag"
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
              <div class="score-ring" :style="scoreRingStyle(seoStore.analyzeResult.overall_score)">
                <span class="score-value">{{ seoStore.analyzeResult.overall_score }}</span>
              </div>
              <div class="overall-meta">
                <div class="grade-label">{{ seoStore.analyzeResult.overall_grade }}</div>
                <div class="overall-summary">{{ seoStore.analyzeResult.summary }}</div>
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
                <el-tag :type="scoreTagType(seoStore.analyzeResult.seo.score)" size="small">
                  {{ seoStore.analyzeResult.seo.score }} · {{ seoStore.analyzeResult.seo.grade }}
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
              <div v-if="seoStore.analyzeResult.seo.title.issues.length" class="issue-list">
                <div
                  v-for="(issue, i) in seoStore.analyzeResult.seo.title.issues"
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
              <div v-if="seoStore.analyzeResult.seo.keywords.issues.length" class="issue-list">
                <div
                  v-for="(issue, i) in seoStore.analyzeResult.seo.keywords.issues"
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
                <el-tag :type="scoreTagType(seoStore.analyzeResult.readability.score)" size="small">
                  {{ seoStore.analyzeResult.readability.score }} · {{ readabilityLevel }}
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
                <span class="stat-val">{{ seoStore.analyzeResult.readability.avg_sentence_length }}</span>
              </div>
              <div class="sub-stat">
                <span class="stat-key">平均词长</span>
                <span class="stat-val">{{ seoStore.analyzeResult.readability.avg_word_length }}</span>
              </div>
              <div class="sub-stat">
                <span class="stat-key">长句数</span>
                <span class="stat-val">{{ seoStore.analyzeResult.readability.long_sentences_count }}</span>
              </div>
            </div>
            <div v-if="seoStore.analyzeResult.readability.issues.length" class="issue-list">
              <div
                v-for="(issue, i) in seoStore.analyzeResult.readability.issues"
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
                <el-tag :type="sentimentTagType(seoStore.analyzeResult.sentiment.sentiment)" size="small">
                  {{ sentimentLabel }}
                </el-tag>
                <span class="sentiment-score">置信度 {{ seoStore.analyzeResult.sentiment.confidence }}</span>
              </div>
              <div class="sentiment-counts">
                <span class="count-pos">正向词 {{ seoStore.analyzeResult.sentiment.positive_words }}</span>
                <span class="count-neg">负向词 {{ seoStore.analyzeResult.sentiment.negative_words }}</span>
              </div>
            </div>
            <div class="sub-section">
              <div class="sub-label">敏感词检测</div>
              <div v-if="seoStore.analyzeResult.sensitive.has_sensitive" class="sensitive-row">
                <el-tag type="danger" size="small">风险</el-tag>
                <span>检测到 {{ seoStore.analyzeResult.sensitive.count }} 个敏感词</span>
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
                v-for="(s, i) in seoStore.analyzeResult.suggestions"
                :key="i"
                class="suggestion-item"
              >
                <el-icon class="suggestion-icon"><InfoFilled /></el-icon>
                {{ s }}
              </div>
            </div>
          </el-card>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, reactive, toRef } from "vue";
import { Search, WarningFilled, CircleCheckFilled, InfoFilled } from "@element-plus/icons-vue";
import SkeletonGrid from "@/components/SkeletonGrid.vue";
import { useStaggerAnimation } from "@/composables/useStaggerAnimation";
import { useSeoStore } from "@/stores/seo";

const seoStore = useSeoStore();

const form = reactive({
  content: "",
  title: "",
  keywords: [],
});
const keywordInput = ref("");

const { getStaggerClass, getStaggerStyle } = useStaggerAnimation(
  toRef(seoStore, "analyzeResult"),
  { type: "scale", delay: 0.05, maxItems: 8 }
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
  const color = score >= 80 ? "#67c23a" : score >= 60 ? "#e6a23c" : "#f56c6c";
  return {
    background: `conic-gradient(${color} ${score * 3.6}deg, rgba(255,255,255,0.1) 0deg)`,
  };
}

function progressColor(score) {
  if (score >= 80) return "#67c23a";
  if (score >= 60) return "#e6a23c";
  return "#f56c6c";
}

function scoreTagType(score) {
  if (score >= 80) return "success";
  if (score >= 60) return "warning";
  return "danger";
}

function sentimentTagType(sentiment) {
  return sentiment === "positive" ? "success" : sentiment === "negative" ? "danger" : "info";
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
  max-width: 1200px;
  margin: 0 auto;
  padding: 24px;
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
  background: var(--el-card-bg-color, #1a1a2e);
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

@media (max-width: 768px) {
  .result-grid {
    grid-template-columns: 1fr;
  }
}
</style>