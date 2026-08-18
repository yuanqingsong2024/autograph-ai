<template>
  <div class="keyword-research page-background">
    <div class="keyword-research-container">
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
              关键词研究
            </h1>
            <p class="header-subtitle header-subtitle-compact">
              挖掘关键词机会，分析竞争难度，发现内容缺口
            </p>
          </div>
        </div>
      </div>

      <!-- 主内容区域 -->
      <div class="main-content">
        <!-- 左侧：搜索和工具 -->
        <div class="left-section">
          <!-- 关键词挖掘 -->
          <el-card class="input-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>关键词挖掘</span>
              </div>
            </template>
            <el-form :model="form" label-position="top">
              <el-form-item label="种子关键词">
                <el-input
                  v-model="form.seed_keyword"
                  placeholder="输入核心关键词，如：SEO优化"
                  clearable
                  @keyup.enter="handleExpand"
                >
                  <template #prefix>
                    <el-icon><Search /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              <el-form-item label="语言">
                <el-radio-group v-model="form.language">
                  <el-radio label="zh">中文</el-radio>
                  <el-radio label="en">英文</el-radio>
                </el-radio-group>
              </el-form-item>
              <el-form-item label="最大结果数">
                <el-slider v-model="form.max_results" :min="10" :max="200" :step="10" show-stops />
              </el-form-item>
              <el-button type="primary" :loading="loading" @click="handleExpand" style="width: 100%">
                <el-icon v-if="!loading"><Search /></el-icon>
                开始挖掘
              </el-button>
            </el-form>
          </el-card>

          <!-- 快速分析 -->
          <el-card class="input-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>关键词难度分析</span>
              </div>
            </template>
            <el-form :model="difficultyForm" label-position="top">
              <el-form-item label="关键词">
                <el-input
                  v-model="difficultyForm.keyword"
                  placeholder="输入要分析的关键词"
                  clearable
                  @keyup.enter="handleAnalyzeDifficulty"
                />
              </el-form-item>
              <el-form-item label="竞争对手 URL（可选）">
                <el-input
                  v-model="difficultyForm.target_url"
                  placeholder="https://competitor.com"
                  clearable
                />
              </el-form-item>
              <el-button type="warning" :loading="difficultyLoading" @click="handleAnalyzeDifficulty" style="width: 100%">
                <el-icon v-if="!difficultyLoading"><DataAnalysis /></el-icon>
                分析难度
              </el-button>
            </el-form>
          </el-card>

          <!-- 关键词分组 -->
          <el-card class="input-card" shadow="never" style="margin-top: 16px">
            <template #header>
              <div class="card-header">
                <span>关键词分组</span>
              </div>
            </template>
            <el-form label-position="top">
              <el-form-item label="输入关键词（每行一个）">
                <el-input
                  v-model="groupKeywordsText"
                  type="textarea"
                  :rows="4"
                  placeholder="SEO优化&#10;网站排名&#10;关键词研究&#10;..."
                />
              </el-form-item>
              <el-form-item label="分组策略">
                <el-select v-model="groupStrategy" style="width: 100%">
                  <el-option label="语义相似度" value="semantic" />
                  <el-option label="搜索意图" value="intent" />
                  <el-option label="主题分类" value="topic" />
                </el-select>
              </el-form-item>
              <el-button type="success" :loading="groupLoading" @click="handleGroupKeywords" style="width: 100%">
                <el-icon v-if="!groupLoading"><Collection /></el-icon>
                分组关键词
              </el-button>
            </el-form>
          </el-card>
        </div>

        <!-- 右侧：结果展示 -->
        <div class="right-section">
          <!-- 概览统计 -->
          <el-row :gutter="16" v-if="result.expansion">
            <el-col :span="8">
              <el-card class="stat-card" shadow="hover">
                <div class="stat-value">{{ result.expansion.total_count }}</div>
                <div class="stat-label">关键词总数</div>
              </el-card>
            </el-col>
            <el-col :span="8">
              <el-card class="stat-card" shadow="hover">
                <div class="stat-value">{{ result.expansion.long_tail?.length || 0 }}</div>
                <div class="stat-label">长尾词</div>
              </el-card>
            </el-col>
            <el-col :span="8">
              <el-card class="stat-card" shadow="hover">
                <div class="stat-value">{{ result.expansion.questions?.length || 0 }}</div>
                <div class="stat-label">问答词</div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 核心关键词 -->
          <el-card class="result-card" shadow="never" v-if="result.expansion?.keywords?.length">
            <template #header>
              <div class="card-header">
                <span>核心关键词</span>
                <el-tag type="info">{{ result.expansion.keywords.length }} 个</el-tag>
              </div>
            </template>
            <div class="keyword-tags">
              <el-tag
                v-for="kw in result.expansion.keywords"
                :key="kw"
                class="keyword-tag"
                @click="handleAnalyzeSingle(kw)"
              >
                {{ kw }}
              </el-tag>
            </div>
          </el-card>

          <!-- 长尾关键词 -->
          <el-card class="result-card" shadow="never" v-if="result.expansion?.long_tail?.length">
            <template #header>
              <div class="card-header">
                <span>长尾关键词</span>
                <el-tag type="success">{{ result.expansion.long_tail.length }} 个</el-tag>
              </div>
            </template>
            <div class="keyword-tags">
              <el-tag
                v-for="kw in result.expansion.long_tail"
                :key="kw"
                type="success"
                class="keyword-tag"
                @click="handleAnalyzeSingle(kw)"
              >
                {{ kw }}
              </el-tag>
            </div>
          </el-card>

          <!-- 问答关键词 -->
          <el-card class="result-card" shadow="never" v-if="result.expansion?.questions?.length">
            <template #header>
              <div class="card-header">
                <span>问答关键词</span>
                <el-tag type="warning">{{ result.expansion.questions.length }} 个</el-tag>
              </div>
            </template>
            <div class="keyword-tags">
              <el-tag
                v-for="kw in result.expansion.questions"
                :key="kw"
                type="warning"
                class="keyword-tag"
              >
                {{ kw }}
              </el-tag>
            </div>
          </el-card>

          <!-- 难度分析结果 -->
          <el-card class="result-card" shadow="never" v-if="difficultyResult.keyword">
            <template #header>
              <div class="card-header">
                <span>难度分析：{{ difficultyResult.keyword }}</span>
              </div>
            </template>
            <div class="difficulty-result">
              <div class="difficulty-score">
                <el-progress
                  type="circle"
                  :percentage="difficultyResult.difficulty_score || 0"
                  :color="getDifficultyColor(difficultyResult.difficulty_level)"
                  :width="120"
                >
                  <template #default>
                    <div class="score-content">
                      <span class="score-value">{{ difficultyResult.difficulty_score || 0 }}</span>
                      <span class="score-label">{{ getDifficultyLabel(difficultyResult.difficulty_level) }}</span>
                    </div>
                  </template>
                </el-progress>
              </div>
              <div class="difficulty-details">
                <div class="detail-item">
                  <span class="detail-label">搜索结果数：</span>
                  <span class="detail-value">{{ difficultyResult.search_results_count || 0 }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">顶级竞争对手：</span>
                  <span class="detail-value">{{ difficultyResult.top_domains?.slice(0, 3).join(', ') || '无' }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">大品牌占据：</span>
                  <el-tag :type="difficultyResult.competition_indicators?.has_big_brands ? 'danger' : 'success'" size="small">
                    {{ difficultyResult.competition_indicators?.has_big_brands ? '是' : '否' }}
                  </el-tag>
                </div>
              </div>
            </div>
            <div class="suggestions" v-if="difficultyResult.suggestions?.length">
              <h4>优化建议</h4>
              <ul>
                <li v-for="s in difficultyResult.suggestions" :key="s">{{ s }}</li>
              </ul>
            </div>
          </el-card>

          <!-- 分组结果 -->
          <el-card class="result-card" shadow="never" v-if="groupResult.groups?.length">
            <template #header>
              <div class="card-header">
                <span>关键词分组</span>
                <el-tag type="info">{{ groupResult.groups.length }} 组</el-tag>
              </div>
            </template>
            <el-collapse>
              <el-collapse-item
                v-for="(group, index) in groupResult.groups"
                :key="index"
                :title="group.name"
              >
                <template #title>
                  <span class="group-title">{{ group.name }}</span>
                  <el-tag v-if="group.intent" size="small" type="info">{{ group.intent }}</el-tag>
                </template>
                <div class="keyword-tags">
                  <el-tag
                    v-for="kw in group.keywords"
                    :key="kw"
                    class="keyword-tag"
                  >
                    {{ kw }}
                  </el-tag>
                </div>
              </el-collapse-item>
            </el-collapse>
          </el-card>

          <!-- 初始状态 -->
          <el-empty v-if="!loading && !result.expansion && !difficultyResult.keyword && !groupResult.groups?.length" description="输入关键词开始研究">
            <template #image>
              <el-icon :size="60"><Search /></el-icon>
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
import { Search, DataAnalysis, Collection } from '@element-plus/icons-vue'
import {
  keywordResearchApi,
  type KeywordExpansionResult,
  type KeywordDifficultyResult,
  type KeywordGroupResult,
  getDifficultyLabel,
  getDifficultyColor
} from '@/api/modules/keywordResearch'

// 表单数据
const form = reactive({
  seed_keyword: '',
  language: 'zh' as 'zh' | 'en',
  max_results: 50
})

const difficultyForm = reactive({
  keyword: '',
  target_url: ''
})

const groupKeywordsText = ref('')
const groupStrategy = ref('semantic')

// 加载状态
const loading = ref(false)
const difficultyLoading = ref(false)
const groupLoading = ref(false)

// 结果数据
const result = reactive<{ expansion: KeywordExpansionResult | null }>({
  expansion: null
})

const difficultyResult = reactive<KeywordDifficultyResult>({
  keyword: '',
  difficulty_score: 0,
  difficulty_level: 'medium',
  search_results_count: 0,
  top_domains: [],
  competition_indicators: {
    has_big_brands: false,
    ad_count: 0,
    avg_domain_authority: 0
  },
  suggestions: []
})

const groupResult = reactive<KeywordGroupResult>({
  groups: [],
  uncategorized: []
})

// 处理关键词扩展
async function handleExpand() {
  if (!form.seed_keyword.trim()) {
    ElMessage.warning('请输入种子关键词')
    return
  }

  loading.value = true
  try {
    const response = await keywordResearchApi.expand({
      seed_keyword: form.seed_keyword.trim(),
      max_results: form.max_results,
      language: form.language
    })
    result.expansion = response.data
    ElMessage.success(`成功挖掘 ${response.data.total_count} 个关键词`)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '关键词扩展失败')
  } finally {
    loading.value = false
  }
}

// 处理难度分析
async function handleAnalyzeDifficulty() {
  if (!difficultyForm.keyword.trim()) {
    ElMessage.warning('请输入要分析的关键词')
    return
  }

  difficultyLoading.value = true
  try {
    const response = await keywordResearchApi.analyzeDifficulty({
      keyword: difficultyForm.keyword.trim(),
      target_url: difficultyForm.target_url.trim() || undefined
    })
    Object.assign(difficultyResult, response.data)
    ElMessage.success('难度分析完成')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '难度分析失败')
  } finally {
    difficultyLoading.value = false
  }
}

