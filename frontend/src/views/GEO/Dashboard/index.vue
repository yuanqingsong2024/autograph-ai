<template>
  <div class="geo-dashboard page-background">
    <div class="page-track page-track--wide">
    <div class="dashboard-container">
      <div class="main-content-area">

        <PageHeader
          title="GEO 仪表盘"
          subtitle="品牌在 AI 搜索平台的表现概览"
          :icon="Monitor"
          :stats="headerStats"
          :compact="true"
        />

        <!-- P1: 数据可信度 - 元信息栏 -->
        <div class="meta-bar" v-if="!loading">
          <div class="meta-item">
            <el-icon><Clock /></el-icon>
            <span>数据更新：{{ dataUpdateText }}</span>
            <!-- C-S6：加载失败/超时时给重试入口 -->
            <el-button
              v-if="loadFailed || loadTimedOut"
              link
              type="primary"
              size="small"
              @click="loadData"
            >重试</el-button>
          </div>
          <div class="meta-item" v-if="totalSampleSize > 0">
            <el-icon><Document /></el-icon>
            <span>样本量：{{ totalSampleSize.toLocaleString() }} 条</span>
          </div>
          <div class="meta-item">
            <el-icon><InfoFilled /></el-icon>
            <el-tooltip content="GEO 评分基于 AI 平台对品牌内容的引用频率、情感倾向和 E-E-A-T 信号综合计算，满分 100 分">
              <span>评分口径：AI 引用 × 情感权重 × E-E-A-T</span>
            </el-tooltip>
          </div>
        </div>

        <!-- P1: 总 GEO 可见度主卡 + 趋势 -->
        <div class="summary-row">
          <el-card class="summary-card" shadow="hover">
            <div class="summary-main">
              <div class="summary-score">
                <span class="score-value">{{ summary.avg_geo_score.toFixed(1) }}</span>
                <span class="score-unit">分</span>
              </div>
              <div class="summary-trend" :class="getTrendClass">
                <el-icon v-if="geoTrend > 0"><Top /></el-icon>
                <el-icon v-else-if="geoTrend < 0"><Bottom /></el-icon>
                <span>{{ Math.abs(geoTrend).toFixed(1) }}% {{ geoTrend > 0 ? '↑' : geoTrend < 0 ? '↓' : '→' }}</span>
                <span class="trend-label">较上周</span>
              </div>
            </div>
            <div class="summary-meta">
              <span class="meta-label">GEO 可见度综合评分</span>
              <!-- C-S6：0.0 分必须区分「真实无数据」还是「加载失败」，二者不可混同 -->
              <span class="meta-sub" v-if="loadFailed">加载失败，请点上方「重试」</span>
              <span class="meta-sub" v-else-if="loadTimedOut">加载超时，请点上方「重试」</span>
              <span class="meta-sub" v-else-if="totalSampleSize === 0">暂无足够样本（真实无数据）</span>
            </div>
          </el-card>

          <!-- 摘要统计 -->
          <div class="stat-cards">
            <div class="stat-mini">
              <span class="stat-val">{{ summary.brand_mentions_this_week }}</span>
              <span class="stat-lbl">本周引用</span>
            </div>
            <div class="stat-mini">
              <span class="stat-val">{{ summary.ai_citations }}</span>
              <span class="stat-lbl">AI 引用</span>
            </div>
            <div class="stat-mini">
              <span class="stat-val">{{ summary.total_content }}</span>
              <span class="stat-lbl">监测内容</span>
            </div>
          </div>
        </div>

        <!-- P1: E-E-A-T 评分卡（含变化） -->
        <el-card class="eeat-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>E-E-A-T 评分</span>
              <span class="card-sub">满分 100，按权重影响综合评分</span>
            </div>
          </template>
          <div class="eeat-grid" v-if="eeatLoaded">
            <div
              v-for="item in eeatItems"
              :key="item.key"
              class="eeat-item"
            >
              <div class="eeat-header">
                <span class="eeat-label">{{ item.label }}</span>
                <span class="eeat-change" :class="getChangeClass(item.change)">
                  {{ item.change > 0 ? '+' : '' }}{{ item.change.toFixed(1) }}%
                </span>
              </div>
              <div class="eeat-score-row">
                <span class="eeat-score">{{ eeat[item.key] }}%</span>
                <el-progress
                  :percentage="eeat[item.key]"
                  :show-text="false"
                  :stroke-width="6"
                  :color="getEeatColor(eeat[item.key])"
                />
              </div>
              <el-button
                size="small"
                text
                class="eeat-evidence-btn"
                @click="showEvidence(item.key)"
              >
                查看证据
                <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </div>
          <!-- P2: 空态（C-G3：原先 el-empty 撑出 ~311px 近空白卡，改为紧凑引导块） -->
          <div v-else class="eeat-empty" data-testid="eeat-empty">
            <p class="eeat-empty__title">
              <el-icon><InfoFilled /></el-icon>
              暂无足够样本计算 E-E-A-T
            </p>
            <p class="eeat-empty__desc">
              E-E-A-T 只用「已完成的 AI 采样结果」计算。先创建追踪器并跑一次采样，
              系统就会按经验、专业、权威、可信四个维度给出评分与变化。
            </p>
            <el-button link type="primary" @click="goCreateTracker">
              去创建追踪器
              <el-icon><ArrowRight /></el-icon>
            </el-button>
          </div>
        </el-card>

        <!-- 平台表现 + 最近引用（双栏） -->
        <div class="lower-section">

          <!-- P1/P2: 平台表现 -->
          <el-card class="platforms-card" shadow="hover">
            <template #header>
              <div class="card-header">
                <span>AI 平台表现</span>
                <!-- P2: 时间范围筛选 -->
                <div class="time-filter">
                  <el-radio-group v-model="timeRange" size="small" @change="loadPlatforms">
                    <el-radio-button value="7">7天</el-radio-button>
                    <el-radio-button value="30">30天</el-radio-button>
                    <el-radio-button value="90">90天</el-radio-button>
                  </el-radio-group>
                </div>
              </div>
            </template>

            <!-- P1: 平台网格 -->
            <div class="platforms-list" v-if="platforms.length">
              <div
                v-for="p in platforms"
                :key="p.platform"
                class="platform-item"
              >
                <div class="platform-header">
                  <span class="platform-name">{{ p.platform }}</span>
                  <el-tag size="small" :type="p.cited ? 'success' : 'info'">
                    {{ p.cited ? '已引用' : '未引用' }}
                  </el-tag>
                </div>
                <div class="platform-sentiment">
                  <span class="sentiment-pos">{{ p.positive }} ↑ 正</span>
                  <span class="sentiment-neg">{{ p.negative }} ↓ 负</span>
                  <span class="sentiment-neu">{{ p.neutral }} → 中</span>
                </div>
                <div class="platform-sample" v-if="p.sample_size">
                  样本 {{ p.sample_size }} 条
                </div>
              </div>
            </div>
            <el-empty v-else-if="!loadingPlatforms" description="暂无平台数据" :image-size="60" />
            <div v-if="loadingPlatforms" class="loading-placeholder">
              <el-icon class="is-loading"><Loading /></el-icon> 加载中...
            </div>
          </el-card>

          <!-- P2: 最近引用 -->
          <el-card class="mentions-card" shadow="hover">
            <template #header>
              <div class="card-header">
                <span>最近引用</span>
                <el-badge :value="mentions.length" type="primary" />
              </div>
            </template>

            <div class="mentions-list" v-if="mentions.length">
              <div
                v-for="m in mentions"
                :key="m.id"
                class="mention-item"
              >
                <!-- P2: 平台徽标 + 查询词 -->
                <div class="mention-header">
                  <el-tag size="small" type="info">{{ m.platform }}</el-tag>
                  <span class="mention-query">"{{ m.query }}"</span>
                </div>
                <!-- P2: 引用片段 -->
                <div class="mention-excerpt">{{ m.content_excerpt }}</div>
                <!-- P2: 元信息 + 操作 -->
                <div class="mention-footer">
                  <div class="mention-meta">
                    <el-tag
                      :type="m.sentiment === 'positive' ? 'success' : m.sentiment === 'negative' ? 'danger' : 'info'"
                      size="small"
                    >
                      {{ m.sentiment === 'positive' ? '正面' : m.sentiment === 'negative' ? '负面' : '中性' }}
                    </el-tag>
                    <span class="mention-time">{{ formatTime(m.created_at) }}</span>
                  </div>
                  <div class="mention-actions">
                    <el-button size="small" text @click="viewEvidence(m)">
                      详情
                    </el-button>
                    <!-- P2: 负面引用标记处理 -->
                    <el-button
                      v-if="m.sentiment === 'negative'"
                      size="small"
                      text
                      type="warning"
                      @click="markProcessed(m.id)"
                    >
                      标记处理
                    </el-button>
                  </div>
                </div>
              </div>
            </div>
            <!-- P2: 空态 -->
            <el-empty v-else-if="!loadingMentions" description="暂无引用记录" :image-size="60" />
            <!-- P2: 加载态 -->
            <div v-if="loadingMentions" class="loading-placeholder">
              <el-icon class="is-loading"><Loading /></el-icon> 加载中...
            </div>
          </el-card>

        </div>

      </div>
    </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { Monitor, Clock, Document, InfoFilled, Top, Bottom, ArrowRight, Loading } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { geoDashboard } from '@/api/modules/geoDashboard'
