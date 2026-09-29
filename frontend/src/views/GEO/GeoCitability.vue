<template>
  <div class="geo-citability page-background">
    <div class="page-track">
      <div class="geo-citability-container">
        <!-- 页头 -->
        <header class="geo-citability-header">
          <div class="header-left">
            <h1 class="page-title">
              <el-icon class="title-icon"><Aim /></el-icon>
              GEO 可引用性评分
            </h1>
            <p class="page-subtitle">评估内容被 AI 搜索引擎引用的可能性（Citability Score）</p>
          </div>
        </header>

        <!-- 输入区 -->
        <div class="input-section">
          <el-card class="input-card">
            <template #header>
              <div class="card-header">
                <span>分析内容</span>
              </div>
            </template>
            <el-tabs v-model="inputType" class="input-tabs">
              <el-tab-pane label="URL 分析" name="url">
                <div class="input-form">
                  <el-input
                    v-model="inputUrl"
                    placeholder="输入要分析的 URL，例如 https://example.com/article"
                    size="large"
                    clearable
                  >
                    <template #prefix>
                      <el-icon><Link /></el-icon>
                    </template>
                  </el-input>
                  <el-button
                    type="primary"
                    size="large"
                    :loading="loading"
                    :disabled="!inputUrl.trim()"
                    @click="analyzeUrl"
                  >
                    <el-icon v-if="!loading"><Search /></el-icon>
                    开始分析
                  </el-button>
                </div>
              </el-tab-pane>
              <el-tab-pane label="文本分析" name="text">
                <div class="input-form vertical">
                  <el-input
                    v-model="inputText"
                    type="textarea"
                    :rows="6"
                    placeholder="粘贴要分析的文章内容或摘要..."
                    size="large"
                  />
                  <el-button
                    type="primary"
                    size="large"
                    :loading="loading"
                    :disabled="!inputText.trim()"
                    @click="analyzeText"
                  >
                    <el-icon v-if="!loading"><Document /></el-icon>
                    开始分析
                  </el-button>
                </div>
              </el-tab-pane>
            </el-tabs>
          </el-card>
        </div>

        <!-- 加载状态 -->
        <div v-if="loading" class="loading-section">
          <el-icon class="loading-spinner"><Loading /></el-icon>
          <span>正在分析内容，请稍候...</span>
        </div>

        <!-- 错误状态 -->
        <div v-else-if="error" class="error-section">
          <el-result
            icon="error"
            :title="errorTitle"
            :sub-title="errorMessage"
          >
            <template #extra>
              <el-button type="primary" @click="retry">重试</el-button>
            </template>
          </el-result>
        </div>

        <!-- 结果展示 -->
        <div v-else-if="result" class="result-section">
          <!-- 总分卡片 -->
          <div class="score-overview">
            <el-card class="total-score-card">
              <div class="score-display">
                <div class="score-circle" :class="scoreGradeClass">
                  <span class="score-value">{{ result.score }}</span>
                  <span class="score-max">/100</span>
                </div>
                <div class="score-info">
                  <div class="score-grade" :class="scoreGradeClass">
                    {{ result.grade }}
                  </div>
                  <div class="score-label">Citability Score</div>
                  <div class="score-meta">
                    字数: {{ result.word_count }} | 
                    可引用句: {{ result.quotable_sentences?.length || 0 }}
                  </div>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 五维分析 -->
          <div class="breakdown-section">
            <h2 class="section-title">
              <el-icon><DataAnalysis /></el-icon>
              五维分析
            </h2>
            <div class="breakdown-grid">
              <el-card
                v-for="(dim, key) in breakdownItems"
                :key="key"
                class="breakdown-card"
                :class="{ 'high-score': dim.score >= 70, 'low-score': dim.score < 50 }"
              >
                <div class="breakdown-header">
                  <span class="dimension-name">{{ dim.name }}</span>
                  <span class="dimension-score" :class="getScoreClass(dim.score)">{{ dim.score }}分</span>
                </div>
                <div class="breakdown-bar">
                  <div class="bar-fill" :style="{ width: dim.score + '%' }" :class="getScoreClass(dim.score)"></div>
                </div>
                <div class="breakdown-weight">权重: {{ dim.weight }}%</div>
                <div class="breakdown-facts" v-if="dim.facts && dim.facts.length">
                  <div v-for="fact in dim.facts" :key="fact" class="fact-tag">
                    {{ fact }}
                  </div>
                </div>
                <div class="breakdown-explain">
                  {{ dim.explanation }}
                </div>
              </el-card>
            </div>
          </div>

          <!-- 改分行动清单 -->
          <div class="suggestions-section">
            <h2 class="section-title">
              <el-icon><List /></el-icon>
              改分行动清单
              <span class="suggestion-count">{{ result.suggestions?.length || 0 }} 项建议</span>
            </h2>
            <div class="suggestions-list">
              <el-card
                v-for="(suggestion, index) in sortedSuggestions"
                :key="index"
                class="suggestion-card"
                :class="`priority-${suggestion.priority}`"
              >
                <template #header>
                  <div class="suggestion-header">
                    <el-checkbox
                      v-model="suggestion.checked"
                      @change="updateProgress"
                    />
                    <span class="suggestion-title">{{ suggestion.title }}</span>
                    <el-tag
                      :type="getPriorityType(suggestion.priority)"
                      size="small"
                    >
                      {{ getPriorityLabel(suggestion.priority) }}
                    </el-tag>
                    <el-tag
                      v-if="suggestion.impact"
                      size="small"
                      effect="plain"
                    >
                      影响: {{ (suggestion.impact * 100).toFixed(0) }}%
                    </el-tag>
                  </div>
                </template>
                <div class="suggestion-body">
                  <p class="suggestion-desc">{{ suggestion.description }}</p>
                  <div class="suggestion-category">
                    <el-tag size="small" effect="plain">{{ suggestion.category }}</el-tag>
                  </div>
                  
                  <!-- 深链行动按钮 -->
                  <div class="suggestion-actions" v-if="getActionLinks(suggestion).length">
                    <el-divider content-position="left">去修复</el-divider>
                    <div class="action-buttons">
                      <el-button
                        v-for="action in getActionLinks(suggestion)"
                        :key="action.key"
                        :type="action.type"
                        size="small"
                        @click="navigateToAction(action)"
                      >
                        <el-icon><component :is="action.icon" /></el-icon>
                        {{ action.label }}
                      </el-button>
                    </div>
                  </div>

                  <!-- 示例 -->
                  <div class="suggestion-example" v-if="suggestion.example">
                    <el-divider content-position="left">修改示例</el-divider>
                    <div class="example-content">
                      <div class="example-item" v-if="suggestion.example.before">
                        <div class="example-label example-bad">❌ 修改前</div>
                        <div class="example-text">{{ suggestion.example.before }}</div>
                      </div>
                      <div class="example-item" v-if="suggestion.example.after">
                        <div class="example-label example-good">✅ 修改后</div>
                        <div class="example-text">{{ suggestion.example.after }}</div>
                      </div>
                    </div>
                  </div>
                </div>
              </el-card>
            </div>

            <!-- 进度 -->
            <div class="progress-summary">
              <el-progress
                :percentage="progressPercentage"
                :color="progressColor"
                :stroke-width="10"
              />
              <span class="progress-text">
                已完成 {{ completedCount }} / {{ totalCount }} 项建议
              </span>
            </div>
          </div>

          <!-- 可引用句子 -->
          <div class="quotable-section" v-if="result.quotable_sentences?.length">
            <h2 class="section-title">
              <el-icon><DocumentCopy /></el-icon>
              可引用句子 ({{ result.quotable_sentences.length }})
            </h2>
            <el-card>
              <div class="quotable-list">
                <div
                  v-for="(sentence, index) in result.quotable_sentences"
                  :key="index"
                  class="quotable-item"
                >
                  <span class="quotable-index">{{ index + 1 }}</span>
                  <span class="quotable-text">{{ sentence }}</span>
                  <el-button
                    size="small"
                    text
                    @click="copyToClipboard(sentence)"
                  >
                    <el-icon><CopyDocument /></el-icon>
                  </el-button>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 再次分析 -->
          <div class="re-analyze">
            <el-button size="large" @click="resetResult">
              <el-icon><RefreshLeft /></el-icon>
              重新分析
            </el-button>
          </div>
        </div>

        <!-- 空状态 -->
        <div v-else class="empty-state">
          <el-result
            icon="info"
            title="输入 URL 或文本开始分析"
            sub-title="我们将从五个维度评估内容的 AI 可引用性潜力"
          >
            <template #extra>
              <div class="empty-tips">
                <h4>分析维度</h4>
                <ul>
                  <li><strong>Answer Block 潜力</strong>：内容是否容易被选为 AI 回答片段</li>
                  <li><strong>自包含性</strong>：内容是否完整，无需外部链接即可理解</li>
                  <li><strong>结构化程度</strong>：标题、列表、表格等结构元素</li>
                  <li><strong>数据统计</strong>：是否包含具体数据和统计信息</li>
                  <li><strong>权威性</strong>：作者、内容来源的权威性信号</li>
                </ul>
              </div>
            </template>
          </el-result>
        </div>
      </div>
    </div>

    <!-- Schema 生成器抽屉 -->
    <SchemaGeneratorDrawer
      v-model="showSchemaDrawer"
      :prefill="schemaPrefill"
      title="从可引用性评分生成 Schema"
      size="650px"
      @generate="handleSchemaGenerate"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { ElMessage } from 'element-plus';
