<template>
  <div class="geo-site-audit page-background">

    <div class="page-track page-track--wide">

    <div class="geo-site-audit-container">
      <div class="main-content-area">
        <PageHeader
          title="GEO 网站审计"
          subtitle="系统化分析网站 GEO 表现，发现优化机会，对比竞品差距"
          :stats="headerStats"
          :compact="true"
        />
      </div>

      <!-- 主内容区域 -->
      <div class="main-content">
        <!-- 左侧：工具面板 -->
        <div class="left-section">
          <!-- 网站审计 -->
          <el-card class="tool-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>网站 GEO 审计</span>
              </div>
            </template>
            <el-form :model="auditForm" label-position="top">
              <el-form-item label="网站 URL">
                <el-input
                  v-model="auditForm.url"
                  placeholder="https://example.com"
                  clearable
                >
                  <template #prefix>
                    <el-icon><Link /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              <el-form-item label="最大页面数">
                <el-input-number v-model="auditForm.max_pages" :min="5" :max="200" style="width: 100%" />
              </el-form-item>
              <el-form-item label="内容类型">
                <el-select v-model="auditForm.content_type" style="width: 100%">
                  <el-option label="文章" value="article" />
                  <el-option label="教程" value="tutorial" />
                  <el-option label="产品" value="product" />
                  <el-option label="新闻" value="news" />
                </el-select>
              </el-form-item>
              <el-form-item label="目标平台">
                <el-select v-model="auditForm.target_platforms" multiple placeholder="选择目标平台" style="width: 100%">
                  <el-option label="豆包" value="doubao" />
                  <el-option label="ChatGPT" value="chatgpt" />
                  <el-option label="Claude" value="claude" />
                  <el-option label="Gemini" value="gemini" />
                  <el-option label="Perplexity" value="perplexity" />
                </el-select>
              </el-form-item>
              <el-button type="primary" :loading="auditLoading" @click="handleAudit" style="width: 100%">
                <el-icon v-if="!auditLoading"><Search /></el-icon>
                开始审计
              </el-button>
            </el-form>
          </el-card>

          <!-- 竞品对比 -->
          <el-card class="tool-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>竞品 GEO 对比</span>
              </div>
            </template>
            <el-form :model="compareForm" label-position="top">
              <el-form-item label="你的网站">
                <el-input v-model="compareForm.your_url" placeholder="https://yoursite.com" clearable />
              </el-form-item>
              <el-form-item label="竞争对手（每行一个）">
                <el-input
                  v-model="compareForm.competitor_urls"
                  type="textarea"
                  :rows="3"
                  placeholder="https://competitor1.com&#10;https://competitor2.com"
                />
              </el-form-item>
              <el-button type="warning" :loading="compareLoading" @click="handleCompare" style="width: 100%">
                <el-icon v-if="!compareLoading"><DataLine /></el-icon>
                开始对比
              </el-button>
            </el-form>
          </el-card>

          <!-- 引用检测 -->
          <el-card class="tool-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>AI 引用检测</span>
              </div>
            </template>
            <el-form label-position="top">
              <el-form-item label="检测内容">
                <el-input
                  v-model="citationContent"
                  type="textarea"
                  :rows="4"
                  placeholder="输入要检测的内容..."
                />
              </el-form-item>
              <el-button type="success" :loading="citationLoading" @click="handleCitationCheck" style="width: 100%">
                <el-icon v-if="!citationLoading"><Document /></el-icon>
                检测引用
              </el-button>
            </el-form>
          </el-card>
        </div>

        <!-- 右侧：结果展示 -->
        <div class="right-section">
          <!-- 审计结果 -->
          <template v-if="auditResult">
            <!-- 概览卡片 -->
            <el-card class="result-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>审计概览</span>
                  <el-tag :type="getGradeType(auditResult.summary.overall_grade)">
                    等级 {{ auditResult.summary.overall_grade }}
                  </el-tag>
                </div>
              </template>
              <div class="overview-grid">
                <div class="overview-item">
                  <div class="overview-icon geo">
                    <el-icon><Cpu /></el-icon>
                  </div>
                  <div class="overview-info">
                    <div class="overview-value">{{ auditResult.summary.overall_geo_score }}</div>
                    <div class="overview-label">GEO 总分</div>
                  </div>
                </div>
                <div class="overview-item">
                  <div class="overview-icon pages">
                    <el-icon><Document /></el-icon>
                  </div>
                  <div class="overview-info">
                    <div class="overview-value">{{ auditResult.summary.analyzed_pages }}/{{ auditResult.summary.total_pages }}</div>
                    <div class="overview-label">分析页面</div>
                  </div>
                </div>
                <div class="overview-item">
                  <div class="overview-icon issues">
                    <el-icon><Warning /></el-icon>
                  </div>
                  <div class="overview-info">
                    <div class="overview-value">{{ auditResult.summary.issues_summary.critical }}</div>
                    <div class="overview-label">严重问题</div>
                  </div>
                </div>
              </div>
            </el-card>

            <!-- 维度得分 -->
            <el-card class="result-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>各维度得分</span>
                </div>
              </template>
              <div class="dimension-scores">
                <div class="dimension-item">
                  <span class="dimension-label">实体密度</span>
                  <el-progress :percentage="auditResult.summary.dimension_scores.entity" :color="getScoreColor(auditResult.summary.dimension_scores.entity)" />
                </div>
                <div class="dimension-item">
                  <span class="dimension-label">引用友好度</span>
                  <el-progress :percentage="auditResult.summary.dimension_scores.citation" :color="getScoreColor(auditResult.summary.dimension_scores.citation)" />
                </div>
                <div class="dimension-item">
                  <span class="dimension-label">结构化程度</span>
                  <el-progress :percentage="auditResult.summary.dimension_scores.structure" :color="getScoreColor(auditResult.summary.dimension_scores.structure)" />
                </div>
                <div class="dimension-item">
                  <span class="dimension-label">可读性</span>
                  <el-progress :percentage="auditResult.summary.dimension_scores.readability" :color="getScoreColor(auditResult.summary.dimension_scores.readability)" />
                </div>
              </div>
            </el-card>

            <!-- 优先级优化建议 -->
            <el-card class="result-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>优化建议</span>
                  <el-tag type="info">{{ auditResult.prioritized_suggestions?.length || 0 }} 条</el-tag>
                </div>
              </template>
              <div class="suggestions-list">
                <el-timeline>
                  <el-timeline-item
                    v-for="(suggestion, index) in auditResult.prioritized_suggestions"
                    :key="index"
                    :type="getPriorityType(suggestion.priority)"
                    :hollow="true"
                  >
                    <div class="suggestion-item">
                      <div class="suggestion-header">
                        <el-tag :type="getPriorityType(suggestion.priority)" size="small">
                          {{ getPriorityLabel(suggestion.priority) }}
                        </el-tag>
                        <span class="suggestion-title">{{ suggestion.title }}</span>
                      </div>
                      <p class="suggestion-desc">{{ suggestion.recommended_action }}</p>
                      <div class="suggestion-meta">
                        <span v-if="suggestion.estimated_impact">预估: {{ suggestion.estimated_impact }}</span>
                        <span v-if="suggestion.effort">工作量: {{ suggestion.effort }}</span>
                      </div>
                    </div>
                  </el-timeline-item>
                </el-timeline>
              </div>
            </el-card>

            <!-- 问题页面 -->
            <el-card class="result-card" shadow="never" v-if="auditResult.top_issues?.length">
              <template #header>
                <div class="card-header">
                  <span>问题页面</span>
                </div>
              </template>
              <el-table :data="auditResult.top_issues" stripe>
                <el-table-column prop="title" label="页面标题" min-width="200">
                  <template #default="{ row }">
                    <el-link :href="row.url" target="_blank" type="primary">{{ row.title || '无标题' }}</el-link>
                  </template>
                </el-table-column>
                <el-table-column prop="geo_score" label="GEO 分数" width="100">
                  <template #default="{ row }">
                    <el-tag :type="getScoreType(row.geo_score)">{{ row.geo_score }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="issues_count" label="问题数" width="80" />
              </el-table>
            </el-card>
          </template>

          <!-- 竞品对比结果 -->
          <template v-if="compareResult">
            <el-card class="result-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>竞品对比</span>
                </div>
              </template>
              <div class="compare-summary">
                <div class="compare-item your-site">
                  <h4>你的网站</h4>
                  <div class="compare-score">{{ compareResult.comparison_summary.your_geo_score }}</div>
                  <div class="compare-label">GEO 分数</div>
                </div>
                <div class="compare-vs">VS</div>
                <div class="compare-item competitors">
                  <h4>竞争对手平均</h4>
                  <div class="compare-score">{{ compareResult.comparison_summary.average_competitor_score }}</div>
                  <div class="compare-label">GEO 分数</div>
                </div>
              </div>
              <el-divider />
              <div class="compare-rank">
                <el-tag type="success" size="large">{{ compareResult.comparison_summary.rank }}</el-tag>
                <span>在 {{ compareResult.comparison_summary.competitor_count + 1 }} 个网站中排名</span>
              </div>
            </el-card>

            <el-card class="result-card" shadow="never" v-if="compareResult.recommendations?.length">
              <template #header>
                <div class="card-header">
                  <span>竞品超越建议</span>
                </div>
              </template>
              <el-timeline>
                <el-timeline-item
                  v-for="(rec, index) in compareResult.recommendations"
                  :key="index"
                  :type="getPriorityType(rec.priority)"
                >
                  <div class="recommendation-item">
                    <div class="rec-header">
                      <el-tag :type="getPriorityType(rec.priority)" size="small">{{ getPriorityLabel(rec.priority) }}</el-tag>
                      <strong>{{ rec.title }}</strong>
                    </div>
                    <p>{{ rec.description }}</p>
                    <div class="rec-action">{{ rec.action }}</div>
                    <div class="rec-impact" v-if="rec.estimated_impact">{{ rec.estimated_impact }}</div>
                  </div>
                </el-timeline-item>
              </el-timeline>
            </el-card>
          </template>

          <!-- 引用检测结果 -->
          <template v-if="citationResult">
            <el-card class="result-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>AI 引用检测</span>
                  <el-tag :type="citationResult.summary.has_any_citation ? 'success' : 'warning'">
                    {{ citationResult.summary.has_any_citation ? '已检测到引用' : '未检测到引用' }}
                  </el-tag>
                </div>
              </template>
              <div class="citation-summary">
                <el-statistic title="检测平台数" :value="citationResult.summary.total_platforms_checked" />
                <el-statistic title="检测到引用的平台" :value="citationResult.summary.platforms_with_citations" />
                <el-statistic title="总引用次数" :value="citationResult.summary.total_citations" />
              </div>
              <el-divider />
              <div class="citation-results">
                <div
                  v-for="(result, platform) in citationResult.results"
                  :key="platform"
                  class="citation-platform"
                >
                  <div class="platform-header">
                    <span class="platform-name">{{ result.platform_name }}</span>
                    <el-tag :type="result.is_cited ? 'success' : 'info'" size="small">
                      {{ result.is_cited ? '已引用' : '未检测到' }}
                    </el-tag>
                  </div>
                </div>
              </div>
            </el-card>
          </template>

          <!-- 初始状态 -->
          <el-empty v-if="!auditLoading && !auditResult && !compareResult && !citationResult" description="输入网站 URL 开始 GEO 审计">
            <template #image>
              <el-icon :size="60"><Cpu /></el-icon>
            </template>
          </el-empty>
        </div>
      </div>
    </div>
  
    </div>
</div>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Cpu, Search, Link, DataLine, Document, Warning } from '@element-plus/icons-vue'
import {
  geoAuditApi,
  type WebsiteAuditRequest,
  type CompetitorCompareRequest,
  getPriorityLabel,
  getPriorityColor
} from '@/api/modules/geoAudit'
import PageHeader from '@/components/PageHeader.vue'

