<template>
  <div class="competitor-analysis page-background">
    <div class="competitor-analysis-container">
      <!-- 页面标题 -->
      <div class="page-header page-header-compact">
        <div class="header-background">
          <div class="header-gradient"></div>
          <div class="header-pattern"></div>
        </div>
        <div class="header-content header-content-compact">
          <div class="header-text header-text-compact">
            <h1 class="header-title header-title-compact">
              <el-icon class="title-icon title-icon-compact"><DataLine /></el-icon>
              竞争对手分析
            </h1>
            <p class="header-subtitle header-subtitle-compact">
              发现竞争对手，分析 SEO/GEO 差距，找到内容优化机会
            </p>
          </div>
        </div>
      </div>

      <!-- 主内容区域 -->
      <div class="main-content">
        <!-- 左侧：工具区域 -->
        <div class="left-section">
          <!-- 竞争对手发现 -->
          <el-card class="input-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>发现竞争对手</span>
              </div>
            </template>
            <el-form :model="discoverForm" label-position="top">
              <el-form-item label="目标网站 URL">
                <el-input
                  v-model="discoverForm.url"
                  placeholder="https://yoursite.com"
                  clearable
                >
                  <template #prefix>
                    <el-icon><Link /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              <el-form-item label="核心关键词（每行一个）">
                <el-input
                  v-model="discoverForm.keywordsText"
                  type="textarea"
                  :rows="3"
                  placeholder="SEO优化&#10;网站排名&#10;内容营销"
                />
              </el-form-item>
              <el-form-item label="最大竞争对手数">
                <el-input-number v-model="discoverForm.max_competitors" :min="3" :max="20" />
              </el-form-item>
              <el-button type="primary" :loading="discoverLoading" @click="handleDiscover" style="width: 100%">
                <el-icon v-if="!discoverLoading"><Search /></el-icon>
                发现竞争对手
              </el-button>
            </el-form>
          </el-card>

          <!-- 快速对比 -->
          <el-card class="input-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>快速对比</span>
              </div>
            </template>
            <el-form label-position="top">
              <el-form-item label="你的网站 URL">
                <el-input v-model="quickCompareForm.target_url" placeholder="https://yoursite.com" clearable />
              </el-form-item>
              <el-form-item label="竞争对手 URL">
                <el-input v-model="quickCompareForm.competitor_url" placeholder="https://competitor.com" clearable />
              </el-form-item>
              <el-button type="warning" :loading="quickCompareLoading" @click="handleQuickCompare" style="width: 100%">
                <el-icon v-if="!quickCompareLoading"><DataAnalysis /></el-icon>
                开始对比
              </el-button>
            </el-form>
          </el-card>

          <!-- 内容差距分析 -->
          <el-card class="input-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>内容差距分析</span>
              </div>
            </template>
            <el-form :model="gapForm" label-position="top">
              <el-form-item label="你的网站 URL">
                <el-input v-model="gapForm.target_url" placeholder="https://yoursite.com" clearable />
              </el-form-item>
              <el-form-item label="竞争对手 URLs（每行一个）">
                <el-input
                  v-model="gapForm.competitorsText"
                  type="textarea"
                  :rows="3"
                  placeholder="https://competitor1.com&#10;https://competitor2.com"
                />
              </el-form-item>
              <el-button type="success" :loading="gapLoading" @click="handleContentGap" style="width: 100%">
                <el-icon v-if="!gapLoading"><Document /></el-icon>
                分析内容差距
              </el-button>
            </el-form>
          </el-card>
        </div>

        <!-- 右侧：结果展示 -->
        <div class="right-section">
          <!-- 概览统计 -->
          <el-row :gutter="16" v-if="discoverResult.competitors?.length">
            <el-col :span="8">
              <el-card class="stat-card" shadow="hover">
                <div class="stat-value">{{ discoverResult.competitors?.length || 0 }}</div>
                <div class="stat-label">发现竞争对手</div>
              </el-card>
            </el-col>
            <el-col :span="8">
              <el-card class="stat-card" shadow="hover">
                <div class="stat-value">{{ averageScore(discoverResult.competitors || [], 'seo_score') }}</div>
                <div class="stat-label">平均 SEO 得分</div>
              </el-card>
            </el-col>
            <el-col :span="8">
              <el-card class="stat-card" shadow="hover">
                <div class="stat-value">{{ averageScore(discoverResult.competitors || [], 'geo_score') }}</div>
                <div class="stat-label">平均 GEO 得分</div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 发现的竞争对手 -->
          <el-card class="result-card" shadow="never" v-if="discoverResult.competitors?.length">
            <template #header>
              <div class="card-header">
                <span>竞争对手列表</span>
                <el-button type="primary" size="small" @click="handleCompareAll">对比所有</el-button>
              </div>
            </template>
            <el-table :data="discoverResult.competitors" stripe>
              <el-table-column prop="url" label="网站" min-width="200">
                <template #default="{ row }">
                  <a :href="row.url" target="_blank" class="competitor-link">{{ formatUrl(row.url) }}</a>
                </template>
              </el-table-column>
              <el-table-column prop="seo_score" label="SEO 得分" width="100" sortable>
                <template #default="{ row }">
                  <el-tag :type="getScoreType(row.seo_score)">{{ row.seo_score || 'N/A' }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="geo_score" label="GEO 得分" width="100" sortable>
                <template #default="{ row }">
                  <el-tag :type="getScoreType(row.geo_score)">{{ row.geo_score || 'N/A' }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="120" fixed="right">
                <template #default="{ row }">
                  <el-button type="primary" size="small" @click="handleCompareWith(row)">
                    对比
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-card>

          <!-- 快速对比结果 -->
          <el-card class="result-card" shadow="never" v-if="quickCompareResult.target">
            <template #header>
              <div class="card-header">
                <span>快速对比结果</span>
              </div>
            </template>
            <div class="compare-result">
              <!-- 你的网站 -->
              <div class="compare-item target">
                <h4>你的网站</h4>
                <div class="compare-url">{{ quickCompareResult.target.url }}</div>
                <div class="compare-scores">
                  <div class="score-item">
                    <span class="score-label">SEO</span>
                    <el-progress :percentage="quickCompareResult.target.seo_score" :color="getScoreColor(quickCompareResult.target.seo_score)" />
                  </div>
                  <div class="score-item">
                    <span class="score-label">GEO</span>
                    <el-progress :percentage="quickCompareResult.target.geo_score" :color="getScoreColor(quickCompareResult.target.geo_score)" />
                  </div>
                </div>
              </div>

              <!-- VS -->
              <div class="compare-vs">VS</div>

              <!-- 竞争对手 -->
              <div class="compare-item competitor" v-if="quickCompareResult.competitor">
                <h4>竞争对手</h4>
                <div class="compare-url">{{ quickCompareResult.competitor.url }}</div>
                <div class="compare-scores">
                  <div class="score-item">
                    <span class="score-label">SEO</span>
                    <el-progress :percentage="quickCompareResult.competitor.seo_score" :color="getScoreColor(quickCompareResult.competitor.seo_score)" />
                  </div>
                  <div class="score-item">
                    <span class="score-label">GEO</span>
                    <el-progress :percentage="quickCompareResult.competitor.geo_score" :color="getScoreColor(quickCompareResult.competitor.geo_score)" />
                  </div>
                </div>
              </div>
            </div>

            <!-- 差距提示 -->
            <div class="gap-summary" v-if="quickCompareResult.gaps?.length">
              <h4>主要差距</h4>
              <ul>
                <li v-for="gap in quickCompareResult.gaps" :key="gap">{{ gap }}</li>
              </ul>
            </div>
          </el-card>

          <!-- 内容差距分析结果 -->
          <el-card class="result-card" shadow="never" v-if="gapResult.gaps?.length">
            <template #header>
              <div class="card-header">
                <span>内容差距</span>
                <el-tag type="warning">{{ gapResult.gaps?.length }} 个机会</el-tag>
              </div>
            </template>
            <el-table :data="gapResult.gaps" stripe>
              <el-table-column prop="keyword" label="关键词" min-width="150" />
              <el-table-column prop="competitor" label="竞争对手" min-width="150">
                <template #default="{ row }">
                  <span class="competitor-name">{{ row.competitor || '多个' }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="opportunity" label="机会评估" width="120">
                <template #default="{ row }">
                  <el-tag :type="getOpportunityType(row.opportunity)">{{ row.opportunity || '中等' }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="建议" width="100">
                <template #default="{ row }">
                  <el-button type="primary" size="small" @click="handleCreateContent(row.keyword)">
                    创建内容
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-card>

          <!-- 完整对比结果 -->
          <el-card class="result-card" shadow="never" v-if="compareResult.target">
            <template #header>
              <div class="card-header">
                <span>完整对比分析</span>
              </div>
            </template>
            <div class="full-compare">
              <!-- 得分对比图表 -->
              <div class="score-comparison">
                <h4>SEO/GEO 得分对比</h4>
                <div class="comparison-chart">
                  <div class="chart-item" v-for="site in [compareResult.target, ...compareResult.competitors]" :key="site.url">
                    <div class="chart-label">{{ formatUrl(site.url) }}</div>
                    <div class="chart-bars">
                      <div class="bar-container">
                        <span class="bar-label">SEO</span>
                        <el-progress :percentage="site.seo_score || 0" :color="getScoreColor(site.seo_score)" />
                      </div>
                      <div class="bar-container">
                        <span class="bar-label">GEO</span>
                        <el-progress :percentage="site.geo_score || 0" :color="getScoreColor(site.geo_score)" />
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 差距分析 -->
              <div class="gap-analysis" v-if="compareResult.gaps?.length">
                <h4>SEO 差距</h4>
                <el-tag v-for="gap in compareResult.gaps" :key="gap" type="warning" class="gap-tag">
                  {{ gap }}
                </el-tag>
              </div>
            </div>
          </el-card>

          <!-- 初始状态 -->
          <el-empty v-if="!discoverLoading && !discoverResult.competitors?.length && !quickCompareResult.target && !gapResult.gaps?.length" description="输入网站 URL 开始分析">
            <template #image>
              <el-icon :size="60"><DataLine /></el-icon>
            </template>
          </el-empty>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, DataAnalysis, Document, DataLine, Link } from '@element-plus/icons-vue'
import {
  competitorAnalysisApi,
  type DiscoverCompetitorsRequest,
  type CompareSitesRequest,
  type ContentGapRequest
} from '@/api/modules/competitorAnalysis'

// 表单数据
const discoverForm = reactive({
  url: '',
  keywordsText: '',
  max_competitors: 10
})

const quickCompareForm = reactive({
  target_url: '',
  competitor_url: ''
})

const gapForm = reactive({
  target_url: '',
  competitorsText: ''
})

// 加载状态
const discoverLoading = ref(false)
const quickCompareLoading = ref(false)
const gapLoading = ref(false)

// 结果数据
const discoverResult = reactive<{ competitors: any[] }>({ competitors: [] })
const quickCompareResult = reactive<any>({})
const gapResult = reactive<{ gaps: any[] }>({ gaps: [] })
const compareResult = reactive<any>({})

// 处理发现竞争对手
async function handleDiscover() {
  if (!discoverForm.url.trim()) {
    ElMessage.warning('请输入目标网站 URL')
    return
  }

  const keywords = discoverForm.keywordsText
    .split('\n')
    .map(k => k.trim())
    .filter(k => k.length > 0)

  if (keywords.length === 0) {
    ElMessage.warning('请至少输入一个核心关键词')
    return
  }

  discoverLoading.value = true
  try {
    const request: DiscoverCompetitorsRequest = {
      url: discoverForm.url.trim(),
      keywords,
      max_competitors: discoverForm.max_competitors
    }
    const response = await competitorAnalysisApi.discover(request)
    discoverResult.competitors = response.data.competitors || []
    ElMessage.success(`发现 ${discoverResult.competitors.length} 个竞争对手`)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '发现竞争对手失败')
  } finally {
    discoverLoading.value = false
  }
}

// 处理快速对比
async function handleQuickCompare() {
  if (!quickCompareForm.target_url.trim() || !quickCompareForm.competitor_url.trim()) {
    ElMessage.warning('请输入两个网站 URL')
    return
  }

  quickCompareLoading.value = true
  try {
    const response = await competitorAnalysisApi.quickCheck(
      quickCompareForm.target_url.trim(),
      quickCompareForm.competitor_url.trim()
    )
    Object.assign(quickCompareResult, response.data)
    ElMessage.success('对比分析完成')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '对比分析失败')
  } finally {
    quickCompareLoading.value = false
  }
}

// 处理内容差距分析
async function handleContentGap() {
  if (!gapForm.target_url.trim()) {
    ElMessage.warning('请输入目标网站 URL')
    return
  }

  const competitors = gapForm.competitorsText
    .split('\n')
    .map(u => u.trim())
    .filter(u => u.length > 0)

  if (competitors.length === 0) {
    ElMessage.warning('请至少输入一个竞争对手 URL')
    return
  }

  gapLoading.value = true
  try {
    const request: ContentGapRequest = {
      target_url: gapForm.target_url.trim(),
      competitor_urls: competitors
    }
    const response = await competitorAnalysisApi.findContentGaps(request)
    gapResult.gaps = response.data.gaps || []
    ElMessage.success(`发现 ${gapResult.gaps.length} 个内容机会`)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '内容差距分析失败')
  } finally {
    gapLoading.value = false
  }
}