import {
  Aim,
  Link,
  Search,
  Document,
  Loading,
  DataAnalysis,
  List,
  DocumentCopy,
  CopyDocument,
  RefreshLeft,
  EditPen,
  DocumentChecked,
  QuestionFilled,
  Connection,
  Promotion
} from '@element-plus/icons-vue';
import { geoScore } from '@/api/modules/seoGrowth';
import { tryTakeHandoff } from '@/utils/handoff';
import SchemaGeneratorDrawer from '@/components/SchemaGeneratorDrawer.vue';

const router = useRouter();

// Schema 抽屉状态
const showSchemaDrawer = ref(false);
const schemaPrefill = ref({});

// 输入状态
const inputType = ref<'url' | 'text'>('url');
const inputUrl = ref('');
const inputText = ref('');

// 结果状态
const loading = ref(false);
const error = ref(false);
const errorTitle = ref('');
const errorMessage = ref('');
const result = ref<any>(null);

// 五维配置
const dimensionConfig: Record<string, { name: string; weight: number; key: string; explanation: string }> = {
  answerBlock: { name: 'Answer Block 潜力', weight: 30, key: 'answer_block', explanation: '内容是否容易被 AI 选为直接引用片段' },
  selfContainment: { name: '自包含性', weight: 25, key: 'self_containment', explanation: '内容是否完整，无需外部链接即可理解' },
  structure: { name: '结构化程度', weight: 20, key: 'structure', explanation: '标题、列表、表格等结构元素的完整性' },
  statistics: { name: '数据统计', weight: 15, key: 'statistics', explanation: '是否包含具体数据和统计信息' },
  authority: { name: '权威性', weight: 10, key: 'authority', explanation: '作者资质、内容来源的权威性信号' }
};