import { getEEATSummary } from '@/api/modules/geoEeat'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'

const router = useRouter()

const loading = ref(true)
const mentions = ref<any[]>([])
const platforms = ref<any[]>([])
const loadingPlatforms = ref(false)
const loadingMentions = ref(false)
const timeRange = ref('30')
const lastUpdated = ref('')
const totalSampleSize = ref(0)
const geoTrend = ref(0) // 较上周变化百分比
// C-S6：区分「加载失败」与「真实无数据」；并做加载超时兜底 + 重试
const loadFailed = ref(false)
const loadTimedOut = ref(false)
// C-S6：加载超时（12s）兜底——避免「数据更新：加载中...」永不消失
const LOAD_TIMEOUT_MS = 12000

const dataUpdateText = computed(() => {
  if (loading.value) return '加载中...'
  if (loadTimedOut.value) return '加载超时'
  if (loadFailed.value) return '加载失败'
  if (!lastUpdated.value) return '暂无数据更新记录'
  return lastUpdated.value
})

const eeat = reactive({
  experience: 0,
  expertise: 0,
  authoritativeness: 0,
  trustworthiness: 0,
})

// E-E-A-T 变化值（模拟，实际从 API 来）
const eeatChanges = reactive({
  experience: 0,
  expertise: 0,
  authoritativeness: 0,
  trustworthiness: 0,
})

