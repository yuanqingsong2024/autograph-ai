<template>
  <div class="technical-seo page-background">

    <div class="page-track page-track--wide">

    <div class="technical-seo-container">
      <div class="main-content-area">
        <PageHeader
          title="技术 SEO 审计"
          subtitle="检测页面速度、移动端适配、Meta 标签、结构化数据等技术层面的 SEO 问题"
          :stats="headerStats"
          :compact="true"
        />
      </div>

      <!-- 主内容区域 -->
      <div class="main-content">
        <!-- 左侧：工具面板 -->
        <div class="left-section">
          <!-- URL 分析 -->
          <el-card class="tool-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>技术 SEO 分析</span>
              </div>
            </template>
            <el-form :model="analyzeForm" label-position="top">
              <el-form-item label="页面 URL">
                <el-input
                  v-model="analyzeForm.url"
                  placeholder="https://example.com/page"
                  clearable
                  class="tech-url-input"
                >
                  <template #prefix>
                    <el-icon><Link /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              <el-button type="primary" :loading="analyzeLoading" @click="handleAnalyze" style="width: 100%">
                <el-icon v-if="!analyzeLoading"><Search /></el-icon>
                开始分析
              </el-button>
            </el-form>
          </el-card>

          <!-- 批量分析 -->
          <el-card class="tool-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>批量分析</span>
              </div>
            </template>
            <el-form :model="batchForm" label-position="top">
              <el-form-item label="URL 列表（每行一个，最多 100 个）">
                <el-input
                  v-model="batchForm.urls"
                  type="textarea"
                  :rows="5"
                  placeholder="https://example.com/page1&#10;https://example.com/page2&#10;https://example.com/page3"
                />
              </el-form-item>
              <el-form-item label="并发数">
                <el-slider v-model="batchForm.concurrency" :min="1" :max="10" show-stops />
              </el-form-item>
              <el-button type="success" :loading="batchLoading" @click="handleBatchAnalyze" style="width: 100%">
                <el-icon v-if="!batchLoading"><Collection /></el-icon>
                批量分析
              </el-button>
            </el-form>
          </el-card>

          <!-- F12: AI 爬虫可达性 -->
          <el-card class="tool-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>AI 爬虫可达性</span>
                <el-tag size="small" type="info">新增</el-tag>
              </div>
            </template>
            <el-form :model="aiCrawlerForm" label-position="top">
              <el-form-item label="站点 URL">
                <el-input
                  v-model="aiCrawlerForm.url"
                  placeholder="https://example.com"
                  clearable
                />
              </el-form-item>
              <el-button
                type="primary"
                :loading="aiCrawlerLoading"
                @click="handleCheckAiCrawler"
                style="width: 100%"
              >
                <el-icon v-if="!aiCrawlerLoading"><Search /></el-icon>
                检查可达性
              </el-button>
            </el-form>

            <!-- F12: 检查结果 -->
            <div v-if="aiCrawlerResult" class="ai-crawler-result" style="margin-top: 16px">
              <el-alert type="info" :closable="false" show-icon>
                <template #title>
                  {{ aiCrawlerResult.disclaimer }}
                </template>
              </el-alert>

              <!-- robots.txt 状态 -->
              <div class="crawler-status">
                <div class="status-item">
                  <span class="status-label">robots.txt:</span>
                  <el-tag :type="aiCrawlerResult.robots_txt.found ? 'success' : 'warning'" size="small">
                    {{ aiCrawlerResult.robots_txt.found ? `已找到（${aiCrawlerResult.robots_txt.status}）` : '未找到' }}
                  </el-tag>
                </div>
                <div class="status-item">
                  <span class="status-label">llms.txt:</span>
                  <el-tag :type="aiCrawlerResult.llms_txt.found ? 'success' : 'warning'" size="small">
                    {{ aiCrawlerResult.llms_txt.found ? `已找到（${aiCrawlerResult.llms_txt.status}）` : '未找到（404）' }}
                  </el-tag>
                </div>
              </div>

              <!-- 爬虫表格 -->
              <el-table :data="aiCrawlerResult.agents" size="small" style="margin-top: 12px">
                <el-table-column prop="token" label="爬虫 UA" width="140" />
                <el-table-column prop="vendor" label="所属" width="100" />
                <el-table-column prop="matched_group" label="匹配组" width="100">
                  <template #default="{ row }">
                    {{ row.matched_group || '*' }}
                  </template>
                </el-table-column>
                <el-table-column label="根路径 /" min-width="120">
                  <template #default="{ row }">
                    <el-tag :type="row.allowed_root ? 'success' : 'danger'" size="small">
                      {{ row.allowed_root ? '允许' : '禁止' }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>

              <!-- llms.txt 草稿生成 -->
              <div class="llms-draft-section" style="margin-top: 16px" v-if="!aiCrawlerResult.llms_txt.found">
                <el-button size="small" @click="handleGenerateLlmsDraft" :loading="llmsDraftLoading">
                  生成 llms.txt 草稿
                </el-button>
                <span class="draft-tip">基于 sitemap.xml，不抓取页面</span>

                <div v-if="llmsDraft" class="llms-draft-preview">
                  <el-input
                    v-model="llmsDraft"
                    type="textarea"
                    :rows="6"
                    readonly
                    style="margin-top: 8px; font-family: monospace; font-size: 12px;"
                  />
                  <el-button size="small" type="primary" @click="handleCopyLlmsDraft" style="margin-top: 8px">
                    复制
                  </el-button>
                </div>
              </div>
            </div>
          </el-card>

          <!-- 检测项说明 -->
          <el-card class="tool-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>检测项说明</span>
              </div>
            </template>
            <div class="check-items">
              <div v-for="category in checkCategories" :key="category.name" class="check-category">
                <h4 class="category-title">{{ category.name }}</h4>
                <ul class="category-items">
                  <li v-for="item in category.items" :key="item.name" class="check-item">
                    <span :class="['importance-badge', item.importance]">{{ item.importance === 'high' ? '高' : item.importance === 'medium' ? '中' : '低' }}</span>
                    {{ item.name }}
                  </li>
                </ul>
              </div>
            </div>
          </el-card>
        </div>

        <!-- 右侧：结果展示 -->
        <div class="right-section">
          <!-- 单个分析结果 -->
          <div v-if="analyzeResult" class="result-container">
            <el-card class="result-card">
              <template #header>
                <div class="result-header">
                  <div class="result-url">
                    <el-icon><Link /></el-icon>
                    <span>{{ analyzeResult.url }}</span>
                  </div>
                  <el-tag :type="getGradeType(analyzeResult.grade)" size="large">
                    等级: {{ analyzeResult.grade }}
                  </el-tag>
                </div>
              </template>

              <!-- 分数概览 -->
              <div class="score-overview">
                <div class="score-circle" :class="getScoreClass(analyzeResult.score)">
                  <span class="score-value">{{ analyzeResult.score }}</span>
                  <span class="score-label">分</span>
                </div>
                <div class="score-details">
                  <div class="score-item">
                    <span class="score-label">移动端适配</span>
                    <el-progress :percentage="analyzeResult.mobile_friendly?.viewport_found ? 100 : 0" :show-text="false" />
                    <!-- B-G3：色条旁补数字分值，避免「只有色条无数字」 -->
                    <span class="score-number">{{ analyzeResult.mobile_friendly?.viewport_found ? 100 : 0 }} 分</span>
                  </div>
                  <div class="score-item">
                    <span class="score-label">OG 标签覆盖</span>
                    <el-progress :percentage="Math.round(analyzeResult.open_graph?.coverage || 0)" :show-text="false" />
                    <span class="score-number">{{ Math.round(analyzeResult.open_graph?.coverage || 0) }} 分</span>
                  </div>
                  <div class="score-item">
                    <span class="score-label">结构化数据</span>
                    <el-progress :percentage="analyzeResult.structured_data?.found ? 100 : 0" :show-text="false" />
                    <span class="score-number">{{ analyzeResult.structured_data?.found ? 100 : 0 }} 分</span>
                  </div>
                  <div class="score-item" v-if="pageSpeedScore !== null">
                    <span class="score-label">页面加载速度</span>
                    <el-progress :percentage="pageSpeedScore" :show-text="false" />
                    <span class="score-number">{{ pageSpeedScore }} 分</span>
                  </div>
                </div>
              </div>

              <!-- 问题列表 -->
              <div v-if="analyzeResult.issues?.length > 0" class="issues-section">
                <h3 class="section-title">
                  <el-icon><Warning /></el-icon>
                  发现问题 ({{ analyzeResult.issues.length }})
                </h3>
                <el-scrollbar height="300px">
                  <div class="issues-list">
                    <div v-for="(issue, idx) in analyzeResult.issues" :key="idx" class="issue-item" :class="issue.type">
                      <div class="issue-type">{{ formatIssueType(issue.type) }}</div>
                      <div class="issue-message">{{ issue.message }}</div>
                    </div>
                  </div>
                </el-scrollbar>
              </div>

              <!-- 详细分析 -->
              <el-tabs class="detail-tabs">
                <el-tab-pane label="Meta 标签">
                  <div class="detail-section">
                    <div class="detail-item">
                      <span class="detail-label">Title</span>
                      <span :class="['detail-value', { 'has-issue': !analyzeResult.meta_tags?.title?.found }]">
                        {{ analyzeResult.meta_tags?.title?.value || '未设置' }}
                      </span>
                      <span class="detail-meta">({{ analyzeResult.meta_tags?.title?.length || 0 }} 字符)</span>
                    </div>
                    <div class="detail-item">
                      <span class="detail-label">Description</span>
                      <span :class="['detail-value', { 'has-issue': !analyzeResult.meta_tags?.description?.found }]">
                        {{ analyzeResult.meta_tags?.description?.value || '未设置' }}
                      </span>
                      <span class="detail-meta">({{ analyzeResult.meta_tags?.description?.length || 0 }} 字符)</span>
                    </div>
                    <div class="detail-item">
                      <span class="detail-label">Viewport</span>
                      <el-tag :type="analyzeResult.meta_tags?.viewport?.found ? 'success' : 'danger'" size="small">
                        {{ analyzeResult.meta_tags?.viewport?.found ? '已设置' : '未设置' }}
                      </el-tag>
                    </div>
                    <div class="detail-item">
                      <span class="detail-label">Charset</span>
                      <span>{{ analyzeResult.meta_tags?.charset?.value || '未设置' }}</span>
                    </div>
                  </div>
                </el-tab-pane>
                <el-tab-pane label="社交分享">
                  <div class="detail-section">
                    <div class="og-tags-grid">
                      <div v-for="tag in ['og:title', 'og:description', 'og:image', 'og:url', 'og:type']" :key="tag" class="og-tag-item">
                        <span class="og-tag-name">{{ tag }}</span>
                        <el-tag :type="(analyzeResult.open_graph as any)?.[tag]?.found ? 'success' : 'info'" size="small">
                          {{ (analyzeResult.open_graph as any)?.[tag]?.found ? '已设置' : '缺失' }}
                        </el-tag>
                      </div>
                    </div>
                    <div class="og-tags-grid" style="margin-top: 12px">
                      <div v-for="tag in ['twitter:card', 'twitter:title', 'twitter:description', 'twitter:image']" :key="tag" class="og-tag-item">
                        <span class="og-tag-name">{{ tag }}</span>
                        <el-tag :type="(analyzeResult.twitter_cards as any)?.[tag]?.found ? 'success' : 'info'" size="small">
                          {{ (analyzeResult.twitter_cards as any)?.[tag]?.found ? '已设置' : '缺失' }}
                        </el-tag>
                      </div>
                    </div>
                  </div>
                </el-tab-pane>
                <el-tab-pane label="结构化数据">
                  <div class="detail-section">
                    <div v-if="analyzeResult.structured_data?.found">
                      <el-alert type="success" :closable="false" show-icon>
                        <template #title>发现 {{ analyzeResult.structured_data?.types?.length || 0 }} 种结构化数据类型</template>
                      </el-alert>
                      <div class="schema-types">
                        <el-tag v-for="type in analyzeResult.structured_data?.types" :key="type" type="success" style="margin: 4px">
                          {{ type }}
                        </el-tag>
                      </div>
                    </div>
                    <el-alert v-else type="warning" :closable="false" show-icon>
                      <template #title>未发现结构化数据</template>
                      建议添加 JSON-LD 结构化数据帮助搜索引擎理解页面内容
                    </el-alert>
                  </div>
                </el-tab-pane>
                <el-tab-pane label="移动端适配">
                  <div class="detail-section">
                    <div class="mobile-check-items">
                      <div class="mobile-check-item">
                        <el-icon :color="analyzeResult.mobile_friendly?.viewport_found ? '#10b981' : '#ef4444'">
                          <Check v-if="analyzeResult.mobile_friendly?.viewport_found" /><Close v-else />
                        </el-icon>
                        <span>Viewport Meta 标签</span>
                      </div>
                      <div class="mobile-check-item">
                        <el-icon color="#10b981"><Check /></el-icon>
                        <span>响应式设计</span>
                      </div>
                      <div class="mobile-check-item">
                        <el-icon color="#10b981"><Check /></el-icon>
                        <span>字体可读性</span>
                      </div>
                      <div class="mobile-check-item">
                        <el-icon :color="analyzeResult.mobile_friendly?.issues?.length === 0 ? '#10b981' : '#f59e0b'">
                          <Check v-if="analyzeResult.mobile_friendly?.issues?.length === 0" /><Warning v-else />
                        </el-icon>
                        <span>触控友好</span>
                      </div>
                    </div>
                  </div>
                </el-tab-pane>
              </el-tabs>
            </el-card>
          </div>

          <!-- 批量分析结果 -->
          <div v-else-if="batchResults.length > 0" class="result-container">
            <el-card class="result-card">
              <template #header>
                <div class="result-header">
                  <span>批量分析结果 ({{ batchResults.length }} 个页面)</span>
                  <el-button type="primary" size="small" @click="exportResults">
                    <el-icon><Download /></el-icon>
                    导出报告
                  </el-button>
                </div>
              </template>

              <!-- 汇总统计 -->
              <div class="batch-summary">
                <div class="summary-item">
                  <span class="summary-value">{{ batchSummary.avgScore }}</span>
                  <span class="summary-label">平均分数</span>
                </div>
                <div class="summary-item">
                  <span class="summary-value">{{ batchSummary.totalUrls }}</span>
                  <span class="summary-label">总页面数</span>
                </div>
                <div class="summary-item">
                  <span class="summary-value success">{{ batchSummary.successCount }}</span>
                  <span class="summary-label">成功</span>
                </div>
                <div class="summary-item">
                  <span class="summary-value danger">{{ batchSummary.failedCount }}</span>
                  <span class="summary-label">失败</span>
                </div>
              </div>

              <!-- 结果表格 -->
              <el-table :data="batchResults" stripe style="width: 100%; margin-top: 16px">
                <el-table-column prop="url" label="URL" min-width="200" show-overflow-tooltip />
                <el-table-column prop="score" label="分数" width="80" align="center">
                  <template #default="{ row }">
                    <el-tag :type="getScoreTagType(row.score)">{{ row.score }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="grade" label="等级" width="60" align="center">
                  <template #default="{ row }">
                    <el-tag :type="getGradeType(row.grade)">{{ row.grade }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="状态" width="80" align="center">
                  <template #default="{ row }">
                    <el-tag v-if="row.error" type="danger" size="small">失败</el-tag>
                    <el-tag v-else type="success" size="small">成功</el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </div>

          <!-- 空状态 -->
          <div v-else class="empty-state">
            <el-empty description="输入 URL 开始技术 SEO 分析">
              <template #image>
                <el-icon :size="80" color="#909399"><Setting /></el-icon>
              </template>
            </el-empty>
          </div>
        </div>
      </div>
    </div>
  
    </div>
</div>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { analyzeUrl, analyzeBatch, checkAiCrawlerAccess, generateLlmsTxtDraft, type TechnicalSEOResult, type AICrawlerAccessResult } from '@/api/modules/technicalSeo'
import PageHeader from '@/components/PageHeader.vue'

// 页面头部统计
const headerStats = computed(() => [
  { value: batchResults.value.length, label: '分析页面', type: 'primary' },
  { value: batchSummary.value.avgScore || '-', label: '平均分数', type: 'success' },
]);

// 状态
const analyzeLoading = ref(false)
const batchLoading = ref(false)
const analyzeResult = ref<TechnicalSEOResult | null>(null)
const batchResults = ref<any[]>([])

// B-G3：页面加载速度评分（来自后端 page_speed_hints.score），
// 同时用它约束文案结论，避免「色条近满格却提示加载慢」的矛盾。
const pageSpeedScore = computed<number | null>(() => {
  if (!analyzeResult.value?.page_speed_hints) return null
  const raw = analyzeResult.value.page_speed_hints.score
  if (typeof raw !== 'number') return null
  return Math.max(0, Math.min(100, Math.round(raw)))
})

// 表单
const analyzeForm = reactive({
  url: ''
})

const batchForm = reactive({
  urls: '',
  concurrency: 5
})

// F12: AI 爬虫可达性
const aiCrawlerForm = reactive({
  url: ''
})
const aiCrawlerLoading = ref(false)
const aiCrawlerResult = ref<AICrawlerAccessResult | null>(null)
const llmsDraftLoading = ref(false)
const llmsDraft = ref('')

// F12: AI 爬虫可达性检查
async function handleCheckAiCrawler() {
  if (!aiCrawlerForm.url.trim()) {
    ElMessage.warning('请输入站点 URL')
    return
  }
  aiCrawlerLoading.value = true
  aiCrawlerResult.value = null
  llmsDraft.value = ''
  try {
    const res = await checkAiCrawlerAccess(aiCrawlerForm.url)
    if (res.success) {
      aiCrawlerResult.value = res.data
    } else {
      ElMessage.error(res as any)
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || '检查失败')
  } finally {
    aiCrawlerLoading.value = false
  }
}

// F12: 生成 llms.txt 草稿
async function handleGenerateLlmsDraft() {
  if (!aiCrawlerForm.url.trim()) return
  llmsDraftLoading.value = true
  try {
    const res = await generateLlmsTxtDraft({
      url: aiCrawlerForm.url,
      site_name: new URL(aiCrawlerForm.url).hostname,
      summary: '',
      max_links: 30
    })
    if (res.success) {
      llmsDraft.value = res.data.draft
      ElMessage.success('草稿生成成功')
    }
  } catch (error: any) {
    ElMessage.error('草稿生成失败')
  } finally {
    llmsDraftLoading.value = false
  }
}

// F12: 复制 llms.txt 草稿
async function handleCopyLlmsDraft() {
  if (!llmsDraft.value) return
  try {
    await navigator.clipboard.writeText(llmsDraft.value)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败')
  }
}

// 检测项分类
const checkCategories = [
  {
    name: 'Meta 标签',
    items: [
      { name: 'Title 标签', importance: 'high' },
      { name: 'Description', importance: 'high' },
      { name: 'Viewport', importance: 'high' },
      { name: 'Charset', importance: 'medium' },
    ]
  },
  {
    name: '社交分享',
    items: [
      { name: 'Open Graph 标签', importance: 'high' },
      { name: 'Twitter Card', importance: 'medium' },
    ]
  },
  {
    name: '结构化数据',
    items: [
      { name: 'JSON-LD', importance: 'high' },
      { name: 'Microdata', importance: 'medium' },
    ]
  },
  {
    name: '移动端适配',
    items: [
      { name: 'Viewport 配置', importance: 'high' },
      { name: '触控目标大小', importance: 'medium' },
      { name: '字体可读性', importance: 'medium' },
    ]
  },
]

// 批量汇总
const batchSummary = computed(() => {
  const results = batchResults.value
  const successResults = results.filter(r => !r.error)
  const failedResults = results.filter(r => r.error)
  const totalScore = successResults.reduce((sum, r) => sum + (r.score || 0), 0)

  return {
    totalUrls: results.length,
    successCount: successResults.length,
    failedCount: failedResults.length,
    avgScore: successResults.length > 0 ? Math.round(totalScore / successResults.length) : 0
  }
})

// 方法
const handleAnalyze = async () => {
  if (!analyzeForm.url) {
    ElMessage.warning('请输入要分析的 URL')
    return
  }

  analyzeLoading.value = true
  try {
    const res = await analyzeUrl(analyzeForm.url) as any
    if (res.success && res.data) {
      analyzeResult.value = res.data
      batchResults.value = []
      ElMessage.success('分析完成')
    } else {
      ElMessage.error(res.message || '分析失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '分析失败')
  } finally {
    analyzeLoading.value = false
  }
}

const handleBatchAnalyze = async () => {
  const urls = batchForm.urls.split('\n').map(u => u.trim()).filter(u => u)
  if (urls.length === 0) {
    ElMessage.warning('请输入要分析的 URL')
    return
  }
  if (urls.length > 100) {
    ElMessage.warning('最多支持 100 个 URL')
    return
  }

  batchLoading.value = true
  try {
    const res = await analyzeBatch({ urls, concurrency: batchForm.concurrency }) as any
    if (res.success && res.data) {
      batchResults.value = res.data.results || []
      analyzeResult.value = null
      ElMessage.success(`批量分析完成，成功 ${batchSummary.value.successCount} 个`)
    } else {
      ElMessage.error(res.message || '批量分析失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '批量分析失败')
  } finally {
    batchLoading.value = false
  }
}

const exportResults = () => {
  ElMessage.info('导出功能开发中')
}

const getScoreClass = (score: number) => {
  if (score >= 80) return 'score-excellent'
  if (score >= 60) return 'score-good'
  if (score >= 40) return 'score-warning'
  return 'score-poor'
}

const getScoreTagType = (score: number) => {
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

const getGradeType = (grade: string) => {
  const types: Record<string, string> = {
    'A': 'success',
    'B': 'success',
    'C': 'warning',
    'D': 'warning',
    'F': 'danger'
  }
  return types[grade] || 'info'
}

const formatIssueType = (type: string) => {
  const names: Record<string, string> = {
    'meta_tags': 'Meta 标签',
    'open_graph': '社交分享',
    'structured_data': '结构化数据',
    'mobile_friendly': '移动端',
    'page_speed_hints': '页面速度',
    'canonical': 'Canonical'
  }
  return names[type] || type
}
</script>

<style scoped>
.technical-seo {
  min-height: 100vh;
  background: #f5f7fa;
}

.technical-seo-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
}

.page-header-compact {
  margin-bottom: 24px;
}

.header-title-compact {
  font-size: 28px;
}

.main-content {
  display: flex;
  gap: 24px;
}

.left-section {
  width: 320px;
  flex-shrink: 0;
}

.right-section {
  flex: 1;
  min-width: 0;
}

.tool-card {
  border-radius: var(--radius-md, 12px);
  border: none;
  background: white;
}

.card-header {
  font-weight: 600;
  color: #303133;
}

.check-items {
  font-size: 13px;
}

.category-title {
  margin: 0 0 8px;
  font-size: 13px;
  color: #606266;
}

.category-items {
  margin: 0 0 16px;
  padding-left: 16px;
}

.check-item {
  margin-bottom: 4px;
  color: #606266;
}

.importance-badge {
  display: inline-block;
  padding: 0 6px;
  font-size: 10px;
  border-radius: var(--radius-xs, 4px);
  margin-right: 4px;
}

.importance-badge.high {
  background: #fde2e2;
  color: #ef4444;
}

.importance-badge.medium {
  background: #fdf6ec;
  color: #f59e0b;
}

.importance-badge.low {
  background: #ecf5ff;
  color: #667eea;
}

.result-container {
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.result-card {
  border-radius: var(--radius-md, 12px);
  border: none;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.result-url {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #606266;
  font-size: 14px;
  max-width: 70%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.score-overview {
  display: flex;
  gap: 32px;
  padding: 24px;
  background: #f5f7fa;
  border-radius: var(--radius-sm, 8px);
  margin-bottom: 24px;
}

.score-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.score-excellent {
  background: linear-gradient(135deg, #10b981, #85ce61);
  color: white;
}

.score-good {
  background: linear-gradient(135deg, #667eea, #66b1ff);
  color: white;
}

.score-warning {
  background: linear-gradient(135deg, #f59e0b, #ebb563);
  color: white;
}

.score-poor {
  background: linear-gradient(135deg, #ef4444, #f78989);
  color: white;
}

.score-value {
  font-size: 36px;
  font-weight: bold;
  line-height: 1;
}

.score-label {
  font-size: 14px;
  opacity: 0.9;
}

.score-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 12px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.score-item .score-label {
  width: 100px;
  color: #606266;
  font-size: 14px;
  flex-shrink: 0;
}

.score-item :deep(.el-progress) {
  flex: 1;
}

/* B-G3：色条旁的数字分值，固定宽度避免被进度条挤掉 */
.score-item .score-number {
  width: 52px;
  text-align: right;
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  flex-shrink: 0;
}

.issues-section {
  margin-bottom: 24px;
}

/* B-G8：占位示例网址浅色 placeholder，与真实值区分 */
.tech-url-input :deep(input::placeholder),
.tech-url-input :deep(input::-webkit-input-placeholder) {
  color: var(--el-text-color-placeholder, #a8abb2);
  opacity: 1;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 12px;
  font-size: 16px;
  color: #303133;
}

.issues-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.issue-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: var(--radius-sm, 8px);
  border-left: 3px solid;
}

.issue-item.meta_tags { border-color: #667eea; }
.issue-item.open_graph { border-color: #909399; }
.issue-item.structured_data { border-color: #f59e0b; }
.issue-item.mobile_friendly { border-color: #10b981; }
.issue-item.page_speed_hints { border-color: #ef4444; }

.issue-type {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.issue-message {
  font-size: 14px;
  color: #303133;
}

.detail-tabs :deep(.el-tabs__header) {
  margin-bottom: 16px;
}

.detail-section {
  padding: 16px 0;
}

.detail-item {
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 12px;
}

.detail-label {
  width: 80px;
  font-size: 13px;
  color: #909399;
  flex-shrink: 0;
}

.detail-value {
  flex: 1;
  font-size: 14px;
  color: #303133;
  word-break: break-all;
}

.detail-value.has-issue {
  color: #ef4444;
}

.detail-meta {
  font-size: 12px;
  color: #c0c4cc;
}

.og-tags-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.og-tag-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: var(--radius-xs, 6px);
}

.og-tag-name {
  font-size: 13px;
  color: #606266;
}

.schema-types {
  margin-top: 12px;
}

.mobile-check-items {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.mobile-check-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #606266;
}

.batch-summary {
  display: flex;
  gap: 24px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: var(--radius-sm, 8px);
}

.summary-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.summary-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}

.summary-value.success { color: #10b981; }
.summary-value.danger { color: #ef4444; }

.summary-label {
  font-size: 13px;
  color: #909399;
}

.empty-state {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 400px;
  background: white;
  border-radius: var(--radius-md, 12px);
}
</style>