// 五维数据
const breakdownItems = computed(() => {
  if (!result.value?.breakdown) return [];
  
  const items = [];
  const breakdown = result.value.breakdown;
  
  for (const [key, config] of Object.entries(dimensionConfig)) {
    const dimData = breakdown[key] || {};
    items.push({
      key,
      name: config.name,
      weight: config.weight,
      score: dimData.score || 0,
      facts: extractFacts(dimData),
      explanation: config.explanation
    });
  }
  
  return items;
});

// 提取事实字段
function extractFacts(dimData: any): string[] {
  if (!dimData) return [];
  const facts: string[] = [];
  
  // 根据维度提取相关事实
  if (dimData.definitions_found) facts.push(`定义: ${dimData.definitions_found} 个`);
  if (dimData.statistics_count) facts.push(`统计: ${dimData.statistics_count} 处`);
  if (dimData.structure_score) facts.push(`结构分: ${dimData.structure_score}`);
  if (dimData.has_lists) facts.push('有列表结构');
  if (dimData.has_tables) facts.push('有表格');
  if (dimData.has_headings) facts.push(`${dimData.has_headings} 个标题`);
  if (dimData.pronoun_ratio !== undefined) facts.push(`代词比例: ${(dimData.pronoun_ratio * 100).toFixed(1)}%`);
  if (dimData.external_links) facts.push(`外链: ${dimData.external_links} 个`);
  if (dimData.word_count) facts.push(`字数: ${dimData.word_count}`);
  
  return facts;
}

// 排序后的建议
const sortedSuggestions = computed(() => {
  if (!result.value?.suggestions) return [];
  
  const priorityOrder: Record<string, number> = { high: 0, medium: 1, low: 2 };
  
  return [...result.value.suggestions].sort((a, b) => {
    // 先按优先级排序
    const priorityDiff = (priorityOrder[a.priority] || 2) - (priorityOrder[b.priority] || 2);
    if (priorityDiff !== 0) return priorityDiff;
    // 再按影响度排序
    return (b.impact || 0) - (a.impact || 0);
  });
});