// 页面头部统计
const headerStats = computed(() => [
  { value: auditResult.value?.summary?.overall_geo_score || '-', label: 'GEO 得分', type: 'success' },
]);

// 表单数据
const auditForm = reactive({
  url: '',
  max_pages: 50,
  content_type: 'article',
  target_platforms: [] as string[]
})

const compareForm = reactive({
  your_url: '',
  competitor_urls: ''
})

const citationContent = ref('')

// 加载状态
const auditLoading = ref(false)
const compareLoading = ref(false)
const citationLoading = ref(false)

// 结果数据
const auditResult = ref<any>(null)
const compareResult = ref<any>(null)
const citationResult = ref<any>(null)

// 处理网站审计
async function handleAudit() {
  if (!auditForm.url.trim()) {
    ElMessage.warning('请输入网站 URL')
    return
  }

  auditLoading.value = true
  try {
    const request: WebsiteAuditRequest = {
      url: auditForm.url.trim(),
      max_pages: auditForm.max_pages,
      content_type: auditForm.content_type,
      target_platforms: auditForm.target_platforms.length > 0 ? auditForm.target_platforms : undefined
    }
    const response = await geoAuditApi.auditWebsite(request)
    auditResult.value = response.data
    ElMessage.success(`审计完成，共分析 ${response.data.summary.analyzed_pages} 个页面`)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '审计失败')
  } finally {
    auditLoading.value = false
  }
}

