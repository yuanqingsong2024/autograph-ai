<template>
  <div class="geo-dashboard page-background">
    <div class="dashboard-container">
      <div class="main-content-area">
        <PageHeader
          title="GEO 仪表盘"
          subtitle="品牌在 AI 搜索平台的表现概览"
          :icon="Monitor"
          :stats="headerStats"
          :compact="true"
        />

        <!-- E-E-A-T 评分卡 -->
        <div class="eeat-section">
          <el-card class="eeat-card" shadow="hover">
            <template #header>
              <span>E-E-A-T 评分</span>
            </template>
            <div class="eeat-grid">
              <div class="eeat-item">
                <div class="eeat-header">
                  <span class="eeat-label">Experience 经验</span>
                  <span class="eeat-score">{{ eeat.experience }}%</span>
                </div>
                <el-progress :percentage="eeat.experience" :show-text="false" />
              </div>
              <div class="eeat-item">
                <div class="eeat-header">
                  <span class="eeat-label">Expertise 专业</span>
                  <span class="eeat-score">{{ eeat.expertise }}%</span>
                </div>
                <el-progress :percentage="eeat.expertise" :show-text="false" />
              </div>
              <div class="eeat-item">
                <div class="eeat-header">
                  <span class="eeat-label">Authoritativeness 权威</span>
                  <span class="eeat-score">{{ eeat.authoritativeness }}%</span>
                </div>
                <el-progress :percentage="eeat.authoritativeness" :show-text="false" />
              </div>
              <div class="eeat-item">
                <div class="eeat-header">
                  <span class="eeat-label">Trustworthiness 可信</span>
                  <span class="eeat-score">{{ eeat.trustworthiness }}%</span>
                </div>
                <el-progress :percentage="eeat.trustworthiness" :show-text="false" />
              </div>
            </div>
          </el-card>
        </div>

        <!-- 平台表现 -->
        <div class="platforms-section">
          <el-card class="platforms-card" shadow="hover">
            <template #header>
              <span>AI 平台表现</span>
            </template>
            <div class="platforms-list">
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
                  <span class="sentiment-pos">{{ p.positive }} 正</span>
                  <span class="sentiment-neg">{{ p.negative }} 负</span>
                  <span class="sentiment-neu">{{ p.neutral }} 中</span>
                </div>
              </div>
            </div>
          </el-card>
        </div>

        <!-- 最近引用 -->
        <el-card class="mentions-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>最近引用</span>
              <el-badge :value="mentions.length" type="primary" />
            </div>
          </template>
          <div class="mentions-list">
            <div
              v-for="m in mentions"
              :key="m.id"
              class="mention-item"
            >
              <div class="mention-platform">
                <el-tag size="small" type="info">{{ m.platform }}</el-tag>
              </div>
              <div class="mention-query">"{{ m.query }}"</div>
              <div class="mention-excerpt">{{ m.content_excerpt }}</div>
              <div class="mention-meta">
                <el-tag :type="m.sentiment === 'positive' ? 'success' : m.sentiment === 'negative' ? 'danger' : 'info'" size="small">
                  {{ m.sentiment }}
                </el-tag>
                <span class="mention-time">{{ formatTime(m.created_at) }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { Monitor } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { geoDashboard } from '@/api/modules/geoDashboard'

const loading = ref(true)
const mentions = ref<any[]>([])
const platforms = ref<any[]>([])

const eeat = reactive({
  experience: 72,
  expertise: 78,
  authoritativeness: 65,
  trustworthiness: 80,
})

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

function formatTime(time: string): string {
  if (!time) return '-'
  const date = new Date(time)
  return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

async function loadData() {
  loading.value = true
  try {
    const [overviewRes, mentionsRes] = await Promise.all([
      geoDashboard.getOverview(),
      geoDashboard.getMentions(10),
    ])

    if (overviewRes.code === 200) {
      Object.assign(summary, overviewRes.data?.summary || {})
      if (overviewRes.data?.eeat_average) {
        const avg = overviewRes.data.eeat_average
        eeat.experience = avg.experience || 0
        eeat.expertise = avg.expertise || 0
        eeat.authoritativeness = avg.authoritativeness || 0
        eeat.trustworthiness = avg.trustworthiness || 0
      }
      if (overviewRes.data?.platform_performance) {
        platforms.value = overviewRes.data.platform_performance.map((p: any) => ({
          platform: p.platform,
          mentioned: p.mentioned || 0,
          positive: p.positive || 0,
          negative: p.negative || 0,
          neutral: p.neutral || 0,
          cited: p.cited || false,
        }))
      }
    }

    if (mentionsRes.code === 200) {
      mentions.value = mentionsRes.data?.mentions || []
    }
  } catch (error) {
    console.error('加载 GEO 数据失败:', error)
  } finally {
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
  padding: var(--page-padding, 12px);
}

.dashboard-container {
  max-width: 1400px;
  margin: 0 auto;
}

.main-content-area {
  display: flex;
  flex-direction: column;
  gap: var(--page-gap, 12px);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* E-E-A-T 网格 */
.eeat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

.eeat-item {
  text-align: center;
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

.eeat-score {
  font-size: 16px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

/* 平台列表 */
.platforms-list {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.platform-item {
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: 12px;
}

.platform-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.platform-name {
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.platform-sentiment {
  display: flex;
  gap: 12px;
  font-size: 13px;
}

.sentiment-pos { color: var(--el-color-success); }
.sentiment-neg { color: var(--el-color-danger); }
.sentiment-neu { color: var(--el-text-color-secondary); }

/* 引用列表 */
.mentions-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.mention-item {
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: 12px;
}

.mention-platform {
  margin-bottom: 8px;
}

.mention-query {
  font-weight: 500;
  color: var(--el-text-color-primary);
  margin-bottom: 8px;
}

.mention-excerpt {
  font-size: 13px;
  color: var(--el-text-color-regular);
  line-height: 1.6;
  margin-bottom: 8px;
  padding: 8px;
  background: var(--el-bg-color);
  border-radius: 6px;
}

.mention-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mention-time {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

@media (max-width: 1200px) {
  .eeat-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .platforms-list {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .eeat-grid {
    grid-template-columns: 1fr;
  }

  .platforms-list {
    grid-template-columns: 1fr;
  }
}
</style>