// 进度计算
const totalCount = computed(() => result.value?.suggestions?.length || 0);
const completedCount = computed(() => {
  if (!result.value?.suggestions) return 0;
  return result.value.suggestions.filter((s: any) => s.checked).length;
});
const progressPercentage = computed(() => {
  if (totalCount.value === 0) return 0;
  return Math.round((completedCount.value / totalCount.value) * 100);
});
const progressColor = computed(() => {
  if (progressPercentage.value >= 80) return 'var(--color-success)';
  if (progressPercentage.value >= 50) return 'var(--color-warning)';
  return 'var(--el-color-primary, #409eff)';
});

// 分数等级样式
const scoreGradeClass = computed(() => {
  const score = result.value?.score || 0;
  if (score >= 80) return 'grade-excellent';
  if (score >= 60) return 'grade-good';
  if (score >= 40) return 'grade-average';
  return 'grade-poor';
});

function getScoreClass(score: number): string {
  if (score >= 70) return 'score-high';
  if (score >= 50) return 'score-medium';
  return 'score-low';
}

function getPriorityType(priority: string): string {
  switch (priority) {
    case 'high': return 'danger';
    case 'medium': return 'warning';
    default: return 'info';
  }
}

function getPriorityLabel(priority: string): string {
  switch (priority) {
    case 'high': return '高优先级';
    case 'medium': return '中优先级';
    default: return '低优先级';
  }
}

// 获取行动链接
function getActionLinks(suggestion: any): any[] {
  const links: any[] = [];

  // B5 修复：schema 建议改为打开抽屉而非跳页
  if (suggestion.category?.includes('schema') || suggestion.title?.toLowerCase().includes('schema')) {
    // 判断建议类型，预填合适的 Schema 类型
    const suggestedType = suggestion.title?.toLowerCase().includes('faq')
      ? 'FAQPage'
      : suggestion.title?.toLowerCase().includes('article')
        ? 'Article'
        : 'FAQPage'

    links.push({
      key: 'schema',
      label: '生成 Schema',
      icon: 'DocumentChecked',
      type: 'primary',
      // action 字段标识用抽屉打开
      action: 'openSchemaDrawer',
      prefill: {
        type: suggestedType,
        url: inputUrl.value || undefined,
        source: 'citability',
      }
    });
  }

  if (suggestion.category?.includes('answer') || suggestion.title?.toLowerCase().includes('answer')) {
    links.push({
      key: 'answer',
      label: '优化 Answer Block',
      icon: 'EditPen',
      type: 'success',
      path: '/geo/optimize',
      query: { tab: 'answer' }
    });
  }

  if (suggestion.category?.includes('structure') || suggestion.title?.toLowerCase().includes('structure')) {
    links.push({
      key: 'structure',
      label: '优化内容结构',
      icon: 'List',
      type: 'warning',
      path: '/geo/optimize',
      query: {}
    });
  }

  if (suggestion.category?.includes('content')) {
    links.push({
      key: 'content',
      label: 'AI 内容创作',
      icon: 'EditPen',
      type: 'primary',
      path: '/workspace',
      query: {}
    });
  }

  // 默认链接到优化页
  if (links.length === 0) {
    links.push({
      key: 'optimize',
      label: '去优化',
      icon: 'Promotion',
      type: 'default',
      path: '/geo/optimize',
      query: { url: inputUrl.value }
    });
  }

  return links;
}

function navigateToAction(action: any) {
  // B5 修复：识别 openSchemaDrawer 动作，打开抽屉
  if (action.action === 'openSchemaDrawer') {
    schemaPrefill.value = action.prefill || {}
    showSchemaDrawer.value = true
    return
  }

  router.push({
    path: action.path,
    query: action.query
  });
}

function updateProgress() {
  // 进度更新逻辑
}

// 分析 URL
async function analyzeUrl() {
  if (!inputUrl.value.trim()) return;
  
  loading.value = true;
  error.value = false;
  result.value = null;
  
  try {
    const response = await geoScore.analyze({ url: inputUrl.value });
    if (response.success) {
      result.value = response.data;
      // 初始化 checked 状态
      if (result.value.suggestions) {
        result.value.suggestions = result.value.suggestions.map((s: any) => ({ ...s, checked: false }));
      }
    }
  } catch (err: any) {
    error.value = true;
    errorTitle.value = '分析失败';
    errorMessage.value = err.message || '无法获取分析结果，请检查 URL 是否可访问';
  } finally {
    loading.value = false;
  }
}