// 处理关键词分组
async function handleGroupKeywords() {
  const keywords = groupKeywordsText.value
    .split('\n')
    .map(k => k.trim())
    .filter(k => k.length > 0)

  if (keywords.length < 2) {
    ElMessage.warning('请至少输入 2 个关键词')
    return
  }

  groupLoading.value = true
  try {
    const response = await keywordResearchApi.group({
      keywords,
      strategy: groupStrategy.value as 'semantic' | 'intent' | 'topic'
    })
    Object.assign(groupResult, response.data)
    ElMessage.success(`成功将关键词分为 ${response.data.groups.length} 组`)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '关键词分组失败')
  } finally {
    groupLoading.value = false
  }
}

// 单个关键词分析
function handleAnalyzeSingle(keyword: string) {
  difficultyForm.keyword = keyword
  handleAnalyzeDifficulty()
}
</script>

<style scoped>
.keyword-research {
  min-height: 100vh;
  padding: 0;
}

.keyword-research-container {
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

.input-card {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 12px;
}

.result-card {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 12px;
}

.stat-card {
  text-align: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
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

.keyword-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.keyword-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.keyword-tag:hover {
  transform: scale(1.05);
}

.difficulty-result {
  display: flex;
  gap: 32px;
  align-items: center;
}

.difficulty-score {
  flex-shrink: 0;
}

.score-content {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.score-value {
  font-size: 28px;
  font-weight: bold;
}

.score-label {
  font-size: 12px;
  color: #666;
}

.difficulty-details {
  flex: 1;
}

.detail-item {
  margin-bottom: 8px;
}

.detail-label {
  color: #666;
}

.detail-value {
  font-weight: 500;
}

.suggestions {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #eee;
}

.suggestions h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
}

.suggestions ul {
  margin: 0;
  padding-left: 20px;
}

.suggestions li {
  margin-bottom: 4px;
  color: #666;
}

.group-title {
  font-weight: 500;
}

@media (max-width: 1024px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}
</style>
