<template>
  <div class="geo-analyze page-background">
    <div class="page-track page-track--wide">
      <div class="geo-analyze-container">
        <div class="main-content-area">
          <PageHeader
            title="GEO 内容分析"
            subtitle="评估内容在 AI 搜索/对话平台（豆包、ChatGPT、Claude 等）中的引用潜力"
            :stats="headerStats"
            :compact="true"
          />
        </div>

        <!-- 主内容区域 -->
        <div class="main-content">
          <!-- 左侧：输入区域 -->
          <div class="input-section">
            <el-card class="input-card" shadow="never">
              <el-form :model="form" label-position="top">
                <el-form-item label="标题（可选）">
                  <el-input
                    v-model="form.title"
                    placeholder="输入内容标题"
                    clearable
                  />
                </el-form-item>
                <el-form-item label="内容文本">
                  <el-input
                    v-model="form.content"
                    type="textarea"
                    :rows="12"
                    placeholder="粘贴或输入要分析的内容文本..."
                    resize="vertical"
                  />
                </el-form-item>
                <el-form-item label="内容类型">
                  <el-select
                    v-model="form.content_type"
                    placeholder="选择内容类型"
                    clearable
                    style="width: 100%"
                  >
                    <el-option label="博客文章" value="blog" />
                    <el-option label="产品文档" value="documentation" />
                    <el-option label="技术教程" value="tutorial" />
                    <el-option label="新闻报道" value="news" />
                    <el-option label="社交媒体" value="social" />
                  </el-select>
                </el-form-item>
                <el-form-item label="目标平台（可选）">
                  <el-select
                    v-model="form.platform"
                    placeholder="不指定则分析所有平台"
                    clearable
                    style="width: 100%"
                  >
                    <el-option
                      v-for="p in geoStore.platforms"
                      :key="p.id"
                      :label="`${p.name} (${p.provider})`"
                      :value="p.id"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="primary"
                    :loading="geoStore.loadingAnalyze"
                    :disabled="!form.content.trim()"
                    @click="handleAnalyze"
                  >
                    <el-icon><Cpu /></el-icon>
                    开始分析
                  </el-button>
                  <el-button @click="handleReset">重置</el-button>
                </el-form-item>
              </el-form>
            </el-card>
          </div>

          <!-- 右侧：结果区域 -->
          <div class="result-section">
            <!-- 骨架屏 -->
            <SkeletonGrid
              v-if="geoStore.loadingAnalyze && !geoStore.hasAnalyzeResult"
              :count="4"
              :columns="2"
              :lines="4"
              show-header
            />

            <!-- 空状态 -->
            <el-empty
              v-else-if="!geoStore.hasAnalyzeResult"
              description="输入内容后点击「开始分析」查看 GEO 评分"
            />

            <!-- 分析结果 -->
            <div v-else class="result-grid">
              <!-- 总分卡片 -->
              <el-card class="overall-card" shadow="hover">
                <div class="overall-score-wrap">
                  <div class="score-ring" :style="scoreRingStyle(result.score)">
                    <span class="score-value">{{ result.score }}</span>
                  </div>
                  <div class="overall-meta">
                    <div class="grade-label">{{ result.grade }} 级</div>
                    <div class="overall-summary">{{ result.summary }}</div>
                  </div>
                </div>
              </el-card>

              <!-- 分项得分卡片 -->
              <el-card class="sub-card" shadow="hover">
                <template #header>
                  <div class="sub-header">
                    <span class="sub-title">分项得分</span>
                  </div>
                </template>
                <div class="score-items">
                  <div class="score-item">
                    <div class="score-item-header">
                      <span class="score-item-label">实体识别</span>
                      <span class="score-item-value"
                        >{{ result.entity_score.score }} 分</span
                      >
                    </div>
                    <el-progress
                      :percentage="result.entity_score.score"
                      :color="progressColor(result.entity_score.score)"
                      :stroke-width="6"
                    />
                    <div class="score-item-meta">
                      识别到 {{ result.entity_score.total_entities }} 个实体
                    </div>
                  </div>

                  <div class="score-item">
                    <div class="score-item-header">
                      <span class="score-item-label">引用友好度</span>
                      <span class="score-item-value"
                        >{{ result.citation_score.score }} 分</span
                      >
                    </div>
                    <el-progress
                      :percentage="result.citation_score.score"
                      :color="progressColor(result.citation_score.score)"
                      :stroke-width="6"
                    />
                    <div class="score-item-meta">
                      FAQ {{ result.citation_score.faq_count }} 个，数据引用
                      {{ result.citation_score.data_references }} 处
                    </div>
                  </div>

                  <div class="score-item">
                    <div class="score-item-header">
                      <span class="score-item-label">结构化程度</span>
                      <span class="score-item-value"
                        >{{ result.structure_score.score }} 分</span
                      >
                    </div>
                    <el-progress
                      :percentage="result.structure_score.score"
                      :color="progressColor(result.structure_score.score)"
                      :stroke-width="6"
                    />
                    <div class="score-item-meta">
                      H2 标题
                      {{ result.structure_score.headings?.h2 || 0 }} 个，列表
                      {{ result.structure_score.lists || 0 }} 处
                    </div>
                  </div>

                  <div class="score-item">
                    <div class="score-item-header">
                      <span class="score-item-label">可读性</span>
                      <span class="score-item-value"
                        >{{ result.readability_score.score }} 分</span
                      >
                    </div>
                    <el-progress
                      :percentage="result.readability_score.score"
                      :color="progressColor(result.readability_score.score)"
                      :stroke-width="6"
                    />
                    <div class="score-item-meta">
                      {{ result.readability_score.word_count }} 字，平均句子长度
                      {{ result.readability_score.avg_sentence_length }}
                    </div>
                  </div>
                </div>
              </el-card>

              <!-- 平台适配得分 -->
              <el-card class="platform-card" shadow="hover">
                <template #header>
                  <div class="sub-header">
                    <span class="sub-title">平台适配得分</span>
                  </div>
                </template>
                <div class="platform-grid">
                  <div
                    v-for="(info, platformId) in result.platform_scores"
                    :key="platformId"
                    class="platform-item"
                  >
                    <div class="platform-name">{{ info.name }}</div>
                    <div class="platform-score" :class="`fit-${info.fit}`">
                      {{ info.score }} 分
                    </div>
                    <div class="platform-fit">
                      <el-tag :type="fitTagType(info.fit)" size="small">
                        {{ fitLabel(info.fit) }}
                      </el-tag>
                    </div>
                  </div>
                  <!-- C-M3：平台分区分度说明——后端仅分高/中/低三档，阈值较粗，
                     同档内分数差异请以具体分值为准 -->
                  <div
                    class="platform-tier-note"
                    data-testid="platform-tier-note"
                  >
                    等级为粗分档（高 ≥85 / 中 ≥70 / 低
                    &lt;70）；同档内以具体分数区分优劣。
                  </div>
                </div>
              </el-card>

              <!-- 优化建议 -->
              <el-card class="suggestions-card" shadow="hover">
                <template #header>
                  <div class="sub-header">
                    <span class="sub-title">优化建议</span>
                    <span class="suggestion-count"
                      >{{ dedupedSuggestions.length }} 条建议</span
                    >
                  </div>
                </template>
                <div class="suggestions-list">
                  <div
                    v-for="(suggestion, index) in dedupedSuggestions"
                    :key="index"
                    class="suggestion-item"
                    :class="`priority-${suggestion.priority}`"
                  >
                    <div class="suggestion-header">
                      <el-tag
                        :type="priorityTagType(suggestion.priority)"
                        size="small"
                      >
                        {{ priorityLabel(suggestion.priority) }}
                      </el-tag>
                      <span class="suggestion-category">{{
                        suggestion.category
                      }}</span>
                    </div>
                    <div class="suggestion-message">
                      {{ suggestion.message }}
                    </div>
                    <div class="suggestion-action">
                      <el-icon><Star /></el-icon>
                      {{ suggestion.action }}
                    </div>
                    <div class="suggestion-impact">
                      <el-icon><InfoFilled /></el-icon>
                      {{ suggestion.impact }}
                    </div>
                  </div>
                </div>
              </el-card>

              <!-- 报告生成 -->
              <ReportCard />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { Cpu, InfoFilled, Star } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { useGeoStore } from "@/stores/geo";