// 处理竞品对比
async function handleCompare() {
  if (!compareForm.your_url.trim()) {
    ElMessage.warning('请输入你的网站 URL')
    return
  }

  const competitors = compareForm.competitor_urls
    .split('\n')
    .map(u => u.trim())
    .filter(u => u.length > 0)

  if (competitors.length === 0) {
    ElMessage.warning('请至少输入一个竞争对手 URL')
    return
  }

  compareLoading.value = true
  try {
    const request: CompetitorCompareRequest = {
      your_url: compareForm.your_url.trim(),
      competitor_urls: competitors
    }
    const response = await geoAuditApi.compareCompetitors(request)
    compareResult.value = response.data
    ElMessage.success('竞品对比完成')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '对比失败')
  } finally {
    compareLoading.value = false
  }
}

// 处理引用检测
async function handleCitationCheck() {
  if (!citationContent.value.trim()) {
    ElMessage.warning('请输入要检测的内容')
    return
  }

  citationLoading.value = true
  try {
    const response = await geoAuditApi.checkCitations(citationContent.value)
    citationResult.value = response.data
    ElMessage.success('引用检测完成')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '检测失败')
  } finally {
    citationLoading.value = false
  }
}

// 工具函数
function getGradeType(grade: string): string {
  const types: Record<string, string> = {
    'A': 'success',
    'B': 'success',
    'C': 'warning',
    'D': 'warning',
    'F': 'danger'
  }
  return types[grade] || 'info'
}