const eeatLoaded = computed(() => eeat.experience + eeat.expertise + eeat.authoritativeness + eeat.trustworthiness > 0)

const eeatItems = computed(() => [
  { key: 'experience' as const, label: 'Experience 经验', change: eeatChanges.experience },
  { key: 'expertise' as const, label: 'Expertise 专业', change: eeatChanges.expertise },
  { key: 'authoritativeness' as const, label: 'Authoritativeness 权威', change: eeatChanges.authoritativeness },
  { key: 'trustworthiness' as const, label: 'Trustworthiness 可信', change: eeatChanges.trustworthiness },
])

const summary = reactive({
  total_content: 0,
  avg_geo_score: 0,
  brand_mentions_this_week: 0,
  ai_citations: 0,
})

const headerStats = computed(() => [
  { value: summary.avg_geo_score.toFixed(1), label: 'GEO 评分', type: 'primary' },
  { value: summary.brand_mentions_this_week, label: '本周引用', type: 'success' },
  { value: summary.ai_citations, label: 'AI 引用', type: 'warning' },
])

// P1: 趋势样式
const getTrendClass = computed(() => {
  if (geoTrend.value > 0) return 'trend-up'
  if (geoTrend.value < 0) return 'trend-down'
  return 'trend-stable'
})

function getChangeClass(change: number): string {
  if (change > 0) return 'change-up'
  if (change < 0) return 'change-down'
  return 'change-stable'
}

// P1: E-E-A-T 进度条颜色
function getEeatColor(score: number): string {
  if (score >= 80) return 'var(--el-color-success)'
  if (score >= 60) return 'var(--el-color-warning)'
  return 'var(--el-color-danger)'
}

// P1: 查看证据（弹窗占位）
function showEvidence(key: string) {
  ElMessage.info(`查看 ${key} 评分证据`)
}

/** C-G3：E-E-A-T 空态引导——直接去创建追踪器，把「空白卡」变成可操作的一步 */
function goCreateTracker() {
  router.push('/geo/ai-visibility')
}

// P2: 查看引用详情
function viewEvidence(mention: any) {
  ElMessage.info(`查看「${mention.query}」引用详情`)
}

// P2: 标记处理（占位，后端实现后可接入）
async function markProcessed(id: number) {
  // TODO: 后端实现后接入 geoDashboard.markProcessed(id)
  mentions.value = mentions.value.map(m => m.id === id ? { ...m, processed: true } : m)
  ElMessage.success('已标记为已处理')
}