import SkeletonGrid from "@/components/SkeletonGrid.vue";
import ReportCard from "./components/ReportCard.vue";
import PageHeader from "@/components/PageHeader.vue";
import { normalizeSuggestions } from "./suggestionCopy";

const geoStore = useGeoStore();

// 页面头部统计
const headerStats = computed(() => [
  { value: geoStore.platforms.length, label: "支持平台", type: "primary" },
  { value: result.value?.score || "-", label: "GEO 得分", type: "success" },
]);

// 安全的结果引用（避免模板中 null 检查）
const result = computed(() => geoStore.analyzeResult!);

const form = ref({
  title: "",
  content: "",
  platform: "",
  content_type: "",
});

onMounted(async () => {
  // 加载平台列表
  await geoStore.fetchPlatforms();
});

async function handleAnalyze() {
  const success = await geoStore.runAnalyze({
    content: form.value.content,
    title: form.value.title,
    platform: form.value.platform || undefined,
    content_type: form.value.content_type || undefined,
  });
  if (success) {
    ElMessage.success("GEO 分析完成");
  }
}

function handleReset() {
  form.value = {
    title: "",
    content: "",
    platform: "",
    content_type: "",
  };
  geoStore.resetResult();
}

// 建议去重 + 占位符映射（C-G5）
//
// 缺陷：后端 message 里带着 `[ARTICLE]` 这类内部枚举占位（见 suggestionCopy.ts 头注释），
// 前端原样渲染就成了「[ARTICLE] 建议增加 FAQ 结构」。这里两件事一起做：
//   1. 把占位符映射成中文内容类型定语（⛔ 不是删掉该条建议）
//   2. 按语义签名去重（同一占位符产生的两种表述合并）
const dedupedSuggestions = computed(() =>
  normalizeSuggestions(result.value?.suggestions || []),
);