function getScoreType(score: number): string {
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

function getScoreColor(score: number): string {
  if (score >= 80) return '#10B981'
  if (score >= 60) return '#F59E0B'
  return '#EF4444'
}

function getPriorityType(priority: string): string {
  const types: Record<string, string> = {
    'critical': 'danger',
    'high': 'warning',
    'medium': 'primary',
    'low': 'info'
  }
  return types[priority] || 'info'
}

/** 获取修复清单优先级类型 */
function getFixPriorityType(priority: string): string {
  const types: Record<string, string> = {
    'high': 'danger',
    'medium': 'warning',
    'low': 'info'
  }
  return types[priority] || 'info'
}

/** 获取修复清单优先级标签 */
function getFixPriorityLabel(priority: string): string {
  const labels: Record<string, string> = {
    'high': '高',
    'medium': '中',
    'low': '低'
  }
  return labels[priority] || priority
}

/** 获取问题类型标签 */
function getIssueKeyLabel(issueKey: string): string {
  const labels: Record<string, string> = {
    'schema': 'Schema',
    'eeat': 'E-E-A-T',
    'citability': 'Citability',
    'content_structure': '内容结构',
    'entity_optimization': '实体优化',
    'readability': '可读性'
  }
  return labels[issueKey] || issueKey
}

/** 导航到修复页面 */
function navigateToFix(item: FixItem) {
  const { route, query } = item.fix_target

  // 根据路由映射到正确的路径
  const routeMap: Record<string, string> = {
    'schema': '/geo/schema',
    'eeat': '/geo/eeat',
    'citability': '/geo/citability',
    'content_structure': '/seo/content',
    'entity_optimization': '/seo/keywords',
    'readability': '/seo/keywords'
  }

  const path = routeMap[route] || route

  if (query) {
    router.push({ path, query })
  } else {
    router.push(path)
  }
}
</script>

<style scoped>
.geo-site-audit {
  min-height: 100vh;
  padding: 0;
}

.geo-site-audit-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
}