// P2: 加载平台数据（时间范围筛选为 UI 状态，后端可扩展）
async function loadPlatforms() {
  loadingPlatforms.value = true
  try {
    const res = await geoDashboard.getPlatforms()
    // BaseResponse 无 code 字段，拦截器已 reject 失败 ⇒ 到此即成功（修 C-S6 全 0）
    if (res) {
      platforms.value = (res.data?.platforms || res.data || []).map((p: any) => ({
        platform: p.platform,
        mentioned: p.mentioned || 0,
        positive: p.positive || 0,
        negative: p.negative || 0,
        neutral: p.neutral || 0,
        cited: p.cited || false,
        sample_size: p.sample_size || 0,
      }))
      totalSampleSize.value = platforms.value.reduce((sum: number, p: any) => sum + (p.sample_size || 0), 0)
    }
  } catch (error) {
    console.error('加载平台数据失败:', error)
  } finally {
    loadingPlatforms.value = false
  }
}

// P2: 加载引用
async function loadMentions() {
  loadingMentions.value = true
  try {
    const res = await geoDashboard.getMentions(10)
    // BaseResponse 无 code 字段，拦截器已 reject 失败 ⇒ 到此即成功
    if (res) {
      mentions.value = res.data?.mentions || []
    }
  } catch (error) {
    console.error('加载引用失败:', error)
  } finally {
    loadingMentions.value = false
  }
}

function formatTime(time: string): string {
  if (!time) return '-'
  const date = new Date(time)
  return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

async function loadData() {
  loading.value = true
  loadFailed.value = false
  loadTimedOut.value = false
  // C-S6：超时兜底——12s 仍未返回则标记超时，避免「加载中...」永不消失
  const timeoutId = setTimeout(() => {
    if (loading.value) {
      loadTimedOut.value = true
      loading.value = false
    }
  }, LOAD_TIMEOUT_MS)
  try {
    const [overviewRes] = await Promise.all([
      geoDashboard.getOverview(),
    ])

    // BaseResponse 无 code 字段（仅 success/message/data），拦截器已 reject 失败
    // ⇒ 到此即成功。原 `overviewRes.code === 200` 恒 false ⇒ 概览永远不渲染（C-S6 根因）。
    if (overviewRes) {
      const data = overviewRes.data
      Object.assign(summary, data?.summary || {})
      if (data?.eeat_average) {
        eeat.experience = data.eeat_average.experience || 0
        eeat.expertise = data.eeat_average.expertise || 0
        eeat.authoritativeness = data.eeat_average.authoritativeness || 0
        eeat.trustworthiness = data.eeat_average.trustworthiness || 0
      }
      if (data?.eeat_changes) {
        Object.assign(eeatChanges, data.eeat_changes)
      }
      if (data?.last_updated) {
        lastUpdated.value = formatTime(data.last_updated)
      }
      if (typeof data?.geo_trend === 'number') {
        geoTrend.value = data.geo_trend
      }
      if (data?.total_sample_size) {
        totalSampleSize.value = data.total_sample_size
      }
    }

    await Promise.all([loadPlatforms(), loadMentions()])
  } catch (error) {
    // C-S6：加载失败必须与「真实无数据」区分（此处为真实失败）
    loadFailed.value = true
    console.error('加载 GEO 数据失败:', error)
  } finally {
    clearTimeout(timeoutId)
    loading.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>

<style scoped lang="scss">
.geo-dashboard {
  min-height: 100vh;
  padding: 0;
  box-sizing: border-box;
}

.dashboard-container {
  max-width: none;
  margin: 0;
  padding: 0;
}

.main-content-area {
  max-width: none;
  margin-left: 0;
  margin-right: 0;
  padding-left: 0;
  padding-right: 0;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.card-sub {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  font-weight: 400;
}

/* P1: 元信息栏 */
.meta-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  padding: 10px 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm);
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* P1: 总评分主卡行 */
.summary-row {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 16px;
  align-items: stretch;
}

.summary-card {
  min-width: 200px;

  .summary-main {
    display: flex;
    align-items: baseline;
    gap: 12px;
    margin-bottom: 8px;
  }

  .summary-score {
    display: flex;
    align-items: baseline;
    gap: 2px;
  }

  .score-value {
    font-size: 48px;
    font-weight: 700;
    color: var(--action-primary);
    line-height: 1;
  }

  .score-unit {
    font-size: 16px;
    color: var(--el-text-color-secondary);
  }

  .summary-trend {
    display: flex;
    align-items: center;
    gap: 2px;
    font-size: 14px;
    font-weight: 600;
    /* C-M3：pill 留内边距不贴边（根因是圆角令牌选错）。
       --radius-full 在 design-system/shadows.css 里被重定义成 50%（供头像等圆形元素），
       用在胶囊上会渲染成椭圆——椭圆最宽处正好在文字所在的垂直中线，
       所以横向 padding 加多大都「贴边」。改用专门的 --radius-pill(9999px) 直边胶囊。 */
    padding: 4px var(--space-2, 16px);
    border-radius: var(--radius-pill, 9999px);

    &.trend-up {
      color: var(--el-color-success);
      background: var(--el-color-success-light-9);
    }

    &.trend-down {
      color: var(--el-color-danger);
      background: var(--el-color-danger-light-9);
    }

    &.trend-stable {
      color: var(--el-text-color-secondary);
      background: var(--el-fill-color);
    }

    .trend-label {
      font-size: 12px;
      font-weight: 400;
      color: var(--el-text-color-secondary);
    }
  }

  .summary-meta {
    .meta-label {
      font-size: 13px;
      color: var(--el-text-color-secondary);
    }

    .meta-sub {
      display: block;
      font-size: 11px;
      color: var(--el-color-warning);
      margin-top: 2px;
    }
  }
}

/* P1: 摘要统计卡片 */
.stat-cards {
  display: flex;
  flex-direction: column;
  gap: 8px;
  justify-content: center;
}

.stat-mini {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm);

  .stat-val {
    font-size: 20px;
    font-weight: 700;
    color: var(--el-text-color-primary);
  }

  .stat-lbl {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

/* E-E-A-T 网格 */
.eeat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(220px, 280px));
  gap: var(--spacing-card-gap, 16px);
  justify-content: start;
}

.eeat-item {
  text-align: left;
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md);
}

.eeat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.eeat-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.eeat-change {
  font-size: 12px;
  font-weight: 600;

  &.change-up { color: var(--el-color-success); }
  &.change-down { color: var(--el-color-danger); }
  &.change-stable { color: var(--el-text-color-secondary); }
}

.eeat-score-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 8px;
}