// 得分环样式
function scoreRingStyle(score: number) {
  const color = scoreColor(score);
  const rotation = (score / 100) * 360;
  return {
    background: `conic-gradient(${color} 0deg ${rotation}deg, var(--el-border-color-light) ${rotation}deg 360deg)`,
  };
}

// 得分颜色
function scoreColor(score: number): string {
  if (score >= 90) return "var(--color-success)";
  if (score >= 80) return "var(--color-success-light, #85ce61)";
  if (score >= 70) return "var(--color-warning)";
  if (score >= 60) return "var(--color-danger)";
  return "var(--el-color-info)";
}

// 进度条颜色
function progressColor(score: number): string {
  if (score >= 90) return "var(--color-success)";
  if (score >= 80) return "var(--color-success-light, #85ce61)";
  if (score >= 70) return "var(--color-warning)";
  if (score >= 60) return "var(--color-danger)";
  return "var(--el-color-info)";
}

// 适配度标签类型
function fitTagType(fit: string): "" | "success" | "warning" | "info" {
  switch (fit) {
    case "high":
      return "success";
    case "medium":
      return "warning";
    case "low":
      return "info";
    default:
      return "";
  }
}

function fitLabel(fit: string): string {
  switch (fit) {
    case "high":
      return "高适配";
    case "medium":
      return "中适配";
    case "low":
      return "低适配";
    default:
      return fit;
  }
}

// 优先级标签
function priorityTagType(priority: string): "" | "danger" | "warning" | "info" {
  switch (priority) {
    case "high":
      return "danger";
    case "medium":
      return "warning";
    case "low":
      return "info";
    default:
      return "";
  }
}

function priorityLabel(priority: string): string {
  switch (priority) {
    case "high":
      return "高优";
    case "medium":
      return "中优";
    case "low":
      return "低优";
    default:
      return priority;
  }
}
</script>

<style scoped>
.geo-analyze {
  min-height: 100vh;
  padding: 20px;
}

.geo-analyze-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
}

.page-header-compact {
  margin-bottom: 20px;
}

.header-title-compact {
  font-size: 24px;
}

.title-icon-compact {
  font-size: 24px;
}

.header-subtitle-compact {
  font-size: 14px;
}

.main-content {
  display: grid;
  grid-template-columns: 1fr 1.5fr;
  gap: 20px;
}

@media (max-width: 1200px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}

.input-card {
  position: sticky;
  top: 20px;
}

.result-section {
  min-height: 400px;
}

.result-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 总分卡片 */
.overall-card {
  text-align: center;
}

.overall-score-wrap {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 16px;
}

.score-ring {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  flex-shrink: 0;
}

.score-ring::before {
  content: "";
  position: absolute;
  width: 100px;
  height: 100px;
  background: white;
  border-radius: 50%;
}

.score-value {
  position: relative;
  z-index: 1;
  font-size: 32px;
  font-weight: bold;
  color: var(--el-text-color-primary);
}

.overall-meta {
  text-align: left;
}

.grade-label {
  font-size: 24px;
  font-weight: bold;
  color: #667eea;
  margin-bottom: 8px;
}

.overall-summary {
  color: var(--el-text-color-regular);
  font-size: 14px;
  line-height: 1.6;
}

/* 分项卡片 */
.score-items {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.score-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.score-item-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.score-item-label {
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.score-item-value {
  color: #667eea;
  font-weight: 500;
}

.score-item-meta {
  margin-top: 8px;
  font-size: 12px;
  color: var(--el-color-info);
}

/* 平台卡片 */
.platform-tier-note {
  grid-column: 1 / -1;
  margin-top: 8px;
  font-size: 12px;
  color: var(--el-color-info);
  line-height: 1.5;
}

.platform-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 12px;
}

.platform-item {
  text-align: center;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.platform-name {
  font-weight: 500;
  color: var(--el-text-color-primary);
  margin-bottom: 8px;
}

.platform-score {
  font-size: 20px;
  font-weight: bold;
  margin-bottom: 8px;
}

.platform-score.fit-high {
  color: var(--color-success);
}

.platform-score.fit-medium {
  color: var(--color-warning);
}

.platform-score.fit-low {
  color: var(--el-color-info);
}

/* 建议卡片 */
.suggestion-count {
  font-size: 12px;
  color: var(--el-color-info);
}

.suggestions-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.suggestion-item {
  padding: 12px;
  border-radius: 8px;
  border-left: 3px solid #667eea;
  background: #f5f7fa;
}

.suggestion-item.priority-high {
  border-left-color: var(--color-danger);
  background: var(--color-danger-light, #fef0f0);
}

.suggestion-item.priority-medium {
  border-left-color: var(--color-warning);
  background: var(--color-warning-light, #fdf6ec);
}

.suggestion-item.priority-low {
  border-left-color: var(--el-color-info);
}

.suggestion-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.suggestion-category {
  font-weight: 500;
  color: var(--el-text-color-regular);
}

.suggestion-message {
  color: var(--el-text-color-primary);
  margin-bottom: 8px;
  line-height: 1.5;
}

.suggestion-action,
.suggestion-impact {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--el-color-info);
  margin-top: 4px;
}
</style>