// 分析文本
async function analyzeText() {
  if (!inputText.value.trim()) return;
  
  loading.value = true;
  error.value = false;
  result.value = null;
  
  try {
    const response = await geoScore.analyzeText({
      content: inputText.value
    });
    if (response.success) {
      result.value = response.data;
      if (result.value.suggestions) {
        result.value.suggestions = result.value.suggestions.map((s: any) => ({ ...s, checked: false }));
      }
    }
  } catch (err: any) {
    error.value = true;
    errorTitle.value = '分析失败';
    errorMessage.value = err.message || '无法分析文本内容';
  } finally {
    loading.value = false;
  }
}

function retry() {
  error.value = false;
  if (inputType.value === 'url') {
    analyzeUrl();
  } else {
    analyzeText();
  }
}

function resetResult() {
  result.value = null;
  inputUrl.value = '';
  inputText.value = '';
}

function copyToClipboard(text: string) {
  navigator.clipboard.writeText(text).then(() => {
    ElMessage.success('已复制到剪贴板');
  });
}

onMounted(() => {
  // F3: 消费 URL 参数预填充
  // 优先级：handoff > url query
  const route = useRoute();

  // 优先处理 handoff（正文模式）
  const handoffKey = route.query.handoff as string | undefined;
  if (handoffKey) {
    const payload = tryTakeHandoff(handoffKey);
    if (payload) {
      // 切换到正文模式并填入正文
      inputType.value = 'text';
      inputText.value = payload.content || '';
      // 不自动触发分析（用户点分析才消耗配额）
      return;
    }
  }

  // 其次处理 url query（URL 模式）
  const urlParam = route.query.url as string | undefined;
  if (urlParam) {
    inputType.value = 'url';
    inputUrl.value = urlParam;
  }
});
</script>

<style scoped lang="scss">
.geo-citability {
  min-height: 100vh;
  background: var(--surface-sunken, var(--el-fill-color-light));
}

.geo-citability-container {
  /* width/padding owned by .page-track */
  width: 100%;
  max-width: none;
  margin: 0;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
  color: var(--text-primary, var(--el-text-color-primary));
}

.title-icon {
  font-size: 24px;
  color: var(--action-primary, var(--el-color-primary));
}

.page-subtitle {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
}

/* 输入区 */
.input-section {
  margin-bottom: 24px;
}

.input-card {
  border-radius: 12px;
}

.card-header {
  font-weight: 600;
}

.input-tabs {
  margin-top: 16px;
}

.input-form {
  display: flex;
  gap: 12px;
  align-items: flex-start;

  &.vertical {
    flex-direction: column;
    gap: 16px;
  }
}