.eeat-score {
  font-size: 18px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.eeat-evidence-btn {
  font-size: 12px;
  padding: 0;
  margin-top: 4px;
}

/* C-G3：E-E-A-T 空态——紧凑引导块，替代 el-empty 的 ~311px 近空白卡 */
.eeat-empty {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  padding: 4px 0;

  &__title {
    display: flex;
    align-items: center;
    gap: 6px;
    margin: 0;
    font-size: 14px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }

  &__desc {
    margin: 0;
    font-size: 13px;
    line-height: 1.6;
    color: var(--el-text-color-secondary);
    max-width: 640px;
  }
}

/* P1/P2: 双栏布局 */
.lower-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

/* 平台列表 */
.platforms-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.platform-item {
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md);
}

.platform-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.platform-name {
  font-weight: 600;
  color: var(--el-text-color-primary);
  font-size: 13px;
}

.platform-sentiment {
  display: flex;
  gap: 8px;
  font-size: 12px;
}

.sentiment-pos { color: var(--el-color-success); }
.sentiment-neg { color: var(--el-color-danger); }
.sentiment-neu { color: var(--el-text-color-secondary); }

.platform-sample {
  margin-top: 4px;
  font-size: 11px;
  color: var(--el-text-color-placeholder);
}

.time-filter {
  display: flex;
}

/* 引用列表 */
.mentions-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.mention-item {
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md);
}

.mention-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.mention-query {
  font-weight: 500;
  color: var(--el-text-color-primary);
  font-size: 13px;
}

.mention-excerpt {
  font-size: 12px;
  color: var(--el-text-color-regular);
  line-height: 1.5;
  margin-bottom: 8px;
  padding: 8px;
  background: var(--el-bg-color);
  border-radius: 6px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.mention-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mention-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.mention-time {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.mention-actions {
  display: flex;
  gap: 4px;
}

.loading-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 40px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

/* 响应式 */
@media (max-width: 1200px) {
  .eeat-grid {
    grid-template-columns: repeat(2, minmax(220px, 280px));
  }

  .lower-section {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .geo-dashboard {
    padding: 16px 12px 24px;
  }

  .summary-row {
    grid-template-columns: 1fr;
  }

  .eeat-grid {
    grid-template-columns: 1fr;
  }

  .platforms-list {
    grid-template-columns: 1fr;
  }
}
</style>