.page-header-compact {
  padding: 32px 24px;
}

.header-title-compact {
  font-size: 28px;
}

.header-subtitle-compact {
  font-size: 14px;
}

.main-content {
  display: grid;
  grid-template-columns: 380px 1fr;
  gap: 24px;
  padding: 24px;
}

.left-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.right-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.tool-card,
.result-card {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 12px;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.overview-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.overview-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 20px;
}

.overview-icon.geo {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.overview-icon.pages {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.overview-icon.issues {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
}

.overview-value {
  font-size: 24px;
  font-weight: bold;
}

.overview-label {
  font-size: 12px;
  color: #666;
}

.dimension-scores {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dimension-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.dimension-label {
  width: 100px;
  font-size: 14px;
  color: #666;
}

.dimension-item :deep(.el-progress) {
  flex: 1;
}

.suggestions-list {
  max-height: 400px;
  overflow-y: auto;
}

.suggestion-item {
  padding: 8px 0;
}

.suggestion-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.suggestion-title {
  font-weight: 500;
}

.suggestion-desc {
  margin: 4px 0;
  font-size: 13px;
  color: #666;
}

.suggestion-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #999;
}

/* 修复清单样式 */
.fix-list {
  max-height: 500px;
  overflow-y: auto;
}

.fix-item {
  padding: 8px 0;
}

.fix-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  flex-wrap: wrap;
}

.fix-issue-key {
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.fix-description {
  margin: 4px 0 8px 0;
  font-size: 13px;
  color: var(--el-text-color-regular);
  line-height: 1.5;
}

.evidence-pages {
  background: var(--el-fill-color-lightest, #f5f7fa);
  border-radius: 6px;
  padding: 8px 12px;
  margin: 8px 0;
}

.evidence-header {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 6px;
}

.evidence-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.evidence-page {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.evidence-url {
  font-size: 12px;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.fix-actions {
  margin-top: 8px;
}

.ranking-info {
  margin-left: 4px;
  cursor: help;
}

.compare-summary {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 32px;
}

.compare-item {
  text-align: center;
  padding: 16px;
  border-radius: 12px;
}

.compare-item.your-site {
  background: linear-gradient(135deg, #e8f4fd 0%, #d4edfc 100%);
}

.compare-item.competitors {
  background: linear-gradient(135deg, #fff3e6 0%, #ffe4cc 100%);
}

.compare-item h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #666;
}

.compare-score {
  font-size: 36px;
  font-weight: bold;
  color: #333;
}

.compare-label {
  font-size: 12px;
  color: #999;
}

.compare-vs {
  font-size: 24px;
  font-weight: bold;
  color: #ccc;
}

.compare-rank {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.recommendation-item {
  padding: 8px 0;
}

.rec-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.rec-action {
  font-size: 13px;
  color: #666;
  margin-top: 4px;
}

.rec-impact {
  font-size: 12px;
  color: #10B981;
  margin-top: 4px;
}

.citation-summary {
  display: flex;
  justify-content: space-around;
}

.citation-results {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.citation-platform {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.platform-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.platform-name {
  font-weight: 500;
}

@media (max-width: 1024px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}
</style>