// 对比单个竞争对手
async function handleCompareWith(competitor: any) {
  quickCompareForm.target_url = discoverForm.url
  quickCompareForm.competitor_url = competitor.url
  await handleQuickCompare()
}

// 对比所有竞争对手
async function handleCompareAll() {
  if (discoverResult.competitors.length === 0) {
    ElMessage.warning('没有可对比的竞争对手')
    return
  }

  const competitors = discoverResult.competitors.map(c => c.url)
  quickCompareLoading.value = true
  try {
    const request: CompareSitesRequest = {
      target_url: discoverForm.url,
      competitor_urls: competitors
    }
    const response = await competitorAnalysisApi.compare(request)
    Object.assign(compareResult, response.data)
    ElMessage.success('完整对比分析完成')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '对比分析失败')
  } finally {
    quickCompareLoading.value = false
  }
}

// 创建内容（跳转）
function handleCreateContent(keyword: string) {
  ElMessage.info(`将为关键词 "${keyword}" 创建内容...`)
  // TODO: 跳转到内容创作页面
}

// 工具函数
function formatUrl(url: string): string {
  try {
    return new URL(url).hostname
  } catch {
    return url
  }
}

function getScoreType(score: number): string {
  if (!score) return 'info'
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

function getScoreColor(score: number): string {
  if (!score) return '#909399'
  if (score >= 80) return '#67C23A'
  if (score >= 60) return '#E6A23C'
  return '#F56C6C'
}

function getOpportunityType(opportunity: string): string {
  const types: Record<string, string> = {
    '高': 'success',
    '中': 'warning',
    '低': 'info'
  }
  return types[opportunity] || 'info'
}

function averageScore(items: any[], key: string): number {
  if (!items.length) return 0
  const sum = items.reduce((acc, item) => acc + (item[key] || 0), 0)
  return Math.round(sum / items.length)
}
</script>

<style scoped>
.competitor-analysis {
  min-height: 100vh;
  padding: 0;
}

.competitor-analysis-container {
  max-width: 1600px;
  margin: 0 auto;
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

.input-card,
.result-card {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 12px;
}

.stat-card {
  text-align: center;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  border: none;
  color: white;
}

.stat-card :deep(.el-card__body) {
  padding: 20px;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
}

.stat-label {
  font-size: 14px;
  opacity: 0.9;
  margin-top: 4px;
}

.competitor-link {
  color: #409eff;
  text-decoration: none;
}

.competitor-link:hover {
  text-decoration: underline;
}

.compare-result {
  display: flex;
  align-items: center;
  gap: 24px;
}

.compare-item {
  flex: 1;
  padding: 16px;
  border-radius: 8px;
  background: #f5f7fa;
}

.compare-item.target {
  background: linear-gradient(135deg, #e8f4fd 0%, #d4edfc 100%);
}

.compare-item.competitor {
  background: linear-gradient(135deg, #fff3e6 0%, #ffe4cc 100%);
}

.compare-item h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #666;
}

.compare-url {
  font-size: 12px;
  color: #999;
  margin-bottom: 12px;
  word-break: break-all;
}

.compare-scores {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.score-label {
  width: 40px;
  font-size: 12px;
  color: #666;
}

.score-item :deep(.el-progress) {
  flex: 1;
}

.compare-vs {
  font-size: 24px;
  font-weight: bold;
  color: #999;
}

.gap-summary {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #eee;
}

.gap-summary h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
}

.gap-summary ul {
  margin: 0;
  padding-left: 20px;
}

.gap-summary li {
  margin-bottom: 4px;
  color: #666;
}

.gap-tag {
  margin-right: 8px;
  margin-bottom: 8px;
}

.competitor-name {
  font-size: 12px;
  color: #999;
}

.full-compare h4 {
  margin: 0 0 16px 0;
}

.comparison-chart {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.chart-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.chart-label {
  font-weight: 500;
  margin-bottom: 8px;
}

.chart-bars {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.bar-container {
  display: flex;
  align-items: center;
  gap: 8px;
}

.bar-label {
  width: 40px;
  font-size: 12px;
  color: #666;
}

.bar-container :deep(.el-progress) {
  flex: 1;
}

.gap-analysis {
  margin-top: 24px;
  padding-top: 24px;
  border-top: 1px solid #eee;
}

@media (max-width: 1024px) {
  .main-content {
    grid-template-columns: 1fr;
  }

  .compare-result {
    flex-direction: column;
  }

  .compare-vs {
    transform: rotate(90deg);
  }
}
</style>