/* 加载状态 */
.loading-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  gap: 16px;
  color: var(--text-secondary, #6b7280);

  .loading-spinner {
    font-size: 32px;
    animation: rotate 1s linear infinite;
  }
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* 结果区域 */
.result-section {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 总分卡片 */
.score-overview {
  margin-bottom: 8px;
}

.total-score-card {
  border-radius: 12px;
}

.score-display {
  display: flex;
  align-items: center;
  gap: 32px;
  padding: 16px;
}

.score-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  font-weight: 700;

  &.grade-excellent {
    background: linear-gradient(135deg, var(--color-success) 0%, var(--color-success-light, #85ce61) 100%);
    color: white;
  }

  &.grade-good {
    background: linear-gradient(135deg, var(--el-color-primary, #409eff) 0%, var(--color-primary-light, #66b1ff) 100%);
    color: white;
  }

  &.grade-average {
    background: linear-gradient(135deg, var(--color-warning) 0%, #ebb563 100%);
    color: white;
  }

  &.grade-poor {
    background: linear-gradient(135deg, var(--color-danger) 0%, #f78989 100%);
    color: white;
  }
}

.score-value {
  font-size: 36px;
  line-height: 1;
}

.score-max {
  font-size: 14px;
  opacity: 0.8;
}

.score-info {
  flex: 1;
}

.score-grade {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 8px;

  &.grade-excellent { color: var(--color-success); }
  &.grade-good { color: var(--el-color-primary, #409eff); }
  &.grade-average { color: var(--color-warning); }
  &.grade-poor { color: var(--color-danger); }
}

.score-label {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
  margin-bottom: 4px;
}

.score-meta {
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
}

/* 五维分析 */
.breakdown-section {
  margin-bottom: 8px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 16px 0;
  color: var(--text-primary, var(--el-text-color-primary));

  .suggestion-count {
    font-size: 14px;
    font-weight: 400;
    color: var(--text-secondary, #6b7280);
    margin-left: auto;
  }
}

.breakdown-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
}

.breakdown-card {
  border-radius: 10px;
  transition: transform 0.2s, box-shadow 0.2s;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }

  &.high-score {
    border-left: 3px solid var(--color-success);
  }

  &.low-score {
    border-left: 3px solid var(--color-danger);
  }
}

.breakdown-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.dimension-name {
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary, var(--el-text-color-primary));
}

.dimension-score {
  font-weight: 700;
  font-size: 16px;

  &.score-high { color: var(--color-success); }
  &.score-medium { color: var(--color-warning); }
  &.score-low { color: var(--color-danger); }
}

.breakdown-bar {
  height: 8px;
  background: var(--el-border-color-light);
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 8px;

  .bar-fill {
    height: 100%;
    border-radius: 4px;
    transition: width 0.3s ease;

    &.score-high { background: linear-gradient(90deg, var(--color-success), var(--color-success-light, #85ce61)); }
    &.score-medium { background: linear-gradient(90deg, var(--color-warning), #ebb563); }
    &.score-low { background: linear-gradient(90deg, var(--color-danger), #f78989); }
  }
}

.breakdown-weight {
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
  margin-bottom: 8px;
}

.breakdown-facts {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-bottom: 8px;
}

.fact-tag {
  font-size: 11px;
  padding: 2px 6px;
  background: var(--surface-card, #fff);
  border: 1px solid var(--border-subtle, var(--el-border-color-light));
  border-radius: 4px;
  color: var(--text-secondary, #6b7280);
}

.breakdown-explain {
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
  line-height: 1.4;
}

/* 建议清单 */
.suggestions-section {
  margin-bottom: 8px;
}

.suggestions-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.suggestion-card {
  border-radius: 10px;

  &.priority-high {
    border-left: 4px solid var(--color-danger);
  }

  &.priority-medium {
    border-left: 4px solid var(--color-warning);
  }
}

.suggestion-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.suggestion-title {
  flex: 1;
  font-weight: 600;
}

.suggestion-body {
  padding: 0 16px 16px;
}

.suggestion-desc {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
  line-height: 1.5;
}

.suggestion-category {
  margin-bottom: 12px;
}

.suggestion-actions {
  margin-top: 12px;
}

.action-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.suggestion-example {
  margin-top: 16px;
}

.example-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.example-item {
  padding: 12px;
  border-radius: 8px;
  background: var(--surface-sunken, var(--el-fill-color-light));
}

.example-label {
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 4px;

  &.example-bad { color: var(--color-danger); }
  &.example-good { color: var(--color-success); }
}

.example-text {
  font-size: 13px;
  color: var(--text-primary, var(--el-text-color-primary));
  line-height: 1.5;
}

/* 进度 */
.progress-summary {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: var(--surface-card, #fff);
  border-radius: 10px;
  margin-top: 16px;

  .el-progress {
    flex: 1;
  }
}

.progress-text {
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
  white-space: nowrap;
}

/* 可引用句子 */
.quotable-section {
  margin-bottom: 8px;
}

.quotable-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quotable-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  background: var(--surface-sunken, var(--el-fill-color-light));
  border-radius: 8px;
}

.quotable-index {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--action-primary, var(--el-color-primary));
  color: white;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}

.quotable-text {
  flex: 1;
  font-size: 14px;
  color: var(--text-primary, var(--el-text-color-primary));
  line-height: 1.5;
}

/* 重新分析 */
.re-analyze {
  display: flex;
  justify-content: center;
  padding: 24px;
}

/* 空状态 */
.empty-state {
  padding: 40px 20px;
}

.empty-tips {
  text-align: left;
  max-width: 500px;

  h4 {
    margin: 0 0 12px 0;
    font-size: 16px;
    color: var(--text-primary, var(--el-text-color-primary));
  }

  ul {
    margin: 0;
    padding-left: 20px;
    color: var(--text-secondary, #6b7280);

    li {
      margin-bottom: 8px;
      line-height: 1.5;
    }
  }
}

/* 响应式 */
@media (max-width: 768px) {
  .score-display {
    flex-direction: column;
    text-align: center;
  }

  .breakdown-grid {
    grid-template-columns: 1fr;
  }

  .suggestion-header {
    flex-wrap: wrap;
  }

  .action-buttons {
    flex-direction: column;
  }
}
</style>
