<template>
  <div class="ai-search-simulator">
    <!-- 页面标题 -->
    <div class="page-header">
      <h1>AI 搜索结果模拟</h1>
      <p class="page-desc">模拟内容在 AI 搜索引擎（Perplexity、秘塔搜索、天工 AI 等）中的展示效果</p>
    </div>

    <!-- 输入区域 -->
    <el-card class="input-card">
      <template #header>
        <div class="card-header">
          <span>输入内容</span>
          <el-button size="small" @click="loadSample">加载示例</el-button>
        </div>
      </template>
      
      <el-form :model="form" label-width="100px">
        <el-form-item label="内容标题">
          <el-input v-model="form.title" placeholder="输入内容标题" />
        </el-form-item>
        <el-form-item label="内容正文">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="6"
            placeholder="输入要模拟的内容正文..."
          />
        </el-form-item>
        <el-form-item label="搜索关键词">
          <el-input v-model="form.query" placeholder="输入目标搜索关键词" />
        </el-form-item>
        <el-form-item label="内容 URL">
          <el-input v-model="form.url" placeholder="输入内容 URL（可选）" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSimulate" :loading="simulating">
            {{ simulating ? '模拟中...' : '开始模拟' }}
          </el-button>
          <el-button @click="handleCompare" :disabled="!form.content">
            平台对比
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 模拟结果 -->
    <div v-if="results" class="results-section">
      <!-- 汇总信息 -->
      <el-card class="summary-card">
        <template #header>
          <span>模拟结果汇总</span>
        </template>
        <el-row :gutter="20">
          <el-col :span="6">
            <div class="summary-item">
              <span class="summary-value">{{ results.summary.total_platforms }}</span>
              <span class="summary-label">监测平台</span>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="summary-item">
              <span class="summary-value">{{ (results.summary.avg_relevance * 100).toFixed(0) }}%</span>
              <span class="summary-label">平均相关性</span>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="summary-item">
              <span class="summary-value">{{ results.summary.avg_position.toFixed(1) }}</span>
              <span class="summary-label">平均排名</span>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="summary-item">
              <span class="summary-value">{{ results.summary.estimated_total_reach.toFixed(0) }}</span>
              <span class="summary-label">预估触达</span>
            </div>
          </el-col>
        </el-row>
      </el-card>

      <!-- 标签页：AI 响应 / SERP -->
      <el-tabs v-model="activeTab" class="results-tabs">
        <!-- AI 响应模拟 -->
        <el-tab-pane label="AI 响应模拟" name="ai-response">
          <div class="platform-results">
            <el-row :gutter="16">
              <el-col
                v-for="(result, platform) in results.platforms"
                :key="String(platform)"
                :span="12"
                :xs="24"
              >
                <el-card class="platform-card" shadow="hover">
                  <template #header>
                    <div class="platform-header">
                      <span class="platform-name">
                        {{ getPlatformIcon(String(platform)) }} {{ result.ai_response.platform_name }}
                      </span>
                      <el-tag :type="result.ai_response.content_in_response ? 'success' : 'info'" size="small">
                        {{ result.ai_response.content_in_response ? '已包含' : '未包含' }}
                      </el-tag>
                    </div>
                  </template>
                  
                  <div class="platform-metrics">
                    <div class="metric-row">
                      <span class="metric-label">相关性</span>
                      <el-progress
                        :percentage="Math.round(result.ai_response.relevance_score * 100)"
                        :color="getProgressColor(result.ai_response.relevance_score)"
                        :show-text="false"
                        style="flex: 1"
                      />
                      <span class="metric-value">{{ (result.ai_response.relevance_score * 100).toFixed(0) }}%</span>
                    </div>
                    <div class="metric-row">
                      <span class="metric-label">引用概率</span>
                      <el-progress
                        :percentage="Math.round(result.ai_response.citation_probability * 100)"
                        :color="getProgressColor(result.ai_response.citation_probability)"
                        :show-text="false"
                        style="flex: 1"
                      />
                      <span class="metric-value">{{ (result.ai_response.citation_probability * 100).toFixed(0) }}%</span>
                    </div>
                  </div>

                  <div v-if="result.ai_response.mentioned_entities?.length" class="entities-section">
                    <span class="section-label">提及实体：</span>
                    <el-tag
                      v-for="entity in result.ai_response.mentioned_entities.slice(0, 5)"
                      :key="entity"
                      size="small"
                      style="margin-right: 4px"
                    >
                      {{ entity }}
                    </el-tag>
                  </div>

                  <div v-if="result.ai_response.quoted_texts?.length" class="quoted-section">
                    <span class="section-label">引用片段：</span>
                    <div class="quoted-text">{{ result.ai_response.quoted_texts[0] }}</div>
                  </div>

                  <div class="response-excerpt">
                    <span class="section-label">响应摘要：</span>
                    <p class="excerpt-text">{{ result.ai_response.response_excerpt }}</p>
                  </div>
                </el-card>
              </el-col>
            </el-row>
          </div>
        </el-tab-pane>

        <!-- SERP 模拟 -->
        <el-tab-pane label="SERP 模拟" name="serp">
          <el-table :data="serpResults" stripe>
            <el-table-column prop="platform_name" label="平台" width="120">
              <template #default="{ row }">
                <span>{{ getPlatformIcon(row.platform) }} {{ row.platform_name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="position" label="排名" width="80">
              <template #default="{ row }">
                <el-tag :type="getPositionType(row.position)">
                  #{{ row.position }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="click_probability" label="点击率" width="150">
              <template #default="{ row }">
                <el-progress
                  :percentage="Math.round(row.click_probability * 100)"
                  :color="getProgressColor(row.click_probability)"
                />
              </template>
            </el-table-column>
            <el-table-column prop="title_tag" label="标题" min-width="200" show-overflow-tooltip />
            <el-table-column prop="snippet" label="摘要" min-width="250" show-overflow-tooltip />
            <el-table-column prop="url_display" label="URL" width="200" show-overflow-tooltip />
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 平台对比对话框 -->
    <el-dialog v-model="compareDialogVisible" title="平台对比分析" width="900px">
      <el-table v-if="comparisonResults" :data="comparisonResults.ranking" stripe>
        <el-table-column type="index" label="排名" width="60" />
        <el-table-column prop="platform_name" label="平台" width="120">
          <template #default="{ row }">
            {{ getPlatformIcon(row.platform) }} {{ row.platform_name }}
          </template>
        </el-table-column>
        <el-table-column prop="relevance_score" label="相关性" width="150">
          <template #default="{ row }">
            <el-progress
              :percentage="Math.round(row.relevance_score * 100)"
              :color="getProgressColor(row.relevance_score)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="citation_probability" label="引用概率" width="150">
          <template #default="{ row }">
            <el-progress
              :percentage="Math.round(row.citation_probability * 100)"
              :color="getProgressColor(row.citation_probability)"
            />
          </template>
        </el-table-column>
        <el-table-column label="实体提及">
          <template #default="{ row }">
            <span v-if="comparisonResults.platforms[row.platform]?.mentioned_entities?.length">
              {{ comparisonResults.platforms[row.platform].mentioned_entities.slice(0, 3).join(', ') }}
            </span>
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  getAISearchPlatforms,
  simulateAISearch,
  simulateSERP,
  compareAISearchPlatforms,
} from '@/api/modules/aiSearchSimulator'
import type { AISearchPlatform } from '@/api/modules/aiSearchSimulator'

// 状态
const activeTab = ref('ai-response')
const simulating = ref(false)
const compareDialogVisible = ref(false)

// 表单
const form = reactive({
  title: '',
  content: '',
  query: '',
  url: '',
})

// 数据
const platforms = ref<AISearchPlatform[]>([])
const results = ref<any>(null)
const comparisonResults = ref<any>(null)

// 计算 SERP 结果
const serpResults = computed(() => {
  if (!results.value) return []
  return Object.entries(results.value.platforms)
    .map(([platform, data]: [string, any]) => ({
      platform,
      ...data.serp,
    }))
    .filter(r => r.position > 0)
    .sort((a, b) => a.position - b.position)
})

// 加载平台列表
async function loadPlatforms() {
  try {
    const res = await getAISearchPlatforms()
    if (res.data?.platforms) {
      platforms.value = res.data.platforms
    }
  } catch (error) {
    console.error('加载平台列表失败:', error)
  }
}

// 执行模拟
async function handleSimulate() {
  if (!form.content) {
    ElMessage.warning('请输入内容正文')
    return
  }

  simulating.value = true
  try {
    const res = await simulateAISearch({
      content: form.content,
      title: form.title,
      query: form.query,
    })

    if (res.data) {
      results.value = res.data
      ElMessage.success('模拟完成')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '模拟失败')
  } finally {
    simulating.value = false
  }
}

// 平台对比
async function handleCompare() {
  if (!form.content) {
    ElMessage.warning('请输入内容正文')
    return
  }

  try {
    const res = await compareAISearchPlatforms({
      content: form.content,
      title: form.title,
      query: form.query,
    })

    if (res.data) {
      comparisonResults.value = res.data
      compareDialogVisible.value = true
    }
  } catch (error: any) {
    ElMessage.error(error.message || '对比失败')
  }
}

// 加载示例
function loadSample() {
  form.title = '人工智能在医疗领域的应用'
  form.content = `人工智能技术正在彻底改变医疗行业的运作方式。从诊断辅助到药物研发，AI 展现出了巨大的潜力。

首先，在医学影像诊断方面，深度学习算法已经能够准确识别 X 光片、CT 扫描和 MRI 图像中的异常。例如，Google Health 开发的 AI 系统在乳腺癌筛查中的准确率超过了人类放射科医生。

其次，在药物研发领域，AI 大幅缩短了新药上市的时间。传统药物研发需要 10-15 年，而 AI 可以通过分析大量化合物数据，快速筛选出有潜力的候选药物。

此外，AI 还在个性化治疗、疾病预测、健康管理等场景中发挥着重要作用。根据 McKinsey 的报告，AI 在医疗领域的应用每年可为全球节省超过 1000 亿美元的医疗支出。

关键数据：
- 73% 的医院正在使用 AI 技术
- AI 诊断准确率可达 94.5%
- 预计 2025 年医疗 AI 市场规模将达到 1500 亿美元`
  form.query = '人工智能 医疗 应用'
  form.url = 'https://example.com/ai-medical-applications'
}

// 工具函数
function getPlatformIcon(platform: string): string {
  const icons: Record<string, string> = {
    perplexity: '🌐',
    metaso: '🔍',
    tiangong: '🏛️',
    kimi: '🌙',
    you: '👤',
    phind: '💻',
    iask: '❓',
  }
  return icons[platform] || '🤖'
}

function getProgressColor(value: number): string {
  if (value >= 0.7) return '#67c23a'
  if (value >= 0.4) return '#e6a23c'
  return '#909399'
}

function getPositionType(position: number): string {
  if (position <= 3) return 'success'
  if (position <= 5) return 'warning'
  return 'info'
}

// 初始化
onMounted(() => {
  loadPlatforms()
})
</script>

<style scoped>
.ai-search-simulator {
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h1 {
  font-size: 24px;
  margin-bottom: 8px;
}

.page-desc {
  color: #909399;
}

.input-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.results-section {
  margin-top: 20px;
}

.summary-card {
  margin-bottom: 20px;
}

.summary-item {
  text-align: center;
  padding: 16px;
}

.summary-value {
  display: block;
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}

.summary-label {
  display: block;
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}

.results-tabs {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
}

.platform-results {
  padding: 10px 0;
}

.platform-card {
  margin-bottom: 16px;
}

.platform-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.platform-name {
  font-weight: 500;
}

.platform-metrics {
  margin-bottom: 16px;
}

.metric-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.metric-label {
  width: 70px;
  font-size: 13px;
  color: #606266;
}

.metric-value {
  width: 40px;
  text-align: right;
  font-size: 13px;
  font-weight: 500;
}

.entities-section,
.quoted-section,
.response-excerpt {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}

.section-label {
  font-size: 13px;
  color: #909399;
}

.quoted-text {
  font-size: 13px;
  color: #606266;
  font-style: italic;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-top: 8px;
}

.excerpt-text {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  margin-top: 8px;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
}
</style>
